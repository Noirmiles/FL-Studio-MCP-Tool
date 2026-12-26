"""Things FL Studio only offers in its menus: deleting a plugin, cloning a
channel, choosing a sidechain input.

Clicks and keys are posted straight to FL's own windows, so FL can stay in the
background and the user's mouse and keyboard are left alone. Each action checks
afterwards, through FL's scripting, that it did what was asked.
"""
from __future__ import annotations

import ctypes
import time
from ctypes import wintypes
from pathlib import Path
from typing import Callable, NamedTuple, Optional

from fltune import picture
from fltune.fl_client import FLClient, FLClientError
from fltune.piano_roll import RollWindow
from fltune.status import process_command_line

LIMITER = "Fruity Limiter"


class MenuError(Exception):
    """Says what went wrong and what is in the project now."""


class Child(NamedTuple):
    handle: int
    kind: str
    title: str
    left: int
    top: int
    right: int
    bottom: int

    @property
    def width(self) -> int:
        return self.right - self.left

    @property
    def height(self) -> int:
        return self.bottom - self.top


class FLWindow(RollWindow):
    """FL Studio's windows, and clicks posted to them."""

    _MOVE, _LEFT, _RIGHT, _SHIFTS = 0x200, (0x201, 0x202, 1), (0x204, 0x205, 2), {"ctrl": 8, "": 0}
    HOME, UP = 0x24, 0x26

    def __init__(self) -> None:
        super().__init__()
        u = self._user32
        u.EnumChildWindows.argtypes = [wintypes.HWND, self._callback, wintypes.LPARAM]
        u.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]

    def project_title(self) -> str:
        return self._title(self._find(self._MAIN))

    def command_line(self) -> str:
        hwnd = self._find(self._MAIN)
        return process_command_line(self._pid(hwnd)) if hwnd else ""

    def _title(self, hwnd: Optional[int]) -> str:
        buf = ctypes.create_unicode_buffer(300)
        if hwnd:
            self._user32.GetWindowTextW(hwnd, buf, 300)
        return buf.value

    def children(self, parent: Optional[int] = None) -> list[Child]:
        """The visible windows inside FL Studio, or inside one of them."""
        found: list[Child] = []

        def check(hwnd, _):
            if self._user32.IsWindowVisible(hwnd):
                kind, rect = ctypes.create_unicode_buffer(64), wintypes.RECT()
                self._user32.GetClassNameW(hwnd, kind, 64)
                self._user32.GetWindowRect(hwnd, ctypes.byref(rect))
                found.append(Child(hwnd, kind.value, self._title(hwnd), rect.left, rect.top, rect.right, rect.bottom))
            return True

        parent = parent or self._find(self._MAIN)
        if parent:
            self._user32.EnumChildWindows(parent, self._callback(check), 0)
        return found

    def child(self, kind: str, title: str = "", parent: Optional[int] = None) -> Optional[Child]:
        return next((c for c in self.children(parent) if c.kind == kind and title in c.title), None)

    def _mouse(self, hwnd: int, message: int, x: int, y: int, keys: int = 0) -> None:
        self._user32.PostMessageW(hwnd, message, keys, (y & 0xFFFF) << 16 | x & 0xFFFF)
        time.sleep(0.05)

    def hover(self, hwnd: int, x: int, y: int) -> None:
        self._user32.PostMessageW(hwnd, self._MOVE, 0, (y & 0xFFFF) << 16 | x & 0xFFFF)
        time.sleep(0.005)

    def click(self, hwnd: int, x: int, y: int) -> None:
        self.drag(hwnd, x, x, y)

    def right_click(self, hwnd: int, x: int, y: int) -> None:
        down, up, held = self._RIGHT
        self._mouse(hwnd, self._MOVE, x, y)
        self._mouse(hwnd, down, x, y, held)
        self._mouse(hwnd, up, x, y)

    def drag(self, hwnd: int, x: int, to_x: int, y: int, shift: str = "", to_y: Optional[int] = None) -> None:
        """Press at `x`, let go at `to_x`. FL only follows a posted drag's first
        move, so there is just one."""
        to_y = y if to_y is None else to_y
        down, up, held = self._LEFT
        keys = self._SHIFTS[shift]
        self._mouse(hwnd, self._MOVE, x, y)
        self._mouse(hwnd, down, x, y, held | keys)
        if (to_x, to_y) != (x, y):
            self._mouse(hwnd, self._MOVE, to_x, to_y, held | keys)
        self._mouse(hwnd, up, to_x, to_y, keys)

    def menu_keys(self, *keys: int) -> None:
        for key in keys:
            self.press_menu(key)
            time.sleep(0.05)

    def answer_ok(self) -> bool:
        """Press OK in FL's own question box, if one is open."""
        hwnd = self._find("TMsgForm")
        if hwnd is None:
            return False
        self._user32.PostMessageW(hwnd, self._WM_KEYDOWN, ord("O"), 1)
        self._user32.PostMessageW(hwnd, self._WM_CHAR, ord("o"), 1)
        self._user32.PostMessageW(hwnd, self._WM_KEYUP, ord("O"), 1 | 0b11 << 30)
        return True


    # --- Windows' own file dialog -----------------------------------------

    _FILE_DIALOG, _SAVE_NAME, _OPEN_NAME, _OK = "#32770", 1001, 1148, 1
    _SELECT, _REPLACE, _GET_TEXT, _PRESS = 0xB1, 0xC2, 0x0D, 0xF5

    def form(self, kind: str) -> Optional[int]:
        """One of FL's separate windows, by class name."""
        return self._find(kind)

    def picture(self, hwnd: int) -> Optional[picture.Picture]:
        return picture.take(hwnd)

    def menu_picture(self) -> Optional[picture.Picture]:
        hwnd = self._find(self._MENU)
        return picture.take(hwnd) if hwnd else None

    def click_inside(self, hwnd: int, x: int, y: int) -> None:
        """Click a place in a window, on whatever part of it is there."""
        rect = wintypes.RECT()
        self._user32.GetWindowRect(hwnd, ctypes.byref(rect))
        sx, sy = rect.left + x, rect.top + y
        parts = [c for c in self.children(hwnd) if c.left <= sx < c.right and c.top <= sy < c.bottom]
        part = min(parts, key=lambda c: c.width * c.height, default=None)
        if part is None:
            self.click(hwnd, x, y)
        else:
            self.click(part.handle, sx - part.left, sy - part.top)

    def close_form(self, hwnd: int) -> None:
        self._user32.PostMessageW(hwnd, self._WM_CLOSE, 0, 0)

    def file_dialog(self) -> bool:
        return self._name_box() is not None

    def _name_box(self) -> Optional[int]:
        dialog = self._find(self._FILE_DIALOG)
        for c in self.children(dialog) if dialog else ():
            if c.kind == "Edit" and self._user32.GetDlgCtrlID(c.handle) in (self._SAVE_NAME, self._OPEN_NAME):
                return c.handle
        return None

    def _send(self, hwnd: int, message: int, number: int, value: object) -> None:
        send = self._user32.SendMessageTimeoutW
        send.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, ctypes.c_void_p, wintypes.UINT, wintypes.UINT,
                         ctypes.c_void_p]
        send(hwnd, message, number, value, 2, 2000, None)

    def choose_file(self, path: Path) -> bool:
        """Fill in the open file dialog and press its button. False if the name didn't arrive."""
        box = self._name_box()
        dialog = self._find(self._FILE_DIALOG)
        if box is None or dialog is None:
            return False
        name = ctypes.create_unicode_buffer(str(path))
        self._send(box, self._SELECT, 0, ctypes.c_void_p(-1))
        self._send(box, self._REPLACE, 1, ctypes.cast(name, ctypes.c_void_p))   # like typing, so the dialog notices
        now = ctypes.create_unicode_buffer(600)
        self._send(box, self._GET_TEXT, 600, ctypes.cast(now, ctypes.c_void_p))
        if now.value != str(path):
            return False
        time.sleep(0.1)
        for c in self.children(dialog):
            if c.kind == "Button" and self._user32.GetDlgCtrlID(c.handle) == self._OK:
                self._user32.PostMessageW(c.handle, self._PRESS, 0, 0)
                return True
        return False

    def cancel_dialog(self) -> None:
        dialog = self._find(self._FILE_DIALOG)
        if dialog:
            self.close_form(dialog)


class FLMenus:
    # Where things are inside FL's windows, in pixels
    _CHANNEL_BUTTON_X, _FIRST_ROW, _ROW_STEP = 145, 26, 12
    _LIMITER_SIZE, _SIDECHAIN_AT = (626, 300), (364, 282)
    _FILE, _TOOLS = 15, 248             # in the main menu
    _FILTER_X = 140                     # in the channel rack's title
    _MENU_ROW = 19

    def __init__(self, client: FLClient, window: Optional[FLWindow] = None, pace: float = 1.0) -> None:
        self._client = client
        self.window = window if window is not None else FLWindow()
        self._pace = pace       # tests run with short waits

    # --- helpers shared with the playlist --------------------------------

    def wait(self, seconds: float) -> None:
        time.sleep(seconds * self._pace)

    def until(self, ready: Callable[[], object], seconds: float) -> bool:
        end = time.monotonic() + seconds * self._pace
        while not ready():
            if time.monotonic() > end:
                return False
            time.sleep(0.03)
        return True

    def ready(self) -> None:
        """Refuse while FL waits for an answer; close a menu that was left open."""
        message = self.window.message()
        if message:
            raise MenuError(f"FL Studio is showing a message ({message}). Nothing was changed. Close it first.")
        self.close_menu()

    def close_menu(self) -> None:
        for _ in range(5):
            if not self.window.menu_open():
                return
            self.window.press_menu(FLWindow.ESCAPE)
            self.wait(0.1)

    def choose(self, *keys: int) -> None:
        """Wait for a menu that was just opened, then walk it with these keys."""
        if not self.until(self.window.menu_open, 3):
            raise MenuError("FL Studio's menu didn't open. Nothing was changed. "
                            "Make sure FL Studio isn't minimized, then try again.")
        self.wait(0.15)
        self.window.menu_keys(*keys)
        if self.window.menu_open():     # a letter only one entry has needs no Enter
            self.window.menu_keys(FLWindow.ENTER)

    def _confirmed(self, done: Callable[[], bool]) -> bool:
        """Answer FL's "about to be deleted" question if it asks, and wait."""
        answered = False

        def look() -> bool:
            nonlocal answered
            if not answered:
                answered = self.window.answer_ok()
            try:
                return done()
            except FLClientError:
                return False    # FL doesn't answer while its question is open
        return self.until(look, 5)

    # --- the main menu ---------------------------------------------------

    def _main_menu(self, x: int) -> None:
        self.ready()
        bar = self.window.child("TNewMenu")
        if bar is None:
            raise MenuError("FL Studio's main menu couldn't be found. Nothing was changed. "
                            "Make sure FL Studio isn't minimized, then try again.")
        self.window.click(bar.handle, x, bar.height // 2)
        if not self.until(self.window.menu_open, 3):
            raise MenuError("FL Studio's menu didn't open. Nothing was changed. "
                            "Make sure FL Studio isn't minimized, then try again.")
        self.wait(0.3)

    def last_tweaked(self, letter: str) -> None:
        """Use an entry of Tools > Last tweaked, by its underlined letter.

        FL 2026 has more entries in columns, and the letter L does something else
        there. So walk up until the highlight is seen on the last but one entry of
        the first column, which is Last tweaked in every version so far."""
        self._main_menu(self._TOOLS)
        plain = self.window.menu_picture()
        for _ in range(45 if plain else 0):
            self.window.menu_keys(FLWindow.UP)
            now = self.window.menu_picture()
            lit = now.changed_rows(plain, 4, 14) if now else None
            if lit and self._MENU_ROW <= plain.height - lit[1] <= self._MENU_ROW * 1.6:
                self.window.menu_keys(FLWindow.RIGHT)
                self.wait(0.3)
                self.window.menu_keys(ord(letter))
                self.until(lambda: not self.window.menu_open(), 1)
                self.close_menu()
                return
        self.close_menu()
        raise MenuError("Last tweaked couldn't be found in FL Studio's Tools menu. Nothing was changed.")

    def export_as_wave(self) -> None:
        """Open File > Export > Wave file, and wait for its file dialog."""
        self._main_menu(self._FILE)
        self.window.menu_keys(ord("E"))
        self.wait(0.3)
        self.window.menu_keys(ord("W"))
        self.fill_dialog(None)

    def fill_dialog(self, path: Optional[Path]) -> None:
        """Wait for a file dialog, then choose this file in it."""
        if not self.until(self.window.file_dialog, 6):
            self.close_menu()
            raise MenuError("FL Studio's file window didn't open. Nothing was changed.")
        self.wait(0.4)
        if path is None:
            return
        if not self.window.choose_file(path) or not self.until(lambda: not self.window.file_dialog(), 5):
            self.window.cancel_dialog()
            raise MenuError("FL Studio's file window didn't take the file name.")

    def show_all_channels(self) -> None:
        """Set the channel rack's filter to All. FL changes it when it adds an audio or automation clip,
        and then hides the other channels from scripts too."""
        if len(self._client.get_channels()) == self._client.count_channels():
            return
        self.ready()
        self._client.show_window("channel_rack")
        self.wait(0.2)
        rack = self.window.child("TStepSeqForm")
        title = self.window.child("TNewCaption", parent=rack.handle) if rack else None
        if title is not None:
            self.window.click(title.handle, self._FILTER_X, title.height // 2)
            self.choose(FLWindow.HOME)
            if self.until(lambda: len(self._client.get_channels()) == self._client.count_channels(), 2):
                return
        self.close_menu()
        raise MenuError("Some channels are hidden by the filter at the top of FL Studio's channel rack. Set it to All.")

    # --- effects ---------------------------------------------------------

    def _open_effect(self, track: int, slot: int, name: str) -> None:
        self.ready()
        self._client.focus_plugin(track, slot, name)
        self.wait(0.3)

    def remove_effect(self, track: int, slot: int, name: str) -> None:
        """Delete an effect. Slots count from 0."""
        before = self._client.get_track_chain(track)
        self._open_effect(track, slot, name)
        self._client.open_menu("plugin", track, slot)
        self.choose(FLWindow.DOWN, FLWindow.DOWN)       # Replace, Delete...
        left = [(e.slot, e.plugin_name) for e in before if e.slot != slot]

        def now() -> list:
            return [(e.slot, e.plugin_name) for e in self._client.get_track_chain(track)]
        if self._confirmed(lambda: now() == left):
            return
        self.close_menu()
        if now() == [(e.slot, e.plugin_name) for e in before]:
            raise MenuError(f"FL Studio didn't delete {name}. Nothing was changed.")
        raise MenuError(f"Track {track} isn't as expected after deleting {name}. Check it in FL Studio, "
                        "and press Ctrl+Z there if something is missing.")

    def set_sidechain(self, track: int, slot: int, source: int) -> int:
        """Make a Fruity Limiter listen to a mixer track that is sent to its own.

        Gives the number its Sidechain box should now show."""
        sources = [t.idx for t in self._client.get_all_tracks()
                   if any(r.dst == track for r in self._client.get_routing(t.idx))]
        if source not in sources:
            raise MenuError(f"Track {source} isn't sent to track {track}.")
        number = sources.index(source) + 1
        self._open_effect(track, slot, LIMITER)
        form = self.window.child("TPluginForm", LIMITER)       # the one in front comes first
        panel = self.window.child("TWPControlForm", parent=form.handle) if form else None
        if panel is None:
            raise MenuError("Fruity Limiter's window couldn't be found. If it is detached, turn off Detached in its menu.")
        x = self._SIDECHAIN_AT[0] * panel.width // self._LIMITER_SIZE[0]
        y = self._SIDECHAIN_AT[1] * panel.height // self._LIMITER_SIZE[1]
        self.window.right_click(panel.handle, x, y)
        # The menu opens on the current choice, so start from the top: "(none)".
        self.choose(FLWindow.HOME, *[FLWindow.DOWN] * number)
        if not self.until(lambda: not self.window.menu_open(), 2):
            self.close_menu()
            raise MenuError("Fruity Limiter's sidechain menu didn't take the choice.")
        return number

    # --- channels --------------------------------------------------------

    def _channel_menu(self, channel: int, name: str) -> None:
        """Open the menu of a channel (counted from 0) by its button in the rack."""
        self.ready()
        names = [c.name for c in self._client.get_channels()]
        other = next((i for i in range(len(names)) if i != channel), None)
        self._client.show_window("channel_rack")
        self.wait(0.2)
        rack = self.window.child("TStepSeqForm")
        panels = [c for c in self.window.children(rack.handle) if c.kind == "TVectorPanel"] if rack else []
        if not panels:
            raise MenuError("FL Studio's channel rack couldn't be found. Nothing was changed.")
        panel = max(panels, key=lambda c: c.width * c.height)
        opened: set[int] = set()
        found = None
        # Clicking a channel's button selects it, which shows whose row it is.
        rows = range(self._FIRST_ROW, max(panel.height, self._FIRST_ROW + 1), self._ROW_STEP)
        guess = self._FIRST_ROW + channel * 31
        for y in sorted(rows, key=lambda y: abs(y - guess)):
            if other is not None:
                self._client.select_channel(other, names[other])
            self.window.click(panel.handle, self._CHANNEL_BUTTON_X, y)
            self.wait(0.1)
            selected = self._client.selected_channels()
            opened.update(selected)
            if selected == [channel]:
                found = y
                break
        for index in opened:
            self._client.close_editor(index)
        if found is None:
            raise MenuError(f"{name.strip()} isn't visible in FL Studio's channel rack. Nothing was changed. "
                            "Set the rack's filter to All and make it taller, then try again.")
        self._client.show_window("channel_rack")
        self.wait(0.1)
        self.window.right_click(panel.handle, self._CHANNEL_BUTTON_X, found)

    def remove_channel(self, channel: int, name: str) -> None:
        before = [c.name for c in self._client.get_channels()]
        self._channel_menu(channel, name)
        self.choose(ord("D"))                           # Delete... has this letter to itself
        left = before[:channel] + before[channel + 1:]
        if self._confirmed(lambda: [c.name for c in self._client.get_channels()] == left):
            return
        self.close_menu()
        raise MenuError(f"FL Studio didn't delete {name.strip()}. Check the channel rack before trying again.")

    def clone_channel(self, channel: int, name: str) -> int:
        """Copy a channel with all its settings, but no notes. Gives the copy's place, from 0."""
        before = [c.name for c in self._client.get_channels()]
        self._channel_menu(channel, name)
        # Change color, Change icon, Cut itself, Clone. Not by way of Delete: as the
        # only entry with its letter, that one is carried out at once.
        self.choose(*[ord("C")] * 4)
        now: list[str] = []

        def cloned() -> bool:
            nonlocal now
            now = [c.name for c in self._client.get_channels()]
            return len(now) == len(before) + 1
        if not self._confirmed(cloned):
            self.close_menu()
            raise MenuError(f"FL Studio didn't clone {name.strip()}. Check the channel rack before trying again.")
        return next((i for i, (a, b) in enumerate(zip(now, before)) if a != b), len(before))
