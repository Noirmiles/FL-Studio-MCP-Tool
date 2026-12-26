"""Exports the song to sound files, with FL Studio's own export window.

It never writes over a file: the name always is one that doesn't exist yet.
"""
from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from fltune.fl_client import FLClient
from fltune.fl_menus import FLMenus, MenuError

FORMATS = {"wav": 16, "mp3": 70, "ogg": 123, "flac": 176, "m4a": 279}     # their switches, from the left
# MIDI files come out empty unless FL first replaces the project's instruments, so never.
_MIDI = 230


@dataclass
class Render:
    folder: Path
    name: str
    formats: list[str]
    mode: Optional[int] = None      # pattern or song mode to go back to afterwards
    started: float = field(default_factory=time.monotonic)

    def files(self) -> list[Path]:
        return sorted(p for p in self.folder.glob("*") if p.is_file() and p.name.startswith(self.name))


class Exporter:
    _FORM, _SIZE = "TWAVRenderForm", (433, 611)
    _FORMAT_ROW, _FORMAT_X = 134, 8
    _SPLIT, _SHOW, _START = (197, 423), (17, 586), (392, 587)
    _ON, _OFF = 170, 90             # how light the middle of a switch is

    def __init__(self, client: FLClient, menus: FLMenus, folder: Optional[Path] = None) -> None:
        self._client, self._menus = client, menus
        self._folder = folder if folder is not None else client.bridge_dir.parents[2] / "Audio" / "Rendered"
        self.running: Optional[Render] = None

    def start(self, name: str, formats: list[str], per_track: bool, song: bool) -> Render:
        if self.busy():
            raise MenuError("FL Studio is still exporting.")
        safe = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", name).strip(" .")[:80] or "Export"
        number, folder = 1, self._folder / safe
        while folder.exists():
            number += 1
            folder = self._folder / f"{safe} {number}"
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
