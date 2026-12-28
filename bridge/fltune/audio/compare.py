"""Two sounds against each other: a mix and a reference, or a vocal and what plays with it."""
from __future__ import annotations

from pathlib import Path

import numpy as np

from fltune.audio.files import read_mono

BAND_NAMES = {
    "sub_20_60": "sub (20-60 Hz)", "bass_60_120": "bass (60-120 Hz)", "low_mid_120_500": "low mids (120-500 Hz)",
    "mid_500_2k": "mids (500 Hz-2 kHz)", "high_mid_2k_5k": "high mids (2-5 kHz)",
    "presence_5k_10k": "presence (5-10 kHz)", "air_10k_20k": "air (10-20 kHz)",
}
_WORTH_DB = 2.5                 # smaller differences between two songs mean little
_EMPTY_DB = 45
_RATE = 22050
_CENTRES = 250 * 2 ** (np.arange(0, 15) / 3)        # third octaves from 250 Hz to 6.3 kHz


def against_reference(mix: dict, reference: dict) -> dict:
    """Differences between two analyses, mix minus reference, and what to do about them."""
    advice = []
    loudness = round(mix["loudness"]["lufs_integrated"] - reference["loudness"]["lufs_integrated"], 1)
    if abs(loudness) >= 1:
        advice.append(f"The mix is {abs(loudness):.1f} LU {'louder' if loudness > 0 else 'quieter'} than the reference. "
                      "Set this last, with the limiter on the master; the balance below already allows for it.")
    # A band this far below the loudest holds only noise, whose level says nothing.
    ours, theirs = ({band: max(level, max(levels.values()) - _EMPTY_DB) for band, level in levels.items()}
                    for levels in (a["spectrum"]["frequency_bands_db"] for a in (mix, reference)))
    apart = {band: ours[band] - theirs[band] for band in ours}
    middle = float(np.median(list(apart.values())))
    bands = {band: round(value - middle, 1) for band, value in apart.items()}
    for band, value in sorted(bands.items(), key=lambda item: -abs(item[1])):
        if abs(value) >= _WORTH_DB:
            advice.append(f"{abs(value):.1f} dB {'more' if value > 0 else 'less'} {BAND_NAMES[band]} than the reference. "
                          f"{'Lower' if value > 0 else 'Raise'} the tracks that live there by "
                          f"{min(3, abs(value) / 2):.0f} dB or so, then compare again.")
    width = round(mix["stereo"]["stereo_width_score"] - reference["stereo"]["stereo_width_score"], 2)
    if abs(width) >= 0.1:
        advice.append(f"The mix is {'wider' if width > 0 else 'narrower'} than the reference.")
    ranges = [a["loudness"]["loudness_range_lra_lu"] for a in (mix, reference)]
    dynamics = None if None in ranges else round(ranges[0] - ranges[1], 1)
    if dynamics is not None and abs(dynamics) >= 3:
        advice.append(f"The mix changes {'more' if dynamics > 0 else 'less'} in loudness over the song than the reference "
                      f"({abs(dynamics):.1f} LU).")
    return {"loudness_difference_lu": loudness, "bands_difference_db": bands, "width_difference": width,
            "loudness_range_difference_lu": dynamics,
            "advice": advice or ["The mix is close to the reference in loudness, balance and width."]}


def _bands(y: np.ndarray) -> np.ndarray:
    """Level in dB of each third octave over time."""
    import librosa
    power = np.abs(librosa.stft(y, n_fft=2048, hop_length=1024)) ** 2
    hz = librosa.fft_frequencies(sr=_RATE, n_fft=2048)
    edge = 2 ** (1 / 6)
    return np.array([10 * np.log10(power[(hz >= c / edge) & (hz < c * edge)].sum(axis=0) + 1e-10) for c in _CENTRES])


def masking(vocal: Path, music: Path) -> dict:
    """Where the music covers the vocal, in the parts where it sings. Both files must start at the same moment."""
    voice, other = read_mono(vocal, _RATE), read_mono(music, _RATE)
    length = min(len(voice), len(other))
    if length < _RATE:
        raise ValueError("Both files must be at least a second long")
    v, m = _bands(voice[:length]), _bands(other[:length])
    level = 10 * np.log10((10 ** (v / 10)).sum(axis=0) + 1e-10)
    sings = level > np.percentile(level, 95) - 25
    if level.max() < -50 or not sings.any():
        raise ValueError(f"{vocal.name} is silent")
    v, m = v[:, sings], m[:, sings]
    usual = np.median(v, axis=1)
    problems = []
    for i, centre in enumerate(_CENTRES):
        if usual[i] < usual.max() - 18:         # the voice has little there to cover
            continue
        covered = float(np.mean(m[i] > v[i]))
        over = float(np.median(m[i] - v[i]))
        if covered >= 0.5 and over > 0:
            problems.append({"hz": int(round(centre, -1)), "covered_percent": round(covered * 100),
                             "music_over_vocal_db": round(over, 1)})
    problems.sort(key=lambda p: -p["music_over_vocal_db"])
    whole = 10 * np.log10((10 ** (m / 10)).sum(axis=0) + 1e-10)
    margin = round(float(np.median(level[sings] - whole)), 1)
    if not problems:
        advice = "The vocal isn't covered in the range that makes words clear."
    elif len(problems) >= 8:
        advice = "The music covers the vocal almost everywhere, so level comes first: raise the vocal or lower the music 2 to 3 dB."
    else:
        places = ", ".join(f"{p['hz']} Hz" for p in problems[:3])
        advice = (f"Cut 2 to 4 dB around {places} on the instruments that play there, or duck them with a sidechain "
                  "while the vocal sings. Boosting the vocal there is the second choice.")
    return {"sings_percent": round(float(sings.mean()) * 100), "vocal_over_music_db": margin,
            "covered": problems, "advice": advice}
