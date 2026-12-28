"""What is played in a sound: key, tempo, notes, chords and drum hits.

All of it is estimated from the sound alone, so each answer says how sure it is.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import numpy as np

RATE = 22050
HOP = 256
NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
_SILENT = 10 ** (-60 / 20)
# How much each step of the scale is heard in music of a key (Krumhansl and Kessler, 1982).
_MAJOR = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
_MINOR = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
_CHORDS = {"": (0, 4, 7), "m": (0, 3, 7)}
RANGES = {"melody": (65.0, 1100.0), "bass": (27.5, 350.0)}


@dataclass(frozen=True)
class Heard:
    """One note: pitch as FL numbers it, times in seconds."""
    pitch: int
    start: float
    length: float
    velocity: float


def _quiet(y: np.ndarray) -> bool:
    return y.size == 0 or float(np.abs(y).max()) < _SILENT


def find_key(y: np.ndarray) -> dict:
    """{"key", "sure" 0 to 1, "or"}"""
    import librosa
    if _quiet(y):
        raise ValueError("The sound is silent")
    if len(y) < RATE // 2:
        raise ValueError("The sound is too short to find a key; it needs at least half a second")
    chroma = librosa.feature.chroma_cqt(y=librosa.effects.harmonic(y), sr=RATE, hop_length=1024, norm=None)
    weights = chroma.sum(axis=1)
    scores = []
    for root in range(12):
        turned = np.roll(weights, -root)
        for profile, kind in ((_MAJOR, "major"), (_MINOR, "minor")):
            scores.append((float(np.corrcoef(turned, profile)[0, 1]), f"{NAMES[root]} {kind}"))
    scores.sort(reverse=True)
    (best, key), (second, other) = scores[:2]
    return {"key": key, "sure": round(float(np.clip((best - second) * 5, 0, 1) * np.clip(best, 0, 1)), 2), "or": other}


def name_says(name: str) -> dict:
    """Tempo and key as written in a sample's file name, such as "Loop_140bpm_F#min"."""
    found = {}
    tempo = (re.search(r"(?<!\d)(\d{2,3})\s*_?-?\s*bpm", name, re.I) or re.search(r"bpm\s*_?-?\s*(\d{2,3})(?!\d)", name, re.I)
             or re.search(r"(?:^|[\s_\-(\[])(\d{2,3})(?=[\s_\-)\].]|$)", name))
    if tempo and 50 <= int(tempo[1]) <= 220:
        # "Kick 083" is no tempo, so a bare number counts only if the sound agrees.
        found["tempo" if "bpm" in tempo[0].lower() else "maybe_tempo"] = int(tempo[1])
    key = re.search(r"(?:^|[\s_\-(\[])([A-G])([#b]?)[\s_]?(major|minor|maj|min|m)?(?=[\s_\-)\].]|$)", name)
    if key and (key[2] or key[3]):
        number = (NAMES.index(key[1]) + {"#": 1, "b": -1, "": 0}[key[2]]) % 12
        found["key"] = f"{NAMES[number]} {'minor' if (key[3] or '').lower() in ('m', 'min', 'minor') else 'major'}"
    return found


def find_tempo(y: np.ndarray, seconds: float) -> dict:
    """{"tempo", "from"}. A loop that is a whole number of bars gives it exactly."""
    import librosa
    if _quiet(y) or seconds < 1:
        return {"tempo": None}
    onsets = librosa.onset.onset_strength(y=y, sr=RATE)
    if librosa.onset.onset_detect(onset_envelope=onsets, sr=RATE).size < 3:
        return {"tempo": None}
    guess = float(np.atleast_1d(librosa.beat.beat_track(onset_envelope=onsets, sr=RATE)[0])[0])
    if guess <= 0:
        return {"tempo": None}
    if seconds <= 40:
        def apart(tempo: float, *times: float) -> float:
            return min(abs(float(np.log2(tempo * t / guess))) for t in times)
        for tempo in sorted((beats * 60 / seconds for beats in (4, 8, 16, 32, 64)), key=lambda t: apart(t, 1)):
            # People rarely pick a tempo with odd decimals; that means it isn't a clean loop. A beat
            # heard at two thirds or three halves is a common mistake, but needs a rounder number.
            odd = abs(tempo - round(tempo))
            if 60 <= tempo <= 200 and (odd < 0.12 and apart(tempo, 0.5, 1, 2) < 0.06
                                       or odd < 0.02 and apart(tempo, 2 / 3, 1.5) < 0.06):
                return {"tempo": round(tempo, 1), "from": "the length of the loop"}
    return {"tempo": round(guess, 1), "from": "the beat"}


def _velocities(levels: list[float]) -> list[float]:
    """Levels as note velocities, the loudest at 1."""
    top = max(levels, default=0) or 1
    return [round(float(np.clip((level / top) ** 0.6, 0.15, 1)), 2) for level in levels]


def single_notes(y: np.ndarray, kind: str = "melody") -> list[Heard]:
    """The notes of one voice or instrument that plays one note at a time."""
    import librosa
    from scipy.ndimage import median_filter
    if _quiet(y):
        return []
    low, high = RANGES[kind]
    frame = 4096 if kind == "bass" else 2048
    pitch, voiced, _ = librosa.pyin(y, sr=RATE, fmin=low, fmax=high, frame_length=frame, hop_length=HOP)
    level = librosa.feature.rms(y=y, frame_length=1024, hop_length=HOP)[0]
    count = min(len(pitch), len(level))
    pitch, voiced, level = pitch[:count], voiced[:count], level[:count]
    numbers = np.where(voiced & (level > level.max() * 0.03), 69 + 12 * np.log2(np.nan_to_num(pitch, nan=440.0) / 440), 0)
    numbers = median_filter(np.round(numbers), size=7).astype(int)
    # The same pitch struck again is a new note: the level jumps.
    rise = np.zeros(count)
    rise[4:] = level[4:] - level[:-4]
    struck = librosa.util.peak_pick(rise / (level.max() or 1), pre_max=6, post_max=6, pre_avg=12, post_avg=12, delta=0.12, wait=12)
    edges = [0, *(np.flatnonzero(np.diff(numbers)) + 1), count]
    for s in struck:
        inside = next(((a, b) for a, b in zip(edges, edges[1:]) if a <= s < b), None)
        if inside and s - inside[0] > 14 and inside[1] - s > 8:
            edges = sorted([*edges, int(s) - 3])
    step, found, levels = HOP / RATE, [], []
    for a, b in zip(edges, edges[1:]):
        if numbers[a] > 0 and (b - a) * step >= 0.06:
            found.append((int(numbers[a]), a * step, (b - a) * step))
            levels.append(float(level[a:b].max()))
    return [Heard(p, s, n, v) for (p, s, n), v in zip(found, _velocities(levels))]


def chords(y: np.ndarray, beat: float) -> list[tuple[str, float, float, tuple[int, ...]]]:
    """(name, start, length, pitches) for each major or minor chord, checked once every `beat` seconds."""
    import librosa
    if _quiet(y):
        return []
    chroma = librosa.feature.chroma_cqt(y=librosa.effects.harmonic(y), sr=RATE, hop_length=512, norm=None)
    per_beat = beat * RATE / 512
    found: list[list] = []
    for i in range(int(np.ceil(len(y) / RATE / beat - 0.25))):
        part = chroma[:, round(i * per_beat):round((i + 1) * per_beat)]
        if not part.size or part.mean() < chroma.mean() * 0.1:
            continue
        notes = part.mean(axis=1)
        notes = notes / (np.linalg.norm(notes) or 1)
        scores = {(root, kind): sum(notes[(root + step) % 12] for step in steps)
                  for root in range(12) for kind, steps in _CHORDS.items()}
        root, kind = max(scores, key=scores.get)
        if found and found[-1][0] == (root, kind) and abs(found[-1][1] + found[-1][2] - i * beat) < 1e-6:
            found[-1][2] += beat
        else:
            found.append([(root, kind), i * beat, beat])
    # One beat that differs in the middle of a chord is the last chord still ringing, or a melody.
    for i in range(len(found) - 2, 0, -1):
        if found[i][2] <= beat and found[i - 1][0] == found[i + 1][0]:
            found[i - 1][2] = found[i + 1][1] + found[i + 1][2] - found[i - 1][1]
            del found[i:i + 2]
    return [(NAMES[root] + kind, start, length, tuple(60 + (root if root < 7 else root - 12) + s for s in _CHORDS[kind]))
            for (root, kind), start, length in found]


def drum_hits(path: Path, start: float, seconds: float) -> dict[str, list[tuple[float, float]]]:
    """{"kick", "snare", "hat"}: (time, velocity) of each hit."""
    import librosa
    from fltune.audio.files import read_mono
    rate, hop = 44100, 256
    y = read_mono(path, rate, start, seconds)
    found: dict[str, list[tuple[float, float]]] = {"kick": [], "snare": [], "hat": []}
    if _quiet(y):
        return found
    lead = 20 * hop         # quiet before the start, so a hit right there shows as a rise
    y = np.concatenate([np.zeros(lead, y.dtype), y])
    power = np.abs(librosa.stft(y, n_fft=1024, hop_length=hop)) ** 2
    hz = librosa.fft_frequencies(sr=rate, n_fft=1024)
    bands = {name: np.sqrt(power[(hz >= low) & (hz < high)].sum(axis=0))
             for name, low, high in (("kick", 20, 130), ("snare", 200, 2500), ("hat", 7000, 18000))}
    rise = np.zeros(power.shape[1])
    for level in bands.values():
        jump = np.maximum(0, level[3:] - level[:-3])
        rise[3:] += (jump / (np.percentile(jump, 99.5) or 1)) ** 0.7
    hits = librosa.util.peak_pick(rise, pre_max=6, post_max=6, pre_avg=20, post_avg=20, delta=0.12, wait=8)

    def added(level: np.ndarray, h: int) -> float:
        """How much a hit adds 20 to 60 ms in, when the click that any drum starts with is over."""
        return max(0.0, float(level[h + 2:h + 9].mean() - level[h - 4:h].min()))
    got = [(max(0.0, ((h - 2) * hop - lead) / rate), *(added(level, h) for level in bands.values())) for h in hits
           if h + 3 < rise.size]
    if not got:
        return found
    top_low, top_mid, top_high = (max(g[i] for g in got) or 1.0 for i in (1, 2, 3))
    loudest = max(top_low, top_mid, top_high)
    kicks = [low > 0.3 * top_low and low > 0.1 * loudest for _, low, _, _ in got]
    # A kick has some middle of its own, the same each time. More than that is a snare on top.
    own = float(np.percentile([g[2] for g, kick in zip(got, kicks) if kick] or [0.0], 25))
    others = [g[2] for g, kick in zip(got, kicks) if not kick]
    top_mid = max(others) if others and max(others) > 0.25 * top_mid else top_mid
    snares = [mid > 0.4 * top_mid and mid > 0.06 * loudest and mid > 0.7 * high and (not kick or mid > 2.5 * own)
              for (_, low, mid, high), kick in zip(got, kicks)]
    # What a hat adds when nothing else hits, to find hats played together with a kick.
    alone = [high for (_, low, _, high), snare in zip(got, snares) if not snare and low < 0.25 * top_low]
    hat = float(np.median(alone)) if alone else 0.5 * top_high
    for (at, low, mid, high), kick, snare in zip(got, kicks, snares):
        if kick:
            found["kick"].append((at, low / top_low))
        if snare:
            found["snare"].append((at, min(1.0, mid / top_mid)))
        elif high > 0.4 * hat and high > 0.004 * loudest and high > 0.25 * mid:
            found["hat"].append((at, high / (max(alone, default=0) or top_high)))
    return {name: [(at, round(min(1.0, max(0.15, v ** 0.6)), 2)) for at, v in some] for name, some in found.items()}
