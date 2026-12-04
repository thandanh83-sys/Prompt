#!/usr/bin/env python3
"""Private JSON-lines bridge for local OM-0 inference (no HTTP listener)."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Isolated Python mode intentionally ignores user-site and PYTHONPATH. Add only
# this repository-owned model directory so the worker imports first-party code.
MODEL_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(MODEL_DIR))

from om0_model import ByteTokenizer, torch  # noqa: E402
from om0_training import _choose_device, load_model  # noqa: E402

MAX_LINE_BYTES = 1_100_000


def build_prompt(messages: list[dict[str, str]]) -> str:
    sections = []
    for index, message in enumerate(messages):
        if not isinstance(message, dict) or message.get("role") not in ("system", "user", "assistant"):
            raise ValueError(f"messages[{index}] has an unsupported role")
        content = message.get("content")
        if not isinstance(content, str):
            raise ValueError(f"messages[{index}].content must be text")
        sections.append(f"{message['role'].capitalize()}: {content}")
    if not any(message.get("role") == "user" for message in messages):
        raise ValueError("at least one user message is required")
    return "\n".join(sections) + "\nAssistant:"


def run(checkpoint: str, requested_device: str) -> int:
    device = _choose_device(requested_device)
    model, metadata = load_model(Path(checkpoint).expanduser(), device)
    tokenizer = ByteTokenizer()
    training = metadata.get("training", {}) if isinstance(metadata, dict) else {}
    print(json.dumps({
        "type": "ready",
        "ok": True,
        "model": "openmind-om0",
        "display_name": "Mộc",
        "device": str(device),
        "completed_steps": training.get("completed_steps", training.get("steps")) if isinstance(training, dict) else None
    }, ensure_ascii=False), flush=True)

    for raw_line in sys.stdin:
        # Initialize per-line state before parsing. Malformed JSON must produce
        # a protocol error, not trigger UnboundLocalError in the error handler.
        request = None
        if len(raw_line.encode("utf-8")) > MAX_LINE_BYTES:
            print(json.dumps({"ok": False, "code": "REQUEST_TOO_LARGE", "error": "request exceeds the 1 MiB limit"}), flush=True)
            continue
        try:
            request = json.loads(raw_line)
            if not isinstance(request, dict):
                raise ValueError("request must be a JSON object")
            request_id = request.get("id")
            if request.get("op") == "shutdown":
                print(json.dumps({"id": request_id, "ok": True, "shutdown": True}), flush=True)
                return 0
            messages = request.get("messages")
            if not isinstance(messages, list) or not messages:
                raise ValueError("messages must be a non-empty array")
            prompt = build_prompt(messages)
            max_new_tokens = request.get("max_new_tokens", 128)
            if isinstance(max_new_tokens, bool) or not isinstance(max_new_tokens, int) or not 1 <= max_new_tokens <= 4096:
                raise ValueError("max_new_tokens must be an integer between 1 and 4096")
            temperature = request.get("temperature", 0.8)
            if isinstance(temperature, bool) or not isinstance(temperature, (int, float)) or not 0 <= temperature <= 2:
                raise ValueError("temperature must be a number between 0 and 2")

            prompt_ids = tokenizer.encode(prompt, add_bos=True, add_eos=False)
            input_ids = torch.tensor([prompt_ids], dtype=torch.long, device=device)
            with torch.inference_mode():
                output = model.generate(
                    input_ids,
                    max_new_tokens=max_new_tokens,
                    temperature=float(temperature),
                    top_k=40,
                )
            answer = tokenizer.decode(output[0, len(prompt_ids):].tolist())
            print(json.dumps({
                "id": request_id,
                "ok": True,
                "model": "openmind-om0",
                "display_name": "Mộc",
                "text": answer,
                "finish_reason": "stop",
                "usage": {
                    "prompt_tokens": len(prompt_ids),
                    "completion_tokens": int(output.size(1) - len(prompt_ids)),
                },
            }, ensure_ascii=False), flush=True)
        except Exception as error:  # return bounded, local error details to the caller
            print(json.dumps({
                "id": request.get("id") if isinstance(request, dict) else None,
                "ok": False,
                "code": "OM0_INFERENCE_FAILED",
                "error": f"{type(error).__name__}: {error}"[:1000],
            }, ensure_ascii=False), flush=True)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--device", choices=("auto", "cpu", "cuda", "mps"), default="auto")
    args = parser.parse_args()
    try:
        return run(args.checkpoint, args.device)
    except Exception as error:
        print(json.dumps({
            "type": "startup-error",
            "ok": False,
            "error": f"{type(error).__name__}: {error}"[:1000],
        }), flush=True)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
