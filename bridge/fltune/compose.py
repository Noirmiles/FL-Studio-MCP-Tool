"""Writes chords, melodies, basslines and drum patterns in a key and style.

The AI can also write its own notes. This gives it a musically correct start in
any scale, the same every time for the same seed.
"""
from __future__ import annotations

import random
import re
from dataclasses import dataclass

NOTES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
SCALES = {
    "major": (0, 2, 4, 5, 7, 9, 11), "minor": (0, 2, 3, 5, 7, 8, 10), "harmonic minor": (0, 2, 3, 5, 7, 8, 11),
    "melodic minor": (0, 2, 3, 5, 7, 9, 11), "dorian": (0, 2, 3, 5, 7, 9, 10), "phrygian": (0, 1, 3, 5, 7, 8, 10),
    "lydian": (0, 2, 4, 6, 7, 9, 11), "mixolydian": (0, 2, 4, 5, 7, 9, 10), "locrian": (0, 1, 3, 5, 6, 8, 10),
    "major pentatonic": (0, 2, 4, 7, 9), "minor pentatonic": (0, 3, 5, 7, 10), "blues": (0, 3, 5, 6, 7, 10),
    "whole tone": (0, 2, 4, 6, 8, 10), "diminished": (0, 2, 3, 5, 6, 8, 9, 11), "phrygian dominant": (0, 1, 4, 5, 7, 8, 10),
    "double harmonic": (0, 1, 4, 5, 7, 8, 11), "hungarian minor": (0, 2, 3, 6, 7, 8, 11),
    "hirajoshi": (0, 2, 3, 7, 8), "in sen": (0, 1, 5, 7, 10), "iwato": (0, 1, 5, 6, 10), "yo": (0, 2, 5, 7, 9),
    # Ragas by their notes only: no ornaments, and one form for up and down.
    "raga bhairav": (0, 1, 4, 5, 7, 8, 11), "raga bhairavi": (0, 1, 3, 5, 7, 8, 10), "raga yaman": (0, 2, 4, 6, 7, 9, 11),
    "raga kafi": (0, 2, 3, 5, 7, 9, 10), "raga todi": (0, 1, 3, 6, 7, 8, 11), "raga marwa": (0, 1, 4, 6, 9, 11),
    "raga purvi": (0, 1, 4, 6, 7, 8, 11), "raga asavari": (0, 2, 3, 5, 7, 8, 10), "raga khamaj": (0, 2, 4, 5, 7, 9, 10),
    "raga malkauns": (0, 3, 5, 8, 10), "raga bhupali": (0, 2, 4, 7, 9), "raga charukeshi": (0, 2, 4, 5, 7, 8, 10),
    # Maqamat, with quarter tones moved to the nearest semitone.
    "maqam hijaz": (0, 1, 4, 5, 7, 8, 10), "maqam nahawand": (0, 2, 3, 5, 7, 8, 11), "maqam kurd": (0, 1, 3, 5, 7, 8, 10),
    "maqam ajam": (0, 2, 4, 5, 7, 9, 11), "maqam bayati": (0, 1, 3, 5, 7, 8, 10), "maqam rast": (0, 2, 4, 5, 7, 9, 10),
    "maqam saba": (0, 1, 3, 4, 7, 8, 10), "maqam sikah": (0, 1, 3, 5, 7, 8, 10),
}
_MINORISH = {"minor", "harmonic minor", "melodic minor", "dorian", "phrygian", "locrian"}
_DIGITS = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7}
_ENDINGS = {"": (), "7": (10,), "maj7": (11,), "9": (10, 14), "maj9": (11, 14), "add9": (14,), "6": (9,), "11": (10, 14, 17)}
_ROMAN = re.compile(r"([b#]?)(VII|VI|IV|V|III|II|I|vii|vi|iv|v|iii|ii|i)(°|o|dim|\+|aug|sus2|sus4)?(maj9|maj7|add9|11|9|7|6)?")

# x is a normal hit, X a loud one, o a quiet one. 16 steps are one bar.
DRUMS = {
    "house": (124, 0, {"kick": "X...X...X...X...", "clap": "....X.......X...", "closed hat": "..x...x...x...x.", "open hat": "..o...o...o...o."}),
    "techno": (132, 0, {"kick": "X...X...X...X...", "closed hat": "o.x.o.x.o.x.o.x.", "clap": "............X...", "rim": "...o..o....o..o."}),
    "trap": (140, 0, {"kick": "X......x..X.....", "snare": "........X.......", "closed hat": "x.x.x.x.x.x.xxxx", "open hat": "..............o."}),
    "drill": (142, 0, {"kick": "X.....x....X....", "snare": "......X.......X.", "closed hat": "x..x..x.x..x..x."}),
    "boom bap": (90, 58, {"kick": "X......xx.x.....", "snare": "....X.......X...", "closed hat": "x.x.x.x.x.x.x.xo"}),
    "lofi": (80, 60, {"kick": "X.....x...x.....", "snare": "....x.......x...", "closed hat": "x.o.x.o.x.o.x.o."}),
    "neo soul": (95, 55, {"kick": "X..x......x..x..", "snare": "....X..o.o..X...", "closed hat": "x.xox.x.x.xox.x.", "shaker": "oxoxoxoxoxoxoxox"}),
    "disco house": (115, 45, {"kick": "X...X...X..xX...", "clap": "....X.......X..o", "closed hat": "x.xxx.xxx.xxx.xx", "open hat": "..x...x...x...x."}),
    "reggaeton": (94, 0, {"kick": "X...X...X...X...", "snare": "...x..x....x..x.", "closed hat": "x.x.x.x.x.x.x.x."}),
    "afrobeats": (106, 20, {"kick": "X..x..x...X.....", "rim": "...x..x....x..x.", "shaker": "xoxoxoxoxoxoxoxo", "clap": "............x..."}),
    "drum and bass": (174, 0, {"kick": "X.........X.....", "snare": "....X.......X...", "closed hat": "x.x.x.x.x.x.x.x."}),
    "uk garage": (132, 50, {"kick": "X.........x.....", "clap": "....X.......X...", "closed hat": "..x..xx...x..xx.", "rim": ".......o.....o.."}),
    "jersey club": (138, 0, {"kick": "X...X...X..X..X.", "clap": "....x.......x...", "closed hat": "..x...x...x...x."}),
    "rock": (120, 0, {"kick": "X.......X.x.....", "snare": "....X.......X...", "closed hat": "x.x.x.x.x.x.x.x."}),
    "funk": (104, 20, {"kick": "X.x.......x..x..", "snare": "....X..o.o..X..o", "closed hat": "xoxoxoxoxoxoxoxo"}),
}
_LOUD = {"X": 1.0, "x": 0.8, "o": 0.5}


@dataclass(frozen=True)
class Written:
    pitch: int
    start: float        # beats
    length: float
    velocity: float


def parse_key(text: str) -> tuple[int, str]:
    """"F# minor" or "D raga bhairav" as a pitch class and a scale."""
    found = re.fullmatch(r"\s*([A-Ga-g])([#b♯♭]?)\s*(.*?)\s*", text)
    scale = found and {"": "major", "m": "minor", "maj": "major", "min": "minor", "aeolian": "minor", "ionian": "major",
                       "natural minor": "minor", "pentatonic": "major pentatonic"}.get(found[3].lower(), found[3].lower())
    if scale not in SCALES:
        for prefix in ("raga ", "maqam "):
            if scale and prefix + scale in SCALES:
                scale = prefix + scale
    if not found or scale not in SCALES:
        raise ValueError(f'{text!r} is not a key I know. Write a note and a scale, such as "A minor". Scales: {", ".join(SCALES)}')
    return (NOTES[found[1].upper()] + {"#": 1, "♯": 1, "b": -1, "♭": -1, "": 0}[found[2]]) % 12, scale


def chord(symbol: str, root: int, scale: str) -> tuple[int, tuple[int, ...]]:
    """A Roman numeral as its root's pitch class, and its notes above that root."""
    found = _ROMAN.fullmatch(symbol.strip())
    if not found:
        raise ValueError(f'{symbol!r} is not a chord I know. Use Roman numerals such as "i", "bVII", "V7", "IVmaj7" or "ii°".')
    sign, numeral, kind, ending = found.groups()
    # Numerals count in the major or minor scale, so they mean the same in every mode.
    home = SCALES[scale] if len(SCALES[scale]) == 7 else SCALES["minor" if 3 in SCALES[scale] and 4 not in SCALES[scale] else "major"]
    if sign:
        home = SCALES["major"]
    place = home[_DIGITS[numeral.upper()] - 1] + {"b": -1, "#": 1, "": 0}[sign]
    third, fifth = (4 if numeral.isupper() else 3), 7
    if kind in ("°", "o", "dim"):
        third, fifth = 3, 6
    elif kind in ("+", "aug"):
        third, fifth = 4, 8
    elif kind == "sus2":
        third = 2
    elif kind == "sus4":
        third = 5
    more = _ENDINGS[ending or ""]
    if kind in ("°", "o", "dim") and ending == "7":
        more = (9,)
    return (root + place) % 12, (0, third, fifth, *more)


def _progression(given: list[str], root: int, scale: str) -> list[tuple[int, tuple[int, ...]]]:
    usual = ["i", "VI", "III", "VII"] if scale in _MINORISH or 3 in SCALES[scale] and 4 not in SCALES[scale] else ["I", "V", "vi", "IV"]
    return [chord(c, root, scale) for c in given or usual]


def chords(key: str, progression: list[str], bars: int, beats: int = 4, octave: int = 5) -> list[Written]:
    """One chord a bar, each moving as little as it can from the one before."""
    root, scale = parse_key(key)
    parts = _progression(progression, root, scale)
    out: list[Written] = []
    last: list[int] = []
    middle = octave * 12 + 4
    for bar in range(bars):
        base, steps = parts[bar % len(parts)]
        options = []
        for turn in range(len(steps)):
            for shift in (-24, -12, 0, 12):
                notes = sorted((octave * 12 + base + s + (12 if i < turn else 0) + shift) for i, s in enumerate(steps))
                options.append(notes)
        def cost(notes: list[int]) -> float:
            centre = abs(sum(notes) / len(notes) - middle)
            if not last:
                return centre
            return sum(min(abs(n - o) for o in last) for n in notes) + centre * 0.3
        last = min(options, key=cost)
        out += [Written(n, bar * beats, beats, 0.7) for n in last]
        out.append(Written(max(0, (octave - 2) * 12 + base), bar * beats, beats, 0.75))
    return out


def _ladder(root: int, scale: str, low: int, high: int) -> list[int]:
    return [n for n in range(low, high + 1) if (n - root) % 12 in SCALES[scale]]


def melody(key: str, progression: list[str], bars: int, beats: int = 4, octave: int = 6, density: float = 0.5,
           seed: int = 1) -> list[Written]:
    """Mostly steps, chord notes on strong beats, and the first idea coming back."""
    root, scale = parse_key(key)
    parts = _progression(progression, root, scale)
    rng = random.Random(seed)
    ladder = _ladder(root, scale, octave * 12 - 5, octave * 12 + 14)
    spots = [i / 2 for i in range(beats * 2)] if density < 0.75 else [i / 4 for i in range(beats * 4)]
    rhythm = {}
    for shape in range(2):
        rhythm[shape] = sorted({0.0} | {s for s in spots if rng.random() < density * (1.25 if s == int(s) else 0.75)})
    contour = {shape: [rng.choice((-2, -1, -1, 1, 1, 2)) for _ in range(len(rhythm[shape]))] for shape in rhythm}
    out: list[Written] = []
    at = min(range(len(ladder)), key=lambda i: abs(ladder[i] - octave * 12 - 4))
    for bar in range(bars):
        shape = 1 if bar % 4 == 2 else 0            # A A B A
        base, steps = parts[bar % len(parts)]
        inside = {(base + s) % 12 for s in steps}
        times = rhythm[shape]
        for i, start in enumerate(times):
            at = max(0, min(len(ladder) - 1, at + (contour[shape][i] if out else 0)))
            if start == int(start) and int(start) % 2 == 0:
                near = [j for j, n in enumerate(ladder) if n % 12 in inside]
                if near:
                    at = min(near, key=lambda j: abs(j - at))
            end = times[i + 1] if i + 1 < len(times) else beats
            out.append(Written(ladder[at], bar * beats + start, min(end - start, 1.5), 0.85 if start == int(start) else 0.7))
    home = [n for n in ladder if n % 12 == root]
    last = out[-1]
    out[-1] = Written(min(home, key=lambda n: abs(n - last.pitch)), last.start, bars * beats - last.start, last.velocity)
    return out


BASS = {
    "roots": "X.......x.......", "eighths": "X.x.x.x.x.x.x.x.", "offbeat": "..x...x...x...x.", "bounce": "X..x..x.X..x..x.",
    "808": "X......x..x.....", "octaves": "X.x.X.x.X.x.X.x.", "walking": "X...x...x...x...",
}


def bass(key: str, progression: list[str], bars: int, beats: int = 4, octave: int = 3, style: str = "roots",
         seed: int = 1) -> list[Written]:
    root, scale = parse_key(key)
    parts = _progression(progression, root, scale)
    if style not in BASS:
        raise ValueError(f"There is no bass style {style!r}. Styles: {', '.join(BASS)}")
    rng = random.Random(seed)
    steps = beats * 4
    hits = [i for i in range(steps) if BASS[style][i % 16] != "."]
    out: list[Written] = []
    for bar in range(bars):
        base, notes = parts[bar % len(parts)]
        following = parts[(bar + 1) % len(parts)][0]
        low = octave * 12 + base
        for i, step in enumerate(hits):
            pitch = low
            if style == "octaves" and i % 2:
                pitch += 12
            elif style == "walking" and i:
                target = octave * 12 + following
                pitch = target + rng.choice((-1, 1, 2, -2)) if i == len(hits) - 1 else low + notes[i % 3]
            elif style in ("bounce", "808") and i == len(hits) - 1 and rng.random() < 0.6:
                pitch = low + notes[2]
            end = hits[i + 1] if i + 1 < len(hits) else steps
            out.append(Written(max(0, pitch), bar * beats + step / 4, max(0.25, (end - step) / 4 * (1 if style == "808" else 0.9)),
                               _LOUD[BASS[style][step % 16]]))
    return out


def drums(style: str, bars: int, seed: int = 1, fills: bool = True) -> dict:
    """Steps for set_steps, with velocities for set_step_details."""
    if style not in DRUMS:
        raise ValueError(f"There is no drum style {style!r}. Styles: {', '.join(DRUMS)}")
    tempo, swing, parts = DRUMS[style]
    rng = random.Random(seed)
    out = {}
    for drum, bar in parts.items():
        text = list(bar * bars)
        if fills and bars >= 4 and drum in ("snare", "clap"):
            for i in range(len(text) - 4, len(text)):
                if text[i] == "." and rng.random() < 0.7:
                    text[i] = "x"
        if fills and bars >= 2 and drum == "kick":
            spot = len(text) - rng.choice((2, 3, 6))
            text[spot] = "x"
        out[drum] = {"steps": "".join("." if c == "." else "x" for c in text),
                     "velocity": [None if c == "." else round(min(1, _LOUD[c] + rng.uniform(-0.04, 0.04)), 2) for c in text]}
    return {"usual_tempo": tempo, "swing_percent": swing, "parts": out}
