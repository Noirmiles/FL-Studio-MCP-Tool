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
    enough = close_enough(target)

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

    if best.setting == now_at:
        return best.setting, best.display
    return turn(best.setting)


class Memory:
    """What each control showed at which setting, so the next search can start next to its goal.

    Only a hint: what a control shows can depend on other controls, so the result
    still has to be read back."""

    def __init__(self) -> None:
        self._shown: dict[tuple, dict[float, float]] = {}

    def note(self, control: tuple, setting: float, value: float) -> None:
        known, at = self._shown.setdefault(control, {}), round(setting, 5)
        if at in known and abs(known[at] - value) > close_enough(value):
            known.clear()               # it means something else now, such as another range
        known[at] = value

    def forget(self, control: tuple) -> None:
        self._shown.pop(control, None)

    def near(self, control: tuple, goal: float) -> Optional[tuple[float, float, float]]:
        """A setting close to the goal, and the lowest and highest value it should show there."""
        known = sorted(self._shown.get(control, {}).items())
        around = [(a, b) for a, b in zip(known, known[1:])
                  if a[1] != b[1] and b[0] - a[0] <= MAX_STEP and (a[1] - goal) * (b[1] - goal) <= 0]
        if not around:
            return None
        (x0, y0), (x1, y1) = min(around, key=lambda pair: pair[1][0] - pair[0][0])
        return x0 + (goal - y0) / (y1 - y0) * (x1 - x0), min(y0, y1), max(y0, y1)


def close_enough(goal: float) -> float:
    return max(abs(goal) * 0.002, 0.005)


SPOTS = 20              # a menu is looked through in this many steps first
MOST_LOOKS = 90         # then between them, for longer menus


def pick(entries: dict[str, float], wanted: str) -> Optional[str]:
    """The entry with this name, or the only one that contains it."""
    want = _plain(wanted)
    same = [e for e in entries if _plain(e) == want]
    if same:
        return same[0]
    near = [e for e in entries if want and want in _plain(e)]
    return near[0] if len(near) == 1 else None


def _plain(text: str) -> str:
    return " ".join(text.lower().split())


def entries_of(turn: Callable[[float], tuple[float, str]], wanted: str = "") -> dict[str, float]:
    """What a menu or switch shows from one end to the other, with a setting for each.

    Stops early once it shows exactly `wanted`. The control is left where it ended up."""
    seen: list[tuple[float, str]] = []
    looks = 0

    def look(setting: float) -> bool:
        nonlocal looks
        looks += 1
        seen.append((setting, turn(setting)[1].strip()))
        return bool(wanted) and _plain(seen[-1][1]) == _plain(wanted)

    done = any(look(i / SPOTS) for i in range(SPOTS + 1))
    # Two entries side by side may hide a third one between them. In a menu
    # shorter than the first look, every entry has shown up more than once.
    while not done and len({text for _, text in seen}) > SPOTS // 2:
        seen.sort()
        gaps = [(a[0] + b[0]) / 2 for a, b in zip(seen, seen[1:]) if a[1] != b[1] and b[0] - a[0] > 0.004]
        if not gaps or looks + len(gaps) > MOST_LOOKS:
            break
        done = any(look(gap) for gap in gaps)
    entries: dict[str, list[float]] = {}
    for setting, text in sorted(seen):
        if text:
            entries.setdefault(text, []).append(setting)
    # The middle of where it shows, away from the edges.
    return {text: at[len(at) // 2] for text, at in entries.items()}
