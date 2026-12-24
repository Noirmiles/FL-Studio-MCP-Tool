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
MIN_LRA_SECONDS = 10
SILENT_DBTP = -70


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
    true_peak = _true_peak_dbtp(samples)
    lra = _loudness_range(samples, sample_rate, meter)
    # DR14 - a simpler RMS-vs-peak metric
    dr14 = _approximate_dr14(samples, sample_rate)
    return {
        "lufs_integrated": round(lufs_integrated, 2),
        "true_peak_dbtp": round(true_peak, 2),
        "loudness_range_lra_lu": None if lra is None else round(lra, 2),
        "dynamic_range_dr14": int(dr14),
    }


def _true_peak_dbtp(samples: np.ndarray) -> float:
    """Highest peak of any channel, 4x oversampled to catch peaks between samples."""
    from scipy.signal import resample_poly
    if samples.ndim == 1:
        samples = samples[:, None]
    block, pad = 480_000, 64     # in blocks, so a long WAV doesn't fill the memory
    peak = float(np.max(np.abs(samples)))
    for start in range(0, len(samples), block):
        lead = min(start, pad)
        up = resample_poly(samples[start - lead: start + block + pad], 4, 1, axis=0)
        peak = max(peak, float(np.max(np.abs(up[lead * 4: (lead + block) * 4]))))
    return float(20 * np.log10(peak + 1e-12))


def _loudness_range(samples: np.ndarray, sample_rate: int, meter) -> float | None:
    """Loudness range as in EBU Tech 3342: the 10th to 95th percentile spread of
    3-second loudness.  None under 10 seconds, too short for it to mean anything."""
    if len(samples) < sample_rate * MIN_LRA_SECONDS:
        return None
    window = sample_rate * 3
    values = np.array([meter.integrated_loudness(samples[i: i + window])
                       for i in range(0, len(samples) - window + 1, sample_rate)])
    values = values[values > -70]
    if not len(values):
        return None
    gate = 10 * np.log10(np.mean(10 ** (values / 10))) - 20
    values = values[values > gate]
    return float(np.percentile(values, 95) - np.percentile(values, 10))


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
    # Band levels (dB) against the typical slope of a finished mix, with the
    # middle band at 0.
    bands = {
        "sub_20_60": (20, 60),
        "bass_60_120": (60, 120),
        "low_mid_120_500": (120, 500),
        "mid_500_2k": (500, 2000),
        "high_mid_2k_5k": (2000, 5000),
        "presence_5k_10k": (5000, 10000),
        "air_10k_20k": (10000, 20000),
    }
    # A long window, to tell sub from bass and neighbouring bass notes apart.
    n_fft = min(16384, len(mono))
    stft = np.abs(librosa.stft(mono, n_fft=n_fft))
    freqs = librosa.fft_frequencies(sr=sample_rate, n_fft=n_fft)
    power = np.mean(stft ** 2, axis=1)
    # Finished music falls by roughly 4.5 dB per octave, so level that slope out.
    level = 10 * np.log10(power * np.maximum(freqs, 1.0) ** 1.5 + 1e-12)
    band_db = {}
    for name, (lo, hi) in bands.items():
        mask = (freqs >= lo) & (freqs < hi)
        band_db[name] = float(10 * np.log10(np.mean(10 ** (level[mask] / 10)))) if mask.any() else -120.0
    middle = float(np.median(list(band_db.values())))
    band_db = {name: round(db - middle, 2) for name, db in band_db.items()}

    # Top 5 separate peaks by energy.
    from scipy.signal import find_peaks
    spec_mean = np.mean(stft, axis=1)
    spec_db = 20 * np.log10(spec_mean / (float(np.sqrt(np.mean(spec_mean ** 2))) + 1e-12) + 1e-12)
    found, _ = find_peaks(spec_db, prominence=3, height=float(spec_db.max()) - 60)
    found = [i for i in found if 20 <= freqs[i] <= 20000]
    peak_freqs = [{"hz": int(round(float(freqs[i]))), "energy_db": round(float(spec_db[i]), 2)}
                  for i in sorted(found, key=lambda i: -spec_db[i])[:5]]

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
        # a number or a one-item array, depending on the librosa version
        tempo = int(round(float(np.atleast_1d(tempo)[0])))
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
    # Level of the mono mix against the stereo signal: 0 dB for identical
    # channels, -3 dB for unrelated ones, far lower when they cancel out.
    stereo_rms = float(np.sqrt((np.mean(L ** 2) + np.mean(R ** 2)) / 2)) + 1e-12
    mono_loss_db = max(-60.0, round(20 * np.log10(M_rms / stereo_rms), 2))
    return {
        "correlation_coefficient": round(correlation, 3),
        "stereo_width_score": float(width),
        "mono_compatibility_db_loss": float(mono_loss_db),
    }


# ---------------------------------------------------------------------
# Warnings + diagnoses derived from the numeric features
# ---------------------------------------------------------------------
def _derive_warnings(loudness: dict, spectrum: dict, stereo: dict) -> tuple[list[str], list[str]]:
    if loudness["true_peak_dbtp"] < SILENT_DBTP:
        return ["The recording is silent - ignore the other measurements"], ["silent"]
    warnings = []
    diagnoses = []
    # Loudness
    if loudness["lufs_integrated"] > -7:
        warnings.append("Integrated LUFS hotter than -7 - likely over-limited / fatiguing")
        diagnoses.append("over_limited")
    lra = loudness["loudness_range_lra_lu"]
    if lra is not None and lra < 4:
        warnings.append("Loudness range below 4 LU - dynamics squashed")
        diagnoses.append("low_dynamics")
    if loudness["true_peak_dbtp"] > -0.3:
        warnings.append("True peak above -0.3 dBTP - risk of inter-sample clipping")
        diagnoses.append("clipping_risk")
    # Spectrum
    bands = spectrum["frequency_bands_db"]
    core = [bands[b] for b in ("bass_60_120", "low_mid_120_500", "mid_500_2k", "high_mid_2k_5k")]
    # A lone kick or bass isn't a mix, so its balance says nothing.
    full_mix = max(core) - min(core) < 18
    if full_mix and bands["low_mid_120_500"] > 6:
        warnings.append("High 120-500 Hz energy - possible boxiness/mud")
        diagnoses.append("boxiness")
    if full_mix and bands["air_10k_20k"] < -12:
        warnings.append("Air band 10-20 kHz quieter than typical - mix may lack sheen")
        diagnoses.append("low_air")
    if full_mix and bands["sub_20_60"] < -12:
        warnings.append("Sub 20-60 Hz energy low - bass foundation may be thin")
        diagnoses.append("thin_sub")
    # Stereo
    if stereo["correlation_coefficient"] < 0.7:
        warnings.append("Stereo correlation below 0.7 - check mono compatibility")
        diagnoses.append("mono_risk")
    if stereo["mono_compatibility_db_loss"] < -5:
        warnings.append(f"Mono summing loses {abs(stereo['mono_compatibility_db_loss']):.1f} dB - phase issues likely")
        diagnoses.append("phase_issues")
    return warnings, diagnoses
