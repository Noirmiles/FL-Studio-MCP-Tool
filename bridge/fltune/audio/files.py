"""Opening sound files the user points at."""
from __future__ import annotations

import io
import struct
from pathlib import Path
from typing import Optional

import numpy as np

from fltune.samples import usable

MAX_SECONDS = 600
_MAX_WRAPPED = 200_000_000


def _unwrapped(path: Path) -> Optional[bytes]:
    """The Ogg file inside a WAV, which is how FL Studio ships its own sounds.

    The start of the Ogg file is either in the data or, in some, in the format."""
    if path.suffix.lower() != ".wav" or path.stat().st_size > _MAX_WRAPPED:
        return None
    data = path.read_bytes()
    if data[:4] != b"RIFF" or data[8:12] != b"WAVE":
        return None
    at, start = 12, b""
    while at + 8 <= len(data):
        kind, size = data[at:at + 4], struct.unpack_from("<I", data, at + 4)[0]
        part = data[at + 8:at + 8 + size]
        if kind == b"fmt ":
            if len(part) < 2 or struct.unpack_from("<H", part)[0] >> 8 != 0x67:     # "Og", "Pg", "Qg"
                return None
            start = part[part.index(b"OggS"):] if b"OggS" in part else b""
        elif kind == b"data":
            return start + part if (start + part)[:4] == b"OggS" else None
        at += 8 + size + (size & 1)
    return None


def open_sound(path: Path):
    """A soundfile.SoundFile, to use in a `with`."""
    import soundfile
    wrapped = _unwrapped(path)
    try:
        return soundfile.SoundFile(io.BytesIO(wrapped) if wrapped else str(path))
    except (soundfile.SoundFileError, RuntimeError) as exc:
        raise ValueError(f"{path.name} can't be read as sound. Export it as WAV and try again.") from exc


def sound_file(path: str) -> Path:
    """The file, if it can be measured. Checks what is in it before anything heavy starts."""
    found = usable(path)
    with open_sound(found) as f:
        if f.frames > MAX_SECONDS * f.samplerate:
            raise ValueError(f"{found.name} is longer than {MAX_SECONDS // 60} minutes")
    return found


def read_mono(path: Path, rate: int, start: float = 0.0, seconds: Optional[float] = None) -> np.ndarray:
    import librosa
    with open_sound(path) as f:
        first = round(start * f.samplerate)
        if first >= f.frames:
            raise ValueError(f"{path.name} is only {f.frames / f.samplerate:.1f} seconds long")
        f.seek(first)
        samples = f.read(-1 if seconds is None else round(seconds * f.samplerate), dtype="float32", always_2d=True)
        mono = samples.mean(axis=1)
        return mono if f.samplerate == rate else librosa.resample(mono, orig_sr=f.samplerate, target_sr=rate)
