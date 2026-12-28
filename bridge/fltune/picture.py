"""Pictures of FL Studio's own windows, for what its scripts can't tell us: which
menu entry is highlighted, and which switches in the export window are on.

Each window is asked to draw itself, so nothing else on the screen is ever seen,
and FL can stay in the background. Pictures are looked at here and thrown away,
except the one the AI app asks for with look_at_fl.
"""
from __future__ import annotations

import ctypes
import struct
import zlib
from ctypes import wintypes
from dataclasses import dataclass
from typing import Optional

_WHOLE_WINDOW = 2


@dataclass(frozen=True)
class Picture:
    width: int
    height: int
    data: bytes         # 4 bytes a pixel: blue, green, red, unused

    def light(self, x: int, y: int) -> int:
        """How light a pixel is, 0 to 255."""
        at = (y * self.width + x) * 4
        return sum(self.data[at:at + 3]) // 3

    def row(self, y: int, left: int, right: int) -> bytes:
        return self.data[(y * self.width + left) * 4:(y * self.width + right) * 4]

    def changed_rows(self, other: "Picture", left: int, right: int) -> Optional[tuple[int, int]]:
        """The first and last row that differ between two pictures of one window."""
        if (self.width, self.height) != (other.width, other.height):
            return None
        rows = [y for y in range(self.height) if self.row(y, left, right) != other.row(y, left, right)]
        return (rows[0], rows[-1]) if rows else None

    def crop(self, left: int, top: int, right: int, bottom: int) -> "Picture":
        left, top = max(0, left), max(0, top)
        right, bottom = min(self.width, right), min(self.height, bottom)
        if right <= left or bottom <= top:
            return self
        return Picture(right - left, bottom - top, b"".join(self.row(y, left, right) for y in range(top, bottom)))

    def png(self, longest: int = 1568) -> bytes:
        """As a PNG file, made smaller if it is larger than an AI can use."""
        import numpy as np
        pixels = np.frombuffer(self.data, np.uint8).reshape(self.height, self.width, 4)[:, :, 2::-1]
        by = -(-max(self.width, self.height) // longest)
        if by > 1:
            high, wide = self.height // by, self.width // by
            pixels = pixels[:high * by, :wide * by].reshape(high, by, wide, by, 3).mean(axis=(1, 3)).astype(np.uint8)
        high, wide = pixels.shape[:2]
        rows = np.concatenate([np.zeros((high, 1), np.uint8), pixels.reshape(high, -1)], axis=1).tobytes()

        def part(kind: bytes, data: bytes) -> bytes:
            return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
        return (b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">2I5B", wide, high, 8, 2, 0, 0, 0))
                + part(b"IDAT", zlib.compress(rows, 6)) + part(b"IEND", b""))


def take(hwnd: int) -> Optional[Picture]:
    user32, gdi32 = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32")
    handle = ctypes.c_void_p
    for call in (user32.GetDC, gdi32.CreateCompatibleDC, gdi32.CreateCompatibleBitmap, gdi32.SelectObject):
        call.restype = handle
    user32.GetDC.argtypes = gdi32.CreateCompatibleDC.argtypes = [handle]
    user32.ReleaseDC.argtypes = gdi32.SelectObject.argtypes = [handle, handle]
    gdi32.CreateCompatibleBitmap.argtypes = [handle, ctypes.c_int, ctypes.c_int]
    gdi32.DeleteDC.argtypes = gdi32.DeleteObject.argtypes = [handle]
    user32.PrintWindow.argtypes = [handle, handle, wintypes.UINT]
    gdi32.GetDIBits.argtypes = [handle, handle, wintypes.UINT, wintypes.UINT, handle, handle, wintypes.UINT]
    rect = wintypes.RECT()
    user32.GetWindowRect.argtypes = [handle, ctypes.POINTER(wintypes.RECT)]
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    width, height = rect.right - rect.left, rect.bottom - rect.top
    if width <= 0 or height <= 0:
        return None
    screen = user32.GetDC(None)
    memory = gdi32.CreateCompatibleDC(screen)
    bitmap = gdi32.CreateCompatibleBitmap(screen, width, height)
    old = gdi32.SelectObject(memory, bitmap)
    try:
        if not user32.PrintWindow(hwnd, memory, _WHOLE_WINDOW):
            return None
        gdi32.SelectObject(memory, old)
        header = ctypes.create_string_buffer(
            struct.pack("<IiiHHIIiiII", 40, width, -height, 1, 32, 0, 0, 0, 0, 0, 0) + bytes(16))
        pixels = ctypes.create_string_buffer(width * height * 4)
        if not gdi32.GetDIBits(memory, bitmap, 0, height, pixels, header, 0):
            return None
        return Picture(width, height, pixels.raw)
    finally:
        gdi32.DeleteObject(bitmap)
        gdi32.DeleteDC(memory)
        user32.ReleaseDC(None, screen)
