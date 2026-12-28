"""Key, tempo, notes, chords, drums, references and masking, on sounds made here."""
import numpy as np
import pytest

pytest.importorskip("librosa")
sf = pytest.importorskip("soundfile")

from fltune import mcp_server  # noqa: E402
from fltune.audio import music  # noqa: E402
from fltune.audio.compare import against_reference, masking  # noqa: E402
from fltune.audio.files import sound_file  # noqa: E402
from tests.test_mcp_server import call, fl  # noqa: E402,F401

RATE = music.RATE


def tone(pitches, seconds, rate=RATE):
    """A plucked sound with a few overtones."""
    t = np.arange(int(seconds * rate)) / rate
    y = sum(np.sin(2 * np.pi * 440 * 2 ** ((p - 69) / 12) * h * t) / h ** 1.5 for p in pitches for h in (1, 2, 3))
    return y * np.exp(-1.5 * t) * np.minimum(1, t * 200) * np.minimum(1, (seconds - t) * 100)


def sequence(*parts): return np.concatenate([tone(p, s) for p, s in parts])


def save(path, y, rate=RATE):
    sf.write(path, y / np.abs(y).max() * 0.7, rate)
    return str(path)


MELODY = [([60], 0.5), ([63], 0.5), ([67], 1.0), ([67], 0.5), ([72], 0.5)]


def test_a_melody_with_a_repeated_note():
    heard = music.single_notes(sequence(*MELODY))
    assert [n.pitch for n in heard] == [60, 63, 67, 67, 72]
    assert [n.start for n in heard] == pytest.approx([0, 0.5, 1, 2, 2.5], abs=0.07)


def test_chords_and_key():
    y = sequence(*[(p, 1.0) for p in ([60, 64, 67], [65, 69, 72], [67, 71, 74], [60, 64, 67])])
    assert [(name, start, length) for name, start, length, _ in music.chords(y, 0.5)] == [
        ("C", 0, 1), ("F", 1, 1), ("G", 2, 1), ("C", 3, 1)]
    assert music.find_key(y)["key"] == "C major"


@pytest.mark.parametrize("name, says", [
    ("Loop_140bpm_F#min", {"tempo": 140, "key": "F# minor"}), ("Pad Bb", {"key": "A# major"}),
    ("Kick 083", {"maybe_tempo": 83}), ("A nice Vocal", {}), ("BPM 95 Am", {"tempo": 95, "key": "A minor"})])
def test_what_a_file_name_says(name, says):
    assert music.name_says(name) == says


def test_silence_and_very_short_sounds():
    quiet = np.zeros(RATE)
    assert music.single_notes(quiet) == [] and music.chords(quiet, 0.5) == [] and music.find_tempo(quiet, 1) == {"tempo": None}
    with pytest.raises(ValueError, match="silent"):
        music.find_key(quiet)
    with pytest.raises(ValueError, match="too short"):
        music.find_key(tone([60], 0.2))


def analysis(loudness, width=0.5, lra=6.0, **bands):
    from fltune.audio.compare import BAND_NAMES
    return {"loudness": {"lufs_integrated": loudness, "loudness_range_lra_lu": lra},
            "stereo": {"stereo_width_score": width},
            "spectrum": {"frequency_bands_db": {b: -20 + loudness + bands.get(b, 0) for b in BAND_NAMES}}}


def test_a_reference_that_is_only_louder_has_the_same_balance():
    out = against_reference(analysis(-14), analysis(-9))
    assert out["loudness_difference_lu"] == -5 and set(out["bands_difference_db"].values()) == {0}
    assert len(out["advice"]) == 1 and "5.0 LU quieter" in out["advice"][0]


def test_a_reference_with_less_of_one_band():
    from fltune.audio.compare import BAND_NAMES
    band = list(BAND_NAMES)[0]
    out = against_reference(analysis(-9, **{band: 6}), analysis(-9))
    assert out["bands_difference_db"][band] == 6 and "6.0 dB more" in out["advice"][0]


def test_masking_finds_the_covered_range(tmp_path):
    rng = np.random.default_rng(1)
    noise = np.fft.rfft(rng.standard_normal(RATE * 3))
    hz = np.fft.rfftfreq(RATE * 3, 1 / RATE)
    def band(low, high, level): return np.fft.irfft(noise * ((hz > low) & (hz < high))) * level
    voice, music_ = tmp_path / "v.wav", tmp_path / "m.wav"
    sf.write(voice, band(250, 5000, 0.05), RATE)
    sf.write(music_, band(900, 1200, 0.2), RATE)
    found = masking(sound_file(str(voice)), sound_file(str(music_)))["covered"]
    assert found and all(800 <= p["hz"] <= 1300 for p in found)
    sf.write(music_, band(900, 1200, 0.005), RATE)
    assert masking(sound_file(str(voice)), sound_file(str(music_)))["covered"] == []


# --- the tools ---

def test_key_and_melody_tools(call, tmp_path):  # noqa: F811
    path = save(tmp_path / "Tune 120bpm.wav", sequence(*MELODY))
    out = call("find_key_and_tempo", path=path)
    assert out["seconds"] == 3 and out["name_says"]["tempo"] == 120
    out = call("audio_to_notes", path=path, kind="melody", tempo=120)
    assert [(n["note"], n["start"]) for n in out["notes"]] == [("C5", 0), ("D#5", 1), ("G5", 2), ("G5", 4), ("C6", 5)]


def test_drums_come_back_as_steps(call, tmp_path):  # noqa: F811
    rate = 44100
    rng, y = np.random.default_rng(2), np.zeros(rate * 2)
    t = np.arange(rate // 5) / rate
    kick = np.sin(2 * np.pi * 55 * t) * np.exp(-18 * t)
    hat = np.diff(np.diff(rng.standard_normal(len(t) + 2))) * np.exp(-90 * t) * 0.08
    for step in range(0, 16, 4):
        y[step * rate // 8:][:len(t)] += kick
        y[(step + 2) * rate // 8:][:len(t)] += hat
    out = call("audio_to_notes", path=save(tmp_path / "d.wav", y, rate), kind="drums", tempo=120)
    assert out["steps"]["kick"].replace(" ", "") == "x...x...x...x..." and out["steps"]["hat"].replace(" ", "") == "..x...x...x...x."


@pytest.mark.parametrize("args, says", [
    ({"channel": 1}, "both channel and name"), ({"kind": "drums", "channel": 1, "name": "Kick"}, "several channels"),
    ({"seconds": 90}, "seconds must"), ({"grid": 0}, "grid must"), ({"tempo": 5}, "between 10 and 522"),
    ({"path": r"\\server\a.wav"}, "network")])
def test_bad_requests(call, tmp_path, args, says):  # noqa: F811
    path = save(tmp_path / "a.wav", tone([60], 1))
    assert says in call.error("audio_to_notes", **{"path": path, "kind": "melody", **args})


def test_compare_reference_with_two_files(call, tmp_path):  # noqa: F811
    y = sequence(*MELODY, *MELODY)
    loud, soft = tmp_path / "loud.wav", tmp_path / "soft.wav"
    sf.write(loud, y / np.abs(y).max() * 0.8, RATE)
    sf.write(soft, y / np.abs(y).max() * 0.2, RATE)
    out = call("compare_reference", reference_path=str(loud), mix_path=str(soft))
    assert out["loudness_difference_lu"] == pytest.approx(-12, abs=0.2)
    assert all(abs(v) < 0.5 for v in out["bands_difference_db"].values())
