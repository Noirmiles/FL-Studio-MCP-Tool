"""The FL script's two bridges: files on a full Python, SysEx on FL 21's."""
import builtins
import json
import sys
from pathlib import Path

import pytest

from fltune import fl_client, sysex_link
from fltune.safety import SafetyLayer
from tests.fixtures.fake_fl_modules import install_fakes, uninstall_fakes

SCRIPT = Path(__file__).parent.parent / "fltune" / "fl" / "device_fltune.py"
FL_MODULES = {"channels", "patterns", "mixer", "plugins", "ui", "general", "transport", "device",
              "playlist", "arrangement"}
FL21_BUILT_INS = FL_MODULES | {"sys"}

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="FL runs on Windows")


def load(cut_down: bool) -> dict:
    """exec the source, as FL does. cut_down allows only what FL 21 has."""
    real = builtins.__import__

    def limited(name, *args, **kwargs):
        if name not in FL21_BUILT_INS:
            raise ModuleNotFoundError(f"No module named {name!r}")
        return real(name, *args, **kwargs)

    names = dict(vars(builtins), __import__=limited if cut_down else real)
    if cut_down:
        del names["open"]       # checked in FL 21.2.3: NameError
    space = {"__name__": "device_fltune", "__builtins__": names}
    exec(compile(SCRIPT.read_text(encoding="utf-8"), "device_fltune", "exec"), space)
    return space


@pytest.fixture
def script(tmp_path):
    install_fakes()
    space = load(False)
    space["BRIDGE_DIR"] = str(tmp_path)
    yield space
    uninstall_fakes()


class Event:
    handled = False
    status = 0xBF


def test_request_and_response_files(script, tmp_path):
    script["OnInit"]()
    status = json.loads((tmp_path / "script_status.json").read_text())
    assert status["script_version"] == script["SCRIPT_VERSION"] and status["python"]
    sys.modules["mixer"]._track_names[1] = 'Kick "808" é \U0001f941'
    (tmp_path / "request.abc.json").write_text(json.dumps({"op": "get_all_tracks", "id": "abc"}))
    event = Event()
    script["OnMidiMsg"](event)
    raw = (tmp_path / "response.abc.json").read_text()
    assert raw.endswith("\n") and event.handled
    resp = json.loads(raw)
    assert resp["id"] == "abc" and resp["tracks"][1]["name"] == 'Kick "808" é \U0001f941'


@pytest.mark.parametrize("body", ["{", "[1]", "", '{"id": "../x", "op": "get_tempo"}'])
def test_bad_requests_are_ignored(script, tmp_path, body):
    script["OnInit"]()
    (tmp_path / "request.bad.json").write_text(body)
    script["OnMidiMsg"](Event())
    assert not list(tmp_path.glob("response.*"))


def test_a_locked_request_is_read_at_the_next_wake_and_runs_once(script, tmp_path):
    script["OnInit"]()
    (tmp_path / "request.abc.json").write_text('{"op": "get_info", "id": "abc"}')
    read, ran = script["_read_text"], []

    def locked(path):
        raise PermissionError("in use")
    script["_read_text"] = locked
    script["OnMidiMsg"](Event())
    assert not list(tmp_path.glob("response.*"))
    script["_read_text"] = lambda path: ran.append(path) or read(path)
    script["OnMidiMsg"](Event())
    script["OnMidiMsg"](Event())
    assert (tmp_path / "response.abc.json").exists() and len(ran) == 1


def test_unusable_folder_is_reported(script, tmp_path, capsys):
    script["BRIDGE_DIR"] = str(tmp_path / "missing")
    script["OnInit"]()
    assert "cannot use" in capsys.readouterr().out


VALUES = [
    None, True, False, 0, -12, 3.25, 1e-07, 1.5e300, "", 'a"b\\c/\n\t\x01', "é ☃ \U0001f941",
    [], {}, [1, [2, {"a": [None]}]], {"op": "x", "writes": [{"param_index": 1, "value": 0.5}]},
]


@pytest.mark.parametrize("value", VALUES, ids=repr)
def test_mini_json_agrees_with_the_real_one(value):
    install_fakes()
    try:
        s = load(True)
    finally:
        uninstall_fakes()
    for text in (json.dumps(value), json.dumps(value, ensure_ascii=False), json.dumps(value, indent=2)):
        assert s["_loads"](text) == value
    assert json.loads(s["_dumps"](value)) == value


@pytest.mark.parametrize("text", [
    "", "{", "[1,", '{"a"}', '{"a":1,}', "[1 2]", '"\\x"', '"\\u12"', "tru", "1 2", "-", "[" * 100000])
def test_mini_json_rejects_malformed_text(text):
    install_fakes()
    try:
        s = load(True)
    finally:
        uninstall_fakes()
    with pytest.raises(ValueError):
        s["_loads"](text)


# --- SysEx ---

class LoopbackMidi:
    """Stands in for fltune.midi_out: a loopMIDI port with the script on it."""

    def __init__(self, script):
        self.script = script

    def get_output_names(self): return ["FLTune-Midi"]
    def get_input_names(self): return ["FLTune-Midi"]

    def open_input(self, name, on_sysex):
        assert name == "FLTune-Midi"
        self.on_sysex = on_sysex
        sys.modules["device"].on_send = self.send_long
        return self

    on_sysex = staticmethod(lambda message: None)

    def open_output(self, name):
        assert name == "FLTune-Midi"
        return self

    def send_long(self, message):
        self.on_sysex(message)          # everyone hears everything
        event = Event()
        event.status, event.sysex = 0xF0, message
        # The API docs say OnMidiMsg comes first; FL 21.2.3 skips it for SysEx.
        # Going through both covers either behaviour.
        self.script["OnMidiMsg"](event)
        if not event.handled:
            self.script["OnSysEx"](event)

    def close(self): pass


@pytest.fixture(params=[False, True], ids=["full", "fl21"])
def sysex(request, tmp_path, monkeypatch):
    install_fakes()
    space = load(request.param)
    assert (space["_os"] is None) is request.param
    space["BRIDGE_DIR"] = str(tmp_path)
    space["OnInit"]()
    monkeypatch.setattr(fl_client, "_get_midi", lambda: LoopbackMidi(space))
    yield fl_client.FLClient(bridge_dir=tmp_path, timeout_s=0.3)
    uninstall_fakes()


def test_everything_works_over_sysex(sysex, tmp_path):
    sys.modules["mixer"]._track_names[1] = "Kick é \U0001f941"
    tracks = sysex.get_all_tracks()             # long enough to need many messages
    assert len(tracks) == 126 and tracks[1].name == "Kick é \U0001f941"
    safety = SafetyLayer(sysex, settle_s=0)
    writes = [(i, 0.5) for i in range(20)]      # a request split over messages
    assert all(r.ok for r in safety.set_params(writes, track=3, slot=0).results)
    assert sys.modules["plugins"]._param_state[(3, 0, 19)] == 0.5
    assert safety.undo_last().ok
    assert sys.modules["plugins"]._param_state[(3, 0, 19)] == 0.0
    assert not list(tmp_path.glob("request.*"))


def test_nothing_changes_when_the_reply_cannot_get_back(sysex):
    sysex.get_tempo()
    sys.modules["device"].assigned = False
    with pytest.raises(fl_client.FLClientError, match="Timed out"):
        sysex.set_track_volume(1, 0.1)
    assert sys.modules["mixer"]._track_volume[1] == 0.78
    sys.modules["device"].assigned = True
    assert sysex.get_tempo() == 140.0           # finds the link again


def test_fl21_says_when_the_output_is_not_linked(capsys):
    install_fakes()
    sys.modules["device"].assigned = False
    load(True)["OnInit"]()
    uninstall_fakes()
    assert "NOT ready" in capsys.readouterr().out


def test_foreign_and_broken_sysex_is_ignored(sysex):
    sysex.get_tempo()
    sent = sys.modules["device"]
    seen = []
    sent.on_send = seen.append
    port = fl_client._get_midi()
    for msg in (b"\xf0\x7e\x7f\x06\x01\xf7", b"\xf0\x7dFT\xf7",
                *sysex_link.encode(sysex_link.REQUEST, "abcdefgh", "{not json")):
        port.send_long(msg)
    assert seen == []


@pytest.mark.parametrize("size", [0, 1, 480, 481, 100_000])
def test_sysex_round_trip(size):
    text = "x" * size
    got = [sysex_link.decode(m) for m in sysex_link.encode(2, "abcdefgh", text)]
    assert "".join(g[4] for g in got) == text
    assert [g[2] for g in got] == list(range(len(got))) and got[0][3] == len(got)


@pytest.mark.parametrize("lost", ["request", "reply"])
def test_a_lost_message_is_repeated_but_the_change_is_made_once(sysex, monkeypatch, lost):
    monkeypatch.setattr(fl_client, "_ASK_AGAIN_S", 0.05)
    before = sysex.get_all_tracks()[1].volume
    mixer, device, link = sys.modules["mixer"], sys.modules["device"], sysex._link
    made, set_volume = [], mixer.setTrackVolume
    monkeypatch.setattr(mixer, "setTrackVolume", lambda *a: (made.append(a), set_volume(*a)))
    place, name = (link._out, "send_long") if lost == "request" else (device, "on_send")
    real, left = getattr(place, name), [1]

    def lossy(message):
        # The loopback carries both directions; lose only the first of the wanted kind.
        kind = sysex_link.REQUEST if lost == "request" else sysex_link.REPLY
        if left and message[4] == kind:
            left.pop()
            return None
        return real(message)
    monkeypatch.setattr(place, name, lossy)
    answer = sysex.set_track_volume(1, 0.25)
    assert not left and len(made) == 1 and mixer._track_volume[1] == 0.25
    assert answer.before == before       # so undo still goes back to the right place


def test_an_older_script_is_not_sent_a_change_twice(sysex, monkeypatch):
    monkeypatch.setattr(fl_client, "_ASK_AGAIN_S", 0.05)
    sysex.get_tempo()
    sysex._answers_once = False
    sent = []
    monkeypatch.setattr(sysex._link._out, "send_long", lambda m: sent.append(m))
    with pytest.raises(fl_client.FLClientError, match="may still have been made"):
        sysex.set_track_volume(1, 0.25)
    assert len(sent) == 1
