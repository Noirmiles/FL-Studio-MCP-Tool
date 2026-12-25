"""The tools for single settings: EQ, stereo image, mix, swing, pitch, steps."""
import sys

import pytest

from tests.test_mcp_server import call, fl, mixer  # noqa: F401


@pytest.mark.parametrize("text, hz", [("1457Hz", 1457), ("1.4kHz", 1400), ("90 Hz", 90), ("1,5kHz", 1500)])
def test_reading_a_frequency(fl, text, hz):  # noqa: F811
    assert fl._hz(text) == pytest.approx(hz)


def test_track_eq_and_undo(call):  # noqa: F811
    before = call("get_track", track=3)["eq"]
    out = call("set_track_eq", track=3, band="mid", gain_db=-4.5, freq_hz=800, width_percent=40)
    assert out["before"] == {"gain_db": 0, "freq": "1500Hz", "width_percent": 27}
    assert out["after"] == {"gain_db": -4.5, "freq": "800Hz", "width_percent": 40}
    now = call("get_track", track=3)["eq"]
    assert now["low"] == before["low"] and now["high"] == before["high"]
    call("undo_last")
    assert call("get_track", track=3)["eq"] == before


@pytest.mark.parametrize("args, says", [
    ({}, "Pass gain_db"), ({"gain_db": 19}, "between -18 and 18"), ({"freq_hz": 5}, "between 10 and 16000"),
    ({"gain_db": 3, "width_percent": 101}, "between 0 and 100"),
])
def test_bad_eq_settings_write_nothing(call, args, says):  # noqa: F811
    assert says in call.error("set_track_eq", track=3, band="low", **args)
    assert "knobs" not in sys.modules["general"].__dict__ or not any(sys.modules["general"].knobs.values())


def test_stereo_image_and_undo(call):  # noqa: F811
    before = call("get_track", track=3)
    out = call("set_track", track=3, stereo_separation=-0.5, swap_channels=True, invert_polarity=True, effects_on=False)
    assert (out["stereo_separation"], out["swap_channels"], out["invert_polarity"], out["effects_on"]) == (
        -0.5, True, True, False)
    call("undo_last")
    assert call("get_track", track=3) == before
    assert "between -1 and 1" in call.error("set_track", track=3, stereo_separation=2, volume=0.1)
    assert call("get_track", track=3) == before


def test_effect_mix_and_undo(call):  # noqa: F811
    at = dict(track=3, slot=1)
    assert call("set_effect_mix", **at, plugin="Pro-Q 3", percent=60) == {
        "plugin": "Pro-Q 3", "before_percent": 100, "percent": 60}
    call("undo_last")
    assert call("set_effect_mix", **at, plugin="Pro-Q 3", percent=100)["before_percent"] == 100
    call.error("set_effect_mix", **at, plugin="bx_glue", percent=10)
    assert call("set_effect_mix", **at, plugin="Pro-Q 3", percent=100)["before_percent"] == 100


def test_swing_and_undo(call):  # noqa: F811
    assert call("set_swing", percent=50) == {"before_percent": 0, "percent": 50}
    call("undo_last")
    assert call("set_swing", percent=0)["before_percent"] == 0
    assert "between 0 and 100" in call.error("set_swing", percent=101)


def test_channel_pitch_and_undo(call):  # noqa: F811
    assert call("set_channel", channel=1, name="Kick", pitch_cents=150)["after"]["pitch_cents"] == 150
    call("undo_last")
    assert sys.modules["channels"].pitch[0] == 0
    assert "200 cents" in call.error("set_channel", channel=1, name="Kick", pitch_cents=300)


def test_step_details_and_undo(call):  # noqa: F811
    assert "None of these steps" in call.error("set_step_details", channel=1, name="Kick", detail="pan", values=[1])
    call("set_steps", channel=1, name="Kick", steps="x...x...")
    out = call("set_step_details", channel=1, name="Kick", detail="velocity", values=[0.5, 1, None, None, None])
    assert out["before"] == [0.79, None, None, None, 0.79]
    assert out["after"] == [0.5, None, None, None, 0.79]
    call("undo_last")
    assert set(sys.modules["channels"].details.values()) == {100}
    out = call("set_step_details", channel=1, name="Kick", detail="pitch", values=[-12])
    assert out["after"] == [-12] and "between" in call.error(
        "set_step_details", channel=1, name="Kick", detail="pan", values=[-2])


def test_a_played_note_ends(call):  # noqa: F811
    assert call("play_note", channel=2, name="Clap", pitch="C5", velocity=1, seconds=0.05)["played"] == "C5"
    assert sys.modules["channels"].played == [(1, 60, 127), (1, 60, 0)]


def test_playlist_track_and_undo(call):  # noqa: F811
    assert call("set_playlist_track", track=6, muted=True) == {"track": 6, "muted": True, "soloed": False}
    assert call("set_playlist_track", track=6, muted=True)["muted"]         # not a toggle
    assert call("set_playlist_track", track=6, muted=False, soloed=True) == {"track": 6, "muted": False, "soloed": True}
    call("undo_last")
    assert sys.modules["playlist"].muted == {6} and not sys.modules["playlist"].solo
    call("rename", kind="playlist_track", number=6, name="Track 6", new_name="Vocals", color="#3366FF")
    assert sys.modules["playlist"].names == {6: "Vocals"}


def test_going_to_a_bar(call):  # noqa: F811
    song = sys.modules["transport"]
    assert call("transport", action="go_to", bar=3, mode="song")["mode"] == "song"
    assert song.position == 768 and not song.isPlaying()
    assert call("transport", action="go_to", bar=1, mode="song")["mode"] == "song"      # not a toggle
    assert call("transport", action="play", mode="pattern")["mode"] == "pattern"
    assert song.isPlaying()
    assert "Pass the bar" in call.error("transport", action="go_to")


@pytest.mark.parametrize("request_, says", [
    ({"what": "eq_gain", "index": 3, "value": 1801}, "must be"),
    ({"what": "eq_gain", "index": 3, "part": 3}, "no such"),
    ({"what": "stereo", "index": 500}, "no such"),
    ({"what": "stereo", "index": 1, "value": True}, "must be a number"),
    ({"what": "playlist_mute", "index": 0}, "no such"),
    ({"what": "volume"}, "unknown setting"),
])
def test_the_script_checks_settings_itself(fl, request_, says):  # noqa: F811
    answer = fl._dispatch({"op": "control", **request_})
    assert answer["status"] == "error" and says in answer["message"]
