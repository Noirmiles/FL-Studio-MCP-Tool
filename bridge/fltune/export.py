"""Exports the song to sound files, with FL Studio's own export window.

It never writes over a file: the name always is one that doesn't exist yet.
"""
from __future__ import annotations

import re
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional

from fltune.fl_client import FLClient
from fltune.fl_menus import FLMenus, MenuError
from fltune.project_file import saved_with
from fltune.samples import SOUNDS, browser_folders
from fltune.status import file_major

FORMATS = {"wav": 16, "mp3": 70, "ogg": 123, "flac": 176, "m4a": 279}     # their switches, from the left
# MIDI files come out empty unless FL first replaces the project's instruments, so never.
_MIDI = 230


def installed_fl(wanted: Optional[int]) -> Optional[Path]:
    """The FL Studio to open a project with: the version that saved it, or the next newer one."""
    folders = {packs.parents[2] for packs in browser_folders() if packs.name == "Packs" and len(packs.parents) > 2}
    found = {}
    for folder in folders | {f for one in folders for f in one.parent.glob("FL Studio*")}:
        for name in ("FL64.exe", "FL.exe"):
            major = file_major(str(folder / name)) if (folder / name).is_file() else None
            if major:
                found.setdefault(major, folder / name)
    if not found:
        return None
    return found[min((m for m in found if m >= (wanted or 0)), default=max(found))]


def safe_name(name: str) -> str:
    return re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", name).strip(" .")[:80] or "Export"


@dataclass
class Render:
    folder: Path
    name: str
    formats: list[str]
    mode: Optional[int] = None      # pattern or song mode to go back to afterwards
    started: float = field(default_factory=time.monotonic)
    process: Optional[subprocess.Popen] = None     # FL Studio itself, when it only came to export a file

    def files(self) -> list[Path]:
        return sorted(p for p in self.folder.glob("*") if p.is_file() and p.name.startswith(self.name))


class Exporter:
    _FORM, _SIZE = "TWAVRenderForm", (433, 611)
    _FORMAT_ROW, _FORMAT_X = 134, 8
    _SPLIT, _SHOW, _START = (197, 423), (17, 586), (392, 587)
    _ON, _OFF = 170, 90             # how light the middle of a switch is

    def __init__(self, client: FLClient, menus: FLMenus, folder: Optional[Path] = None,
                 program: Callable[[Optional[int]], Optional[Path]] = installed_fl) -> None:
        self._client, self._menus, self._program = client, menus, program
        self._folder = folder if folder is not None else client.bridge_dir.parents[2] / "Audio" / "Rendered"
        self.running: Optional[Render] = None

    @property
    def folder(self) -> Path:
        return self._folder

    def start(self, name: str, formats: list[str], per_track: bool, song: bool) -> Render:
        if self.busy():
            raise MenuError("FL Studio is still exporting.")
        safe = safe_name(name)
        folder = self._new_folder(safe)
        self._client.transport_stop()
        self._client.control("song_mode", value=int(song))
        self._menus.export_as_wave()
        folder.mkdir(parents=True)
        started = False
        try:
            self._menus.fill_dialog(folder / f"{safe}.wav")
            window = self._menus.window
            if not self._menus.until(self.busy, 6):
                raise MenuError("FL Studio's export window didn't open. Nothing was exported.")
            self._menus.wait(0.4)
            form = window.form(self._FORM)
            wanted = {(x, self._FORMAT_ROW): f in formats for f, x in FORMATS.items()}
            wanted[_MIDI, self._FORMAT_ROW] = False
            wanted[self._SPLIT] = per_track
            wanted[self._SHOW] = False
            for at, on in wanted.items():
                if self._switch(form, at) != on:
                    window.click_inside(form, *at)
                    self._menus.wait(0.15)
            if any(self._switch(form, at) != on for at, on in wanted.items()):
                raise MenuError("The switches in FL Studio's export window didn't react. Nothing was exported.")
            window.click_inside(form, *self._START)
            started = True
        finally:
            if not started:
                form = self._menus.window.form(self._FORM)
                if form:
                    self._menus.window.close_form(form)
                if not any(folder.iterdir()):
                    folder.rmdir()
        self.running = Render(folder, safe, formats)
        return self.running

    def _new_folder(self, name: str) -> Path:
        number, folder = 1, self._folder / name
        while folder.exists():
            number += 1
            folder = self._folder / f"{name} {number}"
        return folder

    def start_file(self, path: str) -> Render:
        """Have FL Studio export a saved project by itself. It must not be running."""
        # Opening \\server\... would send the user's Windows login to that server.
        if path.replace("/", "\\").startswith("\\\\"):
            raise MenuError("Projects on a network path can't be used. Copy the file to this computer first.")
        project = Path(path)
        if project.suffix.lower() != ".flp" or not project.is_absolute() or not project.is_file():
            raise MenuError(f"There is no project file {path}")
        if self._menus.window.running() or self.busy():
            raise MenuError("FL Studio is open. Ask the user to close it first, or use export_song for the open project.")
        program = self._program(saved_with(project))
        if program is None:
            raise MenuError("FL Studio's program wasn't found, so nothing was exported.")
        safe = safe_name(project.stem)
        folder = self._new_folder(safe)
        folder.mkdir(parents=True)
        process = subprocess.Popen([str(program), "/R", "/Ewav", f"/O{folder}", str(project)],
                                   stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.running = Render(folder, "", ["wav"], process=process)
        return self.running

    def recent(self, limit: int = 20) -> list[Path]:
        """The newest sound files in FL's Rendered folder."""
        found = [(p.stat().st_mtime, p) for p in self._folder.rglob("*") if p.suffix.lower() in SOUNDS and p.is_file()]
        return [p for _, p in sorted(found, reverse=True)[:limit]]

    def _switch(self, form: int, at: tuple[int, int]) -> bool:
        shown = self._menus.window.picture(form)
        if shown is None or (shown.width, shown.height) != self._SIZE:
            raise MenuError("FL Studio's export window doesn't look as expected, so nothing was exported. Open all "
                            "its sections and turn off extra scaling in FL Studio's general settings, then try again.")
        light = shown.light(*at)
        if self._OFF < light < self._ON:
            raise MenuError("A switch in FL Studio's export window couldn't be read, so nothing was exported.")
        return light >= self._ON

    def busy(self) -> bool:
        if self.running is not None and self.running.process is not None and self.running.process.poll() is None:
            return True
        return self._menus.window.form(self._FORM) is not None

    def asking(self) -> bool:
        """FL shows a message, and waits for an answer."""
        return self.busy() and self._menus.window.form("TMsgForm") is not None

    def finished(self, seconds: float) -> bool:
        """Wait for the export at most this long."""
        end = time.monotonic() + seconds
        while self.busy():
            if time.monotonic() > end or self.asking():
                return False
            time.sleep(0.2)
        return True
