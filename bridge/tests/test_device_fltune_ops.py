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
