"""Edits that change how many notes there are, or when they start against each other.
All times are in ticks."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import replace
from typing import Sequence

from fltune.piano_roll import Note


def repeat(notes: Sequence[Note], start: int, length: int, times: int) -> list[Note]:
    """Copies of the notes, one stretch after the other. A note that reaches past the stretch is cut off there."""
    end = start + length
    fitted = [replace(n, length=min(n.length, end - n.time)) if n.length else n for n in notes]
    return [replace(n, time=n.time + i * length) for i in range(times + 1) for n in fitted]


def strum(notes: Sequence[Note], step: int) -> list[Note]:
    """Notes that start together come one after the other, `step` apart: low to high, or high to low if it's
    negative. They still end where they ended."""
    chords: dict[int, list[Note]] = defaultdict(list)
    for note in notes:
        chords[note.time].append(note)
    out = []
    for chord in chords.values():
        for i, note in enumerate(sorted(chord, key=lambda n: n.number, reverse=step < 0)):
            later = i * abs(step)
            out.append(replace(note, time=note.time + later, length=max(1, note.length - later) if note.length else 0))
    return out


def chop(notes: Sequence[Note], piece: int) -> list[Note]:
    """Each note as several, `piece` long. What is left over at the end becomes a shorter one."""
    return [replace(n, time=n.time + at, length=min(piece, n.length - at)) if n.length else n
            for n in notes for at in range(0, max(1, n.length), piece)]


def glue(notes: Sequence[Note], gap: int) -> list[Note]:
    """Notes of the same pitch with at most `gap` between them become one, with the first one's settings."""
    out: list[Note] = []
    last: dict[tuple, int] = {}
    for note in sorted(notes, key=lambda n: n.time):
        key = (note.number, note.color, note.slide)
        i = last.get(key)
        if i is not None and out[i].length and note.time - (out[i].time + out[i].length) <= gap:
            end = max(out[i].time + out[i].length, note.time + note.length)
            out[i] = replace(out[i], length=end - out[i].time)
        else:
            last[key] = len(out)
            out.append(note)
    return out
