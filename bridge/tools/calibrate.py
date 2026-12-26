r"""calibrate — measure a plugin's value curves from a live FL Studio.

FL only takes normalized 0..1 floats; what a knob DISPLAYS for each float
is per-plugin. This sweeps every named parameter of one loaded plugin
across its range, records the number each position displays, and writes a
curve file the app uses to turn "250 Hz" into the right float
(see fltune/curves.py).

Parameters that differ only by a number ("Band 1 Freq" .. "Band 24 Freq")
share one curve, so only the first of each is swept.

BEFORE YOU RUN IT
  * Stop playback and turn monitoring down. Every knob is swept end to
    end, output gain included.
  * The plugin's settings are put back afterwards (also if the sweep
    fails part-way), but save the project first anyway.

Usage:
  python bridge/tools/calibrate.py --track 3 --slot 0
  python bridge/tools/calibrate.py --track 3 --slot 0 --points 65 --dry-run
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Optional

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from fltune.curves import CURVES_DIR, Curve, param_key, parse_display  # noqa: E402
from fltune.fl_client import FLClient  # noqa: E402
from fltune.safety import SETTLE_S  # noqa: E402

# FL's set_params / get_params accept at most this many entries per request.
_CHUNK = 256

# Units that are perceived on a ratio scale; interpolate these in log space.
_LOG_UNITS = ("Hz", "ms")


def _chunks(seq: list, n: int = _CHUNK):
    for i in range(0, len(seq), n):
        yield seq[i:i + n]


def build_curve(samples: list[tuple[float, str]]) -> Optional[dict]:
    """Turn one parameter's (normalized, display text) samples into a curve
    entry, or None if the parameter isn't a usable numeric control (an
    enum, a toggle, or a display that doesn't move monotonically)."""
    parsed = [(n, parse_display(text)) for n, text in samples]
    numeric = [(n, p) for n, p in parsed if p is not None]
    if len(numeric) < max(4, len(samples) // 2):
        return None
    unit = Counter(u for _, (_, u) in numeric).most_common(1)[0][0]
    points: list[list[float]] = []
    for n, (value, u) in numeric:
        if u != unit:
            continue
        if points and value == points[-1][1]:
            continue   # plateau: keep the first position that shows it
        points.append([round(n, 6), value])
    if len(points) < 4:
        return None
    scale = "log" if unit in _LOG_UNITS and min(p for _, p in points) > 0 else "lin"
    try:
        Curve(unit, points, scale)
    except ValueError:
        return None
    return {"unit": unit, "scale": scale, "points": points}


def calibrate(
    client: FLClient,
    track: int,
    slot: int,
    points: int = 33,
    settle_s: float = SETTLE_S,
    log=print,
) -> dict:
    """Sweep the plugin at (track, slot) and return the curve document."""
    info = client.get_selected_plugin(track, slot)
    if not info.plugin_name:
        raise SystemExit(f"No plugin at track {track} slot {slot + 1}.")

    reps: dict[str, int] = {}      # param key -> index of the param we sweep
    originals: dict[int, float] = {}
    for p in info.params:
        key = param_key(p.name)
        if key and key not in reps:
            reps[key] = p.index
            originals[p.index] = p.value
    indices = list(reps.values())
    log(f"{info.plugin_name}: sweeping {len(indices)} of {len(info.params)} named params "
        f"at {points} positions")

    samples: dict[int, list[tuple[float, str]]] = {i: [] for i in indices}
    try:
        for k in range(points):
            norm = k / (points - 1)
            for chunk in _chunks(indices):
                client.set_params([(i, norm) for i in chunk], track=track, slot=slot)
            time.sleep(settle_s)   # displays lag the write
            for chunk in _chunks(indices):
                for p in client.get_params(chunk, track=track, slot=slot).params:
                    samples[p.index].append((norm, p.display))
    finally:
        for chunk in _chunks(list(originals.items())):
            client.set_params(chunk, track=track, slot=slot)
        log("Original settings restored.")

    params = []
    for key, index in reps.items():
        entry = build_curve(samples[index])
        if entry is not None:
            params.append(dict(match=key, **entry))
    log(f"{len(params)} numeric curve(s); {len(reps) - len(params)} param(s) skipped "
        "(enums, toggles, or non-monotonic displays)")
    return {
        "plugin": info.plugin_name,
        "source": "calibrated",
        "points_per_param": points,
        "params": params,
    }


def curve_filename(plugin_name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", plugin_name.lower()).strip("_") + ".json"


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--track", type=int, required=True, help="mixer track index (0 = Master)")
    ap.add_argument("--slot", type=int, required=True, help="FX slot index, 0-based")
    ap.add_argument("--points", type=int, default=33, help="positions sampled per knob")
    ap.add_argument("--out", type=Path, default=CURVES_DIR, help="folder for the curve file")
    ap.add_argument("--dry-run", action="store_true", help="sweep and report, write nothing")
    args = ap.parse_args(argv)
    if args.points < 5:
        ap.error("--points must be at least 5")

    doc = calibrate(FLClient(), args.track, args.slot, points=args.points)
    for p in doc["params"]:
        lo, hi = p["points"][0][1], p["points"][-1][1]
        print(f"  {p['match']:<32} {lo:g} .. {hi:g} {p['unit']}  ({p['scale']}, {len(p['points'])} pts)")
    if args.dry_run:
        print("Dry run: nothing written.")
        return 0
    args.out.mkdir(parents=True, exist_ok=True)
    path = args.out / curve_filename(doc["plugin"])
    path.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    print(f"Wrote {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
