"""Calibrated value curves: real units (Hz, dB, ms) <-> normalized 0..1.

FL only accepts normalized floats, and how a plugin maps them to what its
knob shows is per-plugin and undocumented. A curve is that mapping for one
parameter, stored as a table of (normalized, physical) points and
interpolated between them. With a curve, the model can ask for "250 Hz"
and the code works out the float.

Curve files live in app/data/curves/*.json, one per plugin:

    {"plugin": "Fruity Parametric EQ 2", "source": "analytic",
     "params": [{"match": "band # freq", "unit": "Hz", "scale": "log",
                 "points": [[0.0, 20.0], [1.0, 20000.0]]}]}

`match` is the parameter name lowercased with every run of digits replaced
by "#", so one entry covers "Band 1 freq" .. "Band 7 freq". `scale` says
how to interpolate between points: "log" for frequencies and times, "lin"
otherwise. Two points with "log" is an exact exponential.

Tables for plugins without a known formula come from tools/calibrate.py,
which sweeps each knob in a live FL session and records what it displays.
"""
from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

CURVES_DIR = Path(__file__).parent / "data" / "curves"

_DIGITS = re.compile(r"\d+")
_NUMBER = re.compile(r"[-+]?\d+(?:\.\d+)?")

# Units the model or a plugin display may use -> (canonical unit, multiplier).
_UNIT_ALIASES = {
    "hz": ("Hz", 1.0), "khz": ("Hz", 1000.0),
    "db": ("dB", 1.0),
    "ms": ("ms", 1.0), "s": ("ms", 1000.0), "sec": ("ms", 1000.0),
    "%": ("%", 1.0),
}


@dataclass(frozen=True)
class Physical:
    """A write expressed in real units, e.g. Physical(250.0, "Hz")."""
    target: float
    unit: str


def canonical_unit(unit: str) -> tuple[str, float]:
    """("kHz") -> ("Hz", 1000.0). Unknown units pass through unchanged."""
    u = (unit or "").strip()
    return _UNIT_ALIASES.get(u.lower(), (u, 1.0))


def param_key(name: str) -> str:
    """'Band 3 Freq' -> 'band # freq'."""
    return _DIGITS.sub("#", (name or "").strip().lower())


def _plugin_key(name: str) -> str:
    return re.sub(r"\s+", " ", (name or "").strip().lower())


def parse_display(text: str) -> Optional[tuple[float, str]]:
    """'1.20 kHz' -> (1200.0, 'Hz'); '-6.0 dB' -> (-6.0, 'dB'); 'Opto' -> None.
    The unit is '' when the display carries none."""
    if not text:
        return None
    cleaned = text.replace(",", "").replace("−", "-")
    m = _NUMBER.search(cleaned)
    if not m:
        return None
    suffix = cleaned[m.end():].strip().split(" ")[0] if cleaned[m.end():].strip() else ""
    unit, mult = canonical_unit(suffix)
    if suffix.lower() not in _UNIT_ALIASES:
        unit, mult = "", 1.0
    return float(m.group(0)) * mult, unit


class Curve:
    """Monotonic (normalized, physical) table for one parameter."""

    def __init__(self, unit: str, points: list, scale: str = "lin") -> None:
        pts = sorted((float(n), float(p)) for n, p in points)
        if len(pts) < 2:
            raise ValueError("a curve needs at least two points")
        phys = [p for _, p in pts]
        rising = all(b > a for a, b in zip(phys, phys[1:]))
        falling = all(b < a for a, b in zip(phys, phys[1:]))
        if not (rising or falling):
            raise ValueError("curve points must be strictly monotonic")
        if scale == "log" and min(phys) <= 0:
            raise ValueError("a log curve needs positive values")
        self.unit = unit
        self.scale = scale
        self._pts = pts
        self._rising = rising

    @property
    def low(self) -> float:
        return min(self._pts[0][1], self._pts[-1][1])

    @property
    def high(self) -> float:
        return max(self._pts[0][1], self._pts[-1][1])

    def _f(self, p: float) -> float:
        return math.log(p) if self.scale == "log" else p

    def to_norm(self, physical: float) -> float:
        """Normalized value that produces `physical`, clamped to the range."""
        p = min(self.high, max(self.low, float(physical)))
        pts = self._pts if self._rising else self._pts[::-1]
        for (n0, p0), (n1, p1) in zip(pts, pts[1:]):
            if p0 <= p <= p1:
                t = (self._f(p) - self._f(p0)) / (self._f(p1) - self._f(p0))
                return n0 + t * (n1 - n0)
        return pts[-1][0]

    def to_physical(self, norm: float) -> float:
        n = min(self._pts[-1][0], max(self._pts[0][0], float(norm)))
        for (n0, p0), (n1, p1) in zip(self._pts, self._pts[1:]):
            if n0 <= n <= n1:
                t = (n - n0) / (n1 - n0)
                v = self._f(p0) + t * (self._f(p1) - self._f(p0))
                return math.exp(v) if self.scale == "log" else v
        return self._pts[-1][1]


class CurveSet:
    """All curves loaded from a directory, looked up by plugin + param name."""

    def __init__(self, curves_dir: Optional[Path] = None) -> None:
        self._dir = Path(curves_dir) if curves_dir else CURVES_DIR
        self._by_plugin: Optional[dict[str, dict[str, Curve]]] = None

    def _load(self) -> dict[str, dict[str, Curve]]:
        if self._by_plugin is None:
            loaded: dict[str, dict[str, Curve]] = {}
            for path in sorted(self._dir.glob("*.json")):
                try:
                    doc = json.loads(path.read_text(encoding="utf-8"))
                    params = {
                        param_key(p["match"]): Curve(p["unit"], p["points"], p.get("scale", "lin"))
                        for p in doc["params"]
                    }
                    loaded[_plugin_key(doc["plugin"])] = params
                except (OSError, ValueError, KeyError, TypeError):
                    continue  # one bad file must not take the others down
            self._by_plugin = loaded
        return self._by_plugin

    def find(self, plugin_name: str, param_name: str) -> Optional[Curve]:
        """Curve for this parameter, or None. Plugin names match either
        way round on a suffix, so 'Pro-Q 3' finds 'FabFilter Pro-Q 3'."""
        want = _plugin_key(plugin_name)
        if not want:
            return None
        for key, params in self._load().items():
            if key == want or key.endswith(" " + want) or want.endswith(" " + key):
                return params.get(param_key(param_name))
        return None

    def to_norm(self, plugin_name: str, param_name: str, write: Physical) -> float:
        """Convert a real-unit write. Raises ValueError with a message fit
        to show the user when it can't."""
        curve = self.find(plugin_name, param_name)
        if curve is None:
            raise ValueError(
                f"no calibrated curve for {plugin_name} / {param_name}; "
                "give a normalized value, or run tools/calibrate.py"
            )
        unit, mult = canonical_unit(write.unit)
        if unit.lower() != curve.unit.lower():
            raise ValueError(
                f"{param_name} is in {curve.unit}, not {write.unit or 'no unit'}"
            )
        return curve.to_norm(write.target * mult)

    def annotate_context(self, ctx):
        """Tag every param in a chat context that has a curve with its
        `unit` and `range`, so the model knows where real units are
        accepted. Walks nested dicts/lists; returns ctx."""
        def walk(node):
            if isinstance(node, dict):
                name, params = node.get("plugin_name"), node.get("params")
                if isinstance(name, str) and isinstance(params, list):
                    for p in params:
                        if isinstance(p, dict):
                            curve = self.find(name, str(p.get("name", "")))
                            if curve is not None:
                                p["unit"] = curve.unit
                                p["range"] = [round(curve.low, 3), round(curve.high, 3)]
                for v in node.values():
                    walk(v)
            elif isinstance(node, list):
                for v in node:
                    walk(v)
        walk(ctx)
        return ctx


_default: Optional[CurveSet] = None


def default_curves() -> CurveSet:
    global _default
    if _default is None:
        _default = CurveSet()
    return _default
