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
    p = Path(__file__).parent.parent / "fl" / "device_fltune.py"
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
    assert {"src": 3, "dst": 0, "level": 1.0} in resp["sends"]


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
    assert {"src": 3, "dst": 0, "level": 1.0} in resp["routing"]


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
