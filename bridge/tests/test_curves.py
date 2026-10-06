"""Value curves: real units <-> normalized, end to end through the bridge."""
import importlib.util
import json
import math
import sys
from pathlib import Path

import pytest

from app.chat_shared import parse_action_dict
from app.curves import Curve, CurveSet, Physical, default_curves, param_key, parse_display
from app.fl_client import FLClient
from app.safety import SafetyLayer
from tests.fake_fl_filesystem import FakeFLFilesystem
from tests.fixtures.fake_fl_modules import install_fakes, uninstall_fakes

EQ2 = "Fruity Parametric EQ 2"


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


def _hz(v):
    return "%.0f Hz" % (20 * 10 ** (3 * v))


def _db(v):
    return "%.1f dB" % (36 * v - 18)


@pytest.fixture
def eq2(fl, tmp_path):
    """An EQ2 on track 4 slot 0 whose displays follow the shipped formulas."""
    plugins = sys.modules["plugins"]
    plugins._chains[4] = {0: (EQ2, 36)}
    plugins._param_names.update({
        (4, 0, 0): "Band 1 level", (4, 0, 7): "Band 1 freq",
        (4, 0, 8): "Band 2 freq", (4, 0, 14): "Band 1 width",
    })
    plugins._displays.update({(4, 0, 0): _db, (4, 0, 7): _hz, (4, 0, 8): _hz})
    with FakeFLFilesystem(tmp_path, fl._dispatch):
        yield SafetyLayer(FLClient(bridge_dir=tmp_path, timeout_s=2.0), settle_s=0.0)


def _state():
    return sys.modules["plugins"]._param_state


# ---- Curve math ----------------------------------------------------------

def test_log_curve_is_the_exact_exponential():
    c = Curve("Hz", [[0.0, 20.0], [1.0, 20000.0]], "log")
    assert c.to_norm(20) == 0.0 and c.to_norm(20000) == 1.0
    assert c.to_norm(632.4555) == pytest.approx(0.5, abs=1e-6)       # 20 * 10^1.5
    assert c.to_physical(1 / 3) == pytest.approx(200.0)
    assert c.to_physical(c.to_norm(250)) == pytest.approx(250.0)


def test_linear_curve_and_clamping():
    c = Curve("dB", [[0.0, -18.0], [1.0, 18.0]])
    assert c.to_norm(0) == pytest.approx(0.5)
    assert c.to_norm(-6) == pytest.approx(1 / 3)
    assert c.to_norm(99) == 1.0 and c.to_norm(-99) == 0.0             # clamped
    assert (c.low, c.high) == (-18.0, 18.0)


def test_table_curve_interpolates_between_measured_points():
    c = Curve("ms", [[0.0, 1.0], [0.5, 10.0], [1.0, 1000.0]], "log")
    assert c.to_norm(10) == pytest.approx(0.5)
    assert c.to_norm(100) == pytest.approx(0.75)                       # halfway in log space
    assert c.to_physical(0.25) == pytest.approx(math.sqrt(10))


def test_falling_curve_is_supported():
    c = Curve("dB", [[0.0, 0.0], [1.0, -60.0]])
    assert c.to_norm(-30) == pytest.approx(0.5)


@pytest.mark.parametrize("points,scale", [
    ([[0, 1]], "lin"),                       # one point
    ([[0, 1], [0.5, 3], [1, 2]], "lin"),     # not monotonic
    ([[0, 0], [1, 10]], "log"),              # log through zero
])
def test_bad_curves_are_rejected(points, scale):
    with pytest.raises(ValueError):
        Curve("x", points, scale)


@pytest.mark.parametrize("text,expected", [
    ("250 Hz", (250.0, "Hz")), ("1.20 kHz", (1200.0, "Hz")), ("-6.0 dB", (-6.0, "dB")),
    ("0.35 s", (350.0, "ms")), ("12ms", (12.0, "ms")), ("42", (42.0, "")),
    ("4.0:1", (4.0, "")), ("Opto", None), ("", None),
])
def test_parse_display(text, expected):
    assert parse_display(text) == expected


def test_param_key_collapses_band_numbers():
    assert param_key("Band 12 Freq") == param_key("band 3 freq") == "band # freq"


# ---- CurveSet ------------------------------------------------------------

def test_shipped_eq2_curves_match_the_formulas():
    curves = default_curves()
    freq = curves.find(EQ2, "Band 5 freq")
    level = curves.find(EQ2, "Band 2 level")
    assert freq.unit == "Hz" and level.unit == "dB"
    for norm in (0.0, 0.2, 0.5, 0.83, 1.0):
        assert freq.to_physical(norm) == pytest.approx(20 * 10 ** (3 * norm))
        assert level.to_physical(norm) == pytest.approx(36 * norm - 18)
    assert curves.find(EQ2, "Band 1 width") is None
    assert curves.find("Some Other Plugin", "Band 1 freq") is None


def test_plugin_name_matches_with_or_without_vendor_prefix(tmp_path):
    (tmp_path / "q.json").write_text(json.dumps({
        "plugin": "Pro-Q 3",
        "params": [{"match": "band # frequency", "unit": "Hz", "scale": "log",
                    "points": [[0, 10], [1, 30000]]}],
    }))
    (tmp_path / "broken.json").write_text("{not json")       # ignored, not fatal
    curves = CurveSet(tmp_path)
    assert curves.find("FabFilter Pro-Q 3", "Band 1 Frequency") is not None
    assert curves.find("Pro-Q 3", "Band 24 Frequency") is not None
    assert curves.find("Pro-Q 30", "Band 1 Frequency") is None


def test_to_norm_converts_units_and_explains_failures():
    curves = default_curves()
    assert curves.to_norm(EQ2, "Band 1 freq", Physical(2, "kHz")) == pytest.approx(2 / 3)
    with pytest.raises(ValueError, match="is in Hz, not dB"):
        curves.to_norm(EQ2, "Band 1 freq", Physical(-3, "dB"))
    with pytest.raises(ValueError, match="no calibrated curve"):
        curves.to_norm(EQ2, "Band 1 width", Physical(50, "%"))


def test_annotate_context_tags_only_params_with_curves():
    ctx = {"track": 4, "chain": [{"slot": 0, "plugin_name": EQ2, "params": [
        {"index": 7, "name": "Band 1 freq", "value": 0.3},
        {"index": 14, "name": "Band 1 width", "value": 0.5},
    ]}]}
    default_curves().annotate_context(ctx)
    freq, width = ctx["chain"][0]["params"]
    assert freq["unit"] == "Hz" and freq["range"] == [20.0, 20000.0]
    assert "unit" not in width
    assert default_curves().annotate_context(None) is None


# ---- Real-unit writes through the safety layer -----------------------------

def test_real_unit_write_lands_on_target_and_reads_back(eq2):
    batch = eq2.set_params(
        [(7, Physical(250, "Hz")), (0, Physical(-6, "dB")), (14, 0.4)],
        track=4, slot=0, settle=True,
    )
    assert [r.ok for r in batch.results] == [True, True, True]
    assert _state()[(4, 0, 7)] == pytest.approx(math.log10(250 / 20) / 3)
    assert _state()[(4, 0, 0)] == pytest.approx(1 / 3)
    assert batch.results[0].display == "250 Hz" and batch.results[1].display == "-6.0 dB"


def test_real_unit_write_is_undoable(eq2):
    _state()[(4, 0, 7)] = 0.9
    eq2.set_params([(7, Physical(1, "kHz"))], track=4, slot=0, settle=True)
    assert eq2.undo_last().ok
    assert _state()[(4, 0, 7)] == 0.9


def test_write_without_a_curve_fails_alone(eq2):
    batch = eq2.set_params(
        [(14, Physical(50, "%")), (8, Physical(100, "Hz"))], track=4, slot=0, settle=True,
    )
    assert [r.ok for r in batch.results] == [False, True]
    assert "no calibrated curve" in batch.results[0].error
    assert (4, 0, 14) not in _state()
    assert batch.results[1].display == "100 Hz"


def test_batch_where_every_write_is_rejected_sends_nothing(eq2):
    batch = eq2.set_params([(14, Physical(50, "%"))], track=4, slot=0, settle=True)
    assert [r.ok for r in batch.results] == [False]
    assert len(eq2.log) == 0


def test_wrong_curve_is_caught_by_the_settled_read_back(eq2):
    """If the plugin shows something else, the step says so."""
    sys.modules["plugins"]._displays[(4, 0, 7)] = lambda v: "%.0f Hz" % (10 + 1000 * v)
    batch = eq2.set_params([(7, Physical(250, "Hz"))], track=4, slot=0, settle=True)
    assert batch.results[0].ok is False
    assert batch.results[0].error.startswith("wanted 250 Hz, plugin shows")


def test_settled_read_back_replaces_the_same_tick_display(eq2):
    """Normalized writes get their display re-read too."""
    batch = eq2.set_params([(8, 0.5)], track=4, slot=0, settle=True)
    assert batch.results[0].display == "632 Hz"


# ---- Model output ----------------------------------------------------------

def _parse(action):
    return parse_action_dict(
        {"action": "propose_suggestion", "suggestion": {"title": "t", "actions": [action]}},
        owned_plugin_lookup={}, suggest_alternatives=lambda name, n: [],
    ).suggestion.actions[0]


def test_parser_keeps_real_unit_targets_unclamped():
    a = _parse({"op": "set_param", "track": 4, "slot": 0, "param_index": 7,
                "target": 250, "unit": "Hz"})
    assert (a.target, a.unit, a.value) == (250.0, "Hz", None)


def test_parser_treats_out_of_range_value_with_unit_as_a_target():
    a = _parse({"op": "set_param", "track": 4, "slot": 0, "param_index": 7,
                "value": 250, "unit": "Hz"})
    assert (a.target, a.unit, a.value) == (250.0, "Hz", None)


def test_parser_leaves_normalized_writes_alone():
    a = _parse({"op": "set_param", "track": 4, "slot": 0, "param_index": 7, "value": 0.4})
    assert (a.target, a.unit, a.value) == (None, None, 0.4)
    b = _parse({"op": "set_param", "track": 4, "slot": 0, "param_index": 7, "value": 250})
    assert (b.target, b.value) == (None, 0.5)          # old clamp still applies
    c = _parse({"op": "set_track_volume", "track": 4, "value": 0.8, "unit": "dB", "target": -3})
    assert (c.target, c.unit, c.value) == (None, None, 0.8)


# ---- Calibration tool ------------------------------------------------------

def test_calibrate_measures_curves_and_restores_settings(fl, tmp_path):
    from tools.calibrate import calibrate

    plugins = sys.modules["plugins"]
    plugins._chains[4] = {0: ("Mystery EQ", 4)}
    plugins._param_names.update({
        (4, 0, 0): "Band 1 Freq", (4, 0, 1): "Band 2 Freq",
        (4, 0, 2): "Gain", (4, 0, 3): "Mode",
    })
    plugins._displays.update({
        (4, 0, 0): _hz, (4, 0, 1): _hz, (4, 0, 2): _db,
        (4, 0, 3): lambda v: "Opto" if v < 0.5 else "Electro",
    })
    plugins._param_state.update({(4, 0, 0): 0.31, (4, 0, 1): 0.62, (4, 0, 2): 0.5, (4, 0, 3): 0.0})

    with FakeFLFilesystem(tmp_path, fl._dispatch):
        doc = calibrate(FLClient(bridge_dir=tmp_path, timeout_s=2.0), 4, 0,
                        points=17, settle_s=0.0, log=lambda *_: None)

    assert doc["plugin"] == "Mystery EQ" and doc["source"] == "calibrated"
    by_match = {p["match"]: p for p in doc["params"]}
    assert set(by_match) == {"band # freq", "gain"}          # one curve per band; enum skipped
    assert by_match["band # freq"]["scale"] == "log" and by_match["gain"]["scale"] == "lin"
    freq = Curve(**{k: by_match["band # freq"][k] for k in ("unit", "points", "scale")})
    assert freq.to_norm(250) == pytest.approx(math.log10(250 / 20) / 3, abs=0.01)
    # Swept params are back where they started; the unswept band was never touched.
    assert plugins._param_state[(4, 0, 0)] == 0.31 and plugins._param_state[(4, 0, 2)] == 0.5
    assert plugins._param_state[(4, 0, 1)] == 0.62 and plugins._param_state[(4, 0, 3)] == 0.0
