"""Tests for the WASAPI loopback capture module.

Real capture is hardware-dependent (no audio device in CI / pytest), so
we mock pyaudiowpatch entirely and verify the contract:
  - duration_s validation
  - output WAV format (sample rate, channels, bit depth)
  - error paths surface as AudioCaptureError
  - default device discovery
"""
from __future__ import annotations

import sys
import wave
from unittest.mock import MagicMock, patch

import pytest


def _install_fake_pyaudiowpatch():
    """Inject a fake pyaudiowpatch module into sys.modules.  Returns the
    MagicMock so the test can verify call shapes."""
    fake = MagicMock()
    fake.paInt16 = 8  # PyAudio's paInt16 constant value (don't rely on this; just any int)
    fake_pyaudio_instance = MagicMock()
    fake_pyaudio_instance.get_default_wasapi_loopback.return_value = {
        "index": 7,
        "name": "Speakers (Loopback)",
        "maxInputChannels": 2,
        "defaultSampleRate": 48000.0,
    }
    fake_pyaudio_instance.get_device_info_by_index.return_value = {"defaultSampleRate": 48000.0}
    fake_pyaudio_instance.get_sample_size.return_value = 2  # 16-bit = 2 bytes
    fake_stream = MagicMock()
    # Return a fixed chunk of bytes on each read; the capture loop runs
    # for duration_s * sample_rate / chunk iterations.
    fake_stream.read.return_value = b"\x00\x00" * 1024 * 2  # 1024 frames * 2 ch * 2 bytes
    fake_pyaudio_instance.open.return_value = fake_stream
    fake.PyAudio = MagicMock(return_value=fake_pyaudio_instance)
    sys.modules["pyaudiowpatch"] = fake
    return fake, fake_pyaudio_instance, fake_stream


def _uninstall_fake_pyaudiowpatch():
    sys.modules.pop("pyaudiowpatch", None)


@pytest.fixture
def fake_pyaudio():
    """Install the fake before the test, remove after."""
    fake, instance, stream = _install_fake_pyaudiowpatch()
    yield fake, instance, stream
    _uninstall_fake_pyaudiowpatch()


def test_capture_writes_wav_with_expected_format(fake_pyaudio, tmp_path):
    from app.audio.capture import capture_loopback
    out = tmp_path / "test.wav"
    capture_loopback(duration_s=4.0, output_path=out)
    assert out.exists()
    with wave.open(str(out), "rb") as wav:
        assert wav.getnchannels() == 2
        assert wav.getsampwidth() == 2
        assert wav.getframerate() == 48000   # the device's own rate


def test_capture_uses_default_loopback_device_when_unspecified(fake_pyaudio):
    fake, instance, _ = fake_pyaudio
    from app.audio.capture import capture_loopback
    capture_loopback(duration_s=4.0)
    instance.get_default_wasapi_loopback.assert_called_once()


def test_capture_uses_explicit_device_index_when_given(fake_pyaudio):
    _, instance, _ = fake_pyaudio
    from app.audio.capture import capture_loopback
    capture_loopback(duration_s=4.0, device_index=12)
    # When index is explicit, it should NOT discover the default.
    instance.get_default_wasapi_loopback.assert_not_called()
    args, kwargs = instance.open.call_args
    assert kwargs["input_device_index"] == 12


def test_capture_rejects_zero_or_negative_duration():
    from app.audio.capture import capture_loopback, AudioCaptureError
    with pytest.raises(AudioCaptureError):
        capture_loopback(duration_s=0)
    with pytest.raises(AudioCaptureError):
        capture_loopback(duration_s=-3)


def test_capture_raises_when_pyaudiowpatch_missing():
    """If PyAudioWPatch isn't installed, surface a useful error."""
    from app.audio.capture import capture_loopback, AudioCaptureError
    _uninstall_fake_pyaudiowpatch()
    # Also block actual import
    real = sys.modules.pop("pyaudiowpatch", None)
    sys.modules["pyaudiowpatch"] = None  # makes import return None / raise
    # Force ImportError on the next import attempt:
    with patch.dict(sys.modules, {"pyaudiowpatch": None}):
        with pytest.raises(AudioCaptureError) as exc:
            capture_loopback(duration_s=4.0)
        assert "PyAudioWPatch" in str(exc.value) or "not installed" in str(exc.value).lower()
    if real is not None:
        sys.modules["pyaudiowpatch"] = real


def test_estimate_capture_duration_safely():
    from app.audio.capture import estimate_capture_duration_safely
    assert estimate_capture_duration_safely(0.5) == 4.0
    assert estimate_capture_duration_safely(8.0) == 8.0
    assert estimate_capture_duration_safely(20.0) == 16.0
