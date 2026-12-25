"""Real pipeline controller with a fake microphone and transcription."""
import numpy as np
import execution.files as files
import main


def test_create_and_cancel_delete_through_controller(tmp_path, monkeypatch):
    workspace = tmp_path / "workspace"
    monkeypatch.setattr(main, "SAFE_WORKSPACE", workspace)
    monkeypatch.setattr(files, "WORKSPACE", workspace)
    monkeypatch.setattr(main, "record", lambda: np.ones(16000, dtype=np.float32))
    monkeypatch.setattr(main, "transcribe", lambda audio, language: ("Create a file called notes", "en"))
    c = main.VoicePipelineController()
    events = []
    c(events.append, "en", lambda prompt: False)
    assert (workspace / "notes.txt").exists()
    assert any(e.stage == "execution" and e.state == "completed" for e in events)

    monkeypatch.setattr(main, "transcribe", lambda audio, language: ("Delete notes", "en"))
    events.clear()
    c(events.append, "en", lambda prompt: False)
    assert (workspace / "notes.txt").exists()
    assert any(e.stage == "execution" and e.state == "cancelled" for e in events)
