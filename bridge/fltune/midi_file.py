"""Standard MIDI files: writing notes to one and reading them back."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional

import mido

PPQ = 960
MAX_BYTES = 10_000_000


@dataclass(frozen=True)
class FileNote:
    """Times in beats (quarter notes)."""
    pitch: int
    start: float
    length: float
    velocity: float


@dataclass(frozen=True)
class Part:
    """One track, and one MIDI channel of it, with its notes."""
    name: str
    drums: bool
    notes: tuple[FileNote, ...]


def write(path: Path, tempo: float, parts: Iterable[Part]) -> None:
    """Never replaces a file."""
    file = mido.MidiFile(type=1, ticks_per_beat=PPQ, charset="utf-8")
    first = mido.MidiTrack([mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(tempo))])
    file.tracks.append(first)
    for number, part in enumerate(parts):
        channel = 9 if part.drums else [c for c in range(16) if c != 9][number % 15]
        events = []
        for n in part.notes:
            start = round(n.start * PPQ)
            end = max(start + 1, round((n.start + n.length) * PPQ))
            events.append((start, 1, n.pitch, max(1, min(127, round(n.velocity * 127)))))
            events.append((end, 0, n.pitch, 0))
        track, now = mido.MidiTrack([mido.MetaMessage("track_name", name=part.name)]), 0
        for at, on, pitch, velocity in sorted(events):      # a note ends before the same pitch starts again
            track.append(mido.Message("note_on" if on else "note_off", channel=channel, note=pitch,
                                      velocity=velocity, time=at - now))
            now = at
        file.tracks.append(track)
    with path.open("xb") as f:
        file.save(file=f)


def read(path: str) -> tuple[Optional[float], list[Part]]:
    """The tempo it starts with, and its parts that have notes."""
    if path.replace("/", "\\").startswith("\\\\"):       # would send the Windows login to that server
        raise ValueError("MIDI files on a network path can't be used. Copy the file to this computer first.")
    found = Path(path)
    if found.suffix.lower() not in (".mid", ".midi") or not found.is_absolute() or not found.is_file():
        raise ValueError(f"There is no MIDI file {path}. Pass its full path.")
    if found.stat().st_size > MAX_BYTES:
        raise ValueError(f"{found.name} is too large for a MIDI file")
    try:
        file = mido.MidiFile(str(found), clip=True)
    except Exception as exc:  # noqa: BLE001 - mido raises many kinds for damaged files
        raise ValueError(f"{found.name} isn't a MIDI file that can be read") from exc
    if file.ticks_per_beat <= 0 or file.type == 2:
        raise ValueError(f"{found.name} is a kind of MIDI file that isn't supported")
    tempo, parts = None, []
    for i, track in enumerate(file.tracks):
        now, name = 0, ""
        held: dict[tuple[int, int], list[tuple[int, int]]] = {}
        notes: dict[int, list[FileNote]] = {}

        def end(channel: int, pitch: int, at: int) -> None:
            start, velocity = held[channel, pitch].pop(0)
            notes.setdefault(channel, []).append(FileNote(
                pitch, start / file.ticks_per_beat, max(1, at - start) / file.ticks_per_beat, velocity / 127))
        for message in track:
            now += message.time
            if message.type == "set_tempo" and tempo is None:
                tempo = round(mido.tempo2bpm(message.tempo), 3)
            elif message.type == "track_name" and not name:
                name = _text(message.name)
            elif message.type == "note_on" and message.velocity:
                held.setdefault((message.channel, message.note), []).append((now, message.velocity))
            elif message.type in ("note_on", "note_off") and held.get((message.channel, message.note)):
                end(message.channel, message.note, now)
        for (channel, pitch), left in held.items():         # never ended: until the track does
            for _ in list(left):
                end(channel, pitch, now)
        for channel, some in sorted(notes.items()):
            label = name or f"Track {i + 1}"
            parts.append(Part(label if len(notes) == 1 else f"{label} (channel {channel + 1})", channel == 9,
                              tuple(sorted(some, key=lambda n: (n.start, n.pitch)))))
    return tempo, parts


def _text(name: str) -> str:
    """mido reads names as Latin-1; most programs write UTF-8."""
    try:
        name = name.encode("latin-1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        pass
    return "".join(c for c in name if c.isprintable()).strip()[:60]
