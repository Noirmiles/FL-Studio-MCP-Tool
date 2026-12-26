"""Finding a knob's setting from what the plugin shows."""
import math

import pytest

from fltune.seek import MAX_STEP, seek


class Knob:
    def __init__(self, show, at):
        self.show, self.at, self.path = show, at, [at]

    def turn(self, value):
        assert 0 <= value <= 1
        self.at = value
        self.path.append(value)
        return value, self.show(value)

    def find(self, target):
        return seek(self.turn, self.at, self.show(self.at), target)


def hz(v): return "%.1f Hz" % (20 * 1000 ** v)
def db(v): return "%.1f dB " % (-60 * (1 - v))
def upside_down(v): return "%.0f %%" % (100 - 100 * v)


@pytest.mark.parametrize("show, start, target, unit", [
    (hz, 0.5, 250, "250"), (hz, 0.0, 12000, "120"), (hz, 1.0, 40, "40"),
    (db, 1.0, -18.0, "-18.0 dB"), (db, 0.2, -3.5, "-3.5 dB"), (upside_down, 0.0, 35, "35 %"),
])
def test_finds_the_value_in_small_steps(show, start, target, unit):
    knob = Knob(show, start)
    value, display = knob.find(target)
    assert float(display.split()[0]) == pytest.approx(target, rel=0.004)
    assert knob.at == value
    assert len(knob.path) < 32
    # Never a jump, except back to an earlier spot after a wrong first guess.
    for a, b in zip(knob.path, knob.path[1:]):
        assert min(abs(b - p) for p in knob.path[:knob.path.index(b)] or [a]) <= MAX_STEP + 1e-9


def test_never_goes_far_past_the_target():
    knob = Knob(lambda v: "%.2f dB" % (-20 + 40 * v), 0.5)      # an output gain at 0 dB
    knob.find(3.0)
    assert max(-20 + 40 * v for v in knob.path) <= 3.0 + 40 * MAX_STEP


def test_out_of_reach_stops_at_the_end():
    knob = Knob(db, 0.5)
    assert knob.find(12.0)[0] == 1.0


def test_a_stepped_knob_gets_the_closest_step():
    steps = [30, 60, 100, 200]
    knob = Knob(lambda v: "%dHz " % steps[min(3, int(v * 4))], 0.9)
    assert knob.find(55)[1] == "60Hz "
    assert knob.at < 0.5


def test_a_display_that_turns_into_a_word():
    knob = Knob(lambda v: "Off" if v < 0.1 else "%.1f dB" % (-60 + 60 * v), 0.3)
    value, display = knob.find(-60)
    assert display != "Off" and float(display.split()[0]) < -50


def test_already_there_leaves_the_knob_alone():
    knob = Knob(db, 0.5)
    assert knob.find(-30.0) == (0.5, "-30.0 dB ")
    assert knob.path == [0.5]


def test_a_word_is_refused():
    with pytest.raises(ValueError, match="not a number"):
        seek(None, 0.5, "Opto", 3)


def test_undo_waits_for_a_plugin_that_reports_late(tmp_path):
    """FabFilter Pro-C 3 still gives the old value right after a write."""
    from fltune.fl_client import ParamBatch, ParamInfo, ParamWriteResult, PluginInfo
    from fltune.safety import SafetyLayer

    class Late:
        value = 0.2

        def set_params(self, writes, track, slot, expect_plugin=None):
            stale, self.value = self.value, writes[0][1]
            return ParamBatch(1, 0, "Pro-C 3", [ParamWriteResult(5, True, stale, "", before=stale)])

        def get_params(self, indices, track, slot):
            return PluginInfo(1, 0, "Pro-C 3", [ParamInfo(5, "Attack", self.value, "")])

    safety = SafetyLayer(Late(), settle_s=0)
    safety.set_params([(5, 0.7)], track=1, slot=0)
    assert safety.undo_last().ok and safety._client.value == 0.2


@pytest.mark.parametrize("ignores, ok", [(1, True), (9, False)])
def test_an_ignored_write_is_repeated(ignores, ok):
    """Auto-Tune Pro ignores changes for a moment after it loads."""
    from fltune.fl_client import ParamBatch, ParamInfo, ParamWriteResult, PluginInfo
    from fltune.safety import SafetyLayer

    class Busy:
        value, left = 0.2, ignores

        def set_params(self, writes, track, slot, expect_plugin=None):
            before = self.value
            if self.left:
                self.left -= 1
            else:
                self.value = writes[0][1]
            return ParamBatch(1, 0, "Auto-Tune Pro", [ParamWriteResult(3, True, self.value, "x", before=before)])

        def get_params(self, indices, track, slot):
            return PluginInfo(1, 0, "Auto-Tune Pro", [ParamInfo(3, "Retune Speed", self.value, "20 ms")])

    safety = SafetyLayer(Busy(), settle_s=0)
    result = safety.set_params([(3, 0.7)], track=1, slot=0, settle=True).results[0]
    assert result.ok is ok and (ok or "kept its setting (20 ms)" in result.error)
    if ok:
        assert safety.undo_last().ok and safety._client.value == 0.2
