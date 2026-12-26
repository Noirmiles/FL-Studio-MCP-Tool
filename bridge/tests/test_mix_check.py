import pytest

from fltune.fl_client import FLClientError, MixerState, Peaks, TrackInfo
from fltune.mix_check import LevelWatch, check


def state(*names, soloed=()):
    tracks = [TrackInfo(i, n, 0.8, 0.5, False, n in soloed) for i, n in enumerate(names)]
    return MixerState(0, True, 120.0, tracks, [], [])


def problems(*args, **kwargs):
    return [f["problem"] for f in check(*args, **kwargs)["findings"]]


def test_a_healthy_mix_has_no_findings():
    out = check(state("Master", "Kick", "Bass", "Pad", "Keys"), [0.6, 0.5, 0.4, 0.2, 0.3])
    assert out["findings"] == [] and out["master_peak_db"] == -4.4
    assert [t["name"] for t in out["tracks"]] == ["Kick", "Bass", "Keys", "Pad"]


def test_near_clipping_solo_and_one_track_far_above_the_rest():
    found = problems(state("Master", "Kick", "Bass", "Pad", "Keys", soloed=("Bass",)),
                     [0.95, 0.9, 0.1, 0.1, 0.1])
    assert ["close to clipping" in found[0], "Kick peaks 19 dB above" in found[1],
            "Bass is soloed" in found[2], len(found)] == [True, True, True, 3]


def test_a_track_over_zero_is_no_problem_by_itself():
    """FL's mixer doesn't clip between tracks, only at the output."""
    assert problems(state("Master", "Kick", "Bass"), [0.5, 1.5, 0.4]) == []


def test_silence():
    out = check(state("Master", "Kick"), [])
    assert out == {"master_peak_db": None, "tracks": [], "findings": []}


def run(readings):
    left = iter(readings)

    def read():
        item = next(left)
        if isinstance(item, Exception):
            raise item
        return item
    watch = LevelWatch(read, poll_s=0.001).start()
    watch._thread.join(2)
    assert not watch.running
    watch.finish()
    return watch


def test_keeps_the_highest_level_until_playback_stops():
    watch = run([Peaks([], False, 0), Peaks([0.5], True, 0.1), FLClientError("busy"),
                 Peaks([0.9, 0.2], True, 0.2), Peaks([0.4, 0.3], True, 0.3), Peaks([0], False, 0.3)])
    assert watch.highest == [0.9, 0.3] and watch.samples == 3


def test_a_single_false_reading_is_ignored():
    """FL 21 does this on a silent track when a sound starts elsewhere."""
    watch = run([Peaks([0, 0.7, 0], True, 0), Peaks([0, 0.68, 1.0], True, 0), Peaks([0, 1.0, 0], True, 0),
                 Peaks([0, 0.6, 0], True, 0), Peaks([], False, 0)])
    assert watch.highest == [0, 0.7, 0]


def test_a_steady_zero_db_counts():
    assert run([Peaks([1.0], True, 0)] * 3 + [Peaks([], False, 0)]).highest == [1.0]


def test_gives_up_when_fl_is_gone():
    assert run([FLClientError("no answer")] * 3).problem == "no answer"
