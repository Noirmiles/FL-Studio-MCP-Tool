"""SafetyLayer — snapshot / changelog / undo.

Runs the real control-surface script (with fake FL modules) behind the
file-IPC mock, so these cover the whole path: app -> FLClient -> script.
"""
import importlib.util
import sys
from pathlib import Path

import pytest

from fltune.fl_client import FLClient, FLClientError
from fltune.safety import MAX_ENTRIES, ChangeLog, SafetyLayer
from tests.fake_fl_filesystem import FakeFLFilesystem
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


@pytest.fixture
def safety(fl, tmp_path):
    with FakeFLFilesystem(tmp_path, fl._dispatch):
        yield SafetyLayer(FLClient(bridge_dir=tmp_path, timeout_s=2.0))


def _params():
    return sys.modules["plugins"]._param_state


def _mixer():
    return sys.modules["mixer"]


# ---- ChangeLog -----------------------------------------------------------

def test_changelog_keeps_only_the_newest_entries():
    log = ChangeLog()
    for i in range(MAX_ENTRIES + 5):
        log.append({"op": "x", "n": i}, label=f"write {i}")
    assert len(log) == MAX_ENTRIES == 50
    assert log.recent(1)[0]["n"] == MAX_ENTRIES + 4
    assert log.peek_label() == f"write {MAX_ENTRIES + 4}"


def test_changelog_ungrouped_writes_are_separate_undo_steps():
    log = ChangeLog()
    log.append({"op": "a"}, label="first")
    log.append({"op": "b"}, label="second")
    assert [e["op"] for e in log.pop_last_group()] == ["b"]
    assert [e["op"] for e in log.pop_last_group()] == ["a"]
    assert log.pop_last_group() == []


def test_changelog_group_pops_together_newest_first():
    log = ChangeLog()
    log.append({"op": "before"}, label="manual")
    log.begin_group("Tame the low end")
    log.append({"op": "a"}, label="ignored")
    log.append({"op": "b"}, label="ignored")
    log.end_group()
    assert log.peek_label() == "Tame the low end"
    assert [e["op"] for e in log.pop_last_group()] == ["b", "a"]
    assert log.peek_label() == "manual"


# ---- plugin params -------------------------------------------------------

def test_param_batch_is_logged_with_before_values_and_undone(safety):
    _params()[(3, 0, 1)] = 0.40
    safety.set_params([(1, 0.25), (4, 0.75)], track=3, slot=0)
    assert _params()[(3, 0, 1)] == 0.25 and _params()[(3, 0, 4)] == 0.75

    entry = safety.log.recent(1)[0]
    assert entry["plugin_name"] == "Pro-Q 3"
    assert entry["items"] == [
        {"index": 1, "before": 0.40, "after": 0.25},
        {"index": 4, "before": 0.0, "after": 0.75},
    ]

    result = safety.undo_last()
    assert result.ok and result.restored == 2
    assert _params()[(3, 0, 1)] == 0.40 and _params()[(3, 0, 4)] == 0.0
    assert len(safety.log) == 0


def test_undo_of_a_switch_that_reads_backwards(safety, monkeypatch):
    plugins = sys.modules["plugins"]        # Fruity Scratcher's Mute
    write = type(plugins).setParamValue
    monkeypatch.setattr(type(plugins), "setParamValue", lambda self, value, *at: write(self, 1.0 - value, *at))
    plugins.setParamValue(0.0, 0, 3, 0)
    assert plugins.getParamValue(0, 3, 0) == 1.0
    safety.set_params([(0, 1.0)], track=3, slot=0)
    assert plugins.getParamValue(0, 3, 0) == 0.0
    assert safety.undo_last().ok and plugins.getParamValue(0, 3, 0) == 1.0


def test_undo_is_not_itself_logged(safety):
    safety.set_params([(1, 0.25)], track=3, slot=0)
    safety.undo_last()
    assert safety.undo_last().label == ""       # nothing left; no redo entry


def test_param_written_twice_in_one_batch_restores_the_original(safety):
    _params()[(3, 0, 1)] = 0.10
    safety.set_params([(1, 0.5), (1, 0.9)], track=3, slot=0)
    assert safety.undo_last().ok
    assert _params()[(3, 0, 1)] == 0.10


def test_write_that_changes_nothing_is_not_logged(safety):
    _params()[(3, 0, 1)] = 0.25
    safety.set_params([(1, 0.25)], track=3, slot=0)
    assert len(safety.log) == 0


def test_failed_write_in_a_batch_is_not_logged(safety):
    safety.set_params([(1, 1.5), (2, 0.5)], track=3, slot=0)
    assert [i["index"] for i in safety.log.recent(1)[0]["items"]] == [2]


def test_single_set_param_is_snapshotted_and_undone(safety):
    _params()[(3, 0, 7)] = 0.30
    safety.set_param(7, 0.80, track=3, slot=0)
    assert _params()[(3, 0, 7)] == 0.80
    assert safety.undo_last().ok
    assert _params()[(3, 0, 7)] == 0.30


def test_single_set_param_on_empty_slot_raises_plugin_not_valid(safety):
    with pytest.raises(FLClientError) as exc:
        safety.set_param(0, 0.5, track=3, slot=5)
    assert "Plugin not valid" in str(exc.value)
    assert len(safety.log) == 0


def test_single_set_param_rejects_out_of_range_locally(safety):
    with pytest.raises(ValueError):
        safety.set_param(0, 1.5, track=3, slot=0)


def test_single_set_param_falls_back_on_old_script(fl, tmp_path, monkeypatch):
    """A script without set_params still takes the write; it just can't
    be undone."""
    real = fl._dispatch

    def old_script(req):
        if req.get("op") == "set_params":
            return {"status": "error", "message": "unknown op: 'set_params'"}
        return real(req)

    with FakeFLFilesystem(tmp_path, old_script):
        safety = SafetyLayer(FLClient(bridge_dir=tmp_path, timeout_s=2.0))
        safety.set_param(7, 0.80, track=3, slot=0)
        safety.set_param(7, 0.60, track=3, slot=0)   # goes straight to set_param now
    assert _params()[(3, 0, 7)] == 0.60
    assert len(safety.log) == 0


def test_undo_refuses_when_a_different_plugin_took_the_slot(safety):
    safety.set_params([(1, 0.25)], track=3, slot=0)
    sys.modules["plugins"]._chains[3][0] = ("Fruity Limiter", 20)
    result = safety.undo_last()
    assert not result.ok and result.restored == 0
    assert "plugin changed" in result.problems[0]
    assert _params()[(3, 0, 1)] == 0.25         # left alone


# ---- mixer ---------------------------------------------------------------

def test_mixer_writes_are_logged_and_undone(safety):
    mixer = _mixer()
    safety.set_track_volume(3, 0.50)
    safety.set_track_pan(3, 0.20)
    safety.mute_track(5, True)
    safety.solo_track(6, True)
    safety.route_track(1, 4, True)
    safety.set_route_send_level(1, 4, 0.5)
    assert len(safety.log) == 6

    for _ in range(6):
        assert safety.undo_last().ok
    assert mixer._track_volume[3] == 0.78
    assert mixer._track_pan[3] == 0.0            # FL pans -1..1
    assert 5 not in mixer._muted and 6 not in mixer._soloed
    assert (1, 4) not in mixer._routes
    assert len(safety.log) == 0


def test_mute_that_is_already_in_that_state_is_not_logged(safety):
    safety.mute_track(5, False)
    assert len(safety.log) == 0


def test_write_without_before_is_not_logged(tmp_path):
    """Older script: the write succeeds but reports no `before`."""
    with FakeFLFilesystem(tmp_path, lambda req: {"status": "ok"}):
        safety = SafetyLayer(FLClient(bridge_dir=tmp_path, timeout_s=2.0))
        safety.set_track_volume(3, 0.5)
    assert len(safety.log) == 0


# ---- groups --------------------------------------------------------------

def test_a_suggestion_undoes_as_one_step(safety):
    mixer = _mixer()
    safety.set_track_pan(2, 0.9)                 # earlier manual edit
    safety.log.begin_group("Open up the vocal")
    safety.set_params([(1, 0.25), (4, 0.75)], track=3, slot=0)
    safety.set_track_volume(3, 0.60)
    safety.mute_track(5, True)
    safety.log.end_group()

    result = safety.undo_last()
    assert result.ok and result.label == "Open up the vocal" and result.restored == 4
    assert _params()[(3, 0, 1)] == 0.0 and _params()[(3, 0, 4)] == 0.0
    assert mixer._track_volume[3] == 0.78 and 5 not in mixer._muted
    assert mixer._track_pan[2] == pytest.approx(0.8)            # the manual edit is its own step
    assert safety.log.peek_label() == "pan on track 2"


def test_undo_with_empty_log_reports_nothing(safety):
    result = safety.undo_last()
    assert result.label == "" and not result.ok and result.restored == 0


def test_undo_reports_bridge_failure_and_keeps_going(fl, tmp_path):
    real = fl._dispatch
    state = {"fail_pan": False}

    def flaky(req):
        if state["fail_pan"] and req.get("op") == "set_track_pan":
            return {"status": "error", "message": "boom"}
        return real(req)

    with FakeFLFilesystem(tmp_path, flaky):
        safety = SafetyLayer(FLClient(bridge_dir=tmp_path, timeout_s=2.0))
        safety.log.begin_group("Two moves")
        safety.set_track_volume(3, 0.5)
        safety.set_track_pan(3, 0.2)
        safety.log.end_group()
        state["fail_pan"] = True
        result = safety.undo_last()

    assert not result.ok and result.restored == 1
    assert "boom" in result.problems[0]
    assert _mixer()._track_volume[3] == 0.78     # the other restore still ran
