"""In-process dispatch tests for device_fltune.py.

We can't run device_fltune in FL Studio from pytest, so we inject fake
mixer/plugins/general/transport modules into sys.modules first, then
load device_fltune via importlib and call its _dispatch() directly.
"""
import importlib.util
import sys
from pathlib import Path

import pytest

from tests.fixtures.fake_fl_modules import install_fakes, uninstall_fakes


@pytest.fixture
def fl():
    install_fakes()
    sys.modules.pop("device_fltune", None)
    p = Path(__file__).parent.parent / "fltune" / "fl" / "device_fltune.py"
    spec = importlib.util.spec_from_file_location("device_fltune", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    yield mod
    sys.modules.pop("device_fltune", None)
    uninstall_fakes()


def test_dispatch_get_all_tracks(fl):
    resp = fl._dispatch({"op": "get_all_tracks"})
    assert resp["status"] == "ok"
    assert len(resp["tracks"]) == 126
    assert resp["tracks"][0]["name"] == "Master"
    assert resp["tracks"][1]["name"] == "Kick"
    assert resp["tracks"][3]["name"] == "Vocals"
    assert resp["tracks"][0]["muted"] is False


def test_dispatch_get_track_chain(fl):
    resp = fl._dispatch({"op": "get_track_chain", "track": 3})
    assert resp["status"] == "ok"
    assert resp["track"] == 3
    assert len(resp["slots"]) == 2
    assert resp["slots"][0] == {"slot": 0, "plugin_name": "Pro-Q 3", "param_count": 24}
    assert resp["slots"][1] == {"slot": 2, "plugin_name": "bx_glue", "param_count": 12}


def test_dispatch_get_routing(fl):
    resp = fl._dispatch({"op": "get_routing", "track": 3})
    assert resp["status"] == "ok"
    assert resp["track"] == 3
    assert {"src": 3, "dst": 0, "level": 0.8, "level_known": True} in resp["sends"]


def test_dispatch_get_tempo(fl):
    resp = fl._dispatch({"op": "get_tempo"})
    assert resp["status"] == "ok"
    assert resp["tempo"] == 140.0


def test_dispatch_get_mixer_state(fl):
    resp = fl._dispatch({"op": "get_mixer_state"})
    assert resp["status"] == "ok"
    assert resp["focused_track"] == 3
    assert resp["is_playing"] is False
    assert resp["tempo"] == 140.0
    assert len(resp["tracks"]) == 126
    # Master chain has Pro-L 2 at slot 0 plus a FakeSpreader at slot 9
    # (the latter is scaffolding for step_param tests).
    assert len(resp["master_chain"]) == 2
    by_slot = {s["slot"]: s for s in resp["master_chain"]}
    assert by_slot[0]["plugin_name"] == "Pro-L 2"
    assert by_slot[9]["plugin_name"] == "FakeSpreader"
    assert {"src": 3, "dst": 0, "level": 0.8, "level_known": True} in resp["routing"]


def test_dispatch_get_selected_plugin_includes_track_name(fl):
    # FakeMixer has track 3 named "Vocals" in its _track_names dict.
    # FakePlugins has track 3 / slot 0 = "Pro-Q 3" with 24 params.
    resp = fl._dispatch({"op": "get_selected_plugin", "track": 3, "slot": 0})
    assert resp["status"] == "ok"
    assert resp["track_name"] == "Vocals"


def test_dispatch_step_param_walks_until_display_changes(fl):
    # FakePlugins seeds (0, 9, 0) at value 0.0 → display "HARD".
    # Stepping +1 should walk past 0.5 and the display should flip to "SOFT".
    resp = fl._dispatch({
        "op": "step_param", "track": 0, "slot": 9,
        "param_index": 0, "direction": 1,
    })
    assert resp["status"] == "ok"
    assert resp["display"] == "SOFT"
    assert resp["changed"] is True
    assert resp["value"] > 0.4  # walked past the 0.5 boundary


def test_dispatch_step_param_boundary_no_change(fl):
    # Force value to 0.0, then step -1 — already at the floor, no flip possible.
    fl._dispatch({
        "op": "set_param", "track": 0, "slot": 9,
        "param_index": 0, "value": 0.0,
    })
    resp = fl._dispatch({
        "op": "step_param", "track": 0, "slot": 9,
        "param_index": 0, "direction": -1,
    })
    assert resp["status"] == "ok"
    assert resp["changed"] is False
    assert resp["display"] == "HARD"


def test_dispatch_step_param_rejects_bad_direction(fl):
    resp = fl._dispatch({
        "op": "step_param", "track": 0, "slot": 9,
        "param_index": 0, "direction": 0,
    })
    assert resp["status"] == "error"


def test_dispatch_step_param_uses_locked_setparamvalue_signature(fl):
    """Regression guard: _step_param must call setParamValue with the
    locked (value, paramIndex, track, slot) ordering — same as _set_param.
    A swapped order writes to the wrong (track, slot) cell, breaking on
    real FL even though earlier fake versions matched the swap."""
    import sys
    plugins = sys.modules["plugins"]
    # Seed a known cell.
    plugins.setParamValue(0.0, 0, 0, 9)  # (value, param, track=0, slot=9)
    fl._dispatch({
        "op": "step_param", "track": 0, "slot": 9,
        "param_index": 0, "direction": 1,
    })
    # The walked value should land at (track=0, slot=9, param=0) — the
    # cell our seed used. Wrong arg order would land at (9, 0, 0) instead.
    assert (0, 9, 0) in plugins._param_state
    assert plugins._param_state[(0, 9, 0)] >= 0.5  # walked past the SOFT boundary


# ---- Mixer + transport write ops (Phase 3, Task 5) ---------------------

def test_dispatch_set_track_volume(fl):
    resp = fl._dispatch({"op": "set_track_volume", "track": 3, "value": 0.75})
    assert resp["status"] == "ok"
    import sys
    mixer = sys.modules["mixer"]
    assert mixer._track_volume[3] == 0.75


def test_dispatch_set_track_volume_rejects_out_of_range(fl):
    resp = fl._dispatch({"op": "set_track_volume", "track": 3, "value": 1.5})
    assert resp["status"] == "error"


def test_dispatch_set_track_pan(fl):
    resp = fl._dispatch({"op": "set_track_pan", "track": 2, "value": 0.3})
    assert resp["status"] == "ok"
    import sys
    mixer = sys.modules["mixer"]
    assert mixer._track_pan[2] == pytest.approx(-0.4)   # FL pans -1..1


def test_dispatch_mute_track_toggle_logic(fl):
    import sys
    mixer = sys.modules["mixer"]
    # Currently unmuted; on=1 should mute
    assert 5 not in mixer._muted
    resp = fl._dispatch({"op": "mute_track", "track": 5, "on": 1})
    assert resp["status"] == "ok"
    assert 5 in mixer._muted
    # Calling with on=1 again should be a no-op (no toggle)
    fl._dispatch({"op": "mute_track", "track": 5, "on": 1})
    assert 5 in mixer._muted
    # on=0 should unmute
    fl._dispatch({"op": "mute_track", "track": 5, "on": 0})
    assert 5 not in mixer._muted
    # on=0 again should be a no-op
    fl._dispatch({"op": "mute_track", "track": 5, "on": 0})
    assert 5 not in mixer._muted


def test_unmuting_right_after_muting_works_while_fl_still_reports_unmuted(fl):
    import sys
    mixer = sys.modules["mixer"]
    mixer.mute_lag = 5
    fl._dispatch({"op": "mute_track", "track": 5, "on": 1})
    fl._dispatch({"op": "mute_track", "track": 5, "on": 0})
    assert 5 not in mixer._muted


def test_dispatch_solo_track_toggle_logic(fl):
    import sys
    mixer = sys.modules["mixer"]
    assert 5 not in mixer._soloed
    fl._dispatch({"op": "solo_track", "track": 5, "on": 1})
    assert 5 in mixer._soloed
    # on=1 again — no toggle
    fl._dispatch({"op": "solo_track", "track": 5, "on": 1})
    assert 5 in mixer._soloed
    fl._dispatch({"op": "solo_track", "track": 5, "on": 0})
    assert 5 not in mixer._soloed


def test_dispatch_route_track(fl):
    import sys
    mixer = sys.modules["mixer"]
    resp = fl._dispatch({"op": "route_track", "src": 1, "dst": 4, "on": 1})
    assert resp["status"] == "ok"
    assert (1, 4) in mixer._routes
    # on=0 removes
    fl._dispatch({"op": "route_track", "src": 1, "dst": 4, "on": 0})
    assert (1, 4) not in mixer._routes


def test_dispatch_set_route_send_level(fl):
    import sys
    mixer = sys.modules["mixer"]
    # First create the route
    fl._dispatch({"op": "route_track", "src": 1, "dst": 4, "on": 1})
    resp = fl._dispatch({
        "op": "set_route_send_level", "src": 1, "dst": 4, "value": 0.5,
    })
    assert resp["status"] == "ok"
    assert mixer.getRouteToLevel(1, 4) == 0.5


def test_dispatch_transport_play_stop(fl):
    import sys
    transport = sys.modules["transport"]
    assert transport._playing is False
    resp = fl._dispatch({"op": "transport_play"})
    assert resp["status"] == "ok"
    assert transport._playing is True
    resp = fl._dispatch({"op": "transport_stop"})
    assert resp["status"] == "ok"
    assert transport._playing is False


def test_dispatch_transport_record_toggle(fl):
    import sys
    transport = sys.modules["transport"]
    transport._recording = False
    fl._dispatch({"op": "transport_record", "on": 1})
    assert transport._recording is True
    # already armed — no-op
    fl._dispatch({"op": "transport_record", "on": 1})
    assert transport._recording is True
    fl._dispatch({"op": "transport_record", "on": 0})
    assert transport._recording is False


def test_dispatch_transport_record_rejects_bad_on(fl):
    resp = fl._dispatch({"op": "transport_record", "on": 2})
    assert resp["status"] == "error"


# ---- set_params batch (write N, read back, one round trip) -------------

def test_dispatch_set_params_writes_all_and_reads_back(fl):
    plugins = sys.modules["plugins"]
    resp = fl._dispatch({
        "op": "set_params", "track": 3, "slot": 0,
        "writes": [
            {"param_index": 1, "value": 0.25},
            {"param_index": 4, "value": 0.75},
        ],
    })
    assert resp["status"] == "ok"
    assert (resp["track"], resp["slot"]) == (3, 0)
    assert resp["results"] == [
        {"param_index": 1, "status": "ok", "before": 0.0, "value": 0.25, "display": ""},
        {"param_index": 4, "status": "ok", "before": 0.0, "value": 0.75, "display": ""},
    ]
    assert resp["plugin_name"] == "Pro-Q 3"
    assert plugins._param_state[(3, 0, 1)] == 0.25
    assert plugins._param_state[(3, 0, 4)] == 0.75


def test_dispatch_set_params_reads_back_display_string(fl):
    resp = fl._dispatch({
        "op": "set_params", "track": 0, "slot": 9,
        "writes": [{"param_index": 0, "value": 0.9}],
    })
    assert resp["results"][0]["display"] == "SOFT"


def test_dispatch_set_params_bad_write_does_not_abort_batch(fl):
    plugins = sys.modules["plugins"]
    resp = fl._dispatch({
        "op": "set_params", "track": 3, "slot": 0,
        "writes": [
            {"param_index": 1, "value": 1.5},        # out of range
            {"param_index": "x", "value": 0.5},      # unparseable
            {"param_index": 2, "value": 0.5},        # fine
        ],
    })
    assert resp["status"] == "ok"
    statuses = [r["status"] for r in resp["results"]]
    assert statuses == ["error", "error", "ok"]
    assert "0.0..1.0" in resp["results"][0]["message"]
    assert (3, 0, 1) not in plugins._param_state
    assert plugins._param_state[(3, 0, 2)] == 0.5


def test_dispatch_set_params_reads_back_after_all_writes(fl):
    """Two writes to the same param: both results report the settled value."""
    resp = fl._dispatch({
        "op": "set_params", "track": 3, "slot": 0,
        "writes": [
            {"param_index": 1, "value": 0.2},
            {"param_index": 1, "value": 0.6},
        ],
    })
    assert [r["value"] for r in resp["results"]] == [0.6, 0.6]


def test_dispatch_set_params_empty_slot_is_plugin_not_valid(fl):
    resp = fl._dispatch({
        "op": "set_params", "track": 3, "slot": 5,
        "writes": [{"param_index": 0, "value": 0.5}],
    })
    assert resp["status"] == "error"
    assert "Plugin not valid" in resp["message"]


@pytest.mark.parametrize("writes", [None, [], "nope", [{"param_index": 0, "value": 0.5}] * 257])
def test_dispatch_set_params_rejects_bad_writes_list(fl, writes):
    resp = fl._dispatch({"op": "set_params", "track": 3, "slot": 0, "writes": writes})
    assert resp["status"] == "error"


def test_set_params_end_to_end_through_client(fl, tmp_path):
    """FLClient.set_params against the real script dispatch over file IPC."""
    from fltune.fl_client import FLClient
    from tests.fake_fl_filesystem import FakeFLFilesystem

    with FakeFLFilesystem(tmp_path, fl._dispatch):
        batch = FLClient(bridge_dir=tmp_path, timeout_s=2.0).set_params(
            [(0, 0.9), (0, 1.5)], track=0, slot=9,
        )
    results = batch.results
    assert (batch.track, batch.slot, batch.plugin_name) == (0, 9, "FakeSpreader")
    assert results[0].before == 0.0
    assert results[0].ok and results[0].value == 0.9 and results[0].display == "SOFT"
    assert not results[1].ok and "0.0..1.0" in results[1].error


# ---- match FL's real API ------------------------------------------------

def test_centre_pan_reads_and_writes_as_half(fl):
    mixer = sys.modules["mixer"]
    assert fl._dispatch({"op": "get_all_tracks"})["tracks"][1]["pan"] == 0.5
    resp = fl._dispatch({"op": "set_track_pan", "track": 1, "value": 0.0})
    assert mixer._track_pan[1] == -1.0
    assert (resp["before"], resp["after"]) == (0.5, 0.0)
    fl._dispatch({"op": "set_track_pan", "track": 1, "value": 0.5})
    assert mixer._track_pan[1] == 0.0


def test_play_twice_keeps_playing(fl):
    fl._dispatch({"op": "transport_play"})
    fl._dispatch({"op": "transport_play"})
    assert sys.modules["transport"]._playing is True


def test_send_level_needs_a_route(fl):
    resp = fl._dispatch({"op": "set_route_send_level", "src": 1, "dst": 4, "value": 0.5})
    assert resp["status"] == "error"
    assert "not routed" in resp["message"]


def test_removing_a_route_reports_its_level(fl):
    fl._dispatch({"op": "route_track", "src": 1, "dst": 4, "on": 1})
    fl._dispatch({"op": "set_route_send_level", "src": 1, "dst": 4, "value": 0.3})
    resp = fl._dispatch({"op": "route_track", "src": 1, "dst": 4, "on": 0})
    assert resp["level_before"] == 0.3


def test_get_info(fl):
    assert fl._dispatch({"op": "get_info"}) == {
        "status": "ok", "script_version": fl.SCRIPT_VERSION, "api_version": 40,
        "send_levels": True}


# --- adding plugins ---

def test_picker_needs_the_mixer_in_front_on_the_right_track(fl):
    ui = sys.modules["ui"]
    refused = {"status": "error", "message": "mixer not focused"}
    assert fl._dispatch({"op": "open_picker", "track": 7}) == refused and ui.picker is None
    assert fl._dispatch({"op": "focus_mixer", "track": 7}) == {"status": "ok"}
    assert fl._dispatch({"op": "open_picker", "track": 6}) == refused
    assert fl._dispatch({"op": "open_picker", "track": 7}) == {"status": "ok"} and ui.picker == 1


def test_picker_for_instruments(fl):
    assert fl._dispatch({"op": "open_picker"}) == {"status": "ok"}
    assert sys.modules["ui"].picker == 0


def test_picker_in_fl_21_uses_the_f8_command(fl, monkeypatch):
    pressed = []
    monkeypatch.delattr(type(sys.modules["ui"]), "showPicker")
    monkeypatch.setattr(sys.modules["transport"], "globalTransport", lambda *a: pressed.append(a), raising=False)
    assert fl._dispatch({"op": "open_picker"}) == {"status": "ok"}
    assert pressed == [(67, 1)]


def test_get_all_plugins_and_channels(fl):
    found = fl._dispatch({"op": "get_all_plugins"})["plugins"]
    assert [3, 2, "bx_glue", "bx_glue"] in found
    sys.modules["plugins"]._channel_plugins[1] = "FLEX"
    assert fl._dispatch({"op": "get_channels"})["channels"] == [["Kick", ""], ["Clap", "FLEX"]]


def test_set_effect_enabled_checks_the_plugin(fl):
    req = {"op": "set_effect_enabled", "track": 3, "slot": 2, "on": 0}
    assert "plugin changed" in fl._dispatch(dict(req, expect_plugin="Other"))["message"]
    assert "Plugin not valid" in fl._dispatch(dict(req, slot=5))["message"]
    assert "0 or 1" in fl._dispatch(dict(req, on=2))["message"]
    assert fl._dispatch(dict(req, expect_plugin="bx_glue")) == {"status": "ok", "before": 1.0, "after": 0.0}


def test_set_effect_enabled_in_fl_21(fl, monkeypatch):
    kind = type(sys.modules["mixer"])
    monkeypatch.delattr(kind, "setPluginMuteState")
    monkeypatch.delattr(kind, "getPluginMuteState")
    req = {"op": "set_effect_enabled", "track": 3, "slot": 2}
    assert fl._dispatch(dict(req, on=0)) == {"status": "ok", "before": 1.0, "after": 0.0}
    assert sys.modules["mixer"]._effects_off == {(3, 2)}
    assert fl._dispatch(dict(req, on=1)) == {"status": "ok", "before": 0.0, "after": 1.0}


def test_mute_channel_checks_the_name(fl):
    req = {"op": "mute_channel", "channel": 1, "on": 1}
    assert "changed" in fl._dispatch(dict(req, expect_name="Kick"))["message"]
    assert fl._dispatch(dict(req, expect_name="Clap  #2")) == {"status": "ok", "before": 0.0, "after": 1.0}
