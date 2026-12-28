"""Loops made out of a chopped sample."""
import numpy as np
import pytest

pytest.importorskip("librosa")
import soundfile  # noqa: E402

from fltune import serato  # noqa: E402
from fltune.audio import chops  # noqa: E402
from fltune.piano_roll import PianoRoll, Score  # noqa: E402
from tests.test_mcp_server import fl, mixer  # noqa: E402, F401
from tests.test_menus_and_playlist import studio  # noqa: E402, F401
from tests.test_serato import sampler  # noqa: E402, F401

RATE = 22050
PITCHES = [57, 60, 64, 55]


def song(tempo=96.6, first=0.2, beats=40, quiet=8):
    """A pluck on every beat; the first ones can hardly be heard."""
    y = np.zeros(int((beats * 60 / tempo + first + 1) * RATE), "float32")
    for i in range(beats):
        t = np.arange(int(0.4 * RATE)) / RATE
        pitch = 440 * 2 ** ((PITCHES[i // 4 % 4] + i % 3 * 12 - 69) / 12)
        pluck = np.sin(2 * np.pi * pitch * t) * np.exp(-6 * t) * (0.02 if i < quiet else 0.4 + 0.1 * (i % 4 == 0))
        at = round((first + i * 60 / tempo) * RATE)
        y[at:at + len(t)] += pluck.astype("float32")
    return y


@pytest.fixture(scope="module")
def heard():
    y = song()
    tempo, first = chops.find_grid(chops.onsets(y, RATE), RATE, 96)
    return tempo, first, chops.listen(y, RATE, tempo, first, 1)


def test_the_beats_are_found(heard):
    tempo, first, slices = heard
    assert tempo == pytest.approx(96.6, abs=0.1) and first == pytest.approx(0.2, abs=0.05) and len(slices) == 32
    assert max(s.level for s in slices[:8]) < 0.15 < 0.6 < min(s.level for s in slices[8:])


@pytest.mark.parametrize("beats", [0.5, 1, 2, 4])
@pytest.mark.parametrize("bars, bar", [(1, 4), (2, 4), (4, 4), (2, 3)])
def test_every_loop_can_be_played(heard, beats, bars, bar):
    slices = heard[2]
    loops = chops.Flipper(slices, beats, bars, bar, seed=3).loops(10)
    assert len({loop.name for loop in loops}) == 10
    for loop in loops:
        assert loop.hits, loop.name
        for h in loop.hits:
            assert 0 <= h.pad < 32 and h.start >= 0 and 0 < h.length <= beats + 1e-9 and 0 < h.velocity <= 1
            assert h.start + h.length <= bars * bar + 1e-9, loop.name
        ends = sorted((h.start, h.start + h.length) for h in loop.hits)
        assert all(a[1] <= b[0] + 1e-9 for a, b in zip(ends, ends[1:])), f"{loop.name} plays two at once"
        assert max(h.start for h in loop.hits) >= (bars - 1) * bar, f"{loop.name} leaves the last bar empty"


def test_loops_differ_and_leave_the_quiet_part_out(heard):
    slices = heard[2]
    loops = chops.Flipper(slices, 1, 2, 4, seed=1).loops(5)
    assert len({loop.hits for loop in loops}) == 5 and min(h.pad for loop in loops for h in loop.hits) >= 8
    assert loops == chops.Flipper(slices, 1, 2, 4, seed=1).loops(5) != chops.Flipper(slices, 1, 2, 4, seed=2).loops(5)


def test_a_very_short_sample(heard):
    for loop in chops.Flipper(heard[2][8:11], 1, 2, 4, seed=1).loops(5):
        assert loop.hits and max(h.pad for h in loop.hits) < 3


@pytest.fixture
def rolls(monkeypatch):
    """What is in the piano roll, by pattern."""
    import sys
    kept: dict = {}

    def pattern():
        return sys.modules["patterns"].patternNumber()
    monkeypatch.setattr(PianoRoll, "read", lambda self, channel, name: Score(96, kept.get(pattern(), ()), pattern()))

    def write(self, channel, name, notes):
        kept[pattern()] = tuple(notes)
        return Score(96, tuple(notes), pattern())
    monkeypatch.setattr(PianoRoll, "write", write)
    return kept


def test_five_versions_in_patterns_of_their_own(studio, sampler, rolls, tmp_path):  # noqa: F811
    path = tmp_path / "Song.wav"
    soundfile.write(path, song(), RATE)
    at = {"channel": sampler.channel, "name": "Serato Sample"}
    assert "Pass file" in studio.error("flip_sample", **at)
    studio("chop_sample", **at, file=str(path))
    out = studio("flip_sample", **at)
    assert [v["pattern"] for v in out["versions"]] == [4, 5, 6, 7, 8] and out["listened_to"] == "Song.wav"
    assert out["sample_tempo"] == pytest.approx(96.6, abs=0.1) and out["strong_pads"] == 24
    assert sorted(rolls) == [4, 5, 6, 7, 8]
    for v in out["versions"]:
        assert [n.number - serato.FIRST_NOTE + 1 for n in rolls[v["pattern"]]] == v["pads"]
    shown = studio("get_patterns")
    assert shown["selected"] == 4 and {"pattern": 5, "name": "Flip 2 Call and answer"}.items() <= next(
        p for p in shown["patterns"] if p["pattern"] == 5).items()
    studio("undo_last")
    assert not any(rolls.values()) and studio("get_patterns")["selected"] != 4


def test_what_flip_sample_refuses(studio, sampler, rolls, tmp_path):  # noqa: F811
    path = tmp_path / "Song.wav"
    soundfile.write(path, np.zeros(RATE * 20, "float32"), RATE)
    at = {"channel": sampler.channel, "name": "Serato Sample", "file": str(path)}
    assert "silent" in studio.error("flip_sample", **at)
    assert "beats must be" in studio.error("flip_sample", **at, beats=0.25)
    assert "versions must be" in studio.error("flip_sample", **at, versions=50)
    assert "not Serato Sample" in studio.error("flip_sample", channel=1, name="Kick", file=str(path)) and not rolls
