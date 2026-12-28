"""Mac support. All but the last test run anywhere."""
import ctypes
import subprocess
import sys
import time

import pytest

from fltune import error_log, mac, mcp_server, midi_mac, setup_command
from fltune.piano_roll import SCRIPT_NAME, Note, PianoRollError
from tests.test_mcp_server import TOOLS, Caller, fl  # noqa: F401
from tests.test_menus_and_playlist import DirectClient

WINDOWS_ONLY = mac.WINDOWS_ONLY         # before conftest empties it


@pytest.fixture
def call(tmp_path, fl, monkeypatch):  # noqa: F811
    monkeypatch.setattr(mac, "WINDOWS", False)
    monkeypatch.setattr(mac, "WINDOWS_ONLY", WINDOWS_ONLY)
    client = DirectClient(bridge_dir=tmp_path / "Settings" / "Hardware" / "FLTune Support")
    client.script = fl
    return Caller(mcp_server.build_server(client, require_wake=False))


def test_tools_that_need_windows_say_so(call):
    assert WINDOWS_ONLY < TOOLS
    assert "only on Windows so far" in call.error("add_effect", track=1, plugin="Fruity Limiter")
    assert "only on Windows so far" in call.error("export_song", name="x")
    assert "Emptying a pattern" in call.error("edit_pattern", pattern=1, clear=True)


def test_the_rest_works(call):
    assert call("set_track", track=1, pan=0.5)["after"]["pan"] == 0.5
    assert call("undo_last")["ok"] and call("get_track", track=1)["pan"] == 0
    assert call("get_project")["window_title"] is None
    assert call("set_steps", channel=1, name="Kick", steps="x...x...x...x...")


def test_notes_through_fl_s_shortcut(call, tmp_path, monkeypatch):
    """FL runs the script that was used last again, so ours has to have been used once."""
    scripts, pressed = tmp_path / "Settings" / "Piano roll scripts", []

    def osascript(command, **options):
        pressed.append(command)
        script = (scripts / f"{SCRIPT_NAME}.pyscript").read_text()
        token = script.split('reply = "')[1].split("|")[0]
        (scripts / f"{SCRIPT_NAME} {token}.txt").write_text(f"{token}|96|60,0,96,0.8,0.5,0.5,0,0.5,0.5,0,0,0,0,0,0|end")
        return subprocess.CompletedProcess(command, 0, "", "")
    monkeypatch.setattr(mac.subprocess, "run", osascript)
    assert call("get_notes", channel=1)["notes"][0]["note"] == "C5"
    assert pressed[0][0] == "osascript" and "key code 16 using {command down, option down}" in pressed[0][2]


def test_notes_explain_what_is_missing(tmp_path, fl, monkeypatch):  # noqa: F811
    client = DirectClient(bridge_dir=tmp_path / "Settings" / "Hardware" / "FLTune Support")
    client.script = fl
    roll = mac.MacPianoRoll(client, reply_timeout_s=0.05)
    monkeypatch.setattr(mac.subprocess, "run", lambda c, **o: subprocess.CompletedProcess(c, 0, "", ""))
    with pytest.raises(PianoRollError, match="Scripting > FL Tune Support once"):
        roll.read(0, "Kick")
    with pytest.raises(PianoRollError, match="Scripting > FL Tune Support once"):
        roll.write(0, "Kick", [Note(60, 0, 96)])
    monkeypatch.setattr(mac.subprocess, "run", lambda c, **o: subprocess.CompletedProcess(c, 1, "", "not allowed\nassistive access (-1719)"))
    with pytest.raises(PianoRollError, match="Accessibility.*not allowed assistive"):
        roll.read(0, "Kick")


def test_setup_on_a_mac(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(setup_command.sys, "platform", "darwin")
    bridge = tmp_path / "Settings" / "Hardware" / "FLTune Support"
    bridge.parent.mkdir(parents=True)
    assert setup_command.run(bridge) == 0
    assert (bridge / "device_fltune.py").is_file()
    assert (tmp_path / "Settings" / "Piano roll scripts" / f"{SCRIPT_NAME}.pyscript").is_file()
    assert "IAC Driver" in capsys.readouterr().out


def test_the_newest_fl_s_sounds_come_first(tmp_path):
    for app in ("FL Studio 21.app", "FL Studio 2026.app", "Other.app"):
        (tmp_path / app / "Contents/Resources/FL/Data/Patches/Packs").mkdir(parents=True)
    assert [p.parents[5].name for p in mac.packs(tmp_path)] == ["FL Studio 2026.app", "FL Studio 21.app"]


def test_reports_leave_out_a_mac_user_s_name():
    assert error_log.clean("/Users/jane/Music/x.flp") == "/Users/<user>/Music/x.flp"


def test_midi_packets():
    message = b"\xf0\x7dFT" + b"x" * 480 + b"\xf7"
    buffer = ctypes.create_string_buffer(midi_mac.pack(message))
    assert list(midi_mac.unpack(ctypes.addressof(buffer))) == [message]


def test_sysex_in_pieces():
    got = []
    collector = midi_mac.Collector(got.append)
    for piece in (b"\xbf\x01\x01", b"\xf0\x7dab", b"cd\xf8", b"e\xf7\xf0\x7dz\xf7"):
        collector.add(piece)
    assert got == [b"\xf0\x7dabcde\xf7", b"\xf0\x7dz\xf7"]


def test_a_message_that_arrives_after_closing_is_dropped():
    got = []
    buffer = ctypes.create_string_buffer(midi_mac.pack(b"\xf0\x7dab\xf7"))
    midi_mac._listening[-1] = midi_mac.Collector(got.append)
    midi_mac._receive(ctypes.addressof(buffer), -1 % 2 ** 64, None)
    assert got == []                    # another port's number
    midi_mac._listening[7] = midi_mac._listening.pop(-1)
    midi_mac._receive(ctypes.addressof(buffer), 7, None)
    del midi_mac._listening[7]
    midi_mac._receive(ctypes.addressof(buffer), 7, None)
    assert got == [b"\xf0\x7dab\xf7"]


_KEPT = []      # macOS may call these until the program ends


@pytest.mark.skipif(sys.platform != "darwin", reason="needs macOS")
def test_real_coremidi():
    """Through macOS itself, with a port of our own in place of the IAC Driver's."""
    cf, cm, client = midi_mac._frameworks()
    got, sent = [], []
    collector = midi_mac.Collector(got.append)
    read = midi_mac._READ(lambda packets, a, b: [collector.add(m) for m in midi_mac.unpack(packets)] and None)
    _KEPT.append(read)
    destination, source = ctypes.c_uint32(), ctypes.c_uint32()
    name = midi_mac.cf_text(cf, "FLTune-Midi test")
    cm.MIDIDestinationCreate.argtypes = [ctypes.c_uint32, ctypes.c_void_p, midi_mac._READ, ctypes.c_void_p, ctypes.c_void_p]
    cm.MIDISourceCreate.argtypes = [ctypes.c_uint32, ctypes.c_void_p, ctypes.c_void_p]
    cm.MIDIReceived.argtypes = [ctypes.c_uint32, ctypes.c_char_p]
    assert cm.MIDIDestinationCreate(client, name, read, None, ctypes.byref(destination)) == 0
    assert cm.MIDISourceCreate(client, name, ctypes.byref(source)) == 0
    message = b"\xf0\x7dFT" + b"x" * 480 + b"\xf7"

    def wait(ready):
        end = time.monotonic() + 5
        while not ready() and time.monotonic() < end:
            time.sleep(0.02)
        return ready()
    assert wait(lambda: "FLTune-Midi test" in midi_mac.get_output_names())
    assert "FLTune-Midi test" in midi_mac.get_input_names()
    out = midi_mac.open_output("FLTune-Midi test")
    out.send_short(0xBF, 1, 1)
    out.send_long(message)
    assert wait(lambda: got == [message])
    out.close()
    port = midi_mac.open_input("FLTune-Midi test", sent.append)
    assert cm.MIDIReceived(source, midi_mac.pack(message)) == 0
    assert wait(lambda: sent == [message])
    port.close()
    cm.MIDIEndpointDispose.argtypes = [ctypes.c_uint32]
    assert cm.MIDIEndpointDispose(source) == 0 and cm.MIDIEndpointDispose(destination) == 0
    assert wait(lambda: "FLTune-Midi test" not in midi_mac.get_output_names())      # or later tests would use it
    with pytest.raises(OSError):
        midi_mac.open_output("nothing")
