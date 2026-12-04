#!/usr/bin/env python3
"""Offline teacher-data generation using only a locally trained OpenMind OM-0 checkpoint.

All generated records remain pending human review. This module does not call
third-party inference services, hosted endpoints or any HTTP service.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import tempfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PROMPTS = Path(__file__).with_name("teacher_prompts.jsonl")
DEFAULT_CHECKPOINT = REPOSITORY_ROOT / "artifacts" / "openmind-om0.pt"
MAX_RESPONSE_CHARS = 40_000
SYSTEM_INSTRUCTION = (
    "Create one supervised training example for an experimental language model. "
    "Answer the user task directly and accurately using original wording. Do not quote "
    "books, articles, song lyrics or other copyrighted passages. Do not reveal private "
    "chain-of-thought; provide concise explanations or verifiable steps when useful. "
    "Use only supplied context when a context is provided, and state when it is insufficient. "
    "Do not invent citations, sources, dates or facts. Keep the answer suitable for general education."
)
NATIVE_TEACHER = {
    "id": "openmind-om0",
    "name": "OpenMind OM-0",
    "provider": "openmind-native",
    "model_tag": "openmind-om0",
    "enabled": True,
    "distillation_allowed": True,
}


def load_teacher_registry(_catalog_path: Path | None = None) -> dict[str, dict[str, Any]]:
    """Expose only the OpenMind-owned local checkpoint as a training teacher."""
    return {NATIVE_TEACHER["id"]: dict(NATIVE_TEACHER)}


def read_prompts(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        raise FileNotFoundError(f"Prompt file does not exist: {path}")
    prompts: list[dict[str, str]] = []
    seen_ids: set[str] = set()
    with path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                item = json.loads(line)
            except json.JSONDecodeError as error:
                raise ValueError(f"{path}:{line_number}: invalid JSON: {error}") from error
            if not isinstance(item, dict):
                raise ValueError(f"{path}:{line_number}: prompt must be a JSON object")
            prompt_id, prompt, category = item.get("id"), item.get("prompt"), item.get("category", "general")
            if not isinstance(prompt_id, str) or not prompt_id.strip():
                raise ValueError(f"{path}:{line_number}: prompt id is required")
            if not isinstance(prompt, str) or not prompt.strip():
                raise ValueError(f"{path}:{line_number}: prompt text is required")
            if not isinstance(category, str):
                raise ValueError(f"{path}:{line_number}: category must be text")
            clean_id = prompt_id.strip()
            if clean_id in seen_ids:
                raise ValueError(f"{path}:{line_number}: duplicate prompt id {clean_id}")
            prompts.append({"id": clean_id, "prompt": prompt.strip(), "category": category.strip()})
            seen_ids.add(clean_id)
    if not prompts:
        raise ValueError("No training prompts were found")
    return prompts


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _read_existing_ids(path: Path) -> set[str]:
    ids: set[str] = set()
    if not path.exists():
        return ids
    with path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                item = json.loads(line)
            except json.JSONDecodeError as error:
                raise ValueError(f"{path}:{line_number}: existing output is invalid JSONL") from error
            if isinstance(item, dict):
                for key in ("id", "request_key_hash"):
                    if isinstance(item.get(key), str):
                        ids.add(item[key])
    return ids


def _generate_local_answer(model, tokenizer, torch_module, prompt: str, *, max_tokens: int, temperature: float) -> str:
    prompt_text = (
        "System:\n" + SYSTEM_INSTRUCTION + "\nUser:\n" + prompt.strip() + "\nAssistant:\n"
    )
    prompt_ids = tokenizer.encode(prompt_text, add_bos=True, add_eos=False)
    input_ids = torch_module.tensor([prompt_ids], dtype=torch_module.long, device=next(model.parameters()).device)
    with torch_module.inference_mode():
        output = model.generate(
            input_ids,
            max_new_tokens=max_tokens,
            temperature=temperature,
            top_k=40,
        )
    answer = tokenizer.decode(output[0, len(prompt_ids):].tolist()).strip()
    if not answer:
        raise RuntimeError("The local OM-0 checkpoint generated an empty answer; no sample was written.")
    if len(answer) > MAX_RESPONSE_CHARS:
        raise RuntimeError("OM-0 answer exceeded the maximum sample length.")
    return answer


def generate_samples(args) -> int:
    if __package__:
        from .om0_model import ByteTokenizer, torch
        from .om0_training import _choose_device, load_model
    else:
        from om0_model import ByteTokenizer, torch
        from om0_training import _choose_device, load_model

    checkpoint_path = Path(args.checkpoint).expanduser().resolve()
    device = _choose_device(args.device)
    model, checkpoint = load_model(checkpoint_path, device)
    training = checkpoint.get("training", {})
    steps = training.get("completed_steps", training.get("steps", 0)) if isinstance(training, dict) else 0
    if not isinstance(steps, int) or steps < 1:
        raise ValueError("Teacher generation requires a checkpoint with at least one completed training step.")
    checkpoint_hash = _sha256_file(checkpoint_path)
    profile = load_teacher_registry()["openmind-om0"]
    prompts = read_prompts(Path(args.prompts))
    if args.limit:
        prompts = prompts[:args.limit]

    output_path = Path(args.output).expanduser()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if output_path.exists() and not args.append:
        raise FileExistsError(f"{output_path} already exists; use --append or choose another output path")
    seen = _read_existing_ids(output_path)
    generated = 0

    with output_path.open("a", encoding="utf-8") as handle:
        for task in prompts:
            request_key = f"{profile['id']}:{checkpoint_hash}:{task['id']}"
            request_key_hash = hashlib.sha256(request_key.encode("utf-8")).hexdigest()
            if request_key_hash in seen:
                continue
            response = _generate_local_answer(
                model, ByteTokenizer(), torch, task["prompt"],
                max_tokens=args.max_tokens, temperature=args.temperature
            )
            record_id = hashlib.sha256(
                (request_key + "\n" + response).encode("utf-8")
            ).hexdigest()[:20]
            record = {
                "format_version": 1,
                "id": record_id,
                "request_key_hash": request_key_hash,
                "task_id": task["id"],
                "category": task["category"],
                "prompt": task["prompt"],
                "response": response,
                "review_status": "pending",
                "reviewed_by": None,
                "reviewed_at": None,
                "provenance": {
                    "source_kind": "openmind-native-checkpoint",
                    "provider": "openmind-native",
                    "teacher_id": profile["id"],
                    "model_tag": profile["model_tag"],
                    "checkpoint_sha256": checkpoint_hash,
                    "checkpoint_training_steps": steps,
                    "generated_at": datetime.now(timezone.utc).isoformat(),
                    "generation": {
                        "temperature": args.temperature,
                        "max_tokens": args.max_tokens,
                        "device": str(device),
                    },
                },
            }
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
            handle.flush()
            seen.update((request_key_hash, record_id))
            generated += 1
            print(f"pending review: {task['id']} <- {profile['id']} [{record_id}]")
    print(f"Generated {generated} new local samples. All samples are pending human review: {output_path}")
    return generated


def review_dataset(path: Path, sample_ids: set[str], decision: str, reviewer: str) -> int:
    if decision not in {"approved", "rejected"}:
        raise ValueError("decision must be approved or rejected")
    if not reviewer.strip():
        raise ValueError("reviewer must not be empty")
    if not sample_ids:
        raise ValueError("at least one sample id is required")
    if not path.is_file():
        raise FileNotFoundError(path)

    rows: list[dict[str, Any]] = []
    matched: set[str] = set()
    with path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as error:
                raise ValueError(f"{path}:{line_number}: invalid JSONL") from error
            if not isinstance(row, dict):
                raise ValueError(f"{path}:{line_number}: expected a JSON object")
            if row.get("id") in sample_ids:
                if row.get("review_status") != "pending":
                    raise ValueError(f"{row.get('id')} is not pending review")
                row["review_status"] = decision
                row["reviewed_by"] = reviewer.strip()
                row["reviewed_at"] = datetime.now(timezone.utc).isoformat()
                matched.add(row["id"])
            rows.append(row)

    missing = sample_ids - matched
    if missing:
        raise ValueError("Sample ids not found: " + ", ".join(sorted(missing)))

    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=path.parent, prefix=path.name + ".", suffix=".tmp", delete=False
    ) as temporary:
        temporary_path = Path(temporary.name)
        for row in rows:
            temporary.write(json.dumps(row, ensure_ascii=False) + "\n")
    temporary_path.replace(path)
    return len(matched)


def dataset_summary(path: Path) -> dict[str, Any]:
    counts: Counter[str] = Counter()
    teachers: Counter[str] = Counter()
    pending_ids: list[str] = []
    with path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as error:
                raise ValueError(f"{path}:{line_number}: invalid JSONL") from error
            if not isinstance(row, dict):
                raise ValueError(f"{path}:{line_number}: expected a JSON object")
            counts[str(row.get("review_status", "unknown"))] += 1
            provenance = row.get("provenance") or {}
            teachers[str(provenance.get("teacher_id", "unknown"))] += 1
            if row.get("review_status") == "pending":
                pending_ids.append(str(row.get("id", "missing-id")))
    return {
        "total": sum(counts.values()),
        "review_status": dict(counts),
        "teacher_counts": dict(teachers),
        "pending_ids": pending_ids,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Offline OpenMind OM-0 teacher-data pipeline")
    commands = parser.add_subparsers(dest="command", required=True)

    generate = commands.add_parser("generate", help="Generate pending-review samples from a local trained OM-0 checkpoint")
    generate.add_argument("--prompts", default=str(DEFAULT_PROMPTS))
    generate.add_argument("--output", required=True)
    generate.add_argument("--checkpoint", default=str(DEFAULT_CHECKPOINT))
    generate.add_argument("--device", choices=("auto", "cpu", "cuda", "mps"), default="auto")
    generate.add_argument("--max-tokens", type=int, default=512)
    generate.add_argument("--temperature", type=float, default=0.3)
    generate.add_argument("--limit", type=int, default=0)
    generate.add_argument("--append", action="store_true")
    generate.set_defaults(handler=generate_samples)

    review = commands.add_parser("review", help="Approve or reject samples after human inspection")
    review.add_argument("--input", required=True)
    review.add_argument("--ids", required=True)
    review.add_argument("--decision", choices=("approved", "rejected"), required=True)
    review.add_argument("--reviewed-by", required=True)

    def run_review(args):
        sample_ids = {part.strip() for part in args.ids.split(",") if part.strip()}
        changed = review_dataset(Path(args.input), sample_ids, args.decision, args.reviewed_by)
        print(f"Updated {changed} samples.")

    review.set_defaults(handler=run_review)

    summary = commands.add_parser("summary", help="Show review counts and pending sample ids")
    summary.add_argument("--input", required=True)
    summary.set_defaults(handler=lambda args: print(json.dumps(
        dataset_summary(Path(args.input)), ensure_ascii=False, indent=2
    )))
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if getattr(args, "max_tokens", 1) < 1 or getattr(args, "max_tokens", 1) > 4096:
        raise SystemExit("--max-tokens must be between 1 and 4096")
    if getattr(args, "limit", 0) < 0:
        raise SystemExit("--limit cannot be negative")
    if hasattr(args, "temperature") and not 0 <= args.temperature <= 2:
        raise SystemExit("--temperature must be between 0 and 2")
    args.handler(args)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (FileNotFoundError, FileExistsError, RuntimeError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        raise SystemExit(1)
