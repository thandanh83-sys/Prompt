#!/usr/bin/env python3
"""OM-0 corpus validation, checkpoint management and model training."""
from __future__ import annotations
import hashlib
import json
import math
import random
import re
from dataclasses import asdict
from pathlib import Path
if __package__:
    from .om0_model import ByteTokenizer, ModelConfig, OpenMindDecoderLM, CHECKPOINT_SCHEMA_VERSION, TOKENIZER_VERSION, torch
else:
    from om0_model import ByteTokenizer, ModelConfig, OpenMindDecoderLM, CHECKPOINT_SCHEMA_VERSION, TOKENIZER_VERSION, torch

def _require_torch():
    if torch is None:
        raise RuntimeError("PyTorch is required. Install it in the local Python environment first.")


def _validate_corpus_manifest(data_path: Path, manifest_path: Path | None = None) -> dict:
    """Require an explicit, integrity-checked rights and privacy review before training."""
    data_path = data_path.expanduser().resolve()
    root = data_path if data_path.is_dir() else data_path.parent
    selected_manifest = Path(manifest_path).expanduser().resolve() if manifest_path else root / "manifest.json"
    if not selected_manifest.is_file():
        raise ValueError("Training requires a manifest.json with verified source, license, privacy review and file hashes.")
    try:
        manifest = json.loads(selected_manifest.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError("Dataset manifest is unreadable or invalid JSON") from error
    if not isinstance(manifest, dict) or manifest.get("schema_version") != 1:
        raise ValueError("Unsupported dataset manifest schema")
    if manifest.get("training_allowed") is not True:
        raise ValueError("Dataset manifest does not explicitly allow model training")
    if manifest.get("provenance_reviewed") is not True or manifest.get("rights_status") != "approved":
        raise ValueError("Dataset provenance and training rights must be reviewed and approved")
    if manifest.get("privacy_reviewed") is not True or manifest.get("privacy_review_status") != "approved":
        raise ValueError("Dataset privacy review must be approved before training")
    if not isinstance(manifest.get("license"), str) or not manifest["license"].strip():
        raise ValueError("Dataset manifest must record the exact license or documented permission")
    permitted = manifest.get("permitted_uses")
    if not isinstance(permitted, list) or "model-training" not in permitted:
        raise ValueError("Dataset license/permission must explicitly include model-training")
    if not isinstance(manifest.get("reviewed_by"), str) or not manifest["reviewed_by"].strip():
        raise ValueError("Dataset manifest must identify the reviewer")
    if not isinstance(manifest.get("reviewed_at"), str) or not manifest["reviewed_at"].strip():
        raise ValueError("Dataset manifest must record the review date")

    if data_path.is_file():
        selected_files = [data_path]
    elif data_path.is_dir():
        selected_files = sorted([*data_path.rglob("*.txt"), *data_path.rglob("*.jsonl")])
    else:
        raise FileNotFoundError("Training corpus path does not exist: " + str(data_path))
    if not selected_files:
        raise ValueError("No .txt or .jsonl training files found")
    records = manifest.get("files")
    if not isinstance(records, list):
        raise ValueError("Dataset manifest must list every training file")
    declared = {}
    for record in records:
        if not isinstance(record, dict) or not isinstance(record.get("path"), str):
            raise ValueError("Dataset manifest contains an invalid file record")
        relative = Path(record["path"])
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError("Dataset manifest file paths must stay inside the corpus directory")
        if relative.as_posix() in declared:
            raise ValueError("Dataset manifest contains duplicate file paths")
        declared[relative.as_posix()] = record
    actual_paths = set()
    for file_path in selected_files:
        try:
            relative = file_path.relative_to(root).as_posix()
        except ValueError as error:
            raise ValueError("Training files must remain inside the corpus directory") from error
        actual_paths.add(relative)
        record = declared.get(relative)
        if record is None:
            raise ValueError("Dataset manifest is missing training file: " + relative)
        payload = file_path.read_bytes()
        expected_size = record.get("size_bytes")
        expected_sha = record.get("git_blob_sha1")
        actual_sha = hashlib.sha1(b"blob " + str(len(payload)).encode("ascii") + b"\0" + payload).hexdigest()
        if expected_size != len(payload) or expected_sha != actual_sha:
            raise ValueError("Dataset file integrity check failed: " + relative)
    if actual_paths != set(declared):
        raise ValueError("Dataset manifest must match the selected training files exactly")
    return manifest


def _read_teacher_jsonl_documents(file_path: Path, tokenizer: ByteTokenizer) -> list[list[int]]:
    """Load reviewed teacher rows as independent training examples."""
    if __package__:
        from .teacher_data_pipeline import load_teacher_registry
    else:
        from teacher_data_pipeline import load_teacher_registry

    teachers = load_teacher_registry()
    token_documents: list[list[int]] = []
    approved_count = 0
    with file_path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as error:
                raise ValueError(f"{file_path}:{line_number}: invalid JSON: {error}") from error
            if not isinstance(record, dict):
                raise ValueError(f"{file_path}:{line_number}: each JSONL row must be an object")

            review_status = record.get("review_status")
            if review_status in ("pending", "rejected"):
                continue
            if review_status != "approved":
                raise ValueError(f"{file_path}:{line_number}: review_status must be pending, approved or rejected")
            reviewer = record.get("reviewed_by")
            if not isinstance(reviewer, str) or not reviewer.strip():
                raise ValueError(f"{file_path}:{line_number}: approved rows require reviewed_by")
            prompt = record.get("prompt")
            response = record.get("response")
            if not isinstance(prompt, str) or not prompt.strip():
                raise ValueError(f"{file_path}:{line_number}: approved rows require a non-empty prompt")
            if not isinstance(response, str) or not response.strip():
                raise ValueError(f"{file_path}:{line_number}: approved rows require a non-empty response")

            provenance = record.get("provenance")
            if not isinstance(provenance, dict) or provenance.get("source_kind") != "openmind-native-checkpoint":
                raise ValueError(f"{file_path}:{line_number}: unsupported teacher data provenance")
            teacher_id = provenance.get("teacher_id")
            profile = teachers.get(teacher_id)
            if not profile or not profile.get("enabled") or not profile.get("distillation_allowed"):
                raise ValueError(f"{file_path}:{line_number}: teacher is not approved in the OpenMind native teacher registry")
            if provenance.get("provider") != "openmind-native":
                raise ValueError(f"{file_path}:{line_number}: only OpenMind native checkpoint samples are accepted")
            if provenance.get("model_tag") != profile.get("model_tag"):
                raise ValueError(f"{file_path}:{line_number}: teacher model identity does not match the native registry")
            checkpoint_hash = provenance.get("checkpoint_sha256")
            if not isinstance(checkpoint_hash, str) or not re.fullmatch(r"[0-9a-f]{64}", checkpoint_hash):
                raise ValueError(f"{file_path}:{line_number}: a valid source checkpoint SHA-256 is required")

            conversation = f"User:\n{prompt.strip()}\nAssistant:\n{response.strip()}\n"
            token_documents.append(tokenizer.encode(conversation))
            approved_count += 1

    return token_documents if approved_count else []

def _read_teacher_jsonl(file_path: Path, tokenizer: ByteTokenizer) -> list[int]:
    """Compatibility helper that flattens individually reviewed teacher rows."""
    return [
        token for document in _read_teacher_jsonl_documents(file_path, tokenizer)
        for token in document
    ]


def _read_corpus_documents(data_path: Path, tokenizer: ByteTokenizer) -> list[tuple[str, list[int]]]:
    """Read each independently sourced file as a separate split unit."""
    if not data_path.exists():
        raise FileNotFoundError(f"Training corpus does not exist: {data_path}")
    if data_path.is_file():
        if data_path.suffix.lower() not in (".txt", ".jsonl"):
            raise ValueError("A training file must use .txt or reviewed .jsonl")
        files = [data_path]
    else:
        files = sorted([*data_path.rglob("*.txt"), *data_path.rglob("*.jsonl")])
    if not files:
        raise ValueError("No .txt or .jsonl training files found in the supplied corpus directory")

    documents: list[tuple[str, list[int]]] = []
    for file_path in files:
        if file_path.suffix.lower() == ".jsonl":
            for row_index, token_ids in enumerate(
                _read_teacher_jsonl_documents(file_path, tokenizer), start=1
            ):
                documents.append((file_path.as_posix() + "#row-" + str(row_index), token_ids))
            continue
        text = file_path.read_text(encoding="utf-8")
        token_ids = tokenizer.encode(text) if text.strip() else []
        if token_ids:
            documents.append((file_path.as_posix(), token_ids))
    if not documents:
        raise ValueError(
            "No usable training text found. Teacher JSONL rows must be manually reviewed and marked approved."
        )
    return documents


def _read_corpus(data_path: Path, tokenizer: ByteTokenizer) -> list[int]:
    """Compatibility helper returning a flattened stream; training uses document units."""
    return [token for _, document in _read_corpus_documents(data_path, tokenizer) for token in document]


def _choose_device(requested: str):
    _require_torch()
    if requested != "auto":
        if requested == "cuda" and not torch.cuda.is_available():
            raise RuntimeError("CUDA was requested but is unavailable")
        if requested == "mps" and not (hasattr(torch.backends, "mps") and torch.backends.mps.is_available()):
            raise RuntimeError("MPS was requested but is unavailable")
        return torch.device(requested)
    if torch.cuda.is_available():
        return torch.device("cuda")
    if hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
        return torch.device("mps")
    return torch.device("cpu")


def _sample_batch(tokens, batch_size: int, sequence_length: int, device):
    if tokens.numel() <= sequence_length + 1:
        raise ValueError("Corpus split is too small for the configured sequence length")
    starts = torch.randint(0, tokens.numel() - sequence_length, (batch_size,))
    x = torch.stack([tokens[start:start + sequence_length] for start in starts])
    y = torch.stack([tokens[start + 1:start + sequence_length + 1] for start in starts])
    return x.to(device), y.to(device)


def _estimate_loss(model, tokens, *, batch_size: int, sequence_length: int, device, batches: int = 5):
    model.eval()
    values = []
    with torch.no_grad():
        for _ in range(batches):
            x, y = _sample_batch(tokens, batch_size, sequence_length, device)
            _, loss = model(x, y)
            values.append(float(loss.item()))
    model.train()
    return sum(values) / len(values)


def _load_checkpoint_file(checkpoint_path: Path, device):
    if not checkpoint_path.is_file():
        raise FileNotFoundError("OM-0 checkpoint does not exist: " + str(checkpoint_path))
    checkpoint = torch.load(checkpoint_path, map_location=device, weights_only=True)
    if not isinstance(checkpoint, dict):
        raise ValueError("OM-0 checkpoint must be a dictionary")
    if checkpoint.get("schema_version") != CHECKPOINT_SCHEMA_VERSION:
        raise ValueError("Unsupported OM-0 checkpoint schema")
    if checkpoint.get("model_id") != "openmind-om0" or checkpoint.get("tokenizer") != TOKENIZER_VERSION:
        raise ValueError("Checkpoint identity or tokenizer version is invalid")
    if not isinstance(checkpoint.get("model_config"), dict) or not isinstance(checkpoint.get("state_dict"), dict):
        raise ValueError("Checkpoint is missing model configuration or weights")
    return checkpoint

def train(args) -> dict:
    _require_torch()
    random.seed(args.seed)
    torch.manual_seed(args.seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(args.seed)

    device = _choose_device(args.device)
    resume_checkpoint = None
    if args.resume:
        resume_checkpoint = _load_checkpoint_file(Path(args.resume), device)
        config = ModelConfig(**resume_checkpoint["model_config"]).validate()
        if args.seq_len is not None and args.seq_len != config.max_seq_len:
            raise ValueError(
                "Resume checkpoint uses seq_len=" + str(config.max_seq_len)
                + "; omit --seq-len or use that exact value"
            )
        sequence_length = config.max_seq_len
    else:
        sequence_length = args.seq_len or 128
        config = ModelConfig(
            max_seq_len=sequence_length, d_model=args.d_model, n_layers=args.layers,
            n_heads=args.heads, n_kv_heads=args.kv_heads,
            position_embedding_type=args.position_embedding, rope_theta=args.rope_theta,
            dropout=args.dropout,
        ).validate()

    manifest = _validate_corpus_manifest(Path(args.data), getattr(args, "manifest", None))
    dataset_fingerprint = hashlib.sha256(
        json.dumps(manifest.get("files", []), sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    documents = _read_corpus_documents(Path(args.data), ByteTokenizer())
    if len(documents) < 2:
        raise ValueError(
            "Document-level validation requires at least two independent source files. "
            "Split the corpus into separate source documents; do not split one document "
            "into random token windows because that leaks source content across validation."
        )
    random.Random(args.seed).shuffle(documents)
    validation_count = max(1, int(round(len(documents) * 0.1)))
    validation_documents = documents[:validation_count]
    train_documents = documents[validation_count:]
    train_ids = [token for _, document in train_documents for token in document]
    validation_ids = [token for _, document in validation_documents for token in document]
    token_ids = train_ids + validation_ids
    train_tokens = torch.tensor(train_ids, dtype=torch.long)
    validation_tokens = torch.tensor(validation_ids, dtype=torch.long)
    if train_tokens.numel() <= sequence_length + 1 or validation_tokens.numel() <= sequence_length + 1:
        raise ValueError(
            "Train and validation document groups must each contain more than "
            "sequence_length + 1 byte tokens. Add more independent source documents "
            "or use a smaller --seq-len."
        )

    if resume_checkpoint is None:
        model = OpenMindDecoderLM(config).to(device)
        optimizer = torch.optim.AdamW(model.parameters(), lr=args.learning_rate)
        start_step = 0
        best_validation_loss = float("inf")
    else:
        model = OpenMindDecoderLM(config).to(device)
        model.load_state_dict(resume_checkpoint["state_dict"], strict=True)
        optimizer = torch.optim.AdamW(model.parameters(), lr=args.learning_rate)
        optimizer_state = resume_checkpoint.get("optimizer_state_dict")
        optimizer_restored = isinstance(optimizer_state, dict)
        if optimizer_restored:
            optimizer.load_state_dict(optimizer_state)
            for group in optimizer.param_groups:
                group["lr"] = args.learning_rate
        training_state = resume_checkpoint.get("training", {})
        start_step = max(0, int(training_state.get("steps", 0)))
        try:
            best_validation_loss = float(training_state.get("best_validation_loss", float("inf")))
        except (TypeError, ValueError):
            best_validation_loss = float("inf")
        if training_state.get("dataset_fingerprint") != dataset_fingerprint:
            best_validation_loss = float("inf")
            print("Dataset fingerprint changed or is absent; resetting the previous best validation loss.")
        print(
            "Resuming OM-0 from " + str(args.resume) + " at step " + str(start_step)
            + "; optimizer_state="
            + ("restored" if optimizer_restored else "not present (fresh AdamW state)")
        )

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if resume_checkpoint is not None and Path(args.resume).resolve() != output_path.resolve():
        # Preserve the starting checkpoint at the requested destination even if
        # the new validation loss does not beat the previous run's best value.
        torch.save(resume_checkpoint, output_path)

    parameter_count = sum(parameter.numel() for parameter in model.parameters())
    print(
        "OM-0 training on " + str(device) + "; parameters=" + format(parameter_count, ",")
        + "; additional_steps=" + str(args.steps)
        + "; total_target_step=" + str(start_step + args.steps)
    )
    print(
        "Corpus byte-tokens=" + format(len(token_ids), ",")
        + "; train=" + format(train_tokens.numel(), ",")
        + "; validation=" + format(validation_tokens.numel(), ",")
        + "; sequence_length=" + str(sequence_length)
        + "; batch_size=" + str(args.batch_size)
        + "; grad_accumulation=" + str(args.grad_accumulation)
        + "; effective_batch_size=" + str(args.batch_size * args.grad_accumulation)
        + "; source_documents=" + str(len(documents))
        + "; train_documents=" + str(len(train_documents))
        + "; validation_documents=" + str(len(validation_documents))
        + "; dataset_id=" + str(manifest.get("dataset_id", "unspecified"))
        + "; position_embedding=" + config.position_embedding_type
        + "; query_heads=" + str(config.n_heads)
        + "; key_value_heads=" + str(config.effective_kv_heads)
    )

    for step in range(start_step + 1, start_step + args.steps + 1):
        model.train()
        optimizer.zero_grad(set_to_none=True)
        for _micro_step in range(args.grad_accumulation):
            x, y = _sample_batch(train_tokens, args.batch_size, sequence_length, device)
            _, loss = model(x, y)
            (loss / args.grad_accumulation).backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), args.grad_clip)
        optimizer.step()
        if step == start_step + 1 or step % args.eval_every == 0 or step == start_step + args.steps:
            train_loss = _estimate_loss(
                model, train_tokens, batch_size=args.batch_size,
                sequence_length=sequence_length, device=device,
            )
            validation_loss = _estimate_loss(
                model, validation_tokens, batch_size=args.batch_size,
                sequence_length=sequence_length, device=device,
            )
            print("step=" + str(step) + " train_loss=" + format(train_loss, ".4f")
                  + " validation_loss=" + format(validation_loss, ".4f"))
            if validation_loss < best_validation_loss:
                best_validation_loss = validation_loss
                checkpoint = {
                    "schema_version": CHECKPOINT_SCHEMA_VERSION,
                    "model_id": "openmind-om0",
                    "model_config": asdict(config),
                    "tokenizer": TOKENIZER_VERSION,
                    "state_dict": model.state_dict(),
                    "optimizer_state_dict": optimizer.state_dict(),
                    "training": {
                        "steps": step,
                        "completed_steps": step,
                        "seed": args.seed,
                        "best_validation_loss": best_validation_loss,
                        "initialization": "random",
                        "architecture": "om0-rope-gqa" if config.position_embedding_type == "rotary" else "om0-learned-position",
                        "created_by": "OpenMind OM-0",
                        "continued_from": str(args.resume) if args.resume else None,
                        "dataset_id": manifest.get("dataset_id"),
                        "source_document_count": len(documents),
                        "train_document_count": len(train_documents),
                        "validation_document_count": len(validation_documents),
                        "split_seed": args.seed,
                        "split_strategy": "document-level-v1",
                        "micro_batch_size": args.batch_size,
                        "gradient_accumulation_steps": args.grad_accumulation,
                        "effective_batch_size": args.batch_size * args.grad_accumulation,
                        "dataset_fingerprint": dataset_fingerprint,
                    },
                }
                torch.save(checkpoint, output_path)

    print("Best checkpoint saved to " + str(output_path))
    return {
        "ok": True,
        "checkpoint": str(output_path),
        "best_validation_loss": best_validation_loss,
        "completed_steps": start_step + args.steps,
    }


def load_model(checkpoint_path: Path, device):
    _require_torch()
    checkpoint = _load_checkpoint_file(checkpoint_path, device)
    config = ModelConfig(**checkpoint["model_config"]).validate()
    model = OpenMindDecoderLM(config).to(device)
    model.load_state_dict(checkpoint["state_dict"], strict=True)
    model.eval()
    return model, checkpoint

def evaluate_checkpoint(
    checkpoint_path: Path,
    data_path: Path,
    *,
    manifest_path: Path | None = None,
    requested_device: str = "auto",
) -> dict:
    """Evaluate a checkpoint on an independently approved corpus."""
    manifest = _validate_corpus_manifest(data_path, manifest_path)
    dataset_fingerprint = hashlib.sha256(
        json.dumps(manifest.get("files", []), sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    device = _choose_device(requested_device)
    model, checkpoint = load_model(checkpoint_path, device)
    training_state = checkpoint.get("training", {})
    training_fingerprint = (
        training_state.get("dataset_fingerprint") if isinstance(training_state, dict) else None
    )
    if training_fingerprint and training_fingerprint == dataset_fingerprint:
        raise ValueError("Evaluation corpus fingerprint matches the training corpus; use a separate held-out corpus.")

    documents = _read_corpus_documents(Path(data_path), ByteTokenizer())
    sequence_length = model.config.max_seq_len
    negative_log_likelihood = 0.0
    target_tokens = 0
    model.eval()
    with torch.no_grad():
        for _name, document in documents:
            for start in range(0, len(document) - 1, sequence_length):
                targets = document[start + 1:start + sequence_length + 1]
                inputs = document[start:start + len(targets)]
                if not inputs or not targets:
                    continue
                input_tensor = torch.tensor([inputs], dtype=torch.long, device=device)
                target_tensor = torch.tensor([targets], dtype=torch.long, device=device)
                _, loss = model(input_tensor, target_tensor)
                count = len(targets)
                negative_log_likelihood += float(loss.item()) * count
                target_tokens += count

    if target_tokens == 0:
        raise ValueError("Evaluation corpus contains no next-token targets.")
    average_loss = negative_log_likelihood / target_tokens
    checkpoint_digest = hashlib.sha256(Path(checkpoint_path).read_bytes()).hexdigest()
    return {
        "ok": True,
        "model_id": checkpoint["model_id"],
        "checkpoint_sha256": checkpoint_digest,
        "dataset_id": manifest.get("dataset_id"),
        "dataset_fingerprint": dataset_fingerprint,
        "documents_evaluated": len(documents),
        "target_tokens": target_tokens,
        "average_cross_entropy": average_loss,
        "perplexity": math.exp(average_loss) if average_loss < 700 else None,
        "device": str(device),
        "training_dataset_fingerprint_present": bool(training_fingerprint),
        "note": "Keep this held-out corpus untouched by training and model selection.",
    }


def inspect_checkpoint(checkpoint_path: Path, requested_device: str = "auto") -> dict:
    """Validate a real checkpoint and its strict model weights without generating text."""
    path = Path(checkpoint_path).expanduser()
    if not path.is_file():
        return {
            "ok": False,
            "status": "missing",
            "code": "OM0_CHECKPOINT_NOT_FOUND",
            "checkpoint": str(path),
        }
    try:
        device = _choose_device(requested_device)
        _, checkpoint = load_model(path, device)
        stat = path.stat()
        training = checkpoint.get("training", {})
        return {
            "ok": True,
            "status": "ready",
            "model_id": checkpoint["model_id"],
            "checkpoint": str(path.resolve()),
            "size_bytes": stat.st_size,
            "device": str(device),
            "completed_steps": training.get("completed_steps", training.get("steps")) if isinstance(training, dict) else None,
            "best_validation_loss": training.get("best_validation_loss") if isinstance(training, dict) else None,
            "tokenizer": checkpoint["tokenizer"],
            "schema_version": checkpoint["schema_version"],
        }
    except Exception as error:
        return {
            "ok": False,
            "status": "invalid",
            "code": "OM0_CHECKPOINT_INVALID",
            "checkpoint": str(path),
            "error_type": type(error).__name__,
        }


def generate(args) -> str:
    device = _choose_device(args.device)
    model, _ = load_model(Path(args.checkpoint), device)
    tokenizer = ByteTokenizer()
    prompt_ids = tokenizer.encode(args.prompt, add_bos=True, add_eos=False)
    input_ids = torch.tensor([prompt_ids], dtype=torch.long, device=device)
    output = model.generate(input_ids, max_new_tokens=args.max_new_tokens,
                            temperature=args.temperature, top_k=args.top_k)
    text = tokenizer.decode(output[0, len(prompt_ids):].tolist())
    print(text, end="")
    return text
