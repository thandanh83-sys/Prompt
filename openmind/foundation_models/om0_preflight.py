#!/usr/bin/env python3
"""Read-only hardware and corpus readiness check for native OpenMind training."""
from __future__ import annotations
import argparse
import json
import os
import platform
import shutil
import sys
from pathlib import Path


def _physical_memory_bytes() -> int | None:
    if os.name == "nt":
        try:
            import ctypes
            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]
            status = MEMORYSTATUSEX()
            status.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                return int(status.ullTotalPhys)
        except Exception:
            return None
    try:
        return int(os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE"))
    except (AttributeError, OSError, ValueError):
        return None


def _torch_status() -> dict:
    try:
        import torch
    except Exception as error:
        return {"installed": False, "error": type(error).__name__}
    cuda = bool(torch.cuda.is_available())
    mps = bool(hasattr(torch.backends, "mps") and torch.backends.mps.is_available())
    result = {
        "installed": True, "version": str(torch.__version__),
        "cuda_available": cuda, "mps_available": mps,
        "device": "cuda" if cuda else ("mps" if mps else "cpu"),
    }
    if cuda:
        try:
            result["gpu_name"] = torch.cuda.get_device_name(0)
            result["gpu_vram_bytes"] = int(torch.cuda.get_device_properties(0).total_memory)
        except Exception:
            pass
    return result


def build_report(repo_root: Path, data_path: Path | None = None) -> dict:
    repo_root = repo_root.resolve()
    usage = shutil.disk_usage(repo_root)
    memory = _physical_memory_bytes()
    torch_info = _torch_status()
    report = {
        "report_schema": 1,
        "tool": "OpenMind OM-0 Training Preflight",
        "read_only": True,
        "system": {
            "os": platform.platform(), "python": sys.version.split()[0],
            "cpu": platform.processor() or "unknown", "logical_cpu_count": os.cpu_count(),
            "physical_memory_bytes": memory,
            "physical_memory_gib": round(memory / (1024 ** 3), 2) if memory else None,
            "disk_free_bytes": int(usage.free),
            "disk_free_gib": round(usage.free / (1024 ** 3), 2),
        },
        "pytorch": torch_info,
        "corpus": {"path": None, "manifest_status": "not-checked"},
        "recommendation": {
            "profile": "cpu-smoke-test",
            "architecture": {"d_model": 64, "layers": 2, "heads": 2,
                             "kv_heads": 1, "sequence_length": 64, "batch_size": 1},
            "warning": "Smoke-test profile only; not a useful general-purpose assistant model.",
        },
        "ready_for_training": False, "blockers": [],
    }
    if not torch_info["installed"]:
        report["blockers"].append("PyTorch is not installed in this Python environment.")
    if not torch_info.get("cuda_available") and not torch_info.get("mps_available"):
        report["blockers"].append("No supported accelerator detected; CPU is for small smoke tests only.")
    if usage.free < 20 * (1024 ** 3):
        report["blockers"].append("Less than 20 GiB free disk space; reserve space before training.")
    if data_path is not None:
        selected = data_path.expanduser().resolve()
        report["corpus"]["path"] = str(selected)
        if not selected.exists():
            report["corpus"]["manifest_status"] = "missing-path"
            report["blockers"].append("The selected corpus path does not exist.")
        else:
            try:
                try:
                    from .om0_training import _validate_corpus_manifest
                except ImportError:
                    sys.path.insert(0, str(Path(__file__).resolve().parent))
                    from om0_training import _validate_corpus_manifest
                manifest = _validate_corpus_manifest(selected)
                report["corpus"]["manifest_status"] = "approved-and-integrity-checked"
                report["corpus"]["dataset_id"] = manifest.get("dataset_id")
                report["corpus"]["file_count"] = len(manifest.get("files", []))
            except Exception as error:
                report["corpus"]["manifest_status"] = "blocked"
                report["corpus"]["manifest_error"] = str(error)
                report["blockers"].append("Corpus validation failed: " + str(error))
    report["ready_for_training"] = (
        torch_info["installed"]
        and report["corpus"]["manifest_status"] == "approved-and-integrity-checked"
        and usage.free >= 20 * (1024 ** 3)
        and (torch_info.get("cuda_available") or torch_info.get("mps_available"))
    )
    report["status"] = "hardware-and-corpus-gates-passed" if report["ready_for_training"] else "preflight-only"
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--data", type=Path, help="Optional approved corpus path to validate")
    parser.add_argument("--json", type=Path, help="Optional path to write the JSON report")
    args = parser.parse_args(argv)
    report = build_report(args.repo_root, args.data)
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    print(rendered)
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(rendered + "\n", encoding="utf-8")
    return 0 if report["ready_for_training"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
