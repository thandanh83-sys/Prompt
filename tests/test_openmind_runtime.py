import pytest

from openmind.local_runtime import OpenMindLocalRuntime, OpenMindRuntimeError


def test_local_runtime_reports_checkpoint_state_without_starting_worker(tmp_path):
    runtime = OpenMindLocalRuntime()
    runtime._checkpoint = tmp_path / "not-trained.pt"

    status = runtime.status()

    assert status["backend"] == "openmind-om0"
    assert status["model"] == "openmind-om0"
    assert status["worker_source_present"] is True
    assert status["checkpoint_present"] is False
    assert status["ready"] is False


def test_local_runtime_fails_closed_when_checkpoint_is_missing(tmp_path):
    runtime = OpenMindLocalRuntime()
    runtime._checkpoint = tmp_path / "not-trained.pt"

    with pytest.raises(OpenMindRuntimeError, match="OPENMIND_CHECKPOINT_MISSING"):
        runtime._start()

    assert runtime._process is None
