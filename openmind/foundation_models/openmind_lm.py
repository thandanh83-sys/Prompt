#!/usr/bin/env python3
"""OpenMind OM-0 CLI entrypoint with backwards-compatible public imports."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
if __package__:
    from .om0_model import ByteTokenizer, ModelConfig, OpenMindDecoderLM, torch, TOKENIZER_VERSION, CHECKPOINT_SCHEMA_VERSION
    from .om0_training import _read_teacher_jsonl, _read_corpus, _choose_device, _sample_batch, _estimate_loss, _load_checkpoint_file, train, load_model, generate, inspect_checkpoint, evaluate_checkpoint
    from .om0_server import serve
else:
    from om0_model import ByteTokenizer, ModelConfig, OpenMindDecoderLM, torch, TOKENIZER_VERSION, CHECKPOINT_SCHEMA_VERSION
    from om0_training import _read_teacher_jsonl, _read_corpus, _choose_device, _sample_batch, _estimate_loss, _load_checkpoint_file, train, load_model, generate, inspect_checkpoint, evaluate_checkpoint
    from om0_server import serve

def checkpoint_status(args):
    import json
    result = inspect_checkpoint(args.checkpoint, args.device)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if not result["ok"]:
        raise SystemExit(2)
    return result

def evaluate_command(args):
    result = evaluate_checkpoint(
        Path(args.checkpoint),
        Path(args.data),
        manifest_path=Path(args.manifest) if args.manifest else None,
        requested_device=args.device,
    )
    rendered = json.dumps(result, ensure_ascii=False, indent=2)
    print(rendered)
    if args.output:
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(rendered + "\n", encoding="utf-8")
    return result


def build_parser():
    parser = argparse.ArgumentParser(description="OpenMind OM-0 from-scratch byte-level language model")
    commands = parser.add_subparsers(dest="command", required=True)
    train_parser = commands.add_parser("train", help="Train OM-0 from random initialization")
    train_parser.add_argument("--data", required=True, help="Owned/licensed .txt corpus or directory containing .txt and human-approved teacher .jsonl files")
    train_parser.add_argument("--manifest", help="Dataset rights/provenance manifest; defaults to manifest.json beside the corpus")
    train_parser.add_argument("--output", default="artifacts/openmind-om0.pt")
    train_parser.add_argument("--steps", type=int, default=1000, help="Number of additional training steps")
    train_parser.add_argument("--resume", help="Continue from an existing OM-0 checkpoint")
    train_parser.add_argument(
        "--seq-len", type=int, default=None,
        help="Sequence length (default 128 for new training; resume uses the checkpoint value)",
    )
    train_parser.add_argument("--d-model", type=int, default=128)
    train_parser.add_argument("--layers", type=int, default=4)
    train_parser.add_argument("--heads", type=int, default=4)
    train_parser.add_argument("--kv-heads", type=int, default=2, help="Number of key/value heads for grouped-query attention")
    train_parser.add_argument("--position-embedding", choices=("rotary", "learned"), default="rotary")
    train_parser.add_argument("--rope-theta", type=float, default=10000.0)
    train_parser.add_argument("--dropout", type=float, default=0.1)
    train_parser.add_argument("--batch-size", type=int, default=16)
    train_parser.add_argument(
        "--grad-accumulation", type=int, default=1,
        help="Micro-batches per optimizer step; increases effective batch size without holding all samples in memory",
    )
    train_parser.add_argument("--learning-rate", type=float, default=3e-4)
    train_parser.add_argument("--grad-clip", type=float, default=1.0)
    train_parser.add_argument("--eval-every", type=int, default=100)
    train_parser.add_argument("--seed", type=int, default=42)
    train_parser.add_argument("--device", choices=("auto", "cpu", "cuda", "mps"), default="auto")
    train_parser.set_defaults(handler=train)

    generate_parser = commands.add_parser("generate", help="Generate text from a trained OM-0 checkpoint")
    generate_parser.add_argument("--checkpoint", required=True)
    generate_parser.add_argument("--prompt", required=True)
    generate_parser.add_argument("--max-new-tokens", type=int, default=100)
    generate_parser.add_argument("--temperature", type=float, default=0.8)
    generate_parser.add_argument("--top-k", type=int, default=40)
    generate_parser.add_argument("--device", choices=("auto", "cpu", "cuda", "mps"), default="auto")
    generate_parser.set_defaults(handler=generate)

    evaluate_parser = commands.add_parser("evaluate", help="Evaluate a checkpoint on an independent approved corpus")
    evaluate_parser.add_argument("--checkpoint", required=True)
    evaluate_parser.add_argument("--data", required=True)
    evaluate_parser.add_argument("--manifest", help="Dataset manifest; defaults to manifest.json beside the corpus")
    evaluate_parser.add_argument("--device", choices=("auto", "cpu", "cuda", "mps"), default="auto")
    evaluate_parser.add_argument("--output", help="Optional JSON report path")
    evaluate_parser.set_defaults(handler=evaluate_command)

    # Inference runs in-process through the private stdio worker; no HTTP model server exists.

    status_parser = commands.add_parser("status", help="Validate the configured OM-0 checkpoint and model weights")
    status_parser.add_argument("--checkpoint", default="artifacts/openmind-om0.pt")
    status_parser.add_argument("--device", choices=("auto", "cpu", "cuda", "mps"), default="auto")
    status_parser.set_defaults(handler=checkpoint_status)
    return parser

def main(argv: list[str] | None = None):
    args = build_parser().parse_args(argv)
    if args.command == "train":
        if args.steps < 1 or args.batch_size < 1 or args.grad_accumulation < 1 or args.eval_every < 1:
            raise SystemExit("steps, batch-size, grad-accumulation and eval-every must be positive")
        if (args.seq_len is not None and args.seq_len < 8) or args.grad_clip <= 0 or args.learning_rate <= 0:
            raise SystemExit("sequence length, grad-clip and learning-rate must be positive")
        if args.kv_heads < 1 or args.heads % args.kv_heads:
            raise SystemExit("kv-heads must be positive and divide heads")
        if args.rope_theta <= 0:
            raise SystemExit("rope-theta must be positive")
    args.handler(args)

if __name__ == "__main__":
    main()
