"""Turn a knob until the plugin shows a wanted value.

For plugins without a calibrated curve (see fltune/curves.py): FL takes 0 to 1,
and the only clue to what that means is the text the plugin displays. The
knob goes from where it is towards the target in small steps, so the sound
never jumps far past it, and then narrows down.
"""
from __future__ import annotations

from typing import Callable, NamedTuple, Optional

from fltune.curves import parse_display

FIRST_STEP, MAX_STEP = 0.01, 0.08   # of the knob's 0 to 1 range
MAX_TURNS = 40
_SAME = 0.0005      # settings this close are one setting


class Reading(NamedTuple):
    setting: float
    display: str
    off: Optional[float]    # shown value minus target; None if it isn't a number


def seek(turn: Callable[[float], tuple[float, str]], start: float, display: str,
         target: float, unit: str = "") -> tuple[float, str]:
    """The setting whose display is closest to `target`, and that display.

    `unit` picks the value from a display that shows two. `turn` sets the knob and gives (value, display) as the plugin reports them.
    The knob is left on the result."""
    turns = 0
    now_at = start

    def reading(setting: float, text: str) -> Reading:
        shown = parse_display(text, unit)
        return Reading(setting, text, None if shown is None else shown[0] - target)

    def look(setting: float) -> Reading:
        nonlocal turns, now_at
        turns, now_at = turns + 1, setting
        return reading(setting, turn(setting)[1])

    first = best = reading(start, display)
    if first.off is None:
        raise ValueError(f"it shows {display.strip()!r}, not a number")
    enough = max(abs(target) * 0.002, 0.005)

    def found() -> bool:
        return abs(best.off) <= enough or turns >= MAX_TURNS

    # Walk until the target is passed. The first direction is a guess.
    near = far = None
    for direction in ((1, -1) if start < 0.5 else (-1, 1)):
        here, step = first, FIRST_STEP
        while not found():
            setting = min(1.0, max(0.0, here.setting + direction * step))
            if abs(setting - here.setting) < _SAME:
                break                               # the end of the knob
            there = look(setting)
            if there.off is None or abs(there.off) > abs(here.off) and there.off * here.off > 0:
                break                               # "Off", or the wrong way
            if abs(there.off) < abs(best.off):
                best = there
            if there.off * here.off < 0:
                near, far = here, there
                break
            here, step = there, min(MAX_STEP, step * 2)
        if near or found() or abs(best.off) < abs(first.off):
            break

    halve = False
    while near and not found() and abs(far.setting - near.setting) > _SAME:
        # Where a straight line says; every other time the middle, for curves.
        part = 0.5 if halve else min(0.9, max(0.1, near.off / (near.off - far.off)))
        halve = not halve
        middle = look(near.setting + part * (far.setting - near.setting))
        if middle.off is None:
            break
        if abs(middle.off) < abs(best.off):
            best = middle
        if middle.off * near.off > 0:
            near = middle
        else:
            far = middle

    if best.setting == now_at and turns == 0:
        return start, display
    return turn(best.setting)
