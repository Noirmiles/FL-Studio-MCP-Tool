import sys

import pytest

from fltune import fl_client, midi_out
from fltune.fl_client import FLClient


def test_pack_short_puts_status_in_the_low_byte():
    assert midi_out.pack_short(0xBF, 1, 2) == 0x0201BF


@pytest.mark.parametrize("msg", [(0x10, 1, 1), (0xBF, 128, 1), (0xBF, 1, -1)])
def test_pack_short_rejects_invalid_bytes(msg):
    with pytest.raises(ValueError):
        midi_out.pack_short(*msg)


@pytest.mark.skipif(sys.platform != "win32", reason="winmm is Windows-only")
def test_opening_a_missing_port_fails():
    with pytest.raises(OSError, match="not found"):
        midi_out.open_output("no such port 123")


class _Port:
    def __init__(self):
        self.sent = []

    def send_short(self, *msg):
        self.sent.append(msg)

    def close(self):
        pass


def test_wake_recovers_when_loopmidi_starts_later(tmp_path, monkeypatch):
    ports, port = [], _Port()
    midi = fl_client._get_midi()        # the Mac has its own
    monkeypatch.setattr(midi, "get_output_names", lambda: list(ports))
    monkeypatch.setattr(midi, "open_output", lambda name: port)
    client = FLClient(bridge_dir=tmp_path)
    client._send_wake("a")
    assert client.ensure_wake() is False
    ports.append("FLTune-Midi")
    assert client.ensure_wake() is True
    client._send_wake("b")
    assert port.sent == [(0xBF, 1, 1)]
