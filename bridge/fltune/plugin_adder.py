"""Adds plugins to the open FL Studio project.

FL Studio scripts can't load plugins, but they can open FL's plugin picker.
FL only opens it while FL is the active window, so FL comes to the front for
about a second and the user's window then comes back. The typing is posted to
the picker's window, so the mouse and keyboard are left alone.

The picker only searches the plugins in the user's FL folders, and takes the
closest name when nothing fits. So each add puts a copy of the plugin's entry
there under a name nothing else has, and removes it afterwards.

Sounds go the same way: the entry is then a preset for a channel that plays them.
"""
from __future__ import annotations

import ctypes
import logging
import os
import re
import shutil
import time
from contextlib import contextmanager
from ctypes import wintypes
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator, Optional

from fltune.fl_client import FLClient, FLClientError
from fltune.fl_files import AUDIO_CLIP, SAMPLER, sound_preset
from fltune.plugin_library import FOLDERS, INSTRUMENT, Plugin
from fltune.status import process_path

_log = logging.getLogger(__name__)

TEMP_FOLDER = "FL Tune Support (temporary)"
# Two spaces after the name: unique, invisible in the mixer, and plain enough
# for FL 21, whose scripts can't read back a name with a no-break space.
SUFFIX = "  "
EFFECT_SLOTS = 10
PATCHER = "Patcher"
LOADING = "Fruity Wrapper"      # what FL calls a VST that hasn't finished loading
LOAD_TIMEOUT_S = 45.0
NOTHING_HAPPENED_S = 5.0
LATE_S = 2.0            # how much longer to look before trying a second time
SETTLE_S = 3.0          # FL shows placeholder names for a moment while a plugin loads
_FL_EXES = ("fl64.exe", "fl.exe")


class PluginAddError(Exception):
    """Says what went wrong and what is in the project now."""


@dataclass(frozen=True)
class Added:
    plugin_name: str            # as FL reports it
    track: Optional[int] = None
    slot: Optional[int] = None  # counted from 0
    channel: Optional[int] = None


class PickerWindow:
    """FL Studio's windows, found by class name."""

    _MAIN, _PICKER = "TFruityLoopsMainForm", "TPlugListForm"
    _MESSAGES = ("TMsgForm", "#32770")      # FL's own, and dialogs opened by plugins
    _WM_KEYDOWN, _WM_KEYUP, _WM_CHAR = 0x100, 0x101, 0x102
    ENTER, ESCAPE, BACKSPACE = 13, 27, 8

    def __init__(self) -> None:
        self._user32 = u = ctypes.WinDLL("user32")
        self._callback = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        u.EnumWindows.argtypes = [self._callback, wintypes.LPARAM]
        u.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        u.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        u.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
        u.IsWindowVisible.argtypes = [wintypes.HWND]
        u.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
        u.GetForegroundWindow.restype = wintypes.HWND
        u.SetForegroundWindow.argtypes = [wintypes.HWND]
        u.BringWindowToTop.argtypes = [wintypes.HWND]
        u.SetFocus.argtypes = [wintypes.HWND]
        u.AttachThreadInput.argtypes = [wintypes.DWORD, wintypes.DWORD, wintypes.BOOL]

    def _find(self, class_name: str) -> Optional[int]:
        found: list[int] = []

        def check(hwnd, _):
            buf = ctypes.create_unicode_buffer(64)
            self._user32.GetClassNameW(hwnd, buf, 64)
            if buf.value == class_name and self._user32.IsWindowVisible(hwnd):
                if self._is_fl(hwnd):
                    found.append(hwnd)
            return True

        self._user32.EnumWindows(self._callback(check), 0)
        return found[0] if found else None

    def is_open(self) -> bool:
        return self._find(self._PICKER) is not None

    @contextmanager
    def in_front(self) -> Iterator[None]:
        """Make FL Studio the active window, then give the user theirs back."""
        main, before = self._find(self._MAIN), self._user32.GetForegroundWindow()
        if main is None or self._is_fl(before):
            yield
            return
        self._activate(main)
        try:
            yield
        finally:
            # Not if the user has already moved on to another window.
            if before and self._is_fl(self._user32.GetForegroundWindow()):
                self._activate(before)

    def _pid(self, hwnd: Optional[int]) -> int:
        pid = wintypes.DWORD()
        self._user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        return pid.value

    def _is_fl(self, hwnd: Optional[int]) -> bool:
        return os.path.basename(process_path(self._pid(hwnd)) or "").lower() in _FL_EXES

    def _activate(self, hwnd: int) -> None:
        u = self._user32
        u.SetForegroundWindow(hwnd)
        time.sleep(0.1)
        now = u.GetForegroundWindow()
        if now == hwnd:
            return
        # Windows only lets the active program hand over; join its input first.
        theirs = u.GetWindowThreadProcessId(now, None)
        ours = ctypes.WinDLL("kernel32").GetCurrentThreadId()
        u.AttachThreadInput(ours, theirs, True)
        try:
            u.BringWindowToTop(hwnd)
            u.SetForegroundWindow(hwnd)
        finally:
            u.AttachThreadInput(ours, theirs, False)
        time.sleep(0.1)

    def start_clean(self) -> None:
        """Keep the user's typing out of the picker, and remove what already got in.

        FL has to be in front while the picker is open, so whatever the user types in a
        game or a document goes there. Without the keyboard focus, only what we post does."""
        hwnd = self._find(self._PICKER)
        if hwnd is None:
            return
        u = self._user32
        theirs, ours = u.GetWindowThreadProcessId(hwnd, None), ctypes.WinDLL("kernel32").GetCurrentThreadId()
        if u.AttachThreadInput(ours, theirs, True):
            try:
                u.SetFocus(None)
            finally:
                u.AttachThreadInput(ours, theirs, False)
        for _ in range(40):
            u.PostMessageW(hwnd, self._WM_CHAR, self.BACKSPACE, 1)

    def message(self) -> Optional[str]:
        """The title of a message FL or a plugin is waiting on, if there is one."""
        hwnd = next(filter(None, map(self._find, self._MESSAGES)), None)
        if hwnd is None:
            return None
        buf = ctypes.create_unicode_buffer(200)
        self._user32.GetWindowTextW(hwnd, buf, 200)
        return buf.value or "message"

    def type(self, text: str) -> None:
        hwnd = self._find(self._PICKER)
        for ch in text if hwnd else "":
            self._user32.PostMessageW(hwnd, self._WM_CHAR, ord(ch), 1)
            time.sleep(0.01)

    def press(self, key: int) -> None:
        hwnd = self._find(self._PICKER)
        if hwnd:
            self._user32.PostMessageW(hwnd, self._WM_KEYDOWN, key, 1)
            self._user32.PostMessageW(hwnd, self._WM_KEYUP, key, 1 | 0b11 << 30)


def clean_up(folder: Path, wait_s: float = 3.0) -> None:
    """Remove our own entries, including any left by a crash.

    FL can hold the file for a moment after loading it. Never raises: the
    plugin is already in the project, and the next add tries again."""
    end = time.monotonic() + wait_s
    for path in folder.glob("*.fst"):
        while True:
            try:
                path.unlink(missing_ok=True)
                break
            except OSError as exc:
                if time.monotonic() > end:
                    _log.warning("Could not remove %s: %s", path, exc)
                    break
                time.sleep(0.05)
    try:
        folder.rmdir()
    except OSError:
        pass        # gone already, or something else is in it


@contextmanager
def temporary_entry(database: Path, plugin: Plugin, preset: Optional[bytes] = None) -> Iterator[str]:
    """List the plugin (or this preset) under a unique name for a moment; gives that name."""
    folder = database / FOLDERS[plugin.kind] / TEMP_FOLDER
    name = plugin.name + SUFFIX
    clean_up(folder)
    try:
        try:
            folder.mkdir(parents=True, exist_ok=True)
            if preset is None:
                shutil.copyfile(plugin.path, folder / f"{name}.fst")
            else:
                (folder / f"{name}.fst").write_bytes(preset)
        except OSError as exc:
            raise PluginAddError(f"Couldn't prepare FL Studio's plugin list: {exc}. "
                                 "Nothing was added.") from exc
        yield name
    finally:
        clean_up(folder)


class PluginAdder:
    def __init__(self, client: FLClient, database: Path, window: Optional[PickerWindow] = None,
                 load_timeout_s: float = LOAD_TIMEOUT_S, pace: float = 1.0) -> None:
        self._client, self._database = client, database
        self._window = window if window is not None else PickerWindow()
        self._load_timeout = load_timeout_s
        self._pace = pace       # tests run with short waits

    def add_effect(self, plugin: Plugin, track: int, preset: Optional[bytes] = None) -> Added:
        before = {(e.track, e.slot): e for e in self._client.get_all_plugins()}
        if sum(t == track for t, _ in before) >= EFFECT_SLOTS:
            raise PluginAddError(f"Track {track} already has {EFFECT_SLOTS} effects, the most FL "
                                 "Studio allows. Nothing was added.")

        def new_effects():
            return [e for e in self._client.get_all_plugins()
                    if (e.track, e.slot) not in before
                    or before[e.track, e.slot].plugin_name != e.plugin_name]

        def right(e) -> bool:
            # FL puts its VFX plugins inside Patcher, as they only work there.
            shown = PATCHER if plugin.name.startswith("VFX ") else plugin.name
            return e.track == track and e.shown_name.strip() == shown

        for effect in self._pick(plugin, track, new_effects, right, preset):
            where = f"track {effect.track} slot {effect.slot + 1}"
            if effect.plugin_name == LOADING:
                raise PluginAddError(f"FL Studio couldn't finish loading {plugin.name}. Look at FL "
                                     f"Studio for a message, then delete the empty plugin on {where}.")
            if right(effect):
                return Added(effect.plugin_name, track=track, slot=effect.slot)
            state = "It is still on."
            try:
                self._client.set_effect_enabled(effect.track, effect.slot, False, effect.plugin_name)
                state = "It was switched off."
            except FLClientError:
                pass
            raise PluginAddError(f"FL Studio added {effect.plugin_name} on {where} instead of "
                                 f"{plugin.name} on track {track}. {state} Delete it in the mixer.")
        raise PluginAddError(self._nothing(plugin))

    def add_instrument(self, plugin: Plugin, preset: Optional[bytes] = None) -> Added:
        before = self._client.get_channels()

        def new_channels():
            now = self._client.get_channels()
            return now[len(before):]

        def right(c) -> bool:       # FL calls a second one "FLEX #2"
            return re.sub(r"\s*#\d+$", "", c.name).strip() == plugin.name

        for channel in self._pick(plugin, None, new_channels, right, preset):
            index = channel.index
            if channel.plugin_name == LOADING:
                raise PluginAddError(f"FL Studio couldn't finish loading {plugin.name}. Look at FL "
                                     f"Studio for a message, then delete channel {index + 1}.")
            if right(channel):
                return Added(channel.plugin_name, channel=index)
            raise PluginAddError(f"FL Studio added {channel.plugin_name or channel.name} to the channel "
                                 f"rack instead of {plugin.name}. Delete channel {index + 1}.")
        raise PluginAddError(self._nothing(plugin))

    def _nothing(self, plugin: Plugin) -> str:
        message = self._window.message()
        why = (f"FL Studio is showing a message ({message}). Close it" if message else
               "Make sure FL Studio isn't minimized or showing a message")
        return f"FL Studio didn't add {plugin.name}. Nothing was changed. {why}, then try again."

    def add_sound(self, sound: Path, clip: bool = False) -> Added:
        """Add a channel that plays a file: a sampler, or an audio clip for the playlist.

        FL then only shows channels of that kind, which the caller has to undo."""
        # The name is typed into the picker, so keep to what any keyboard has.
        name = re.sub(r"[^ -~]|#", "", sound.stem).strip()[:40].strip() or "Sound"
        entry = Plugin(name, INSTRUMENT, "", (), sound, False)
        before = self._client.count_channels()

        def new_channels():
            now = self._client.get_channels()
            return now[-1:] if self._client.count_channels() > before and now else []

        def right(c) -> bool:
            return re.sub(r"\s*#\d+$", "", c.name).strip() == name

        for channel in self._pick(entry, None, new_channels, right, sound_preset(sound, AUDIO_CLIP if clip else SAMPLER)):
            if right(channel):
                return Added("", channel=before)        # new channels go to the end of the rack
            raise PluginAddError(f"FL Studio added {channel.plugin_name or channel.name} instead of {name}. "
                                 "Delete the last channel in the rack.")
        raise PluginAddError(self._nothing(entry))

    def add_preset(self, preset: Path, kind: str, track: Optional[int] = None) -> Added:
        """Add the plugin a preset file was saved from, with that preset. `track` for an effect."""
        name = re.sub(r"[^ -~]|#", "", preset.stem).strip()[:40].strip() or "Preset"
        try:
            data = preset.read_bytes()
        except OSError as exc:
            raise PluginAddError(f"The preset file couldn't be read: {exc}. Nothing was added.") from exc
        entry = Plugin(name, kind, "", (), preset, False)
        if track is not None:
            return self.add_effect(entry, track, data)
        return self.add_instrument(entry, data)

    def _pick(self, plugin: Plugin, track: Optional[int], look, right, preset: Optional[bytes] = None) -> list:
        """Choose the plugin in the picker and wait. Gives what `look` finds,
        as soon as it is `right` or has had time to become so."""
        message = self._window.message()
        if message:
            raise PluginAddError(f"FL Studio is showing a message ({message}). Nothing was added. "
                                 "Close it first.")
        # A picker that is still closing would swallow the name.
        if not self._until(lambda: not self._window.is_open(), 3):
            raise PluginAddError("FL Studio's plugin picker is already open. Nothing was added. "
                                 "Close it first.")
        found = self._try(plugin, track, look, right, preset)
        # About one time in a hundred FL takes the name and then does nothing. Try once more,
        # but only if it is sure that nothing came of it.
        if not found and not self._window.message() and not self._window.is_open():
            if not self._nothing_comes(look):
                return self._wait(look, right)
            if self._window.message() or self._window.is_open():
                return found
            _log.info("%s didn't load, trying once more", plugin.name)
            found = self._try(plugin, track, look, right, preset)
            if len(found) > 1:
                raise PluginAddError(f"FL Studio was slow, so {plugin.name} was added {len(found)} times. "
                                     "Delete the ones you don't need.")
        return found

    def _nothing_comes(self, look) -> bool:
        """True if FL goes on answering that nothing was added."""
        end = time.monotonic() + LATE_S * self._pace
        while time.monotonic() < end:
            try:
                if look():
                    return False
            except FLClientError:       # busy, so it may be loading after all
                return False
            time.sleep(0.15 * self._pace)
        return True

    def _try(self, plugin: Plugin, track: Optional[int], look, right, preset: Optional[bytes]) -> list:
        with temporary_entry(self._database, plugin, preset) as name:
            with self._window.in_front():
                self._open(track)
                if not self._until(self._window.is_open, 4):
                    raise PluginAddError(self._nothing(plugin))
                time.sleep(0.15 * self._pace)
                self._window.start_clean()
                self._window.type(name)
                time.sleep(0.25 * self._pace)
                # The first time after FL starts, it finds the name before it selects it,
                # and ignores Enter until then.
                for _ in range(5):
                    self._window.press(PickerWindow.ENTER)
                    if self._until(lambda: not self._window.is_open(), 1):
                        break
            return self._wait(look, right)

    def _open(self, track: Optional[int]) -> None:
        if track is None:
            self._client.open_picker()
            return
        # A plugin window can take the focus back, and the effect would then
        # land on that plugin's track. The script refuses until it is right.
        for _ in range(20):
            self._client.focus_mixer(track)
            time.sleep(0.2 * self._pace)
            try:
                self._client.open_picker(track)
                return
            except FLClientError as exc:
                if "mixer not focused" not in str(exc):
                    raise
        raise PluginAddError("FL Studio's mixer couldn't be brought to the front. Nothing was added. "
                             "Make sure FL Studio isn't minimized or showing a message.")

    def _wait(self, look, right) -> list:
        start = time.monotonic()
        appeared = None
        found: list = []
        while time.monotonic() - start < self._load_timeout:
            time.sleep(0.15 * self._pace)
            try:
                found = look()
            except FLClientError:
                continue        # FL doesn't answer while it loads a big plugin
            loading = any(f.plugin_name == LOADING for f in found)
            if found and not loading:
                appeared = appeared or time.monotonic()
                if all(right(f) for f in found) or time.monotonic() - appeared > SETTLE_S * self._pace:
                    break
            if self._window.message():
                break           # "There was a problem opening the plugin"
            if not found and time.monotonic() - start > NOTHING_HAPPENED_S * self._pace:
                break
        for _ in range(3):      # the first Escape can just clear the name
            if not self._window.is_open():
                break
            self._window.press(PickerWindow.ESCAPE)
            time.sleep(0.3 * self._pace)
        return found

    def _until(self, ready, seconds: float) -> bool:
        end = time.monotonic() + seconds * self._pace
        while not ready():
            if time.monotonic() > end:
                return False
            time.sleep(0.03)
        return True
