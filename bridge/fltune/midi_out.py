"""MIDI input and output through Windows' built-in winmm API.

Covers just what the bridge needs: a short "wake up" message, and SysEx both
ways for FL Studio 21. Replaces mido + python-rtmidi, which has no prebuilt wheel for newer Pythons and
would make every installer need a C++ compiler.
"""
from __future__ import annotations

import ctypes
import sys
import threading
import time
from ctypes import wintypes
from typing import Callable

_CALLBACK_NULL = 0
_CALLBACK_EVENT = 0x50000
_MHDR_DONE = 1
_SEND_TIMEOUT_S = 2.0
_IN_BUFFERS = 64
_IN_BUFFER_SIZE = 1024


class _MidiHdr(ctypes.Structure):
    _fields_ = [
        ("lpData", ctypes.c_void_p),
        ("dwBufferLength", wintypes.DWORD),
        ("dwBytesRecorded", wintypes.DWORD),
        ("dwUser", ctypes.c_size_t),
        ("dwFlags", wintypes.DWORD),
        ("lpNext", ctypes.c_void_p),
        ("reserved", ctypes.c_size_t),
        ("dwOffset", wintypes.DWORD),
        ("dwReserved", ctypes.c_size_t * 8),
    ]


class _MidiInCaps(ctypes.Structure):
    _fields_ = [
        ("wMid", wintypes.WORD),
        ("wPid", wintypes.WORD),
        ("vDriverVersion", wintypes.UINT),
        ("szPname", wintypes.WCHAR * 32),
        ("dwSupport", wintypes.DWORD),
    ]


class _MidiOutCaps(ctypes.Structure):
    _fields_ = [
        ("wMid", wintypes.WORD),
        ("wPid", wintypes.WORD),
        ("vDriverVersion", wintypes.UINT),
        ("szPname", wintypes.WCHAR * 32),
        ("wTechnology", wintypes.WORD),
        ("wVoices", wintypes.WORD),
        ("wNotes", wintypes.WORD),
        ("wChannelMask", wintypes.WORD),
        ("dwSupport", wintypes.DWORD),
    ]


def _winmm():
    if sys.platform != "win32":
        raise OSError("MIDI output is only supported on Windows")
    lib = ctypes.WinDLL("winmm")
    lib.midiOutGetDevCapsW.argtypes = [
        ctypes.c_size_t, ctypes.POINTER(_MidiOutCaps), wintypes.UINT]
    lib.midiOutOpen.argtypes = [
        ctypes.POINTER(ctypes.c_void_p), wintypes.UINT,
        ctypes.c_size_t, ctypes.c_size_t, wintypes.DWORD]
    lib.midiOutShortMsg.argtypes = [ctypes.c_void_p, wintypes.DWORD]
    lib.midiOutClose.argtypes = [ctypes.c_void_p]
    lib.midiOutReset.argtypes = [ctypes.c_void_p]
    lib.midiInGetDevCapsW.argtypes = [
        ctypes.c_size_t, ctypes.POINTER(_MidiInCaps), wintypes.UINT]
    lib.midiInOpen.argtypes = [
        ctypes.POINTER(ctypes.c_void_p), wintypes.UINT,
        ctypes.c_size_t, ctypes.c_size_t, wintypes.DWORD]
    for name in ("midiInStart", "midiInReset", "midiInClose"):
        getattr(lib, name).argtypes = [ctypes.c_void_p]
    for name in ("midiOutPrepareHeader", "midiOutUnprepareHeader", "midiOutLongMsg",
                 "midiInPrepareHeader", "midiInUnprepareHeader", "midiInAddBuffer"):
        getattr(lib, name).argtypes = [
            ctypes.c_void_p, ctypes.POINTER(_MidiHdr), wintypes.UINT]
    return lib


def pack_short(status: int, data1: int, data2: int) -> int:
    """MIDI bytes in the order midiOutShortMsg wants them."""
    if not (0x80 <= status <= 0xFF and 0 <= data1 <= 0x7F and 0 <= data2 <= 0x7F):
        raise ValueError(f"not a MIDI message: {status}, {data1}, {data2}")
    return status | (data1 << 8) | (data2 << 16)


def _check(err: int, what: str) -> None:
    if err:
        raise OSError(f"{what} failed (MMRESULT {err})")


def _header(size: int, data: bytes = b"") -> tuple[_MidiHdr, ctypes.Array]:
    buf = ctypes.create_string_buffer(data, size)
    hdr = _MidiHdr(lpData=ctypes.addressof(buf), dwBufferLength=size)
    return hdr, buf      # the caller keeps buf alive


def get_input_names() -> list[str]:
    lib = _winmm()
    names = []
    for i in range(lib.midiInGetNumDevs()):
        caps = _MidiInCaps()
        failed = lib.midiInGetDevCapsW(i, ctypes.byref(caps), ctypes.sizeof(caps))
        names.append("" if failed else caps.szPname)
    return names


def get_output_names() -> list[str]:
    lib = _winmm()
    names = []
    for i in range(lib.midiOutGetNumDevs()):
        caps = _MidiOutCaps()
        failed = lib.midiOutGetDevCapsW(i, ctypes.byref(caps), ctypes.sizeof(caps))
        names.append("" if failed else caps.szPname)   # keep index == device id
    return names


class MidiOut:
    def __init__(self, lib, handle: ctypes.c_void_p) -> None:
        self._lib = lib
        self._handle = handle

    def send_short(self, status: int, data1: int, data2: int) -> None:
        _check(self._lib.midiOutShortMsg(self._handle, pack_short(status, data1, data2)),
               "midiOutShortMsg")

    def send_long(self, message: bytes) -> None:
        """Send one complete SysEx message (F0 ... F7) and wait until it is out."""
        size = ctypes.sizeof(_MidiHdr)
        hdr, _buf = _header(len(message), message)
        ref = ctypes.byref(hdr)
        _check(self._lib.midiOutPrepareHeader(self._handle, ref, size), "midiOutPrepareHeader")
        try:
            _check(self._lib.midiOutLongMsg(self._handle, ref, size), "midiOutLongMsg")
            deadline = time.monotonic() + _SEND_TIMEOUT_S
            while not hdr.dwFlags & _MHDR_DONE:
                if time.monotonic() > deadline:
                    self._lib.midiOutReset(self._handle)     # hands the buffer back
                    raise OSError("MIDI message was not accepted in time")
                time.sleep(0.0005)
        finally:
            self._lib.midiOutUnprepareHeader(self._handle, ref, size)

    def close(self) -> None:
        if self._handle is not None:
            self._lib.midiOutClose(self._handle)
            self._handle = None


def open_output(name: str) -> MidiOut:
    names = get_output_names()
    if name not in names:
        raise OSError(f"MIDI output {name!r} not found")
    lib = _winmm()
    handle = ctypes.c_void_p()
    err = lib.midiOutOpen(ctypes.byref(handle), names.index(name), 0, 0, _CALLBACK_NULL)
    if err:
        raise OSError(f"midiOutOpen({name!r}) failed (MMRESULT {err})")
    return MidiOut(lib, handle)


class MidiIn:
    """Calls `on_sysex(bytes)` on a helper thread for each complete SysEx message."""

    def __init__(self, lib, device: int, on_sysex: Callable[[bytes], None]) -> None:
        self._lib = lib
        self._on_sysex = on_sysex
        self._kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        self._kernel.CreateEventW.restype = ctypes.c_void_p
        self._kernel.CreateEventW.argtypes = [
            ctypes.c_void_p, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR]
        self._kernel.WaitForSingleObject.argtypes = [ctypes.c_void_p, wintypes.DWORD]
        self._kernel.CloseHandle.argtypes = [ctypes.c_void_p]
        self._event = self._kernel.CreateEventW(None, False, False, None)
        self._handle = ctypes.c_void_p()
        self._closing = False
        self._partial = b""
        try:
            _check(lib.midiInOpen(ctypes.byref(self._handle), device, self._event, 0,
                                  _CALLBACK_EVENT), "midiInOpen")
        except OSError:
            self._kernel.CloseHandle(self._event)
            raise
        self._buffers = [_header(_IN_BUFFER_SIZE) for _ in range(_IN_BUFFERS)]
        size = ctypes.sizeof(_MidiHdr)
        for hdr, _ in self._buffers:
            _check(lib.midiInPrepareHeader(self._handle, ctypes.byref(hdr), size),
                   "midiInPrepareHeader")
            _check(lib.midiInAddBuffer(self._handle, ctypes.byref(hdr), size), "midiInAddBuffer")
        self._thread = threading.Thread(target=self._run, name="fltune-midi-in", daemon=True)
        self._thread.start()
        _check(lib.midiInStart(self._handle), "midiInStart")

    def _run(self) -> None:
        # Windows fills the buffers in the order they were queued.
        at, size = 0, ctypes.sizeof(_MidiHdr)
        while not self._closing:
            self._kernel.WaitForSingleObject(self._event, 100)
            while not self._closing and self._buffers[at][0].dwFlags & _MHDR_DONE:
                hdr, buf = self._buffers[at]
                data = buf.raw[:hdr.dwBytesRecorded]
                hdr.dwBytesRecorded = 0
                self._lib.midiInAddBuffer(self._handle, ctypes.byref(hdr), size)
                at = (at + 1) % len(self._buffers)
                self._collect(data)

    def _collect(self, data: bytes) -> None:
        """A long message may be spread over several buffers."""
        self._partial = data if data[:1] == b"\xf0" else self._partial + data
        if self._partial[:1] == b"\xf0" and self._partial[-1:] == b"\xf7":
            message, self._partial = self._partial, b""
            self._on_sysex(message)

    def close(self) -> None:
        if self._closing:
            return
        self._closing = True
        self._thread.join(timeout=2)
        self._lib.midiInReset(self._handle)
        for hdr, _ in self._buffers:
            self._lib.midiInUnprepareHeader(self._handle, ctypes.byref(hdr), ctypes.sizeof(hdr))
        self._lib.midiInClose(self._handle)
        self._kernel.CloseHandle(self._event)


def open_input(name: str, on_sysex: Callable[[bytes], None]) -> MidiIn:
    names = get_input_names()
    if name not in names:
        raise OSError(f"MIDI input {name!r} not found")
    return MidiIn(_winmm(), names.index(name), on_sysex)
