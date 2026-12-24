"""The MCP tools, run against the real FL script (with fake FL modules)
through the real file bridge."""
import importlib.util
import json
import os
import sys
import wave
from pathlib import Path

import anyio
import pytest
from mcp import Client, StdioServerParameters

from app import mcp_server
from app.fl_client import FLClient
from tests.fake_fl_filesystem import FakeFLFilesystem
from tests.fixtures.fake_fl_modules import install_fakes, uninstall_fakes

TOOLS = {
    "fl_status", "get_mixer", "get_track", "get_plugin_params", "set_plugin_params",
    "set_track", "set_send", "transport", "analyze_audio", "recent_changes",
    "undo_last", "search_mix_notes",
}


@pytest.fixture
def fl():
    install_fakes()
    path = Path(__file__).parent.parent / "fl" / "device_fltune.py"
    spec = importlib.util.spec_from_file_location("device_fltune", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    yield mod
    uninstall_fakes()


class Caller:
    def __init__(self, server):
        self.server = server

    def raw(self, name, **args):
        async def go():
            async with Client(self.server) as c:
                return await c.call_tool(name, args)
        return anyio.run(go)

    def __call__(self, name, **args):
        r = self.raw(name, **args)
        assert not r.is_error, r.content
        return json.loads(r.content[0].text)

    def error(self, name, **args):
        r = self.raw(name, **args)
        assert r.is_error, r.content
        return r.content[0].text


@pytest.fixture
def call(tmp_path, fl):
    with FakeFLFilesystem(tmp_path, lambda req: fl._dispatch(req)):
        client = FLClient(bridge_dir=tmp_path, timeout_s=2.0)
        yield Caller(mcp_server.build_server(client, require_wake=False))


def mixer():
    return sys.modules["mixer"]


def params():
    return sys.modules["plugins"]._param_state


def test_versions_match(fl):
    assert fl.SCRIPT_VERSION == mcp_server.SCRIPT_VERSION


# --- reading ---

def test_status_when_connected(call):
    assert call("fl_status") == {"connected": True, "midi_api_version": 40,
                                 "can_set_send_levels": True, "tempo": 140.0}


def test_status_spots_an_old_script(tmp_path):
    with FakeFLFilesystem(tmp_path, lambda r: {"status": "error", "message": "unknown op: 'x'"}):
        server = mcp_server.build_server(FLClient(bridge_dir=tmp_path), require_wake=False)
        status = Caller(server)("fl_status")
    assert status["connected"] is False and "out of date" in status["problem"]


def test_missing_port_fails_fast_and_recovers(tmp_path, fl, monkeypatch):
    client = FLClient(bridge_dir=tmp_path, timeout_s=2.0)
    up = []
    monkeypatch.setattr(client, "ensure_wake", lambda: bool(up))
    call = Caller(mcp_server.build_server(client))
    assert "loopMIDI" in call.error("get_mixer")
    up.append(1)
    with FakeFLFilesystem(tmp_path, fl._dispatch):
        assert call("get_mixer")["tempo"] == 140.0


def test_get_mixer_hides_unused_tracks(call):
    mixer()._track_volume = {i: 0.8 for i in range(126)}
    out = call("get_mixer")
    assert [t["name"] for t in out["tracks"]] == ["Master", "Kick", "Bass", "Vocals"]
    assert out["unused_tracks_hidden"] == 122
    assert out["tracks"][1]["pan"] == 0.0
    assert len(call("get_mixer", include_unused=True)["tracks"]) == 126


def test_get_track_numbers_slots_like_fl(call):
    out = call("get_track", track=3)
    assert [(p["slot"], p["plugin"]) for p in out["plugins"]] == [(1, "Pro-Q 3"), (3, "bx_glue")]
    assert out["sends"] == [{"to_track": 0, "level": 0.8}]


def test_get_plugin_params_filters_and_limits(call):
    out = call("get_plugin_params", track=3, slot=1, name_contains="param 1", limit=2)
    assert out["matching"] == 11 and [p["index"] for p in out["params"]] == [1, 10]
    assert "is empty" in call.error("get_plugin_params", track=3, slot=2)


# --- changing and undoing ---

def test_param_batch_is_one_undo_step(call):
    out = call("set_plugin_params", track=3, slot=1, plugin="Pro-Q 3",
               changes=[{"index": 1, "value": 0.25}, {"index": 4, "value": 0.75}])
    assert out["all_ok"] and params()[(3, 0, 1)] == 0.25 and params()[(3, 0, 4)] == 0.75
    assert call("recent_changes")["changes"][0]["writes"] == 2
    assert call("undo_last")["ok"]
    assert params()[(3, 0, 1)] == 0.0 and params()[(3, 0, 4)] == 0.0


def test_real_units_use_the_calibrated_curve(call):
    p = sys.modules["plugins"]
    p._chains[3][0] = ("Fruity Parametric EQ 2", 24)
    p._param_names[(3, 0, 5)] = "Band 1 freq"
    p._displays[(3, 0, 5)] = lambda v: f"{20 * 1000 ** v:.0f} Hz"
    out = call("set_plugin_params", track=3, slot=1, plugin="Fruity Parametric EQ 2",
               changes=[{"index": 5, "value": 200, "unit": "Hz"}])
    assert out["results"][0]["display"] == "200 Hz"


@pytest.mark.parametrize("args, message", [
    (dict(plugin="Pro-L 2", changes=[{"index": 1, "value": 0.5}]), "holds Pro-Q 3"),
    (dict(plugin="Pro-Q 3", changes=[{"index": 1, "value": 0.5}, {"index": 2, "value": 9}]),
     "between 0 and 1"),
    (dict(plugin="Pro-Q 3", changes=[]), "must not be empty"),
])
def test_bad_param_calls_write_nothing(call, args, message):
    before = dict(params())
    assert message in call.error("set_plugin_params", track=3, slot=1, **args)
    assert params() == before


def test_set_track_and_undo(call):
    out = call("set_track", track=1, volume=0.5, pan=-0.5, muted=True, soloed=True)
    assert out["after"] == {"track": 1, "name": "Kick", "volume": 0.5, "pan": -0.5,
                            "muted": True, "soloed": True}
    assert mixer()._track_pan[1] == -0.5
    call("undo_last")
    assert call("get_track", track=1)["volume"] == 0.78
    assert mixer()._track_pan[1] == 0.0
    assert not mixer()._muted and not mixer()._soloed


def test_set_track_checks_everything_before_writing(call):
    assert "pan" in call.error("set_track", track=1, volume=0.2, pan=3)
    assert mixer()._track_volume[1] == 0.78
    assert "no mixer track" in call.error("set_track", track=999, volume=0.2)
    assert "at least one" in call.error("set_track", track=1)


def test_half_failed_change_says_so_and_can_be_undone(call, monkeypatch):
    def broken(*a):
        raise RuntimeError("busy")
    monkeypatch.setattr(mixer(), "setTrackPan", broken)
    text = call.error("set_track", track=1, volume=0.2, pan=0.5)
    assert "pan failed" in text and "Already applied: volume" in text
    call("undo_last")
    assert mixer()._track_volume[1] == 0.78


def test_send_create_remove_and_undo(call):
    assert {"to_track": 4, "level": 0.3} in call("set_send", from_track=1, to_track=4, level=0.3)["sends"]
    assert len(call("set_send", from_track=1, to_track=4, enabled=False)["sends"]) == 1
    call("undo_last")
    assert mixer().getRouteToLevel(1, 4) == 0.3      # level came back too
    call("undo_last")
    assert (1, 4) not in mixer()._routes
    assert "itself" in call.error("set_send", from_track=1, to_track=1)


def test_undo_with_nothing_to_undo(call):
    assert call("undo_last")["undone"] is None


def test_transport(call):
    call("transport", action="play")
    call("transport", action="play")
    assert call("get_mixer")["playing"] is True
    call("transport", action="stop")
    assert call("get_mixer")["playing"] is False


# --- measuring and notes ---

def test_analyze_needs_playback(call):
    assert "not playing" in call.error("analyze_audio")
    assert "between 4 and 16" in call.error("analyze_audio", seconds=60)


def test_analyze_wav_file_handles_silence(call, tmp_path):
    pytest.importorskip("pyloudnorm")
    path = tmp_path / "silence.wav"
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(48000)
        w.writeframes(b"\0" * 48000 * 4 * 2)
    assert call("analyze_audio", wav_path=str(path))["duration_s"] == 2.0
    assert "Not a WAV" in call.error("analyze_audio", wav_path=str(tmp_path / "x.txt"))


def test_capture_gives_up_when_no_sound_arrives(monkeypatch):
    import threading
    from app.audio import capture
    release = threading.Event()
    monkeypatch.setattr(capture, "capture_loopback", lambda duration_s: release.wait(10))
    with pytest.raises(mcp_server.ToolError, match="No sound"):
        mcp_server._capture_and_analyze(-4.8)     # waits 0.2 s
    release.set()


def test_search_mix_notes(call):
    out = call("search_mix_notes", query="sidechain kick and bass", limit=2)["results"]
    assert len(out) == 2 and any("sidechain" in (r["heading"] + r["text"]).lower() for r in out)
    assert call("search_mix_notes", query="zzzxqj")["results"] == []


# --- the real process ---

def test_server_over_stdio_without_the_desktop_app(tmp_path):
    root = Path(__file__).parent.parent
    check = ("import sys; from app import mcp_server; "
             "assert 'PySide6' not in sys.modules; mcp_server.main()")
    params_ = StdioServerParameters(
        command=sys.executable, args=["-c", check], cwd=str(root),
        env={**os.environ, "FLTUNE_BRIDGE_DIR": str(tmp_path / "missing")})

    async def go():
        async with Client(params_) as c:
            tools = {t.name for t in (await c.list_tools()).tools}
            return tools, await c.call_tool("fl_status", {})
    tools, status = anyio.run(go)
    assert tools == TOOLS
    assert "not installed" in status.content[0].text


def test_live_check_passes_and_restores_everything(call):
    from tools.live_check import run
    p = sys.modules["plugins"]
    p._chains[1] = {0: ("Fruity Parametric EQ 2", 24)}
    for i in (3, 4):
        p._param_names[(1, 0, i)] = f"Band {i} freq"
        p._displays[(1, 0, i)] = lambda v: f"{20 * 1000 ** v:.0f} Hz"
    before = call("get_track", track=1)
    report = anyio.run(run, call.server, 1, 4)
    assert [r for r in report if r[1] == "FAIL"] == []
    assert [r[0] for r in report if r[1] == "skipped"] == ["audio analysis"]
    assert call("get_track", track=1) == before


def test_older_fl_without_send_levels(call, monkeypatch):
    cls = type(mixer())
    monkeypatch.delattr(cls, "setRouteToLevel")
    monkeypatch.delattr(cls, "getRouteToLevel")
    assert call("fl_status")["can_set_send_levels"] is False
    assert "Nothing was changed" in call.error("set_send", from_track=1, to_track=4, level=0.3)
    assert (1, 4) not in mixer()._routes
    assert {"to_track": 4, "level": None} in call("set_send", from_track=1, to_track=4)["sends"]
    call("undo_last")
    assert (1, 4) not in mixer()._routes


def test_set_track_waits_until_fl_reports_the_mute(call):
    mixer().mute_lag = 3
    assert call("set_track", track=1, muted=True)["after"]["muted"] is True
    call("undo_last")
    assert not mixer()._muted
