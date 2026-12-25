"""Two small file types FL Studio reads, written from scratch: a channel preset
that points at a sound file, and the curve of an automation clip.

Neither format is documented. What is here was read off files FL Studio 21 and
2026 write themselves, and tested in both.
"""
from __future__ import annotations

import struct
from dataclasses import dataclass
from pathlib import Path

SAMPLER, AUDIO_CLIP = 0, 4          # channel types
_MADE_BY = b"20.8.3.2304\0"         # from version 12 on, FL reads names as Unicode
_CURVE = struct.Struct("<ddfI")
_CURVE_KIND = (4, 3)                # version, and "automation" rather than "envelope"
_CURVE_END = struct.pack("<I", 1) + b"\xff" * 16 + struct.pack("<4I", 128, 128, 0, 128)
HOLD = 2                            # keep the last value, then jump


def _event(number: int, value: bytes) -> bytes:
    if number < 192:
        return bytes([number]) + value
    size, prefix = len(value), b""
    while True:
        prefix += bytes([size & 127 | (128 if size > 127 else 0)])
        size >>= 7
        if not size:
            return bytes([number]) + prefix + value


def sound_preset(sound: Path, kind: int) -> bytes:
    """A channel that plays this file, as a sampler or as an audio clip."""
    body = b"".join(_event(number, value) for number, value in (
        (199, _MADE_BY), (28, b"\x03"), (64, b"\0\0"), (21, bytes([kind])), (0, b"\x01"), (20, b"\0"),
        (196, (str(sound) + "\0").encode("utf-16-le"))))
    return b"FLhd" + struct.pack("<IHHH", 6, 0x20, 1, 96) + b"FLdt" + struct.pack("<I", len(body)) + body


@dataclass(frozen=True)
class Point:
    beat: float             # from the start of the clip
    value: float            # 0 to 1
    curve: float = 0.0      # -1 to 1: how the line that ends here bends
    hold: bool = False      # stay at the last value until here, then jump


def curve_file(points: list[Point]) -> bytes:
    out, last = struct.pack("<3I", *_CURVE_KIND, len(points)), 0.0
    for p in points:
        out += _CURVE.pack(p.beat - last, p.value, p.curve, HOLD if p.hold else 0)
        last = p.beat
    return out + _CURVE_END


def read_curve(data: bytes) -> list[Point]:
    try:
        version, _, count = struct.unpack_from("<3I", data)
        if version != _CURVE_KIND[0] or not 0 < count < 100_000:
            raise ValueError("this version of FL Studio stores automation in a way that isn't known yet")
        points, beat = [], 0.0
        for i in range(count):
            step, value, curve, shape = _CURVE.unpack_from(data, 12 + i * _CURVE.size)
            beat += step
            points.append(Point(beat, value, curve, shape & 0xFF == HOLD))
        return points
    except struct.error as exc:
        raise ValueError("FL Studio's automation file is incomplete") from exc
