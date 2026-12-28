"""The setup checks behind the status window. No window code in here.

Each check says what is wrong and, where possible, names an action that fixes
it. Nothing here changes the FL Studio project.
"""
from __future__ import annotations

import ctypes
import os
import re
import sys
from ctypes import wintypes
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from fltune import my_notes
from fltune.fl_client import FLClient, FLClientError
from fltune.plugin_library import EFFECT, INSTRUMENT, PluginLibrary, database_dir

OK, BAD, WAIT = "ok", "bad", "wait"     # green, red, grey
SCRIPT_NAME = "device_fltune.py"
_FOLDER_LINE = '\nINSTALLED_IN = ""\n'
SERVER_EXES = ("fl-studio-mcp-tool.exe", "fltune-mcp.exe")
FL_EXES = ("fl64.exe", "fl.exe")
FIRST_FL_WITH_FILES = 24    # older versions answer over MIDI and need port numbers


@dataclass(frozen=True)
class Check:
    title: str
    state: str
    detail: str
    button: str = ""
    action: str = ""


def bundled_script() -> Optional[Path]:
    """The FL Studio script that came with this copy, if there is one."""
    path = Path(__file__).resolve().parent / "fl" / SCRIPT_NAME
    return path if path.is_file() else None


def script_version(path: Path) -> Optional[int]:
    try:
        found = re.search(r"^SCRIPT_VERSION = (\d+)", path.read_text(encoding="utf-8"), re.M)
    except (OSError, UnicodeDecodeError):
        return None
    return int(found[1]) if found else 0


def install_script(bridge_dir: Path) -> None:
    source = bundled_script()
    if source is None:
        raise OSError("This copy doesn't include the FL Studio script. Install the tool again.")
    if not bridge_dir.parent.is_dir():
        raise OSError("FL Studio's settings folder wasn't found. Open FL Studio once, "
                      "close it, and try again.")
    bridge_dir.mkdir(exist_ok=True)
    script = source.read_text(encoding="utf-8")
    if script.count(_FOLDER_LINE) != 1:
        raise OSError("The FL Studio script in this copy is damaged. Install the tool again.")
    script = script.replace(_FOLDER_LINE, f"\nINSTALLED_IN = {ascii(str(bridge_dir))}\n")
    (bridge_dir / SCRIPT_NAME).write_text(script, encoding="utf-8")


def update_script(bridge_dir: Path) -> bool:
    """Install the script if it is missing or older than ours. Never replaces a newer one."""
    source = bundled_script()
    installed = script_version(bridge_dir / SCRIPT_NAME)
    if source is None or (installed is not None and installed >= (script_version(source) or 0)):
        return False
    install_script(bridge_dir)
    return True


def fl_name(major: Optional[int]) -> str:
    if not major:
        return "FL Studio"
    return f"FL Studio {2000 + major if major >= FIRST_FL_WITH_FILES else major}"


class System:
    """What the checks need to know about this PC."""

    def processes(self) -> dict[str, int]:
        """Running programs: lower-case file name -> process id."""
        return _processes()

    def fl_major(self, pid: int) -> Optional[int]:
        path = process_path(pid)
        return file_major(path) if path else None

    def loopmidi_exe(self) -> Optional[Path]:
        for var in ("ProgramFiles(x86)", "ProgramFiles"):
            path = Path(os.environ.get(var, "")) / "Tobias Erichsen" / "loopMIDI" / "loopMIDI.exe"
            if path.is_file():
                return path
        return None


class Checker:
    def __init__(self, client: Optional[FLClient] = None, system: Optional[System] = None) -> None:
        # Short timeout: a healthy FL Studio answers in well under a second.
        self.client = client if client is not None else FLClient(timeout_s=2.0)
        self.system = system if system is not None else System()
        self.library = PluginLibrary(database_dir(self.client.bridge_dir))

    def run(self) -> list[Check]:
        running = self.system.processes()
        port = self._port("loopmidi.exe" in running)
        script = self._script()
        fl, ports = self._fl(running, port.state == OK, script.state == OK)
        return [self._loopmidi(running), port, script, fl, ports, self._plugins(), self._research(),
                self._ai(running, fl.state == OK)]

    def close(self) -> None:
        self.client.close()

    def _loopmidi(self, running: dict) -> Check:
        title = "loopMIDI"
        if "loopmidi.exe" in running:
            return Check(title, OK, "Running")
        if self.system.loopmidi_exe():
            return Check(title, BAD, "Installed, but not running", "Open", "open_loopmidi")
        return Check(title, BAD, "Not installed", "Download", "get_loopmidi")

    def _port(self, loopmidi_running: bool) -> Check:
        title = "FLTune-Midi port"
        if self.client.wake_port():
            return Check(title, OK, "Found")
        self.client.close()     # don't keep a handle to a port that is gone
        if not loopmidi_running:
            return Check(title, WAIT, "Waiting for loopMIDI")
        return Check(title, BAD, "Missing. Add it in loopMIDI.", "Show me how", "help_port")

    def _script(self) -> Check:
        title = "FL Studio script"
        source = bundled_script()
        installed = script_version(self.client.bridge_dir / SCRIPT_NAME)
        if installed is None:
            if source:
                return Check(title, BAD, "Not installed", "Install", "install_script")
            return Check(title, BAD, "Not installed", "Show me how", "help_install")
        if source and installed < (script_version(source) or 0):
            return Check(title, BAD, "An older version is installed", "Update", "install_script")
        return Check(title, OK, "Installed, up to date")

    def _fl(self, running: dict, port_ok: bool, script_ok: bool) -> tuple[Check, Check]:
        title, ports_title = "FL Studio", "FL 21 port numbers"
        pid = next((running[exe] for exe in FL_EXES if exe in running), None)
        if pid is None:
            self.client.close()     # it may come back as another version
            return (Check(title, BAD, "Not open. Start FL Studio."),
                    Check(ports_title, WAIT, "Waiting for FL Studio"))
        major = self.system.fl_major(pid)
        name = fl_name(major)
        old = major is not None and major < FIRST_FL_WITH_FILES
        ports = Check(ports_title, WAIT, "Waiting for FL Studio" if old else f"Not needed for {name}")
        if not (port_ok and script_ok):
            missing = "the port" if not port_ok else "the script"
            return Check(title, WAIT, f"{name} is open, waiting for {missing}"), ports
        try:
            info = self.client.get_info()
        except (FLClientError, OSError) as exc:
            if "unknown op" in str(exc):
                return self._restart(title, name), ports
            if old:
                ports = Check(ports_title, BAD, "The input and output need the same number",
                              "Show me how", "help_fl21")
            return Check(title, BAD, f"{name} is open, but not answering",
                         "Show me how", "help_fl"), ports
        source = bundled_script()
        if source and info.get("script_version") != script_version(source):
            return self._restart(title, name), ports
        if self.client.over_midi:
            ports = Check(ports_title, OK, "Set correctly")
        return Check(title, OK, f"{name} is answering"), ports

    def _plugins(self) -> Check:
        title = "Your plugins"
        if not self.library.plugins():
            return Check(title, WAIT, "No list yet. Open FL Studio once.")
        counts = [(len(self.library.families(k)), k) for k in (EFFECT, INSTRUMENT)]
        detail = ", ".join(f"{n} {kind}{'' if n == 1 else 's'}" for n, kind in counts)
        return Check(title, OK, detail, "See list", "show_plugins")

    @staticmethod
    def _research() -> Check:
        title = "Your research"
        notes, places, gone = my_notes.count()
        if gone:
            return Check(title, WAIT, "An imported folder isn't there anymore", "See list", "show_research")
        if not notes:
            return Check(title, WAIT, "Optional. Add notes of your own.", "Import", "show_research")
        return Check(title, OK, f"{notes} note{'' if notes == 1 else 's'} in {places} folder{'' if places == 1 else 's'}",
                     "See list", "show_research")

    @staticmethod
    def _restart(title: str, name: str) -> Check:
        return Check(title, BAD, f"Restart {name} to load the new script")

    def _ai(self, running: dict, fl_ok: bool) -> Check:
        title = "AI app"
        if any(exe in running for exe in SERVER_EXES):
            return Check(title, OK, "Connected")
        if not fl_ok:
            return Check(title, WAIT, "Waiting for FL Studio")
        return Check(title, WAIT, "None connected yet", "Show me how", "help_ai")


def summary(checks: list[Check]) -> str:
    bad = sum(c.state == BAD for c in checks)
    if bad:
        return f"{bad} thing{'s' if bad > 1 else ''} to fix"
    return "Ready to mix" if checks[-1].state == OK else "Ready. Now open your AI app."


# --- Windows -------------------------------------------------------------

class _ProcessEntry(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD),
        ("th32ProcessID", wintypes.DWORD), ("th32DefaultHeapID", ctypes.c_size_t),
        ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD),
        ("th32ParentProcessID", wintypes.DWORD), ("pcPriClassBase", wintypes.LONG),
        ("dwFlags", wintypes.DWORD), ("szExeFile", wintypes.WCHAR * 260),
    ]


def _kernel32():
    lib = ctypes.WinDLL("kernel32", use_last_error=True)
    lib.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
    lib.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    for name in ("Process32FirstW", "Process32NextW"):
        getattr(lib, name).argtypes = [ctypes.c_void_p, ctypes.POINTER(_ProcessEntry)]
    lib.OpenProcess.restype = ctypes.c_void_p
    lib.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    lib.QueryFullProcessImageNameW.argtypes = [
        ctypes.c_void_p, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
    lib.CloseHandle.argtypes = [ctypes.c_void_p]
    return lib


def _processes() -> dict[str, int]:
    lib = _kernel32()
    snapshot = lib.CreateToolhelp32Snapshot(2, 0)       # 2 = processes
    if snapshot in (None, ctypes.c_void_p(-1).value):
        return {}
    try:
        entry = _ProcessEntry(dwSize=ctypes.sizeof(_ProcessEntry))
        found: dict[str, int] = {}
        more = lib.Process32FirstW(snapshot, ctypes.byref(entry))
        while more:
            found.setdefault(entry.szExeFile.lower(), entry.th32ProcessID)
            more = lib.Process32NextW(snapshot, ctypes.byref(entry))
        return found
    finally:
        lib.CloseHandle(snapshot)


def process_path(pid: int) -> Optional[str]:
    lib = _kernel32()
    handle = lib.OpenProcess(0x1000, False, pid)        # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        return None
    try:
        size = wintypes.DWORD(32768)
        buf = ctypes.create_unicode_buffer(size.value)
        ok = lib.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size))
        return buf.value if ok else None
    finally:
        lib.CloseHandle(handle)


class _UnicodeString(ctypes.Structure):
    _fields_ = [("Length", wintypes.USHORT), ("MaximumLength", wintypes.USHORT), ("Buffer", ctypes.c_void_p)]


def process_command_line(pid: int) -> str:
    """What a program was started with, or "" if Windows won't say."""
    lib = _kernel32()
    handle = lib.OpenProcess(0x1000, False, pid)        # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        return ""
    try:
        query = ctypes.WinDLL("ntdll").NtQueryInformationProcess
        query.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, wintypes.ULONG, ctypes.c_void_p]
        buf = ctypes.create_string_buffer(70000)
        if query(handle, 60, buf, len(buf), None) != 0:     # ProcessCommandLineInformation
            return ""
        text = _UnicodeString.from_buffer(buf)
        return ctypes.wstring_at(text.Buffer, text.Length // 2) if text.Buffer else ""
    finally:
        lib.CloseHandle(handle)


def file_major(path: str) -> Optional[int]:
    """The first number of a program's file version."""
    lib = ctypes.WinDLL("version")
    lib.VerQueryValueW.argtypes = [
        ctypes.c_void_p, wintypes.LPCWSTR, ctypes.POINTER(ctypes.c_void_p),
        ctypes.POINTER(wintypes.UINT)]
    size = lib.GetFileVersionInfoSizeW(path, None)
    if not size:
        return None
    data = ctypes.create_string_buffer(size)
    value, length = ctypes.c_void_p(), wintypes.UINT()
    if (not lib.GetFileVersionInfoW(path, 0, size, data)
            or not lib.VerQueryValueW(data, "\\", ctypes.byref(value), ctypes.byref(length))
            or length.value < 12):
        return None
    # VS_FIXEDFILEINFO: the third number holds major and minor, 16 bits each.
    return ctypes.cast(value, ctypes.POINTER(wintypes.DWORD))[2] >> 16
