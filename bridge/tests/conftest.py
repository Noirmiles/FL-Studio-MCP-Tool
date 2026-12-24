"""Keep tests away from the real Windows Credential Manager, and from a real
FL Studio: with loopMIDI running, a test could otherwise change the open project."""
import importlib.util
import os
from pathlib import Path

# Draw the app's windows in memory, not on the desktop.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import keyring
import pytest
from keyring.backend import KeyringBackend
from keyring.errors import PasswordDeleteError


# The older chat app's tests need its own packages (the chat-app extra).
if importlib.util.find_spec("PySide6") is None:
    collect_ignore = [p.name for p in Path(__file__).parent.glob("test_*.py")
                      if any(name in p.read_text(encoding="utf-8") for name in
                             ("PySide6", "app.ui", "app.worker", "app.suggestion_runner", "app import threads",
                              "openai_client", "ollama_client", "advisor_client", "chat_shared"))]


class MemoryKeyring(KeyringBackend):
    priority = 1

    def __init__(self):
        super().__init__()
        self.saved = {}

    def get_password(self, service, username):
        return self.saved.get((service, username))

    def set_password(self, service, username, password):
        self.saved[(service, username)] = password

    def delete_password(self, service, username):
        if self.saved.pop((service, username), None) is None:
            raise PasswordDeleteError("not found")


@pytest.fixture(autouse=True)
def memory_keyring():
    real = keyring.get_keyring()
    fake = MemoryKeyring()
    keyring.set_keyring(fake)
    yield fake
    keyring.set_keyring(real)


@pytest.fixture(autouse=True)
def no_real_midi(monkeypatch):
    from app import midi_out
    monkeypatch.setattr(midi_out, "get_output_names", lambda: [])
    monkeypatch.setattr(midi_out, "get_input_names", lambda: [])
