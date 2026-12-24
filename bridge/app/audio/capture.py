"""WASAPI loopback audio capture for FLTune Support analysis.

Records N seconds of system audio output from the default WASAPI
loopback device: everything playing on the default output, not only FL
Studio.  Output is a 16-bit stereo WAV at the device's own sample rate.

Used by the chat's 'Analyze' button: capture -> analyzer -> structured
JSON -> LLM proposes mix moves.

API:
    capture_loopback(duration_s=8, device_index=None) -> Path
        Records to a temp WAV and returns the path.

Errors raise AudioCaptureError.  Caller is responsible for deleting
the WAV after analysis.
"""
from __future__ import annotations

import os
import tempfile
import wave
from pathlib import Path
from typing import Optional


class AudioCaptureError(Exception):
    """Raised for any failure during WASAPI loopback capture."""


def _default_loopback_device(pyaudio_module):
    """Return the WASAPI loopback default-speakers device info.

    PyAudioWPatch exposes get_default_wasapi_loopback() which finds the
    loopback equivalent of the default output device.  This is the right
    target when the user wants to capture FL Studio's output without
    any explicit routing setup.
    """
    try:
        return pyaudio_module.PyAudio().get_default_wasapi_loopback()
    except Exception as exc:
        raise AudioCaptureError(
            f"Could not find a WASAPI loopback device: {exc}. "
            "Ensure FL Studio is set to use a WASAPI-capable audio device."
        ) from exc


def capture_loopback(
    duration_s: float = 8.0,
    device_index: Optional[int] = None,
    sample_rate: Optional[int] = None,
    channels: int = 2,
    output_path: Optional[Path] = None,
) -> Path:
    """Record `duration_s` seconds of WASAPI loopback audio to a WAV file.

    `sample_rate` defaults to the device's own.

    Returns the WAV path.  If `output_path` is None, writes to a
    temp file in the system temp dir.
    """
    if duration_s <= 0:
        raise AudioCaptureError(f"duration_s must be positive, got {duration_s}")

    try:
        import pyaudiowpatch as pyaudio
    except ImportError as exc:
        raise AudioCaptureError(
            "PyAudioWPatch not installed.  Run: pip install PyAudioWPatch"
        ) from exc

    if output_path is None:
        fd, tmp = tempfile.mkstemp(suffix=".wav", prefix="fltune_capture_")
        os.close(fd)
        output_path = Path(tmp)

    p = pyaudio.PyAudio()
    try:
        if device_index is None:
            info = _default_loopback_device(pyaudio)
            device_index = int(info["index"])
        else:
            info = p.get_device_info_by_index(device_index)
        # Shared-mode WASAPI only opens at the device's own rate.
        if sample_rate is None:
            sample_rate = int(info["defaultSampleRate"])

        chunk = 1024
        try:
            stream = p.open(
                format=pyaudio.paInt16,
                channels=channels,
                rate=sample_rate,
                frames_per_buffer=chunk,
                input=True,
                input_device_index=device_index,
            )
        except Exception as exc:
            raise AudioCaptureError(
                f"Could not open WASAPI loopback stream on device {device_index}: {exc}"
            ) from exc

        frames = bytearray()
        total_frames_target = int(sample_rate * duration_s)
        frames_captured = 0
        try:
            while frames_captured < total_frames_target:
                data = stream.read(chunk, exception_on_overflow=False)
                frames.extend(data)
                frames_captured += chunk
        finally:
            stream.stop_stream()
            stream.close()

        with wave.open(str(output_path), "wb") as wav:
            wav.setnchannels(channels)
            wav.setsampwidth(p.get_sample_size(pyaudio.paInt16))
            wav.setframerate(sample_rate)
            wav.writeframes(bytes(frames))

        return Path(output_path)
    finally:
        p.terminate()


def estimate_capture_duration_safely(duration_s: float) -> float:
    """Clamp the capture duration to a safe range [4, 16]s.  The UI may
    expose a slider in the future; for now we cap to avoid runaway
    captures and stupid-short ones."""
    return max(4.0, min(16.0, duration_s))
