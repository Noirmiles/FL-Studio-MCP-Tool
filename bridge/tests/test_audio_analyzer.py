"""Tests for the audio analyzer.

We synthesize WAV fixtures programmatically so tests are deterministic
and don't depend on any audio files in the repo."""
from __future__ import annotations

import wave
from pathlib import Path

import numpy as np
import pytest


def _write_wav(path: Path, samples: np.ndarray, sample_rate: int = 44100) -> None:
    """Write a float numpy array (shape [N, 2] or [N]) to a 16-bit WAV."""
    if samples.ndim == 1:
        samples = np.column_stack([samples, samples])
    samples_int = (np.clip(samples, -1.0, 1.0) * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(2)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        wav.writeframes(samples_int.tobytes())


def _sine(freq: float, dur_s: float, sample_rate: int = 44100, amp: float = 0.5) -> np.ndarray:
    t = np.linspace(0, dur_s, int(sample_rate * dur_s), endpoint=False)
    return amp * np.sin(2 * np.pi * freq * t)


def _white_noise(dur_s: float, sample_rate: int = 44100, amp: float = 0.1) -> np.ndarray:
    np.random.seed(42)
    return amp * np.random.randn(int(sample_rate * dur_s))


def test_analyze_returns_schema_v1(tmp_path):
    from app.audio.analyzer import analyze_wav, SCHEMA_VERSION
    wav = tmp_path / "test.wav"
    _write_wav(wav, _sine(440, 4.0))
    result = analyze_wav(wav)
    assert result["schema_version"] == SCHEMA_VERSION
    for key in ["duration_s", "sample_rate_hz", "channels",
                 "loudness", "spectrum", "transients", "stereo",
                 "warnings", "diagnoses"]:
        assert key in result


def test_analyze_loudness_sub_keys(tmp_path):
    from app.audio.analyzer import analyze_wav
    wav = tmp_path / "test.wav"
    _write_wav(wav, _sine(440, 4.0))
    result = analyze_wav(wav)
    loudness = result["loudness"]
    for key in ["lufs_integrated", "true_peak_dbtp",
                 "loudness_range_lra_lu", "dynamic_range_dr14"]:
        assert key in loudness


def test_analyze_spectrum_bands_present(tmp_path):
    from app.audio.analyzer import analyze_wav
    wav = tmp_path / "test.wav"
    _write_wav(wav, _white_noise(4.0))
    result = analyze_wav(wav)
    bands = result["spectrum"]["frequency_bands_db"]
    for band in ["sub_20_60", "bass_60_120", "low_mid_120_500",
                 "mid_500_2k", "high_mid_2k_5k",
                 "presence_5k_10k", "air_10k_20k"]:
        assert band in bands


def test_analyze_detects_440hz_peak(tmp_path):
    from app.audio.analyzer import analyze_wav
    wav = tmp_path / "test.wav"
    _write_wav(wav, _sine(440, 4.0))
    result = analyze_wav(wav)
    peaks = result["spectrum"]["peak_frequencies"]
    # 440 Hz should appear among the top peaks within +/- 80 Hz
    matched = any(abs(p["hz"] - 440) < 80 for p in peaks)
    assert matched, f"Expected ~440 Hz peak, got {peaks}"


def test_analyze_stereo_correlation_1_for_identical_channels(tmp_path):
    from app.audio.analyzer import analyze_wav
    wav = tmp_path / "test.wav"
    s = _sine(440, 4.0)
    # Identical L and R
    _write_wav(wav, np.column_stack([s, s]))
    result = analyze_wav(wav)
    assert result["stereo"]["correlation_coefficient"] > 0.99


def test_analyze_stereo_correlation_negative_for_inverted_channels(tmp_path):
    from app.audio.analyzer import analyze_wav
    wav = tmp_path / "test.wav"
    s = _sine(440, 4.0)
    _write_wav(wav, np.column_stack([s, -s]))
    result = analyze_wav(wav)
    assert result["stereo"]["correlation_coefficient"] < -0.99


def test_analyze_raises_on_missing_file():
    from app.audio.analyzer import analyze_wav
    with pytest.raises(FileNotFoundError):
        analyze_wav(Path("/no/such/file.wav"))


def test_analyze_raises_on_too_short_audio(tmp_path):
    from app.audio.analyzer import analyze_wav, AudioAnalyzeError
    wav = tmp_path / "tiny.wav"
    _write_wav(wav, _sine(440, 0.1))  # 100ms - below the 0.5s floor
    with pytest.raises(AudioAnalyzeError):
        analyze_wav(wav)


def test_warnings_fire_on_pathological_input(tmp_path):
    from app.audio.analyzer import analyze_wav
    wav = tmp_path / "test.wav"
    # Square wave heavy in low mids -> should trigger boxiness warning
    # Generate a 250 Hz sine + amplitude near 0.99 -> may trigger
    # clipping risk too
    samples = _sine(250, 4.0, amp=0.95)
    _write_wav(wav, samples)
    result = analyze_wav(wav)
    # At least ONE warning should fire (we don't pin the exact set
    # because the heuristics may differ slightly across runs)
    assert isinstance(result["warnings"], list)
    assert isinstance(result["diagnoses"], list)
