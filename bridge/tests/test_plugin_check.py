"""The compatibility checker's view of a control."""
from types import SimpleNamespace

import pytest

from fltune import plugin_check
from fltune.plugin_check import LEAVE, kind_of, summary, unit_of

SPOTS = (0.0, 0.25, 0.5, 0.75, 1.0)


@pytest.mark.parametrize("show, kind", [
    (lambda v: f"{v * 10:.1f} dB", "knob"),
    (lambda v: "On" if v > 0.5 else "Off", "switch"),
    (lambda v: "Not Bypassed" if v < 0.5 else "Bypassed", "switch"),
    (lambda v: ["Hall", "Plate", "Room"][min(2, int(v * 3))], "menu"),
    (lambda v: "", "no text"),
    (lambda v: "0 ms", "text never changes"),
    (lambda v: f"{v * 96:.0f} dB/oct", "knob"),
    (lambda v: f"{v * 200:.1f}dB", "in a part that is off"),
])
def test_kinds(show, kind):
    assert kind_of([(v, show(v)) for v in SPOTS]) == kind


def test_a_control_that_ignores_us_is_stuck():
    assert kind_of([(0.3, "3 dB")] * 5) == "stuck"


def test_units():
    assert [unit_of(t) for t in ("250Hz", "1.20 kHz ", "-6.0 dB", "20 ms", "1.4 s", "50%", "Warm", "3:1", "74S")] == \
        ["Hz", "kHz", "dB", "ms", "s", "%", "", "", ""]


def test_controls_that_load_other_sounds_are_left_alone():
    assert LEAVE.search("Preset Next") and LEAVE.search("Randomize") and not LEAVE.search("Presence")


def test_summary_of_a_plugin_that_does_not_load():
    assert "did not load" in summary({"plugin": "X", "loads": False, "error": "no license"})


class _Plugin:
    """Stands in for FL Studio and the tools: one effect with controls that may show no text."""

    def __init__(self, text):
        self.values, self.text, self.used = [0.3, 0.6], text, []

    def get_selected_plugin(self, **_):
        return SimpleNamespace(params=self.get_params([0, 1]).params)

    def get_params(self, indices, **_):
        return SimpleNamespace(params=[SimpleNamespace(index=i, name=f"Knob {i}", value=self.values[i],
                                                       display=self.text) for i in indices])

    def set_params(self, writes, **_):
        for i, v in writes:
            self.values[i] = v

    async def call_tool(self, name, args):
        self.used.append(name)
        if name == "set_plugin_params":
            self.before = list(self.values)
            self.set_params([(c["index"], c["value"]) for c in args["changes"]])
        elif name == "undo_last" and self.used[-2] == "set_plugin_params":
            self.values = self.before
        return SimpleNamespace(structured_content={"slot": 1, "added": "Small"})


@pytest.mark.parametrize("text", ["", "0 ms"])
def test_undo_and_automation_are_tried_without_readable_text_too(text, monkeypatch):
    monkeypatch.setattr(plugin_check.time, "sleep", lambda s: None)
    fl = _Plugin(text)
    result = plugin_check.PluginCheck(fl, fl).check("Small")
    assert result["undo"] is True and result["automation"] == "ok"
    assert "automate" in fl.used and fl.values == [0.3, 0.6]
