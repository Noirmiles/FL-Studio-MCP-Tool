"""MIDI through macOS' built-in CoreMIDI, with the same functions as midi_out.

The port is one of the Mac's own IAC Driver, which passes on what is sent to it, as
loopMIDI does on Windows.
"""
from __future__ import annotations

import ctypes
import itertools
import platform
import struct
import threading
from functools import lru_cache
from typing import Callable, Iterator

_UTF8 = 0x08000100
_DRIVER = "IAC Driver "
_REF = ctypes.c_uint32          # CoreMIDI's handles
_READ = ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)


@lru_cache(maxsize=1)
def _frameworks():
    """CoreFoundation, CoreMIDI, and this program as a MIDI client."""
    folder = "/System/Library/Frameworks/{0}.framework/{0}"
    cf, cm = (ctypes.CDLL(folder.format(name)) for name in ("CoreFoundation", "CoreMIDI"))
    text, out = ctypes.c_void_p, ctypes.POINTER(_REF)
    cf.CFStringCreateWithCString.restype = text
    cf.CFStringCreateWithCString.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_uint32]
    cf.CFStringGetCString.argtypes = [text, ctypes.c_char_p, ctypes.c_long, ctypes.c_uint32]
    cf.CFStringGetCString.restype = ctypes.c_ubyte
    cf.CFRelease.argtypes = [ctypes.c_void_p]
    for name in ("MIDIGetNumberOfDestinations", "MIDIGetNumberOfSources"):
        getattr(cm, name).restype = ctypes.c_ulong
    for name in ("MIDIGetDestination", "MIDIGetSource"):
        getattr(cm, name).restype, getattr(cm, name).argtypes = _REF, [ctypes.c_ulong]
    cm.MIDIObjectGetStringProperty.argtypes = [_REF, text, ctypes.POINTER(ctypes.c_void_p)]
    cm.MIDIClientCreate.argtypes = [text, ctypes.c_void_p, ctypes.c_void_p, out]
    cm.MIDIOutputPortCreate.argtypes = [_REF, text, out]
    cm.MIDIInputPortCreate.argtypes = [_REF, text, _READ, ctypes.c_void_p, out]
    cm.MIDIPortConnectSource.argtypes = [_REF, _REF, ctypes.c_void_p]
    cm.MIDIPortDispose.argtypes = [_REF]
    cm.MIDISend.argtypes = [_REF, _REF, ctypes.c_char_p]
    client = _REF()
    _check(cm.MIDIClientCreate(cf_text(cf, "FL Tune Support"), None, None, ctypes.byref(client)), "MIDIClientCreate")
    return cf, cm, client


def cf_text(cf, text: str) -> ctypes.c_void_p:
    return ctypes.c_void_p(cf.CFStringCreateWithCString(None, text.encode("utf-8"), _UTF8))


def _check(status: int, what: str) -> None:
    if status:
        raise OSError(f"{what} failed ({status})")


def _endpoints(kind: str) -> list[tuple[str, int]]:
    cf, cm, _ = _frameworks()
    shown = ctypes.c_void_p.in_dll(cm, "kMIDIPropertyDisplayName")
    found = []
    for i in range(getattr(cm, f"MIDIGetNumberOf{kind}s")()):
        endpoint = getattr(cm, f"MIDIGet{kind}")(i)
        value, buffer = ctypes.c_void_p(), ctypes.create_string_buffer(512)
        if cm.MIDIObjectGetStringProperty(endpoint, shown, ctypes.byref(value)) or not value.value:
            continue
        cf.CFStringGetCString(value, buffer, len(buffer), _UTF8)
        cf.CFRelease(value)
        found.append((buffer.value.decode("utf-8", "replace").removeprefix(_DRIVER), endpoint))
    return found


def get_output_names() -> list[str]:
    return [name for name, _ in _endpoints("Destination")]


def get_input_names() -> list[str]:
    return [name for name, _ in _endpoints("Source")]


def _named(kind: str, name: str) -> int:
    for found, endpoint in _endpoints(kind):
        if found == name:
            return endpoint
    raise OSError(f"MIDI port {name!r} not found")


def pack(message: bytes) -> bytes:
    """A MIDIPacketList with one packet, to be sent at once."""
    return struct.pack("<IQH", 1, 0, len(message)) + message + b"\0\0\0"


def unpack(address: int) -> Iterator[bytes]:
    """The messages in a MIDIPacketList in memory."""
    count, at = ctypes.c_uint32.from_address(address).value, address + 4
    for _ in range(count):
        length = ctypes.c_uint16.from_address(at + 8).value
        yield ctypes.string_at(at + 10, length)
        at += 10 + length
        if platform.machine() == "arm64":
            at = at + 3 & ~3


class MidiOut:
    def __init__(self, destination: int) -> None:
        cf, self._cm, client = _frameworks()
        self._destination, self._port = destination, _REF()
        _check(self._cm.MIDIOutputPortCreate(client, cf_text(cf, "out"), ctypes.byref(self._port)), "MIDIOutputPortCreate")

    def send_short(self, status: int, data1: int, data2: int) -> None:
        self.send_long(bytes((status, data1, data2)))

    def send_long(self, message: bytes) -> None:
        if self._port is None:
            raise OSError("the MIDI port is closed")
        _check(self._cm.MIDISend(self._port, self._destination, pack(message)), "MIDISend")

    def close(self) -> None:
        if self._port is not None:
            self._cm.MIDIPortDispose(self._port)
            self._port = None


class Collector:
    """Puts SysEx messages together again that came in several packets."""

    def __init__(self, on_sysex: Callable[[bytes], None]) -> None:
        self._on_sysex, self._partial, self._lock = on_sysex, b"", threading.Lock()

    def add(self, data: bytes) -> None:
        with self._lock:
            done = []
            for byte in data:
                if byte == 0xF0:
                    self._partial = b"\xf0"
                elif self._partial and byte < 0xF8:     # the rest are clock ticks, allowed anywhere
                    self._partial += bytes((byte,))
                    if byte == 0xF7:
                        done.append(self._partial)
                        self._partial = b""
        for message in done:
            self._on_sysex(message)


# macOS may still deliver a message while a port is being closed. So it always gets this one
# function, which is never cleaned up, and the port's number to say who the message is for.
_listening: dict[int, Collector] = {}
_numbers = itertools.count(1)


@_READ
def _receive(packets, number, _source) -> None:
    collector = _listening.get(number)
    if collector is not None:
        for message in unpack(packets):
            collector.add(message)


class MidiIn:
    """Calls `on_sysex(bytes)` on one of macOS' threads for each complete SysEx message."""

    def __init__(self, source: int, on_sysex: Callable[[bytes], None]) -> None:
        cf, self._cm, client = _frameworks()
        self._number, self._port = next(_numbers), _REF()
        _check(self._cm.MIDIInputPortCreate(client, cf_text(cf, "in"), _receive, self._number,
                                            ctypes.byref(self._port)), "MIDIInputPortCreate")
        _listening[self._number] = Collector(on_sysex)
        try:
            _check(self._cm.MIDIPortConnectSource(self._port, source, None), "MIDIPortConnectSource")
        except OSError:
            self.close()
            raise

    def close(self) -> None:
        _listening.pop(self._number, None)
        if self._port is not None:
            self._cm.MIDIPortDispose(self._port)
            self._port = None


def open_output(name: str) -> MidiOut:
    return MidiOut(_named("Destination", name))


def open_input(name: str, on_sysex: Callable[[bytes], None]) -> MidiIn:
    return MidiIn(_named("Source", name), on_sysex)
