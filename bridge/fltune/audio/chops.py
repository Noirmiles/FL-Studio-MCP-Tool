"""New loops out of a chopped sample: which slices sound strong and fit each other, and
rhythms that play them.

A slice is a number of beats, one after another from the start point, as Serato Sample's
slicer puts them on its pads. `Hit`s say what to play in beats, so a hit longer than a
slice plays the slices that follow it.
"""
from __future__ import annotations

import random
from dataclasses import dataclass

import numpy as np

HOP = 256
SIZES = (0.5, 1, 2, 4)      # beats in a slice that loops can be made of
_FADE = 0.03


@dataclass(frozen=True)
class Slice:
    level: float            # 0 to 1, against the loudest
    attack: float           # 0 to 1: how hard it starts
    notes: np.ndarray       # how much of each of the 12 notes, of length 1


@dataclass(frozen=True)
class Hit:
    pad: int                # from 0
    start: float            # in beats
    length: float
    velocity: float


@dataclass(frozen=True)
class Loop:
    name: str
    about: str
    hits: tuple[Hit, ...]


def onsets(y: np.ndarray, rate: int) -> np.ndarray:
    import librosa
    return librosa.onset.onset_strength(y=y, sr=rate, hop_length=HOP)


def find_grid(strength: np.ndarray, rate: int, tempo: float, within: float = 0.6) -> tuple[float, float]:
    """The exact tempo near a rounded one, and when the first beat is, in seconds."""
    best = (-1.0, tempo, 0.0)
    if not strength.any():
        return tempo, 0.0
    for bpm in np.arange(tempo - within, tempo + within + 0.01, 0.05):
        step = 60 / bpm * rate / HOP
        count = int((len(strength) - 1) // step)
        if count < 1:
            break
        beats = np.arange(count) * step
        for shift in np.arange(0, step, 1.0):
            score = float(strength[np.round(beats + shift).astype(int).clip(0, len(strength) - 1)].mean())
            if score > best[0]:
                best = (score, float(bpm), float(shift * HOP / rate))
    return round(best[1], 2), best[2]


def listen(y: np.ndarray, rate: int, tempo: float, first: float, beats: float, count: int = 32) -> list[Slice]:
    """The slices that start `first` seconds in. Fewer than `count` if the sound ends."""
    import librosa
    size = beats * 60 / tempo * rate
    strength = onsets(y, rate)
    chroma = librosa.feature.chroma_stft(y=y, sr=rate, hop_length=1024, norm=None)
    found = []
    for i in range(count):
        a, b = round(first * rate + i * size), round(first * rate + (i + 1) * size)
        part = y[a:b]
        if len(part) < size / 2:
            break
        near = strength[max(0, a // HOP - 3):a // HOP + 6]
        notes = chroma[:, a // 1024:max(a // 1024 + 1, b // 1024)].sum(axis=1)
        part = part[:int(len(part) * 0.9)]      # not the start of the next one, if the grid is a bit off
        found.append((float(np.sqrt((part ** 2).mean())), float(near.max()) if near.size else 0.0,
                      notes / (np.linalg.norm(notes) or 1)))
    loudest, hardest = (max((f[k] for f in found), default=0) or 1 for k in (0, 1))
    return [Slice(level / loudest, attack / hardest, notes) for level, attack, notes in found]


class Flipper:
    """Writes loops for one chopped sample. The same seed gives the same loops."""

    def __init__(self, slices: list[Slice], beats: float, bars: int, bar: int, seed: int) -> None:
        self._slices, self._size, self._bars, self._bar = slices, beats, bars, bar
        self._dice = random.Random(seed)
        self._unit = max(1.0, beats)            # places in the sample are multiples of this
        self._end = len(slices) * beats         # beats of sample there are
        self._places = [p * self._unit for p in range(int(self._end // self._unit))]
        self._used: dict[float, int] = {}

    def _pads(self, at: float, length: float) -> list[Slice]:
        first = int(at / self._size)
        return self._slices[first:first + max(1, int(np.ceil(length / self._size - 1e-9)))]

    def _strength(self, at: float, length: float) -> float:
        """How much there is to hear from a place on. Silence counts against it."""
        pads = self._pads(at, length)
        return float(np.mean([p.level - (0.7 if p.level < 0.12 else 0) for p in pads]) + 0.35 * pads[0].attack)

    def _fits(self, a: float, b: float) -> float:
        """How alike the notes of two places are, 0 to 1."""
        return float(self._pads(a, 1)[0].notes @ self._pads(b, 1)[0].notes)

    def _pick(self, length: float, after: float | None = None, every: float = 1) -> float:
        """A strong place with `length` beats after it, that follows `after` well. What was
        picked before is less likely, so that loops differ."""
        places = [p for p in self._places if p % every == 0 and p + length <= self._end + 1e-9]
        places = places or [p for p in self._places if p + length <= self._end + 1e-9] or [0.0]
        ranked = sorted(places, key=lambda p: -(self._strength(p, length) - 0.25 * self._used.get(p, 0)
                                                + (0.5 * self._fits(after, p) if after is not None else 0)
                                                + 0.15 * self._dice.random()))
        self._used[ranked[0]] = self._used.get(ranked[0], 0) + 1
        return ranked[0]

    def _play(self, at: float, start: float, length: float, velocity: float = 0.8) -> list[Hit]:
        """The pads that play the sample from `at` for `length` beats."""
        hits, gone = [], 0.0
        while gone < length - 1e-9:
            pad = int((at + gone) / self._size)
            if pad >= len(self._slices):
                break
            part = min(self._size, length - gone)
            hits.append(Hit(pad, start + gone, part, velocity))
            gone += part
        return hits

    # --- the kinds ---

    def _straight(self) -> list[Hit]:
        total = float(self._bars * self._bar)
        while total > self._end and total > self._bar:
            total -= self._bar
        at, hits, start = self._pick(total, every=self._bar), [], 0.0
        while start < self._bars * self._bar:
            hits += self._play(at, start, min(total, self._bars * self._bar - start))
            start += total
        return hits

    def _answer(self) -> list[Hit]:
        half = min(self._bar, max(self._unit, self._bar // 2))
        call = self._pick(half, every=half)
        hits: list[Hit] = []
        for bar in range(self._bars):
            reply = self._pick(self._bar - half, call) if half < self._bar else None
            start = bar * self._bar
            hits += self._play(call, start, half)
            if reply is not None:
                hits += self._play(reply, start + half, self._bar - half)
            elif bar % 2:
                hits[-1:] = self._play(self._pick(self._bar, call), start, self._bar)
        return hits

    def _stutter(self) -> list[Hit]:
        hits: list[Hit] = []
        phrase = self._pick(self._bar, every=self._bar)
        for bar in range(self._bars):
            start, last = bar * self._bar, (bar + 1) * self._bar - 1
            hits += self._play(phrase if bar % 2 == 0 else self._pick(self._bar, phrase, self._bar), start, self._bar - 1)
            rolled, step = self._pick(self._unit, phrase), 0.25 if bar % 2 else 0.5
            count = round(1 / step)
            hits += [Hit(int(rolled / self._size), last + i * step, step, round(0.55 + 0.35 * (i + 1) / count, 2))
                     for i in range(count)]
        return hits

    def _rhythm(self, bars: list[list[tuple[float, float]]]) -> list[Hit]:
        """Slices on a rhythm of (start, length), which a bar repeats with another end."""
        first: list[float] = []
        hits: list[Hit] = []
        for bar in range(self._bars):
            before = None
            for i, (start, length) in enumerate(bars[bar % len(bars)]):
                if start >= self._bar:
                    break
                again = i < len(first) and i < 2
                at = first[i] if again else self._pick(self._unit, before)
                if bar == 0:
                    first.append(at)
                before = at
                length = min(length, self._size, self._bar - start)
                hits.append(Hit(int(at / self._size), bar * self._bar + start, length, 0.85 if start == 0 else 0.75))
        return hits

    def _bounce(self) -> list[Hit]:
        return self._rhythm([[(0, 0.75), (0.75, 0.75), (1.5, 0.5), (2, 0.75), (2.75, 0.75), (3.5, 0.5)],
                             [(0, 0.75), (0.75, 0.75), (1.5, 1), (2.5, 0.5), (3, 0.5), (3.5, 0.5)]])

    def _space(self) -> list[Hit]:
        return self._rhythm([[(0, 1), (1.5, 1), (3, 0.5)], [(0, 1), (1.5, 0.5), (2.5, 1)]])

    def loops(self, count: int) -> list[Loop]:
        kinds = (("Straight", "the strongest part, played as it is", self._straight),
                 ("Call and answer", "one phrase that keeps coming back, answered differently", self._answer),
                 ("Stutter", "a phrase whose last beat rolls", self._stutter),
                 ("Bounce", "short chops off the beat", self._bounce),
                 ("Space", "a few chops with room for drums", self._space))
        made: list[Loop] = []
        for i in range(count):
            name, about, write = kinds[i % len(kinds)]
            for _ in range(8):          # another go if it came out like one before
                hits = tuple(h for h in write() if h.length > _FADE)
                if all(hits != other.hits for other in made):
                    break
            made.append(Loop(name if i < len(kinds) else f"{name} {i // len(kinds) + 1}", about, hits))
        return made
