"""Private OpenMind OM-0 worker client for the Prompt Evaluator API.

The model process communicates over stdin/stdout JSON Lines only. No model HTTP
endpoint, remote provider, or silent cloud fallback is created here.
"""
from __future__ import annotations

import atexit
import json
import os
import queue
import subprocess
import sys
import threading
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
MODEL_DIR = ROOT / "openmind" / "foundation_models"
WORKER = MODEL_DIR / "om0_worker.py"
DEFAULT_CHECKPOINT = ROOT / "openmind" / "artifacts" / "openmind-om0.pt"

class OpenMindRuntimeError(RuntimeError):
    pass

class OpenMindLocalRuntime:
    def __init__(self) -> None:
        self._process: subprocess.Popen[str] | None = None
        self._messages: queue.Queue[dict[str, Any]] = queue.Queue()
        self._lock = threading.Lock()
        self._reader: threading.Thread | None = None
        self._checkpoint = Path(os.environ.get("OPENMIND_CHECKPOINT", str(DEFAULT_CHECKPOINT))).expanduser()

    def status(self) -> dict[str, Any]:
        return {
            "backend": "openmind-om0",
            "model": "openmind-om0",
            "display_name": "Mộc",
            "worker_source_present": WORKER.is_file(),
            "checkpoint_present": self._checkpoint.is_file(),
            "ready": bool(self._process and self._process.poll() is None),
            "checkpoint_configured": str(self._checkpoint),
        }

    def _read_stdout(self) -> None:
        assert self._process is not None and self._process.stdout is not None
        for line in self._process.stdout:
            try:
                value = json.loads(line)
                if isinstance(value, dict):
                    self._messages.put(value)
            except json.JSONDecodeError:
                self._messages.put({"type": "protocol-error", "error": "Worker returned invalid JSON"})
        self._messages.put({"type": "worker-exit", "error": "OM-0 worker stopped"})

    def _start(self) -> None:
        if not WORKER.is_file():
            raise OpenMindRuntimeError(f"OM-0 worker source not found: {WORKER}")
        if not self._checkpoint.is_file():
            raise OpenMindRuntimeError(
                "OPENMIND_CHECKPOINT_MISSING: OM-0 has source code but no trained checkpoint. "
                "Train and review a valid checkpoint before inference."
            )
        python = os.environ.get("OPENMIND_PYTHON", sys.executable)
        device = os.environ.get("OPENMIND_DEVICE", "auto")
        self._process = subprocess.Popen(
            [python, "-I", str(WORKER), "--checkpoint", str(self._checkpoint), "--device", device],
            cwd=str(ROOT),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            encoding="utf-8",
            bufsize=1,
        )
        self._reader = threading.Thread(target=self._read_stdout, name="openmind-om0-reader", daemon=True)
        self._reader.start()
        try:
            ready = self._messages.get(timeout=float(os.environ.get("OPENMIND_START_TIMEOUT", "120")))
        except queue.Empty as exc:
            self._stop()
            raise OpenMindRuntimeError("Timed out while starting the OM-0 worker") from exc
        if ready.get("type") != "ready" or ready.get("ok") is not True:
            self._stop()
            raise OpenMindRuntimeError(str(ready.get("error") or ready.get("code") or "OM0_STARTUP_FAILED"))
    
    def _stop(self) -> None:
        process, self._process = self._process, None
        if process is None:
            return
        try:
            if process.stdin:
                process.stdin.write(json.dumps({"id": "shutdown", "op": "shutdown"}) + "\n")
                process.stdin.flush()
        except (BrokenPipeError, OSError):
            pass
        try:
            process.terminate()
            process.wait(timeout=3)
        except Exception:
            process.kill()

    def generate(self, messages: list[dict[str, str]], *, max_new_tokens: int = 3000, temperature: float = 0.1) -> str:
        with self._lock:
            if self._process is None or self._process.poll() is not None:
                self._start()
            assert self._process is not None and self._process.stdin is not None
            request_id = "prompt-evaluator"
            payload = {
                "id": request_id,
                "messages": messages,
                "max_new_tokens": max_new_tokens,
                "temperature": temperature,
            }
            try:
                self._process.stdin.write(json.dumps(payload, ensure_ascii=False) + "\n")
                self._process.stdin.flush()
                response = self._messages.get(timeout=float(os.environ.get("OPENMIND_INFERENCE_TIMEOUT", "180")))
            except queue.Empty as exc:
                self._stop()
                raise OpenMindRuntimeError("OM-0 inference timed out") from exc
            if response.get("id") != request_id:
                self._stop()
                raise OpenMindRuntimeError(str(response.get("error") or "Unexpected OM-0 worker response"))
            if response.get("ok") is not True:
                raise OpenMindRuntimeError(str(response.get("error") or response.get("code") or "OM0_INFERENCE_FAILED"))
            text = response.get("text")
            if not isinstance(text, str) or not text.strip():
                raise OpenMindRuntimeError("OM-0 returned an empty response")
            return text

    def close(self) -> None:
        with self._lock:
            self._stop()

runtime = OpenMindLocalRuntime()
atexit.register(runtime.close)
