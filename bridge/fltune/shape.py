"""Finds the knobs that make a sound brighter, wider, wetter and so on, in any plugin,
from the names its parameters have."""
from __future__ import annotations

import re
from typing import NamedTuple, Optional

AMOUNTS = {"a little": 0.06, "some": 0.12, "a lot": 0.25}
# goal -> (names that do it, best first; which way to turn them)
_CUTOFF = r"\bcut ?off\b|\b(filter|flt|lp|lpf|low ?pass|vcf)\s*\d?\s*(frequency|freq)\b"
_WET = r"\b(wet|dry ?/ ?wet|mix)\b"
_DECAY = r"\b(decay|reverb time|rt60|tail|size)\b"
_HIGHS = r"\b(brightness|bright|presence|treble|air|tone|highs|high (gain|shelf gain|level))\b"
_LOWS = r"\b(warmth|warm|saturation|drive|tube|bass|lows|low (gain|shelf gain|level))\b"
GOALS: dict[str, list[tuple[str, int]]] = {
    "brighter": [(_HIGHS, 1), (_CUTOFF, 1), (r"\b(high ?damp(ing)?|damp(ing)?)\b", -1)],
    "darker": [(_HIGHS, -1), (_CUTOFF, -1), (r"\b(high ?damp(ing)?|damp(ing)?)\b", 1)],
    "warmer": [(_LOWS, 1)],
    "dirtier": [(r"\b(drive|distortion|dist|saturation|overdrive|crush|grit|pre ?amp)\b", 1)],
    "cleaner": [(r"\b(drive|distortion|dist|saturation|overdrive|crush|grit|pre ?amp|noise)\b", -1)],
    "wider": [(r"\b(width|stereo|spread|unison (spread|detune|pan)|separation|detune)\b", 1)],
    "narrower": [(r"\b(width|stereo|spread|unison (spread|detune|pan)|separation|detune)\b", -1)],
    "wetter": [(_WET, 1), (r"\bdry( level)?\b", -1)],
    "drier": [(_WET, -1), (r"\bdry( level)?\b", 1)],
    "longer": [(_DECAY, 1), (r"\b(release|sustain|feed ?back)\b", 1)],
    "shorter": [(_DECAY, -1), (r"\b(release|sustain|feed ?back)\b", -1)],
    "punchier": [(r"\b(punch|transient|attack gain)\b", 1), (r"\b(amp|env(elope)?|vol(ume)?)?\s*\d?\s*(attack|att)\b", -1)],
    "softer": [(r"\b(punch|transient|attack gain)\b", -1), (r"\b(amp|env(elope)?|vol(ume)?)?\s*\d?\s*(attack|att)\b", 1)],
    "more movement": [(r"\b(lfo( \d)? (amount|depth|amt)|mod(ulation)? (amount|depth)|depth|chorus|vibrato)\b", 1)],
    "less movement": [(r"\b(lfo( \d)? (amount|depth|amt)|mod(ulation)? (amount|depth)|depth|chorus|vibrato)\b", -1)],
}
# These sound like a match but do something else.
_NOT = re.compile(r"\b(on|off|enabled?|bypass|type|mode|select|sync|key ?track(ing)?|solo|midi|macro name|in|slope|band|pitch|phase|env(elope)?|speed|tension|skew|pulse|time scale|level offset|order|route|dest(ination)?|source)\b", re.I)
_SWITCH = re.compile(r"^\s*(on|off|yes|no|enabled|disabled|true|false|none)?\s*$", re.I)


class Move(NamedTuple):
    index: int
    name: str
    value: float
    to: float


def plan(params: list, goal: str, amount: float, most: int = 2) -> list[Move]:
    """`params` have index, name, value and display. Knobs that are already at their end are left out."""
    for pattern, way in GOALS[goal]:
        found: list[tuple[int, int, Move]] = []
        for p in params:
            hit: Optional[re.Match] = re.search(pattern, p.name, re.I)
            if hit is None or _NOT.search(p.name) or not hit[0].strip() or _SWITCH.match(p.display or "-"):
                continue
            to = min(1.0, max(0.0, p.value + way * amount))
            if abs(to - p.value) > 0.01:
                found.append((len(p.name), p.index, Move(p.index, p.name, p.value, to)))
        if found:
            return [m for _, _, m in sorted(found)[:most]]
    return []
