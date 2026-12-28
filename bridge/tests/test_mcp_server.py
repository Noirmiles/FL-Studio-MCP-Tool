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

from fltune import mcp_server, tool_list
from fltune.fl_client import FLClient
from fltune.plugin_adder import PluginAdder
from fltune.plugin_library import PluginLibrary
from tests.fake_fl_filesystem import FakeFLFilesystem
from tests.fake_plugin_database import FakePicker, add_plugin
from tests.fixtures.fake_fl_modules import install_fakes, uninstall_fakes

TOOLS = {
    "fl_status", "get_mixer", "get_track", "get_plugin_params", "list_choices", "set_plugin_params",
    "set_track", "set_send", "transport", "analyze_audio", "recent_changes",
    "undo_last", "search_mix_notes", "import_research", "find_plugins", "engineer_gear", "add_effect",
    "add_instrument", "set_effect_enabled", "get_channels", "set_channel", "get_steps",
    "set_steps", "get_notes", "write_notes", "edit_notes", "watch_levels", "get_patterns", "select_pattern", "set_tempo", "rename",
    "sidechain", "chop_sample", "flip_sample", "remove_effect", "remove_channel", "clone_channel", "get_playlist", "edit_playlist", "insert_bars",
    "get_error_report", "set_track_eq", "set_effect_mix", "choose_preset", "set_swing", "clone_pattern",
    "set_step_details", "play_note", "edit_clips", "remove_bars", "loop_bars", "get_markers", "add_marker",
    "set_playlist_track", "find_samples", "add_sample", "place_audio", "automate", "get_automation", "edit_automation",
    "export_song", "export_status", "set_playback", "set_time_signature", "record", "fl_history",
    "compare_reference", "check_masking", "find_key_and_tempo", "audio_to_notes", "export_midi", "import_midi",
    "fl_api_read", "fl_api_call", "get_project", "check_project", "set_tracks", "group_tracks", "edit_pattern",
    "list_presets", "find_presets", "add_preset", "shape_sound", "compose", "run_plan", "allow_changes",
    "look_at_fl", "show_in_fl", "review_export", "export_project",
}


@pytest.fixture
def fl():
    install_fakes()
    path = Path(__file__).parent.parent / "fltune" / "fl" / "device_fltune.py"
    spec = importlib.util.spec_from_file_location("device_fltune", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    yield mod
    uninstall_fakes()


class Caller:
    def __init__(self, server):
        self.server = server

    def raw(self, name, /, **args):
        async def go():
            async with Client(self.server) as c:
                return await c.call_tool(name, args)
        return anyio.run(go)

    def __call__(self, name, /, **args):
        r = self.raw(name, **args)
        assert not r.is_error, r.content
        return json.loads(r.content[0].text)

    def error(self, name, /, **args):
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


def a_menu(names):
    p = sys.modules["plugins"]
    p._displays[(3, 0, 7)] = lambda v: names[min(len(names) - 1, int(v * len(names)))]
    params()[(3, 0, 7)] = 0.1


def test_a_menu_is_set_by_name_as_one_undo_step(call):
    a_menu(["Bell", "Low Shelf", "High Shelf"])
    out = call("set_plugin_params", track=3, slot=1, plugin="Pro-Q 3",
               changes=[{"index": 7, "choice": "high shelf"}, {"index": 1, "value": 0.25}])
    assert out["all_ok"] and out["results"][0]["display"] == "High Shelf"
    assert call("undo_last")["ok"]
    assert params()[(3, 0, 7)] == 0.1 and params()[(3, 0, 1)] == 0.0


def test_a_choice_that_jumps_back_is_looked_for_further_on(call):
    """As Diva's do: 0.8 shows poly2 at first, and then duo."""
    names, looks = ["poly", "mono", "legato", "duo", "poly2"], []

    def shows(v):
        looks.append(v)
        fresh = looks[-4:].count(v) < 4
        return names[min(4, int(v * 5)) if fresh else round(v * 4)]
    sys.modules["plugins"]._displays[(3, 0, 7)] = shows
    params()[(3, 0, 7)] = 0.1
    out = call("set_plugin_params", track=3, slot=1, plugin="Pro-Q 3", changes=[{"index": 7, "choice": "poly2"}])
    assert out["all_ok"], out
    assert params()[(3, 0, 7)] > 0.87


def test_an_unknown_choice_lists_the_real_ones_and_changes_nothing(call):
    a_menu(["Bell", "Low Shelf", "High Shelf"])
    out = call("set_plugin_params", track=3, slot=1, plugin="Pro-Q 3", changes=[{"index": 7, "choice": "shelf"}])
    assert not out["all_ok"] and "Bell, Low Shelf, High Shelf" in out["results"][0]["error"]
    assert params()[(3, 0, 7)] == 0.1


def test_a_knob_that_shows_off_takes_a_real_value(call):
    sys.modules["plugins"]._displays[(3, 0, 7)] = lambda v: "Off" if v < 0.05 else f"{20 + 380 * v:.1f} Hz"
    out = call("set_plugin_params", track=3, slot=1, plugin="Pro-Q 3", changes=[{"index": 7, "value": 200, "unit": "Hz"}])
    assert out["all_ok"] and out["results"][0]["display"].startswith("200")
    undone = call("undo_last")
    assert undone["ok"], undone
    assert params().get((3, 0, 7), 0.0) == 0.0


@pytest.mark.parametrize("change", [{"value": 0.5}, {"value": 9, "unit": "dB"}, {"choice": "Warm"}])
def test_a_control_without_a_range_is_set_back(call, change):
    p = sys.modules["plugins"]
    p._displays[(3, 0, 7)] = lambda v: f"{v * 2 ** 30 / 1e4:.1f}dB"      # Distructor's unused modules
    params()[(3, 0, 7)] = 0.0
    out = call("set_plugin_params", track=3, slot=1, plugin="Pro-Q 3", changes=[{"index": 7, **change}])
    assert not out["all_ok"] and "set back" in out["results"][0]["error"]
    assert params()[(3, 0, 7)] == 0.0


def shows_late(monkeypatch, show):
    """A control whose text stays the old one until a value is written twice, as in Waves Curves."""
    p = sys.modules["plugins"]
    told, real = [0.5, 0.5], p.setParamValue

    def write(value, index, *rest, **kw):
        if index == 7:
            told[:] = told[1:] + [value]
        return real(value, index, *rest, **kw)
    monkeypatch.setattr(p, "setParamValue", write)
    params()[(3, 0, 7)] = 0.5
    p._displays[(3, 0, 7)] = lambda v: show(told[0])


@pytest.mark.parametrize("change, shown", [({"value": 9, "unit": "dB"}, "9.0dB"), ({"value": 0.75}, "6.0dB")])
def test_a_text_that_stays_behind_is_asked_for_again(call, monkeypatch, change, shown):
    shows_late(monkeypatch, lambda v: f"{v * 72 - 48:.1f}dB")
    out = call("set_plugin_params", track=3, slot=1, plugin="Pro-Q 3", changes=[{"index": 7, **change}])
    assert out["all_ok"] and out["results"][0]["display"] == shown


@pytest.mark.parametrize("before", [0.9, 0.7917])       # the second one looks as if it was there already
def test_a_search_does_not_start_from_an_old_text(call, monkeypatch, before):
    shows_late(monkeypatch, lambda v: f"{v * 72 - 48:.1f}dB")
    sys.modules["plugins"]._displays[(3, 0, 7)](0)
    write = sys.modules["plugins"].setParamValue
    write(before, 7, 3, 0)
    write(0.5, 7, 3, 0)            # at -12 dB, and still shows the one before
    out = call("set_plugin_params", track=3, slot=1, plugin="Pro-Q 3", changes=[{"index": 7, "value": 9, "unit": "dB"}])
    assert out["all_ok"] and params()[(3, 0, 7)] == pytest.approx(57 / 72, abs=0.002)


def test_a_control_that_turns_out_to_be_off_does_not_stop_the_others(call, monkeypatch):
    """Serato Sample's text is still a number after another control turned it off."""
    p = sys.modules["plugins"]
    told, real = [], p.setParamValue

    def write(value, index, *rest, **kw):
        if index == 7:
            told.append(value)
        return real(value, index, *rest, **kw)
    monkeypatch.setattr(p, "setParamValue", write)
    params()[(3, 0, 7)] = 0.3
    p._displays[(3, 0, 7)] = lambda v: "Off" if told else "30.0 %"
    p._displays[(3, 0, 1)] = lambda v: f"{v * 100:.1f} %"
    out = call("set_plugin_params", track=3, slot=1, plugin="Pro-Q 3",
               changes=[{"index": 7, "value": 60, "unit": "%"}, {"index": 1, "value": 60, "unit": "%"}])
    off, other = out["results"]
    assert not off["ok"] and "it shows Off, not a number" in off["error"] and params()[(3, 0, 7)] == 0.3
    assert other["ok"] and params()[(3, 0, 1)] == pytest.approx(0.6, abs=0.002)


def test_undo_puts_back_a_control_that_another_one_moved(call, monkeypatch):
    p = sys.modules["plugins"]
    params()[(3, 0, 1)], params()[(3, 0, 7)] = 0.4, 0.0
    real = p.setParamValue

    def write(value, index, *rest, **kw):
        real(value, index, *rest, **kw)
        if index == 7:              # a sync switch that also sets the time
            real(0.9, 1, *rest, **kw)
    monkeypatch.setattr(p, "setParamValue", write)
    call("set_plugin_params", track=3, slot=1, plugin="Pro-Q 3", changes=[{"index": 1, "value": 0.2}, {"index": 7, "value": 1}])
    assert call("undo_last")["ok"]
    assert (params()[(3, 0, 1)], params()[(3, 0, 7)]) == (0.4, 0.0)


def test_the_name_is_left_out_of_the_shown_value(call):
    p = sys.modules["plugins"]
    p._param_names[(3, 0, 7)] = "Module 1: Mix"
    p._displays[(3, 0, 7)] = lambda v: f"Module 1: Mix: {v * 100:.0f}%"
    assert call("get_plugin_params", track=3, slot=1, name_contains="mix")["params"][0]["display"] == "0%"


def test_list_choices_puts_the_control_back(call):
    a_menu(["Off", "On"])
    assert call("list_choices", track=3, slot=1, plugin="Pro-Q 3", parameter=7)["choices"] == ["Off", "On"]
    assert params()[(3, 0, 7)] == 0.1
    assert "not Pro-L 2" in call.error("list_choices", track=3, slot=1, plugin="Pro-L 2", parameter=7)


@pytest.mark.parametrize("change", [{}, {"value": 0.5, "choice": "On"}, {"choice": " "}, {"choice": "On", "unit": "dB"}])
def test_a_change_is_a_value_or_a_choice(call, change):
    assert "either a value or a choice" in call.error(
        "set_plugin_params", track=3, slot=1, plugin="Pro-Q 3", changes=[{"index": 1, **change}])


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
    assert out["after"] == {"track": 1, "name": "Kick", "volume": 0.5, "volume_db": -10.21, "pan": -0.5,
                            "muted": True, "soloed": True}
    assert mixer()._track_pan[1] == -0.5
    call("undo_last")
    assert call("get_track", track=1)["volume"] == 0.78
    assert mixer()._track_pan[1] == 0.0
    assert not mixer()._muted and not mixer()._soloed


def test_volume_in_db_and_undo(call):
    now = call("set_track", track=1, volume_db=-3.5)["after"]
    assert now["volume_db"] == pytest.approx(-3.5, abs=0.05)
    assert "only goes to 4.85 dB" in call.error("set_track", track=1, volume_db=12)
    assert call("get_track", track=1)["volume_db"] == now["volume_db"]
    assert "not both" in call.error("set_track", track=1, volume_db=-3, volume=0.5)
    call("undo_last")
    assert mixer()._track_volume[1] == pytest.approx(0.78)
    mixer()._track_volume[2] = 0.0          # from all the way down
    assert call("set_track", track=2, volume_db=-6)["after"]["volume_db"] == pytest.approx(-6, abs=0.05)
    rack = call("set_channel", channel=1, name="Kick", volume_db=-12)["after"]
    assert rack["volume_db"] == pytest.approx(-12, abs=0.05)
    call("undo_last")
    assert call("get_channels")["channels"][0]["volume"] == 0.7812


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


# --- instruments and the channel rack ---

@pytest.fixture
def synth(call):
    """Channel 3 holds Sytrus, whose second control shows dB."""
    p = sys.modules["plugins"]
    sys.modules["channels"].names.append("Lead")
    p._channel_plugins.append("Sytrus")
    p._param_names[(2, -1, 1)] = "Volume"
    p._param_state[(2, -1, 1)] = 0.5
    p._displays[(2, -1, 1)] = lambda v: f"{40 * v - 30:.1f} dB"
    return call


def test_get_channels(synth):
    rack = synth("get_channels")["channels"]
    assert [(c["channel"], c["name"], c["instrument"]) for c in rack] == [
        (1, "Kick", None), (2, "Clap", None), (3, "Lead", "Sytrus")]
    assert rack[2]["volume"] == 0.7812 and rack[2]["mixer_track"] == 0


def test_instrument_params_in_real_units_and_undo(synth):
    found = synth("get_plugin_params", channel=3, name_contains="vol")
    assert found["plugin"] == "Sytrus" and found["channel"] == 3
    out = synth("set_plugin_params", channel=3, plugin="Sytrus",
                changes=[{"index": 1, "value": -4, "unit": "dB"}, {"index": 2, "value": 0.3}])
    assert out["all_ok"] and out["results"][0]["display"] == "-4.0 dB"
    assert synth("undo_last")["ok"]         # both, in one step
    assert params()[(2, -1, 1)] == 0.5 and params()[(2, -1, 2)] == 0.0


def test_plugin_place_must_be_clear(synth):
    assert "either channel" in synth.error("get_plugin_params", channel=3, track=1, slot=1)
    assert "track and slot" in synth.error("get_plugin_params", track=1)
    assert "no instrument" in synth.error("get_plugin_params", channel=1)
    assert "no channel 9" in synth.error("get_plugin_params", channel=9)
    assert "Channel 3 holds Sytrus" in synth.error(
        "set_plugin_params", channel=3, plugin="FLEX", changes=[{"index": 1, "value": 1}])


def test_unreachable_value_says_what_it_shows(synth):
    out = synth("set_plugin_params", channel=3, plugin="Sytrus",
                changes=[{"index": 1, "value": 30, "unit": "dB"}])
    assert not out["all_ok"] and "shows 10.0 dB" in out["results"][0]["error"]
    wrong = synth("set_plugin_params", channel=3, plugin="Sytrus",
                  changes=[{"index": 1, "value": 300, "unit": "Hz"}])
    assert "in dB, not Hz" in wrong["results"][0]["error"]


def test_set_channel_and_undo(synth):
    out = synth("set_channel", channel=3, name="Lead", volume=0.4, pan=-0.25, muted=True,
                soloed=True, mixer_track=5)["after"]
    assert (out["volume"], out["pan"], out["muted"], out["soloed"], out["mixer_track"]) == (0.4, -0.25, True, True, 5)
    before = synth("get_channels")
    assert "Channel 3 is Lead" in synth.error("set_channel", channel=3, name="Bass", volume=0)
    assert "no mixer track" in synth.error("set_channel", channel=3, name="Lead", mixer_track=500)
    assert "at least one" in synth.error("set_channel", channel=3, name="Lead")
    assert synth("get_channels") == before
    synth("undo_last")
    now = synth("get_channels")["channels"][2]
    assert (now["volume"], now["pan"], now["muted"], now["soloed"], now["mixer_track"]) == (0.7812, 0, False, False, 0)


def test_steps_and_undo(call):
    call("set_steps", channel=1, name="Kick", steps="x... x... x... x..x")
    assert call("get_steps", channel=1)["steps"] == "x... x... x... x..x"
    assert call("set_steps", channel=1, name="kick", steps="..x.")["after"] == "..x."
    assert call("get_steps", channel=1)["steps"] == "..x. x... x... x..x"
    assert "only contain" in call.error("set_steps", channel=1, name="Kick", steps="kick")
    call("undo_last")
    assert call("get_steps", channel=1)["steps"] == "x... x... x... x..x"
    assert call("get_steps", channel=2)["steps"] == ".... .... .... ...."


def test_steps_undo_refuses_another_pattern(call):
    call("set_steps", channel=1, name="Kick", steps="x...")
    sys.modules["patterns"].number = 2
    assert "pattern 2 is selected now" in str(call("undo_last")["problems"])


# --- tempo, patterns, names and colors ---

def test_tempo_and_undo(call):
    assert call("set_tempo", bpm=92.5) == {"before": 140.0, "after": 92.5}
    assert "between 10 and 522" in call.error("set_tempo", bpm=5)
    call("undo_last")
    assert call("get_mixer")["tempo"] == 140.0


def test_patterns_and_undo(call):
    sys.modules["patterns"].names[3] = "Drop"
    assert call("get_patterns") == {"selected": 1, "patterns": [
        {"pattern": 1, "name": "Pattern 1", "steps": 16}, {"pattern": 3, "name": "Drop", "steps": 16}]}
    assert call("select_pattern", pattern=3) == {"before": 1, "selected": 3}
    call("set_steps", channel=1, name="Kick", steps="x...")
    assert "1..999" in call.error("select_pattern", pattern=0)      # crashes FL if it gets through
    assert call("undo_last")["ok"] and call("undo_last")["ok"]
    assert call("get_patterns")["selected"] == 1


@pytest.mark.parametrize("kind, number, name", [("track", 1, "Kick"), ("pattern", 1, "Pattern 1")])
def test_rename_and_undo(call, kind, number, name):
    out = call("rename", kind=kind, number=number, name=name, new_name="Boom", color="#ff8800")
    assert out["after"] == {"name": "Boom", "color": "#FF8800"}
    assert "found 'Boom'" in call.error("rename", kind=kind, number=number, name=name, new_name="X")
    assert call("undo_last")["ok"]
    again = call("rename", kind=kind, number=number, name=name, new_name=name)
    assert again["before"] == again["after"] == out["before"]


def test_rename_checks_its_input(call):
    assert call("rename", kind="channel", number=2, name="Clap", new_name=" Snap ")["after"]["name"] == "Snap"
    assert "no such channel" in call.error("rename", kind="channel", number=9, name="Clap", new_name="X")
    assert "Pass new_name" in call.error("rename", kind="track", number=1, name="Kick")
    assert "#FF8800" in call.error("rename", kind="track", number=1, name="Kick", color="red")


# --- measuring and notes ---

def test_watch_levels(call):
    import time
    assert "start first" in call.error("watch_levels", action="finish")
    mixer().peaks = {0: 1.0873, 1: 1.0, 2: 0.1}
    assert call("watch_levels", action="start")["started_playback"] is True
    time.sleep(0.3)
    out = call("watch_levels", action="finish")
    assert out["master_peak_db"] == 2.9
    assert [(t["name"], t["peak_db"]) for t in out["tracks"]] == [("Kick", 0.0), ("Bass", -39.1)]
    assert "2.9 dB over 0" in out["findings"][0]["problem"]
    assert "about 4 dB, starting with Kick" in out["findings"][0]["suggestion"]
    assert call("get_mixer")["playing"] is False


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
    assert "isn't a sound file" in call.error("analyze_audio", wav_path=str(tmp_path / "x.txt"))


def test_capture_gives_up_when_no_sound_arrives(monkeypatch):
    import threading
    from fltune.audio import capture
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
    check = ("import sys; from fltune import mcp_server; "
             "assert 'PySide6' not in sys.modules; mcp_server.main()")
    params_ = StdioServerParameters(
        command=sys.executable, args=["-c", check], cwd=str(root),
        env={**os.environ, "FLTUNE_BRIDGE_DIR": str(tmp_path / "missing" / "FLTune Support")})

    async def go():
        async with Client(params_) as c:
            tools = {t.name for t in (await c.list_tools()).tools}
            return tools, await c.call_tool("fl_status", {})
    tools, status = anyio.run(go)
    assert tools == set(tool_list.EVERYDAY)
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


def test_fl_21_sets_send_levels_through_the_mixers_own_knob(call, monkeypatch):
    cls, general = type(mixer()), sys.modules["general"]
    monkeypatch.delattr(cls, "setRouteToLevel")
    monkeypatch.delattr(cls, "getRouteToLevel")
    knob = (1 << 22) + 536878912 + 4        # track 1, slot 0, send to track 4
    levels = {knob: 12800}

    def event(number, value, flags):
        if flags & 1:
            levels[number] = value
        return levels.get(number, 0)
    monkeypatch.setattr(general, "processRECEvent", event)
    assert call("fl_status")["can_set_send_levels"] is True
    assert {"to_track": 4, "level": 0.3} in call("set_send", from_track=1, to_track=4, level=0.3)["sends"]
    assert levels == {knob: 4800}
    call("undo_last")
    assert (1, 4) not in mixer()._routes


def test_set_track_waits_until_fl_reports_the_mute(call):
    mixer().mute_lag = 3
    assert call("set_track", track=1, muted=True)["after"]["muted"] is True
    call("undo_last")
    assert not mixer()._muted


# --- plugins ---

@pytest.fixture
def studio(tmp_path, fl):
    """The tools, with a plugin list and a fake picker."""
    database, bridge = tmp_path / "db", tmp_path / "bridge"
    bridge.mkdir()
    for name in ("RX 12 De-click", "CLA-76 Mono", "CLA-76 Stereo"):
        add_plugin(database, name, vendor="Someone")
    add_plugin(database, "FLEX", kind="Generators", folder="Fruity")
    with FakeFLFilesystem(bridge, lambda req: fl._dispatch(req)):
        client = FLClient(bridge_dir=bridge, timeout_s=2.0)
        yield Caller(mcp_server.build_server(
            client, require_wake=False, library=PluginLibrary(database),
            adder=PluginAdder(client, database, FakePicker(database), load_timeout_s=0.6, pace=0.05)))


def test_find_plugins(studio):
    out = studio("find_plugins", query="keyboard clicks")
    assert out["go_to"] == {"click removal": [{"plugin": "RX 12 De-click", "why": "widely used"}]} and not out["others"]
    assert "click removal" in out["jobs_to_search"]
    overview = studio("find_plugins")
    assert overview["installed"] == 2 and overview["go_to"]["compressor"] == ["CLA-76 Stereo"]
    assert "Andrew Scheps" in studio("find_plugins", query="compressor")["go_to"]["compressor"][0]["why"]
    assert studio("find_plugins", query="Someone")["others"][0]["vendor"] == "Someone"


def test_find_plugins_without_a_list(call):
    assert "Plugin Manager" in call.error("find_plugins", query="reverb")


def test_engineer_gear(studio):
    gear = {g["gear"]: g for g in studio("engineer_gear", engineer="Scheps")["gear"]}
    assert gear["UREI 1176"]["you_have"] == ["CLA-76 Stereo"]
    assert "There are notes about" in studio.error("engineer_gear", engineer="Nobody")


def test_add_effect_and_undo(studio):
    out = studio("add_effect", track=5, plugin="cla-76")
    assert (out["added"], out["slot"]) == ("CLA-76 Stereo", 1)
    undone = studio("undo_last")
    assert undone["ok"] and "switched off, not removed" in undone["notes"][0]
    assert mixer().getPluginMuteState(5, 0) == 0


def test_undoing_an_added_effect_spares_a_plugin_that_replaced_it(studio):
    studio("add_effect", track=5, plugin="CLA-76 Stereo")
    sys.modules["plugins"]._chains[5][0] = ("Something Else", 3)
    undone = studio("undo_last")
    assert not undone["ok"] and undone["notes"] == []
    assert mixer().getPluginMuteState(5, 0) == 1


def test_add_effect_refuses_unknown_names_and_tracks(studio):
    message = studio.error("add_effect", track=5, plugin="CLA 76")
    assert "no effect named" in message and "CLA-76 Stereo" in message
    assert "no mixer track 999" in studio.error("add_effect", track=999, plugin="RX 12 De-click")
    assert 5 not in sys.modules["plugins"]._chains


def test_add_instrument_and_undo(studio):
    assert studio("add_instrument", plugin="FLEX") == {"added": "FLEX", "channel": 3}
    assert "muted, not removed" in studio("undo_last")["notes"][0]
    assert sys.modules["channels"].muted == {2}


def test_set_effect_enabled_and_undo(call):
    assert call("set_effect_enabled", track=3, slot=3, plugin="bx_glue", enabled=False) == {
        "plugin": "bx_glue", "was_enabled": True, "enabled": False}
    assert mixer().getPluginMuteState(3, 2) == 0
    assert call("undo_last")["ok"] and mixer().getPluginMuteState(3, 2) == 1
    assert "holds bx_glue" in call.error("set_effect_enabled", track=3, slot=3, plugin="Other", enabled=False)


def test_an_effect_that_is_slow_to_switch_is_retried(call, monkeypatch):
    kind, tries = type(mixer()), []
    real = kind.setPluginMuteState
    monkeypatch.setattr(kind, "setPluginMuteState", lambda *a: tries.append(1) or (len(tries) > 2 and real(*a)))
    out = call("set_effect_enabled", track=3, slot=3, plugin="bx_glue", enabled=False)
    assert out["was_enabled"] and not out["enabled"] and len(tries) == 3


def test_an_effect_that_will_not_switch_is_an_error(call, monkeypatch):
    monkeypatch.setattr(type(mixer()), "setPluginMuteState", lambda *a: None)
    import time
    sleep = time.sleep      # shared with the fake FL, which still needs to wait
    monkeypatch.setattr(time, "sleep", lambda s: sleep(min(s, 0.005)))
    assert "didn't switch" in call.error("set_effect_enabled", track=3, slot=3, plugin="bx_glue", enabled=False)
    assert call("undo_last")["undone"] is None
