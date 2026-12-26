"""Keep tests away from a real FL Studio: with loopMIDI running, a test could
otherwise change the open project."""
import pytest


@pytest.fixture(autouse=True)
def no_real_midi(monkeypatch):
    from fltune import midi_out
    monkeypatch.setattr(midi_out, "get_output_names", lambda: [])
    monkeypatch.setattr(midi_out, "get_input_names", lambda: [])
