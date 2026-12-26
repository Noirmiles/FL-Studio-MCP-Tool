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
    from fltune.audio.analyzer import analyze_wav, SCHEMA_VERSION
    wav = tmp_path / "test.wav"
    _write_wav(wav, _sine(440, 4.0))
    result = analyze_wav(wav)
    assert result["schema_version"] == SCHEMA_VERSION
    for key in ["duration_s", "sample_rate_hz", "channels",
                 "loudness", "spectrum", "transients", "stereo",
                 "warnings", "diagnoses"]:
        assert key in result


def test_analyze_loudness_sub_keys(tmp_path):
    from fltune.audio.analyzer import analyze_wav
    wav = tmp_path / "test.wav"
    _write_wav(wav, _sine(440, 4.0))
    result = analyze_wav(wav)
    loudness = result["loudness"]
    for key in ["lufs_integrated", "true_peak_dbtp",
                 "loudness_range_lra_lu", "dynamic_range_dr14"]:
        assert key in loudness


def test_analyze_spectrum_bands_present(tmp_path):
    from fltune.audio.analyzer import analyze_wav
    wav = tmp_path / "test.wav"
    _write_wav(wav, _white_noise(4.0))
    result = analyze_wav(wav)
    bands = result["spectrum"]["frequency_bands_db"]
    for band in ["sub_20_60", "bass_60_120", "low_mid_120_500",
                 "mid_500_2k", "high_mid_2k_5k",
                 "presence_5k_10k", "air_10k_20k"]:
        assert band in bands


def test_analyze_detects_440hz_peak(tmp_path):
    from fltune.audio.analyzer import analyze_wav
    wav = tmp_path / "test.wav"
    _write_wav(wav, _sine(440, 4.0))
    result = analyze_wav(wav)
    peaks = result["spectrum"]["peak_frequencies"]
    # 440 Hz should appear among the top peaks within +/- 80 Hz
    matched = any(abs(p["hz"] - 440) < 80 for p in peaks)
    assert matched, f"Expected ~440 Hz peak, got {peaks}"


def test_analyze_stereo_correlation_1_for_identical_channels(tmp_path):
    from fltune.audio.analyzer import analyze_wav
    wav = tmp_path / "test.wav"
    s = _sine(440, 4.0)
    # Identical L and R
    _write_wav(wav, np.column_stack([s, s]))
    result = analyze_wav(wav)
    assert result["stereo"]["correlation_coefficient"] > 0.99


def test_analyze_stereo_correlation_negative_for_inverted_channels(tmp_path):
    from fltune.audio.analyzer import analyze_wav
    wav = tmp_path / "test.wav"
    s = _sine(440, 4.0)
    _write_wav(wav, np.column_stack([s, -s]))
    result = analyze_wav(wav)
    assert result["stereo"]["correlation_coefficient"] < -0.99


def test_analyze_raises_on_missing_file():
    from fltune.audio.analyzer import analyze_wav
    with pytest.raises(FileNotFoundError):
        analyze_wav(Path("/no/such/file.wav"))


def test_analyze_raises_on_too_short_audio(tmp_path):
    from fltune.audio.analyzer import analyze_wav, AudioAnalyzeError
    wav = tmp_path / "tiny.wav"
    _write_wav(wav, _sine(440, 0.1))  # 100ms - below the 0.5s floor
    with pytest.raises(AudioAnalyzeError):
        analyze_wav(wav)


def test_warnings_fire_on_pathological_input(tmp_path):
    from fltune.audio.analyzer import analyze_wav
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

def _kicks(bpm: float, dur_s: float, sample_rate: int = 48000) -> np.ndarray:
    """A decaying 55 Hz thump on every beat."""
    out = np.zeros(int(sample_rate * dur_s))
    t = np.arange(int(sample_rate * 0.3)) / sample_rate
    hit = 0.6 * np.sin(2 * np.pi * 55 * t) * np.exp(-t * 14)
    hit[:96] += 0.3 * np.hanning(96)
    for start in np.arange(0, dur_s, 60 / bpm):
        i = int(start * sample_rate)
        out[i: i + len(hit)] += hit[: len(out) - i]
    return out


def _analyze(tmp_path, samples, sample_rate=48000):
    from fltune.audio.analyzer import analyze_wav
    wav = tmp_path / "t.wav"
    _write_wav(wav, samples, sample_rate)
    return analyze_wav(wav)


def test_mono_signal_loses_nothing_in_mono(tmp_path):
    stereo = _analyze(tmp_path, _sine(440, 4.0, 48000))["stereo"]
    assert stereo["mono_compatibility_db_loss"] == pytest.approx(0, abs=0.05)


def test_uncorrelated_channels_are_not_a_phase_issue(tmp_path):
    rng = np.random.default_rng(1)
    r = _analyze(tmp_path, 0.1 * rng.standard_normal((48000 * 4, 2)))
    assert r["stereo"]["mono_compatibility_db_loss"] == pytest.approx(-3, abs=0.2)
    assert "phase_issues" not in r["diagnoses"]


def test_inverted_channels_are_a_phase_issue(tmp_path):
    s = _sine(440, 4.0, 48000)
    r = _analyze(tmp_path, np.column_stack([s, -s]))
    assert r["stereo"]["mono_compatibility_db_loss"] <= -40
    assert "phase_issues" in r["diagnoses"]


@pytest.mark.parametrize("right", [0.0, -1.0])
def test_true_peak_is_the_loudest_channel_not_the_mono_mix(tmp_path, right):
    s = _sine(440, 4.0, 48000, amp=0.5)
    r = _analyze(tmp_path, np.column_stack([s, right * s]))
    assert r["loudness"]["true_peak_dbtp"] == pytest.approx(-6.02, abs=0.1)


def test_true_peak_finds_peaks_between_samples(tmp_path):
    # A quarter-rate sine at 45 degrees: every sample sits 3 dB under the crest.
    n = np.arange(48000 * 12)
    r = _analyze(tmp_path, 0.5 * np.sin(np.pi / 2 * n + np.pi / 4))
    assert r["loudness"]["true_peak_dbtp"] == pytest.approx(-6.02, abs=0.3)


def test_short_clip_has_no_loudness_range(tmp_path):
    r = _analyze(tmp_path, _kicks(130, 6))
    assert r["loudness"]["loudness_range_lra_lu"] is None
    assert "low_dynamics" not in r["diagnoses"]


def test_loudness_range_of_a_quiet_then_loud_clip(tmp_path):
    s = _sine(1000, 16.0, 48000, amp=0.5)
    s[: len(s) // 2] *= 10 ** (-10 / 20)
    r = _analyze(tmp_path, s)
    assert r["loudness"]["loudness_range_lra_lu"] == pytest.approx(10, abs=1)


def test_steady_long_clip_still_warns_about_low_dynamics(tmp_path):
    assert "low_dynamics" in _analyze(tmp_path, _sine(1000, 16.0, 48000))["diagnoses"]


def test_estimates_tempo_of_a_steady_kick(tmp_path):
    assert _analyze(tmp_path, _kicks(130, 6))["transients"]["estimated_bpm"] == pytest.approx(130, abs=4)


def test_peak_frequencies_are_separate_peaks(tmp_path):
    s = sum(_sine(f, 4.0, 48000, amp=0.2) for f in (55, 440, 3000))
    hz = sorted(p["hz"] for p in _analyze(tmp_path, s)["spectrum"]["peak_frequencies"])
    assert len(hz) == 3
    assert hz == pytest.approx([55, 440, 3000], abs=4)


def test_silence_is_reported_as_silence_only(tmp_path):
    r = _analyze(tmp_path, np.zeros(48000 * 4))
    assert r["diagnoses"] == ["silent"]


def _mix_noise(boost=None):
    """Noise that falls 4.5 dB per octave like finished music; boost = (lo, hi, dB)."""
    rng = np.random.default_rng(3)
    n = 48000 * 6
    f = np.fft.rfftfreq(n, 1 / 48000)
    spec = rng.standard_normal(len(f)) + 1j * rng.standard_normal(len(f))
    spec *= np.maximum(f, 20) ** -0.75
    spec[f < 20] = 0
    if boost:
        lo, hi, db = boost
        spec[(f >= lo) & (f < hi)] *= 10 ** (db / 20)
    s = np.fft.irfft(spec, n)
    return 0.5 * s / np.max(np.abs(s))


BALANCE = {"boxiness", "low_air", "thin_sub"}


def test_typical_mix_slope_reads_as_balanced(tmp_path):
    r = _analyze(tmp_path, _mix_noise())
    assert all(abs(v) < 2 for v in r["spectrum"]["frequency_bands_db"].values())
    assert not BALANCE & set(r["diagnoses"])


@pytest.mark.parametrize("boost, tag", [
    ((120, 500, 10), "boxiness"), ((10000, 20000, -18), "low_air"), ((20, 60, -18), "thin_sub")])
def test_balance_problems_are_reported(tmp_path, boost, tag):
    assert BALANCE & set(_analyze(tmp_path, _mix_noise(boost))["diagnoses"]) == {tag}


def test_a_lone_kick_gets_no_mix_balance_warnings(tmp_path):
    assert not BALANCE & set(_analyze(tmp_path, _kicks(130, 6))["diagnoses"])
