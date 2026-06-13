"""Audio analyzer for FLTune Support.

Reads a WAV file (produced by capture.py) and emits a structured JSON
dict describing the audio in mix-relevant terms.  The dict gets passed
to the LLM via plugin_context['audio_analysis'] so the model can
propose mixing moves grounded in real measurements.

Schema v1 - frozen.  Adding fields is allowed; renaming/removing isn't.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np


SCHEMA_VERSION = 1


def analyze_wav(wav_path: Path) -> dict[str, Any]:
    """Analyze a WAV file and return the structured analysis dict.

    Raises:
        FileNotFoundError if wav_path doesn't exist
        AudioAnalyzeError on any analysis failure
    """
    wav_path = Path(wav_path)
    if not wav_path.exists():
        raise FileNotFoundError(f"WAV file does not exist: {wav_path}")

    import soundfile as sf
    samples, sample_rate = sf.read(str(wav_path), always_2d=True)
    # samples shape: (frames, channels), float32
    channels = samples.shape[1]
    duration_s = samples.shape[0] / sample_rate
    if duration_s < 0.5:
        raise AudioAnalyzeError(
            f"WAV is too short for analysis ({duration_s:.2f}s); need >=0.5s"
        )

    # Compute each analysis section.
    loudness = _compute_loudness(samples, sample_rate)
    spectrum = _compute_spectrum(samples, sample_rate)
    transients = _compute_transients(samples, sample_rate)
    stereo = _compute_stereo(samples)
    warnings, diagnoses = _derive_warnings(loudness, spectrum, stereo)

    return {
        "schema_version": SCHEMA_VERSION,
        "duration_s": round(duration_s, 2),
        "sample_rate_hz": int(sample_rate),
        "channels": int(channels),
        "loudness": loudness,
        "spectrum": spectrum,
        "transients": transients,
        "stereo": stereo,
        "warnings": warnings,
        "diagnoses": diagnoses,
    }


class AudioAnalyzeError(Exception):
    """Raised for any analysis failure."""


# ---------------------------------------------------------------------
# Loudness - pyloudnorm (BS.1770)
# ---------------------------------------------------------------------
def _compute_loudness(samples: np.ndarray, sample_rate: int) -> dict[str, Any]:
    import pyloudnorm as pyln
    meter = pyln.Meter(sample_rate)
    # samples are float; pyloudnorm expects (frames, channels) or (frames,)
    lufs_integrated = float(meter.integrated_loudness(samples))
    # True peak (dBTP) - max absolute sample, oversampled approx
    true_peak = _true_peak_dbtp(samples)
    # LRA via pyln.loudness_range if available; fallback to simple range
    try:
        lra = float(pyln.normalize.loudness.loudness_range(samples, sample_rate))
    except Exception:
        # Approximation: use a windowed measurement.
        lra = _approximate_lra(samples, sample_rate, meter)
    # DR14 - a simpler RMS-vs-peak metric
    dr14 = _approximate_dr14(samples, sample_rate)
    return {
        "lufs_integrated": round(lufs_integrated, 2),
        "true_peak_dbtp": round(true_peak, 2),
        "loudness_range_lra_lu": round(lra, 2),
        "dynamic_range_dr14": int(dr14),
    }


def _true_peak_dbtp(samples: np.ndarray) -> float:
    # Mono summed; oversample by 4 for a closer-to-truth peak
    if samples.ndim == 2:
        mono = samples.mean(axis=1)
    else:
        mono = samples
    # Naive: just take max abs.  For real true-peak you'd 4x oversample.
    peak = float(np.max(np.abs(mono))) + 1e-12
    return float(20 * np.log10(peak))


def _approximate_lra(samples: np.ndarray, sample_rate: int, meter) -> float:
    # Coarse LRA: chunk the signal into 3-second windows, measure each,
    # take the 95th - 10th percentile of momentary LUFS values.
    window = int(sample_rate * 3.0)
    loudness_values = []
    for start in range(0, samples.shape[0] - window, window):
        chunk = samples[start: start + window]
        try:
            l = meter.integrated_loudness(chunk)
            if l > -70:
                loudness_values.append(l)
        except Exception:
            continue
    if len(loudness_values) < 3:
        return 0.0
    arr = np.array(loudness_values)
    return float(np.percentile(arr, 95) - np.percentile(arr, 10))


def _approximate_dr14(samples: np.ndarray, sample_rate: int) -> int:
    # DR14 = peak/RMS over the loudest 20% of 3-sec windows
    if samples.ndim == 2:
        mono = samples.mean(axis=1)
    else:
        mono = samples
    window = int(sample_rate * 3.0)
    chunks_peak = []
    chunks_rms = []
    for start in range(0, len(mono) - window, window):
        chunk = mono[start: start + window]
        chunks_peak.append(np.max(np.abs(chunk)))
        chunks_rms.append(np.sqrt(np.mean(chunk ** 2)))
    if not chunks_peak:
        return 0
    n = max(1, len(chunks_peak) // 5)
    sorted_idx = np.argsort(chunks_peak)[-n:]
    p = np.mean([chunks_peak[i] for i in sorted_idx]) + 1e-12
    r = np.mean([chunks_rms[i] for i in sorted_idx]) + 1e-12
    return int(round(20 * np.log10(p / r)))


# ---------------------------------------------------------------------
# Spectrum - librosa
# ---------------------------------------------------------------------
def _compute_spectrum(samples: np.ndarray, sample_rate: int) -> dict[str, Any]:
    import librosa
    if samples.ndim == 2:
        mono = samples.mean(axis=1)
    else:
        mono = samples
    mono = mono.astype(np.float32)
    centroid = float(np.mean(librosa.feature.spectral_centroid(y=mono, sr=sample_rate)))
    rolloff = float(np.mean(librosa.feature.spectral_rolloff(y=mono, sr=sample_rate, roll_percent=0.85)))
    # Band energies (dB).  Compute average power in each band relative
    # to the overall RMS.
    bands = {
        "sub_20_60": (20, 60),
        "bass_60_120": (60, 120),
        "low_mid_120_500": (120, 500),
        "mid_500_2k": (500, 2000),
        "high_mid_2k_5k": (2000, 5000),
        "presence_5k_10k": (5000, 10000),
        "air_10k_20k": (10000, 20000),
    }
    stft = np.abs(librosa.stft(mono, n_fft=4096))
    freqs = librosa.fft_frequencies(sr=sample_rate, n_fft=4096)
    overall_rms = float(np.sqrt(np.mean(stft ** 2))) + 1e-12
    overall_db = 20 * np.log10(overall_rms)
    band_db = {}
    for name, (lo, hi) in bands.items():
        mask = (freqs >= lo) & (freqs < hi)
        if not mask.any():
            band_db[name] = -120.0
            continue
        band_rms = float(np.sqrt(np.mean(stft[mask] ** 2))) + 1e-12
        band_db[name] = round(20 * np.log10(band_rms) - overall_db, 2)

    # Top 5 frequency peaks by energy
    spec_mean = np.mean(stft, axis=1)
    # Smooth a bit
    if len(spec_mean) > 32:
        kernel = np.ones(16) / 16
        spec_mean_smooth = np.convolve(spec_mean, kernel, mode="same")
    else:
        spec_mean_smooth = spec_mean
    top_idx = np.argsort(spec_mean_smooth)[-5:][::-1]
    peak_freqs = []
    overall_rms_for_peak = float(np.sqrt(np.mean(spec_mean ** 2))) + 1e-12
    for i in top_idx:
        hz = float(freqs[i])
        if hz < 20 or hz > 20000:
            continue
        e = float(spec_mean[i]) + 1e-12
        db = round(20 * np.log10(e / overall_rms_for_peak), 2)
        peak_freqs.append({"hz": int(hz), "energy_db": db})

    return {
        "spectral_centroid_hz": int(centroid),
        "spectral_rolloff_85pct_hz": int(rolloff),
        "frequency_bands_db": band_db,
        "peak_frequencies": peak_freqs,
    }


# ---------------------------------------------------------------------
# Transients - librosa
# ---------------------------------------------------------------------
def _compute_transients(samples: np.ndarray, sample_rate: int) -> dict[str, Any]:
    import librosa
    if samples.ndim == 2:
        mono = samples.mean(axis=1)
    else:
        mono = samples
    mono = mono.astype(np.float32)
    onset_env = librosa.onset.onset_strength(y=mono, sr=sample_rate)
    onsets = librosa.onset.onset_detect(y=mono, sr=sample_rate, onset_envelope=onset_env)
    duration_s = len(mono) / sample_rate
    events_per_second = round(len(onsets) / max(duration_s, 0.001), 2)
    try:
        tempo, _ = librosa.beat.beat_track(y=mono, sr=sample_rate, onset_envelope=onset_env)
        # tempo is a numpy scalar
        tempo = int(round(float(tempo)))
    except Exception:
        tempo = 0
    # Average attack time approximation: median time-to-peak for each
    # detected onset over a 50ms post-onset window.
    if len(onsets) > 0:
        attack_ms_values = []
        win = int(sample_rate * 0.05)
        for onset_frame in onsets[:20]:  # cap to avoid slow paths
            t0 = librosa.frames_to_samples(onset_frame)
            if t0 + win > len(mono):
                continue
            chunk = np.abs(mono[t0: t0 + win])
            peak_idx = int(np.argmax(chunk))
            attack_ms_values.append(peak_idx / sample_rate * 1000)
        avg_attack_ms = int(np.mean(attack_ms_values)) if attack_ms_values else 0
    else:
        avg_attack_ms = 0
    # Heuristic kick/snare presence: kick at 50-100 Hz, snare 150-300 Hz
    # AND 4-7 kHz peaks
    kick_band = (50, 100)
    snare_lo = (150, 300)
    snare_hi = (4000, 7000)
    n_fft = 4096
    stft = np.abs(librosa.stft(mono, n_fft=n_fft))
    freqs = librosa.fft_frequencies(sr=sample_rate, n_fft=n_fft)
    kick_e = float(np.mean(stft[(freqs >= kick_band[0]) & (freqs < kick_band[1])])) + 1e-12
    overall_e = float(np.mean(stft)) + 1e-12
    kick_present = (20 * np.log10(kick_e / overall_e)) > -3
    snare_lo_e = float(np.mean(stft[(freqs >= snare_lo[0]) & (freqs < snare_lo[1])])) + 1e-12
    snare_hi_e = float(np.mean(stft[(freqs >= snare_hi[0]) & (freqs < snare_hi[1])])) + 1e-12
    snare_present = (20 * np.log10(snare_lo_e / overall_e)) > -3 and (20 * np.log10(snare_hi_e / overall_e)) > -3
    return {
        "events_per_second": events_per_second,
        "average_attack_ms": avg_attack_ms,
        "kick_present": bool(kick_present),
        "snare_present": bool(snare_present),
        "estimated_bpm": tempo,
    }


# ---------------------------------------------------------------------
# Stereo
# ---------------------------------------------------------------------
def _compute_stereo(samples: np.ndarray) -> dict[str, Any]:
    if samples.ndim == 1 or samples.shape[1] < 2:
        return {
            "correlation_coefficient": 1.0,
            "stereo_width_score": 0.0,
            "mono_compatibility_db_loss": 0.0,
        }
    L = samples[:, 0]
    R = samples[:, 1]
    # Pearson correlation
    L_centered = L - np.mean(L)
    R_centered = R - np.mean(R)
    denom = float(np.sqrt(np.sum(L_centered ** 2) * np.sum(R_centered ** 2))) + 1e-12
    correlation = float(np.sum(L_centered * R_centered) / denom)
    # Stereo width: ratio of side to mid energy
    M = (L + R) / 2
    S = (L - R) / 2
    M_rms = float(np.sqrt(np.mean(M ** 2))) + 1e-12
    S_rms = float(np.sqrt(np.mean(S ** 2))) + 1e-12
    width = round(S_rms / (M_rms + S_rms), 2)
    # Mono compatibility: dB loss when summing to mono vs L+R RMS
    mono_sum = L + R
    mono_sum_rms = float(np.sqrt(np.mean(mono_sum ** 2))) + 1e-12
    LR_rms = float(np.sqrt(np.mean(L ** 2) + np.mean(R ** 2))) + 1e-12
    mono_loss_db = round(20 * np.log10(mono_sum_rms / LR_rms), 2)
    return {
        "correlation_coefficient": round(correlation, 3),
        "stereo_width_score": float(width),
        "mono_compatibility_db_loss": float(mono_loss_db),
    }


# ---------------------------------------------------------------------
# Warnings + diagnoses derived from the numeric features
# ---------------------------------------------------------------------
def _derive_warnings(loudness: dict, spectrum: dict, stereo: dict) -> tuple[list[str], list[str]]:
    warnings = []
    diagnoses = []
    # Loudness
    if loudness["lufs_integrated"] > -7:
        warnings.append("Integrated LUFS hotter than -7 - likely over-limited / fatiguing")
        diagnoses.append("over_limited")
    if loudness["loudness_range_lra_lu"] < 4:
        warnings.append("Loudness range below 4 LU - dynamics squashed")
        diagnoses.append("low_dynamics")
    if loudness["true_peak_dbtp"] > -0.3:
        warnings.append("True peak above -0.3 dBTP - risk of inter-sample clipping")
        diagnoses.append("clipping_risk")
    # Spectrum
    bands = spectrum["frequency_bands_db"]
    if bands.get("low_mid_120_500", 0) > -1.5:
        warnings.append("High 120-500 Hz energy - possible boxiness/mud")
        diagnoses.append("boxiness")
    if bands.get("air_10k_20k", -100) < -8:
        warnings.append("Air band 10-20 kHz quieter than typical - mix may lack sheen")
        diagnoses.append("low_air")
    if bands.get("sub_20_60", -100) < -12:
        warnings.append("Sub 20-60 Hz energy low - bass foundation may be thin")
        diagnoses.append("thin_sub")
    # Stereo
    if stereo["correlation_coefficient"] < 0.7:
        warnings.append("Stereo correlation below 0.7 - check mono compatibility")
        diagnoses.append("mono_risk")
    if stereo["mono_compatibility_db_loss"] < -2:
        warnings.append(f"Mono summing loses {abs(stereo['mono_compatibility_db_loss']):.1f} dB - phase issues likely")
        diagnoses.append("phase_issues")
    return warnings, diagnoses
