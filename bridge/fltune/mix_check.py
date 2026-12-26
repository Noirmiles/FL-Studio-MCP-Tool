"""Watch the mixer's level meters while the song plays, then list problems.

Levels are what FL's meters show, read several times a second, so a very
short peak can slip through. Findings state what was measured; whether it
sounds wrong is for the user to judge.
"""
from __future__ import annotations

import math
import statistics
import threading
import time
from typing import Callable, Optional

from fltune.fl_client import FLClientError, MixerState, Peaks

POLL_S = 0.05
MAX_WATCH_S = 15 * 60
SILENT_DB = -60.0
CLOSE_TO_CLIPPING_DB = -1.0
STANDS_OUT_DB = 12.0
MIN_TRACKS_TO_COMPARE = 4


def to_db(level: float) -> float:
    return 20 * math.log10(level) if level > 0 else -math.inf


class LevelWatch:
    """Keeps each track's highest level while FL plays."""

    def __init__(self, read: Callable[[], Peaks], poll_s: float = POLL_S,
                 max_s: float = MAX_WATCH_S) -> None:
        self._read, self._poll, self._max = read, poll_s, max_s
        self._stop = threading.Event()
        self.highest: list[float] = []
        self._last: list[list[float]] = [[], []]        # the two newest readings
        self.samples = 0
        self.seconds = 0.0
        self.problem: Optional[str] = None
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self) -> "LevelWatch":
        self._thread.start()
        return self

    def finish(self) -> None:
        self._stop.set()
        self._thread.join(10)
        self._judge([])

    @property
    def running(self) -> bool:
        return self._thread.is_alive()

    def _run(self) -> None:
        began, misses = time.monotonic(), 0
        while not self._stop.is_set() and time.monotonic() - began < self._max:
            try:
                now, misses = self._read(), 0
            except (FLClientError, ValueError) as exc:
                misses += 1
                if misses >= 3:
                    self.problem = str(exc)
                    return
                continue
            if now.playing:
                self.add(now)
                self.seconds = time.monotonic() - began
            elif self.samples:
                return                  # the song ended or the user stopped it
            self._stop.wait(self._poll)

    def add(self, now: Peaks) -> None:
        self.samples += 1
        self._judge(now.levels)

    def _judge(self, newest: list[float]) -> None:
        """Take in the reading before the newest one.

        FL 21 sometimes reports a single 1.0 on some silent track when a sound
        starts. Real meters fall slowly, so a level counts only if the reading
        before or after it is near."""
        before, level = self._last
        self._last = [level, newest]
        self.highest += [0.0] * (len(level) - len(self.highest))
        for track, value in enumerate(level):
            near = max((r[track] for r in (before, newest) if track < len(r)), default=0.0)
            if near >= value * (0.9 if value == 1.0 else 0.3):
                self.highest[track] = max(self.highest[track], value)


def check(state: MixerState, highest: list[float]) -> dict:
    """{"master_peak_db", "tracks": loudest first, "findings"}"""
    peaks = {t.idx: to_db(highest[t.idx]) if t.idx < len(highest) else -math.inf for t in state.tracks}
    names = {t.idx: t.name for t in state.tracks}
    heard = sorted((i for i in peaks if i and peaks[i] > SILENT_DB), key=lambda i: -peaks[i])
    findings: list[dict] = []

    def add(problem: str, suggestion: str, track: Optional[int] = None) -> None:
        findings.append({"problem": problem, "suggestion": suggestion,
                         **({} if track is None else {"track": track})})

    master = peaks.get(0, -math.inf)
    loudest = ", ".join(f"{names[i]} (track {i})" for i in heard[:3])
    if master > 0:
        add(f"The master goes {master:.1f} dB over 0, so it clips when exported",
            f"Lower the loudest tracks by about {math.ceil(master + 1)} dB, starting with {loudest}. "
            "A limiter on the master only hides it.", 0)
    elif master > CLOSE_TO_CLIPPING_DB:
        add(f"The master peaks at {master:.1f} dB, close to clipping",
            f"For more room, lower the loudest tracks a little: {loudest}. "
            "Leave it if this is a finished, limited master.", 0)
    if len(heard) >= MIN_TRACKS_TO_COMPARE:
        middle = statistics.median(peaks[i] for i in heard)
        for i in heard:
            if peaks[i] - middle >= STANDS_OUT_DB:
                add(f"{names[i]} peaks {peaks[i] - middle:.0f} dB above the typical track",
                    "Fine for a lead, a drum or a group track; otherwise turn it down.", i)
    for t in state.tracks:
        if t.soloed and t.idx:
            add(f"{t.name} is soloed, so the other tracks weren't heard",
                "Turn solo off and check again.", t.idx)
    return {
        "master_peak_db": round(master, 1) if math.isfinite(master) else None,
        "tracks": [{"track": i, "name": names[i], "peak_db": round(peaks[i], 1)} for i in heard],
        "findings": findings,
    }
