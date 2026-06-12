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
    assert len(resp["master_chain"]) == 1
    assert resp["master_chain"][0]["plugin_name"] == "Pro-L 2"
    assert {"src": 3, "dst": 0, "level": 1.0} in resp["routing"]


def test_dispatch_get_selected_plugin_includes_track_name(fl):
    # FakeMixer has track 3 named "Vocals" in its _track_names dict.
    # FakePlugins has track 3 / slot 0 = "Pro-Q 3" with 24 params.
    resp = fl._dispatch({"op": "get_selected_plugin", "track": 3, "slot": 0})
    assert resp["status"] == "ok"
    assert resp["track_name"] == "Vocals"
