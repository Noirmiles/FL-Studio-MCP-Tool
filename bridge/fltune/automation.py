"""Automation clips: a knob that moves by itself during the song.

FL Studio's scripts can't make one, but its Tools menu can, for whatever setting
was changed last, and scripts can change any setting. The new clip's curve is then
loaded from a file through the clip's own window.
"""
from __future__ import annotations

import tempfile
from dataclasses import replace
from pathlib import Path
from typing import Callable

from fltune.fl_client import FLClient
from fltune.fl_files import Point, curve_file, read_curve
from fltune.fl_menus import FLMenus, MenuError
from fltune.playlist import Playlist
from fltune.project_file import Clip

MAX_POINTS = 500


class Automation:
    _STRIP = 19         # height of the bar with the curve's menu button
    _BUTTON = (7, 9)

    def __init__(self, client: FLClient, menus: FLMenus, playlist: Playlist) -> None:
        self._client, self._menus, self._playlist = client, menus, playlist

    def create(self, touch: Callable[[], None], start: int, end: int, points: list[Point]) -> tuple[int, Clip]:
        """`touch` changes the setting to automate. Gives the clip's channel, from 0, and where it is."""
        self._menus.show_all_channels()
        song = self._playlist.read()
        count = self._client.count_channels()
        self._playlist.select(start, end)       # the new clip covers what is selected
        touch()
        self._menus.last_tweaked("A")           # Create automation clip
        made = self._menus.until(lambda: self._client.count_channels() > count, 4)
        self._playlist.select(-1, -1)
        if not made:
            raise MenuError("FL Studio didn't make an automation clip. This setting may have one already; "
                            "look for it with get_channels and change it with edit_automation.")
        self._menus.show_all_channels()
        channel = count
        self.write(channel, points)
        return channel, self._playlist.adopt(song, channel, start)

    def write(self, channel: int, points: list[Point]) -> None:
        with tempfile.TemporaryDirectory(prefix="fltune-") as folder:
            file = Path(folder) / "curve.fnv"
            file.write_bytes(curve_file(points))
            self._state(channel, "O", file)
            for wait in (0.05, 0.5):    # FL reads it after the dialog closes
                self._menus.wait(wait)
                now = self.read(channel)
                if len(now) == len(points) and all(abs(a.beat - b.beat) <= 0.02 and abs(a.value - b.value) <= 0.002
                                                   for a, b in zip(now, points)):
                    return
        raise MenuError("FL Studio didn't take the automation curve. The clip may still have its old one.")

    def read(self, channel: int) -> list[Point]:
        with tempfile.TemporaryDirectory(prefix="fltune-") as folder:
            file = Path(folder) / "curve.fnv"
            self._state(channel, "S", file)
            if not self._menus.until(lambda: file.is_file() and file.stat().st_size > 12, 3):
                raise MenuError("FL Studio didn't write the automation curve out.")
            self._menus.wait(0.05)
            try:
                return read_curve(file.read_bytes())
            except ValueError as exc:
                raise MenuError(f"{str(exc)[0].upper()}{str(exc)[1:]}.") from exc

    def _state(self, channel: int, letter: str, file: Path) -> None:
        """Open state file (O) or Save state file (S) in the menu of the clip's curve."""
        menus, window = self._menus, self._menus.window
        menus.ready()
        name = self._client.get_channels()[channel].name
        self._client.show_channel(channel, name)
        found: list = []

        def ready() -> bool:
            for form in window.children():
                if form.kind == "TPluginForm" and form.title.strip() == name.strip() \
                        and window.child("TMEnvEditor", parent=form.handle):
                    found[:] = [c for c in window.children(form.handle)
                                if c.kind == "TWPControl" and c.height == self._STRIP and c.width > 100]
                    return bool(found)
            return False
        try:
            if not menus.until(ready, 3):
                raise MenuError(f"The automation window of channel {channel + 1} couldn't be opened. Nothing was changed.")
            for wait in (0.05, 0.3, 0.6):       # the window may need a moment before it takes a click
                menus.wait(wait)
                window.click(found[0].handle, *self._BUTTON)
                if menus.until(window.menu_open, 1):
                    break
            else:
                raise MenuError("The menu of the automation curve didn't open. Nothing was changed.")
            for wait in (0.05, 0.3):
                menus.wait(wait)
                window.menu_keys(ord(letter))
                if menus.until(lambda: window.file_dialog() or not window.menu_open(), 0.5):
                    break
            menus.fill_dialog(file)
        finally:
            self._client.close_editor(channel)


def shaped(points: list[Point], length: float) -> list[Point]:
    """The points in order, reaching from the start of the clip to its end."""
    points = sorted(points, key=lambda p: p.beat)
    if points[0].beat > 0:
        points.insert(0, replace(points[0], beat=0.0, curve=0.0, hold=False))
    if points[-1].beat < length:
        points.append(Point(length, points[-1].value))
    return points
