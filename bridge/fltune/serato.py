"""Serato Sample: loading a file and putting its beats on the pads.

It shares its slicer with FL Studio as buttons that count every change of their value
as a press. What it doesn't share, such as which file is loaded and which pads are
filled, is seen in its window.
"""
from __future__ import annotations

import re
from fractions import Fraction
from pathlib import Path
from typing import Optional

from fltune.curves import Choice
from fltune.fl_client import FLClient
from fltune.fl_menus import FLMenus, MenuError
from fltune.picture import Picture
from fltune.safety import SafetyLayer

PLUGIN = "Serato Sample"
SIZES = tuple(2.0 ** n for n in range(-4, 5))       # beats in a slice, smallest first
FIRST_NOTE, PADS = 36, 32
UP, DOWN, SET, MODE, SEEK, BPM = "Slicer Up", "Slicer Down", "Auto Set", "Auto Set Mode", "Seek", "Source Song BPM"


def size_text(beats: float) -> str:
    return str(Fraction(beats))


class SeratoSample:
    # As parts of its window, which can be scaled
    _LOAD = (0.5, 0.33)
    _LOAD_EDGE = (0.305, 0.335)         # the top of that button's frame
    _PAD_X, _PAD_STEP_X, _PAD_Y, _PAD_STEP_Y = 0.030, 0.1222, 0.779, 0.0571

    def __init__(self, client: FLClient, menus: FLMenus, safety: SafetyLayer) -> None:
        self._client, self._menus, self._safety, self._window = client, menus, safety, menus.window

    def _picture(self, name: str) -> Optional[Picture]:
        return self._window.look(name.strip())

    @staticmethod
    def _colour(picture: Picture, x: int, y: int) -> tuple[int, int, int]:
        at = (y * picture.width + x) * 4
        blue, green, red = picture.data[at:at + 3]
        return red, green, blue

    def is_empty(self, picture: Picture) -> bool:
        """Whether it shows its yellow Load Audio File button."""
        top, bottom = (int(p * picture.height) for p in self._LOAD_EDGE)
        found = [self._colour(picture, int(0.42 * picture.width), y) for y in range(top, bottom)]
        return any(red > 90 and red > 2 * blue and green > 1.4 * blue for red, green, blue in found)

    def filled(self, picture: Picture) -> int:
        """How many pads have a slice, which gives them a colour."""
        colours = [self._colour(picture, int((self._PAD_X + i % 8 * self._PAD_STEP_X) * picture.width),
                                int((self._PAD_Y + i // 8 * self._PAD_STEP_Y) * picture.height)) for i in range(PADS)]
        return sum(max(c) - min(c) > 60 for c in colours)

    def load(self, channel: int, name: str, file: Path) -> None:
        """Load a file into one that is still empty. Channels count from 0."""
        self._menus.ready()
        self._client.show_channel(channel, name)
        self._menus.wait(0.5)
        picture = self._picture(name)
        if picture is None:
            raise MenuError(f"{name.strip()}'s window couldn't be seen. Nothing was changed. Make sure FL Studio "
                            "isn't minimized, then try again.")
        if not self.is_empty(picture):
            raise MenuError(f"{name.strip()} already holds a sample. Nothing was changed. Add another {PLUGIN} with "
                            "add_instrument, or load the file in its window.")
        form = self._window.child("TPluginForm", name.strip())
        inside = next((c for c in self._window.children(form.handle) if c.kind.startswith("Qt")), None) if form else None
        if inside is None:
            raise MenuError(f"{name.strip()}'s window isn't the one expected. Nothing was changed.")
        self._window.click(inside.handle, int(self._LOAD[0] * inside.width), int(self._LOAD[1] * inside.height))
        self._menus.fill_dialog(file)

        def loaded() -> bool:
            now = self._picture(name)
            return now is not None and not self.is_empty(now)
        if not self._menus.until(loaded, 30):
            message = self._window.message()
            raise MenuError(f"{PLUGIN} didn't load {file.name}" + (f"; it shows a message ({message})." if message else "."))
        self._menus.wait(1.5)       # it finds the tempo and key

    def tempo(self, channel: int) -> float:
        """The sample's, as Serato Sample found it, in whole beats a minute."""
        params = self._client.get_selected_plugin(track=channel, slot=-1).params
        shown = next((p.display for p in params if p.name.strip() == BPM), "")
        number = re.match(r"\s*(\d+(?:\.\d+)?)", shown)
        if not number or float(number[1]) < 20:
            raise MenuError(f"{PLUGIN} shows no tempo, so it has no sample yet. Load one with chop_sample.")
        return float(number[1])

    def slice(self, channel: int, name: str, beats: float, start: float) -> tuple[Optional[int], str]:
        """One slice of `beats` on each pad, from `start` (0 to 1) in the sample.

        Gives how many pads were filled, if that can be seen, and the tempo it uses."""
        at = {"track": channel, "slot": -1}
        index = {p.name.strip(): p.index for p in self._client.get_selected_plugin(**at).params}
        missing = [n for n in (UP, DOWN, SET, MODE, SEEK, BPM) if n not in index]
        if missing:
            raise MenuError(f"This {PLUGIN} doesn't share {', '.join(missing)}. Nothing was changed. "
                            "Version 2 or newer is needed.")

        def put(what: str, value: float, wait: float = 0.12) -> None:
            self._client.set_params([(index[what], value)], **at)
            self._menus.wait(wait)

        def shows(what: str) -> str:
            return self._client.get_params([index[what]], **at).params[0].display.strip()
        mode = self._safety.set_params([(index[MODE], Choice("Slicer"))], settle=True, **at).results[0]
        if not mode.ok:
            raise MenuError(f"{PLUGIN} couldn't be set to Slicer: {mode.error}")
        for value in (1.0, 0.0):            # wherever these stood, now it is known
            put(UP, value)
        for press in range(len(SIZES) + 1):     # to the smallest
            put(DOWN, float(press % 2 == 0))
        for press in range(SIZES.index(beats)):
            put(UP, float(press % 2 == 0))
        put(SEEK, start, 0.3)
        for value in (1.0, 0.0):
            put(SET, value, 0.3)
        self._menus.wait(0.5)
        self._client.show_channel(channel, name)
        self._menus.wait(0.3)
        picture = self._picture(name)
        return self.filled(picture) if picture else None, shows(BPM)
