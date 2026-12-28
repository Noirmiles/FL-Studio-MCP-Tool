"""A finished export, measured as a whole and part by part, against what a delivery needs."""
from __future__ import annotations

from pathlib import Path

import numpy as np

from fltune.audio.files import open_sound

# loudness (LUFS, loosest and tightest) and the highest true peak
TARGETS = {
    "streaming": (-16.0, -7.0, -1.0), "club": (-10.0, -5.5, -0.3), "mastering": (-28.0, -14.0, -3.0),
    "video": (-16.0, -13.0, -1.0), "podcast": (-17.0, -15.0, -1.0),
}
MAX_PARTS = 24


def sections(path: Path, tempo: float | None, bars: int, beats: int = 4) -> list[dict]:
    """Level, low end and width of each stretch of `bars`, or of an even split without a tempo."""
    with open_sound(path) as f:
        rate, total = f.samplerate, f.frames
        size = round(bars * beats * 60 / tempo * rate) if tempo else max(1, -(-total // 8))
        size = max(size, -(-total // MAX_PARTS), rate)
        if tempo:       # whole multiples of the wanted length, so parts start on a bar
            unit = bars * beats * 60 / tempo * rate
            size = round(unit * max(1, int(np.ceil(size / unit - 1e-6))))
        out, at = [], 0
        while at < total:
            f.seek(at)
            block = f.read(min(size, total - at), dtype="float32", always_2d=True)
            if len(block) < rate / 4:
                break
            mono = block.mean(axis=1)
            level = 10 * np.log10(float(np.mean(block ** 2)) + 1e-12)
            power = np.abs(np.fft.rfft(mono)) ** 2
            low = float(power[np.fft.rfftfreq(len(mono), 1 / rate) < 120].sum())
            side = (block[:, 0] - block[:, -1]) / 2
            out.append({**({"bar": round(at / rate * tempo / 60 / beats) + 1} if tempo else {}),
                        "seconds": round(at / rate, 1), "level_db": round(level, 1),
                        "peak_db": round(20 * np.log10(float(np.abs(block).max()) + 1e-9), 1),
                        "low_end_percent": round(100 * low / (float(power.sum()) + 1e-12)),
                        "width": round(float(np.sqrt(np.mean(side ** 2)) / (np.sqrt(np.mean(mono ** 2)) + np.sqrt(np.mean(side ** 2)) + 1e-9)), 2)})
            at += size
    return out


def findings(whole: dict, parts: list[dict], target: str) -> list[dict]:
    loose, tight, ceiling = TARGETS[target]
    loud, peak = whole["loudness"]["lufs_integrated"], whole["loudness"]["true_peak_dbtp"]
    found = []

    def add(problem: str, fix: str, **where) -> None:
        found.append({"problem": problem, "fix": fix, **where})
    if peak > ceiling:
        add(f"The true peak is {peak:.1f} dB, above the {ceiling:g} dB that suits {target}",
            f"Set the ceiling of the master's limiter to {ceiling:g} dB with true peak on, or lower the master.")
    if loud < loose:
        add(f"It is {loose - loud:.1f} LU quieter than is usual for {target}", "Raise the level into the limiter on the master.")
    elif loud > tight:
        add(f"It is {loud - tight:.1f} LU louder than is usual for {target}", "Ease the limiter or the levels going into it.")
    heard = [p for p in parts if p["level_db"] > -60]
    if len(heard) >= 3:
        levels = [p["level_db"] for p in heard]
        if max(levels) - min(levels) < 1.5:
            add("Every part is about equally loud, so nothing lifts", "Thin out the verses or intro, or bring something new into the drop.")
        middle = float(np.median([p["low_end_percent"] for p in heard]))
        for p in heard:
            where = {"bar": p["bar"]} if "bar" in p else {"seconds": p["seconds"]}
            if p["low_end_percent"] > middle + 25 and p["level_db"] > max(levels) - 6:
                add("Much more low end here than in the rest", "Check kick and bass together in this part.", **where)
    return found
