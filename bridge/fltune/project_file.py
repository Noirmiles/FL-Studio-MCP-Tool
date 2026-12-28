"""Reads the arrangement out of a saved FL Studio project.

FL Studio's scripts can't see playlist clips, but the .flp file lists them all.
Files are only ever read here, never written. The format isn't documented; this
covers what FL Studio 21 and 2026 write, and refuses anything it can't follow.

A .flp is a list of events: an id, then 1, 2 or 4 bytes or a counted block,
depending on the id. The list must end exactly at the end of the file, which
shows whether it was followed correctly.
"""
from __future__ import annotations

import re
import struct
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Iterator, Optional

_LOST = "its format couldn't be followed"
MAX_BYTES = 512 * 1024 * 1024
_ODD_SIZES = {172: 3}         # FL Studio 2025 and newer
_VERSION = 199
_CHANNEL, _PATTERN, _ARRANGEMENT, _CURRENT_ARRANGEMENT = 64, 65, 99, 100
_CHANNEL_TYPE, _PATTERN_NAME, _NAME, _CLIPS, _TRACK, _TRACK_NAME, _ARRANGEMENT_NAME = 21, 193, 203, 233, 238, 239, 241
_CLIP_SIZES = (88, 60, 32)      # FL Studio 2026, 21, and older
_PATTERN_BASE = 20480           # clip sources above this are patterns, below are channels
_TRACKS = 500                   # tracks are stored counted from the bottom
_MUTED = 0x2000
AUTOMATION = 5                  # channel type


class ProjectFileError(Exception):
    """The file couldn't be read as an FL Studio project."""


@dataclass(frozen=True)
class Clip:
    start: int                  # in ticks from the start of the song
    length: int
    track: int                  # counted from 1
    pattern: Optional[int] = None       # counted from 1, or
    channel: Optional[int] = None       # counted from 0: an audio or automation clip
    muted: bool = False

    @property
    def end(self) -> int:
        return self.start + self.length


@dataclass
class Arrangement:
    name: str = "Arrangement"
    clips: list[Clip] = field(default_factory=list)
    track_names: dict[int, str] = field(default_factory=dict)


@dataclass
class Project:
    ppq: int                    # ticks in one beat
    patterns: dict[int, str] = field(default_factory=dict)      # only the named ones
    channels: dict[int, str] = field(default_factory=dict)
    automation: set[int] = field(default_factory=set)           # channels that are automation clips
    arrangements: dict[int, Arrangement] = field(default_factory=dict)
    current: int = 0

    @property
    def arrangement(self) -> Arrangement:
        return self.arrangements.get(self.current) or next(iter(self.arrangements.values()), Arrangement())


def _events(data: bytes, pos: int) -> Iterator[tuple[int, int | bytes]]:
    while pos < len(data):
        event = data[pos]
        pos += 1
        if event < 192:
            size = _ODD_SIZES.get(event) or (1 if event < 64 else 2 if event < 128 else 4)
            yield event, int.from_bytes(data[pos:pos + size], "little")
        else:
            size = shift = 0
            while True:
                byte = data[pos]
                pos += 1
                size |= (byte & 127) << shift
                shift += 7
                if byte < 128:
                    break
            yield event, data[pos:pos + size]
        pos += size
        if pos > len(data):
            raise ProjectFileError(_LOST)


def _text(value: bytes) -> str:
    return value.decode("utf-16-le", "replace").rstrip("\0")


def _clips(data: bytes) -> list[Clip]:
    if not data:
        return []
    for size in _CLIP_SIZES:
        # Every clip carries the pattern base, so a wrong size shows at once.
        if len(data) % size == 0 and all(
                struct.unpack_from("<H", data, at + 4)[0] == _PATTERN_BASE for at in range(0, len(data), size)):
            break
    else:
        raise ProjectFileError("the playlist is stored in a way this version doesn't know")
    found = []
    for at in range(0, len(data), size):
        start, base, source, length, track, _group, _, flags = struct.unpack_from("<IHHIHHHH", data, at)
        found.append(Clip(start, length, _TRACKS - track, pattern=source - base if source > base else None,
                          channel=None if source > base else source, muted=bool(flags & _MUTED)))
    return sorted(found, key=lambda c: (c.start, c.track))


def parse(data: bytes) -> Project:
    if data[:4] != b"FLhd" or len(data) < 22:
        raise ProjectFileError("this isn't an FL Studio project")
    header = 8 + struct.unpack_from("<I", data, 4)[0]
    if data[header:header + 4] != b"FLdt":
        raise ProjectFileError("this isn't an FL Studio project")
    project = Project(ppq=struct.unpack_from("<H", data, 12)[0] or 96)
    channel = pattern = None
    arrangement = None
    track = tracks = 0
    try:
        for event, value in _events(data, header + 8):
            if event == _VERSION and int(value.split(b".")[0]) < 20:
                raise ProjectFileError("it was saved by an FL Studio older than 20")
            elif event == _CHANNEL and not project.arrangements:
                channel = value
            elif event == _CHANNEL_TYPE and channel is not None and value == AUTOMATION:
                project.automation.add(channel)
            elif event == _NAME and channel is not None and not project.arrangements:
                project.channels[channel] = _text(value)
            elif event == _PATTERN:
                pattern = value
            elif event == _PATTERN_NAME and pattern is not None:
                project.patterns[pattern] = _text(value)
            elif event == _ARRANGEMENT:
                arrangement, track = project.arrangements.setdefault(value, Arrangement()), 0
            elif event == _CURRENT_ARRANGEMENT:
                project.current = value
            elif arrangement is None:
                continue
            elif event == _ARRANGEMENT_NAME:
                arrangement.name = _text(value).strip()
            elif event == _CLIPS:
                arrangement.clips = _clips(value)
            elif event == _TRACK:
                track = struct.unpack_from("<I", value)[0]
                tracks += 1
            elif event == _TRACK_NAME and track:
                arrangement.track_names[track] = _text(value)
    except (IndexError, ValueError, struct.error) as exc:
        raise ProjectFileError(_LOST) from exc
    if not project.arrangements or tracks < _TRACKS:
        raise ProjectFileError(_LOST)
    return project


def saved_with(path: Path) -> Optional[int]:
    """The main version of the FL Studio that saved it, such as 21 or 26."""
    try:
        with path.open("rb") as f:
            data = f.read(4096)
        header = 8 + struct.unpack_from("<I", data, 4)[0]
        for event, value in _events(data, header + 8):
            if event == _VERSION:
                return int(value.split(b".")[0])
    except (OSError, IndexError, ValueError, struct.error):
        pass
    return None


def read(path: Path) -> Project:
    try:
        if path.stat().st_size > MAX_BYTES:
            raise ProjectFileError(f"{path.name} is too large")
        return parse(path.read_bytes())
    except OSError as exc:
        raise ProjectFileError(f"{path.name} couldn't be opened: {exc}") from exc


def file_name(window_title: str) -> Optional[str]:
    """The project's file name from FL's window title, or None if it was never saved."""
    found = re.match(r"\s*\*?\s*(.+?\.(?:flp|zip))\b", window_title, re.I)
    return found.group(1) if found and found.group(1).lower().endswith(".flp") else None


def recent_projects() -> list[Path]:
    """FL Studio's own list of recent projects, newest first."""
    if sys.platform != "win32":
        return []
    import winreg
    found: list[Path] = []
    base = r"Software\Image-Line"
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, base) as key:
            versions = [winreg.EnumKey(key, i) for i in range(winreg.QueryInfoKey(key)[0])]
    except OSError:
        return []
    for version in versions:
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, rf"{base}\{version}\MRU") as key:
                found += [Path(str(winreg.EnumValue(key, i)[1])) for i in range(winreg.QueryInfoKey(key)[1])]
        except OSError:
            continue
    return found


def opened_with(command_line: str) -> list[Path]:
    """The project FL Studio was started with, by double-clicking it."""
    return [Path(p) for p in re.findall(r'"([^"]+\.flp)"|(\S+\.flp)', command_line, re.I) for p in p if p]


def locate(name: str, folder: Path, recent: Iterable[Path]) -> list[Path]:
    """Every project file with this name that we can find, last saved first."""
    paths = {p for p in recent if p.name.lower() == name.lower() and p.is_file()}
    if folder.is_dir():
        paths |= {p for p in folder.rglob("*.flp") if p.name.lower() == name.lower()}
    return sorted(paths, key=lambda p: p.stat().st_mtime, reverse=True)
