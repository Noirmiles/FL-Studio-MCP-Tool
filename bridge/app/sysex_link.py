"""Requests and replies to FL Studio as MIDI SysEx messages.

FL Studio 21 gives scripts no file access, so there the bridge's JSON
travels as text inside SysEx instead, both ways over the one loopMIDI port.
That port repeats everything to everyone listening, so each side also hears
its own messages and tells them apart by `kind`. A separate reply port
doesn't work: on startup FL 21 links the output named like the input.

Message: F0 7D 'F' 'T' kind id(8) index(2) total(2) text... F7
7D is MIDI's "non-commercial" maker id. index and total are 14-bit, high
part first. The text is ASCII JSON, so every byte is a valid data byte.
fl/device_fltune.py holds the other end of this format.
"""
from __future__ import annotations

import queue
import threading
import time
from typing import Optional

HEADER = b"\xf0\x7dFT"
REQUEST, REPLY = 1, 2
CHUNK = 480
_TEXT_AT = len(HEADER) + 1 + 8 + 4


def encode(kind: int, msg_id: str, text: str) -> list[bytes]:
    data, tag = text.encode("ascii"), msg_id.encode("ascii")
    if len(tag) != 8:
        raise ValueError("message id must be 8 characters")
    parts = [data[i:i + CHUNK] for i in range(0, len(data), CHUNK)] or [b""]
    n = len(parts)
    if n >= 1 << 14:
        raise ValueError("message is too long")
    return [
        HEADER + bytes([kind]) + tag + bytes([i >> 7, i & 127, n >> 7, n & 127]) + p + b"\xf7"
        for i, p in enumerate(parts)
    ]


def decode(message: bytes) -> Optional[tuple[int, str, int, int, str]]:
    """(kind, id, index, total, text), or None if it isn't ours."""
    if (len(message) <= _TEXT_AT or not message.startswith(HEADER)
            or message[-1] != 0xF7 or any(b > 127 for b in message[1:-1])):
        return None
    at = len(HEADER)
    a, b, c, d = message[at + 9:at + 13]
    return (message[at], message[at + 1:at + 9].decode("ascii"),
            a << 7 | b, c << 7 | d, message[_TEXT_AT:-1].decode("ascii"))


class SysExLink:
    """One request at a time over a loopMIDI port."""

    def __init__(self, midi, port: str) -> None:
        self._lock = threading.Lock()
        self._inbox: queue.Queue = queue.Queue()
        self._in = midi.open_input(port, self._inbox.put)
        try:
            self._out = midi.open_output(port)
        except OSError:
            self._in.close()
            raise

    def request(self, msg_id: str, text: str, timeout_s: float) -> Optional[str]:
        """The reply's text, or None if it didn't all arrive in time."""
        with self._lock:
            while not self._inbox.empty():      # late replies to earlier requests
                self._inbox.get_nowait()
            for message in encode(REQUEST, msg_id, text):
                self._out.send_long(message)
            parts: dict[int, str] = {}
            deadline = time.monotonic() + timeout_s
            while True:
                left = deadline - time.monotonic()
                if left <= 0:
                    return None
                try:
                    got = decode(self._inbox.get(timeout=left))
                except queue.Empty:
                    return None
                if got is None or got[0] != REPLY or got[1] != msg_id:
                    continue
                _, _, index, total, part = got
                parts[index] = part
                if len(parts) == total:
                    return "".join(parts[i] for i in range(total))

    def close(self) -> None:
        self._out.close()
        self._in.close()
