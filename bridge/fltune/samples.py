"""Finds sounds in the folders FL Studio's browser shows: its own packs, and the
folders the user added to it."""
from __future__ import annotations

import os
import re
import sys
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable, Optional

SOUNDS = {".wav", ".mp3", ".ogg", ".flac", ".aif", ".aiff", ".wv"}
MAX_FILES = 400_000


@dataclass(frozen=True)
class Sound:
    path: Path
    folder: str         # inside the browser folder it was found in
    text: str           # what a search looks at

    @property
    def seconds(self) -> Optional[float]:
        """Only WAV files say it in a way that is quick to read."""
        if self.path.suffix.lower() != ".wav":
            return None
        try:
            with wave.open(str(self.path)) as f:
                return round(f.getnframes() / f.getframerate(), 2)
        except (OSError, EOFError, wave.Error, ZeroDivisionError):
            return None


def browser_folders() -> list[Path]:
    """The user's folders in FL Studio's browser, then FL's own packs."""
    if sys.platform != "win32":
        from fltune.mac import packs as inside_the_app
        return inside_the_app()
    import winreg
    found: list[str] = []
    packs: list[str] = []
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Image-Line") as key:
            names = [winreg.EnumKey(key, i) for i in range(winreg.QueryInfoKey(key)[0])]
    except OSError:
        return []
    for name in names:
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, rf"Software\Image-Line\{name}\Search paths") as key:
                for i in range(winreg.QueryInfoKey(key)[1]):        # each is "C:\Folder\",number
                    found += re.findall(r'^"([^"]+)"', str(winreg.EnumValue(key, i)[1]))[:1]
        except OSError:
            continue
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Image-Line\Shared\Paths") as key:
            packs = [str(winreg.QueryValueEx(key, "FL Studio")[0])]
    except OSError:
        pass
    folders = [Path(f) for f in found]
    for p in packs:
        base = Path(p) if not p.lower().endswith(".exe") else Path(p).parent
        folders.append(base / "Data" / "Patches" / "Packs")
    return list(dict.fromkeys(folders))


def usable(path: str) -> Path:
    """The file, if it is a sound on this computer."""
    # Opening \\server\... would send the user's Windows login to that server.
    if path.replace("/", "\\").startswith("\\\\"):
        raise ValueError("Sounds on a network path can't be used. Copy the file to this computer first.")
    found = Path(path)
    if found.suffix.lower() not in SOUNDS:
        raise ValueError(f"{found.name} isn't a sound file FL Studio can load.")
    if not found.is_absolute() or not found.is_file():
        raise ValueError(f"There is no file {path}. Use a path from find_samples.")
    return found


class SampleLibrary:
    def __init__(self, folders: Callable[[], Iterable[Path]] = browser_folders) -> None:
        self._folders = folders
        self._sounds: Optional[list[Sound]] = None

    def _all(self) -> list[Sound]:
        if self._sounds is None:
            sounds: list[Sound] = []
            for root in self._folders():
                for folder, _, files in os.walk(root):
                    inside = os.path.relpath(folder, root)
                    where = root.name if inside == "." else f"{root.name}\\{inside}"
                    for name in files:
                        if os.path.splitext(name)[1].lower() in SOUNDS:
                            sounds.append(Sound(Path(folder, name), where, f"{where}\\{name}".lower()))
                    if len(sounds) >= MAX_FILES:
                        break
            self._sounds = sounds
        return self._sounds

    def search(self, query: str, limit: int, refresh: bool = False) -> tuple[list[Sound], int]:
        """The best matches, and how many there are. Every word has to be in the name
        or its folders; if that finds nothing, the sounds with the most words."""
        if refresh:
            self._sounds = None
        words = query.lower().split()

        def hits(s: Sound) -> int:
            return sum(w in s.text for w in words)
        counted = [(hits(s), s) for s in self._all()]
        best = max((n for n, _ in counted), default=0)
        if words and not best:
            return [], 0
        matches = [s for n, s in counted if n == best]

        def rank(s: Sound) -> tuple:
            name = s.path.stem.lower()
            return -sum(w in name for w in words), len(name), name
        return sorted(matches, key=rank)[:limit], len(matches)
