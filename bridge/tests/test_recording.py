"""Recording, playback, FL's undo history, and undo when another project is opened."""
import sys
import time
from pathlib import Path

import pytest

from tests.test_mcp_server import fl  # noqa: F401
from tests.test_menus_and_playlist import studio  # noqa: F401


def transport(): return sys.modules["transport"]


@pytest.fixture
def takes(studio, tmp_path):  # noqa: F811
    """FL asks what to record, and doesn't go on until it is answered, like FL 21."""
    folder = tmp_path / "Recorded"
    folder.mkdir()
    sys.modules["mixer"].recorded = str(folder)

    def show(title):
        studio.windows.boxes.append(title)
        end = time.time() + 5
        while studio.windows.boxes and time.time() < end:
            time.sleep(0.01)
    studio.show, studio.folder = show, folder
    transport().on_record = lambda: show("Recording")
    return studio


def test_recording_notes(takes):
    out = takes("record", action="start", what="notes", bar=2, count_in=True)
    assert out == {"recording": True, "what": "notes", "armed_tracks": []}
    assert takes.windows.answers == [2] and sys.modules["ui"].count_in
    assert transport().isPlaying() and transport().getSongPos() == 384
    assert "already set to record" in takes.error("record", action="start")
    played = []
    sys.modules["general"].did(lambda: played.append("gone"))
    assert takes("record", action="stop") == {"recording": False, "added_to_project": True, "files": []}
    assert not transport().isPlaying() and not transport().isRecording()
    assert takes("undo_last")["undone"] == "recording" and played == ["gone"]


def test_recording_audio_names_only_the_new_file(takes):
    (takes.folder / "Old take.wav").write_bytes(b"")
    assert "No mixer track is armed" in takes.error("record", action="start", what="audio")
    assert takes("set_track", track=3, armed=True)["armed"] is True
    assert takes("record", action="start", what="audio")["armed_tracks"] == [3]
    (takes.folder / "New take.wav").write_bytes(b"")
    assert [Path(f).name for f in takes("record", action="stop")["files"]] == ["New take.wav"]


def test_no_input_chosen_stops_and_says_what_to_do(takes):
    takes("set_track", track=3, armed=True)
    transport().on_play = lambda: takes.show("Audio input needed")
    said = takes.error("record", action="start", what="audio")
    assert "Audio input needed" in said and "select track 3" in said
    assert not transport().isRecording() and not takes.windows.boxes


def test_no_question_is_told(studio):  # noqa: F811
    out = studio("record", action="start")
    assert out["what"] is None and "right-clicking" in out["note"]
    assert "isn't recording" not in str(studio("record", action="stop"))
    assert "isn't recording" in studio.error("record", action="stop")


def test_playback_settings(studio):  # noqa: F811
    assert studio("set_playback", speed=0.5, metronome=True) == {"speed": 0.5, "metronome": True, "count_in": False}
    assert transport().speed == 0.5
    studio("set_playback", metronome=True)
    assert sys.modules["ui"].metronome
    assert "between 0.25 and 4" in studio.error("set_playback", speed=9)
    assert "at least one" in studio.error("set_playback")


def test_time_signature_and_undo(studio):  # noqa: F811
    assert studio("set_time_signature", beats=6, beat_value=8) == {
        "before": "4/4", "time_signature": "6/8", "beats_per_bar": 3}
    assert studio("set_time_signature", beats=3)["before"] == "6/8"
    studio("undo_last")
    assert sys.modules["general"].signature == (6, 8)
    studio("undo_last")
    assert sys.modules["general"].signature == (4, 4)


def test_time_signature_in_an_older_fl(studio, monkeypatch):  # noqa: F811
    monkeypatch.delattr(type(sys.modules["general"]), "setNumerator")
    assert "Project general settings" in studio.error("set_time_signature", beats=3)


def test_arming_and_undo(studio):  # noqa: F811
    assert studio("set_track", track=2, armed=True)["armed"] is True
    assert studio("get_track", track=2)["armed"] is True
    studio("undo_last")
    assert not sys.modules["mixer"].isTrackArmed(2)


def test_fl_history(studio):  # noqa: F811
    assert studio("fl_history", action="undo")["done"] is False
    undone = []
    sys.modules["general"].did(lambda: undone.append(1))
    assert studio("fl_history", action="undo") == {"done": True} and undone == [1]
    assert studio("fl_history", action="redo") == {"done": True}
    assert "nothing to redo" in studio("fl_history", action="redo")["message"]


def test_undo_several_steps(studio):  # noqa: F811
    for db in (-3, -6, -9):
        studio("set_track", track=3, volume_db=db)
    out = studio("undo_last", steps=2)
    assert len(out["undone"]) == 2 and out["next_undo"]
    assert studio("get_track", track=3)["volume_db"] == pytest.approx(-3, abs=0.1)


def test_undo_never_reaches_into_another_project(studio):  # noqa: F811
    studio("set_track", track=3, volume_db=-6)
    mixer, general = sys.modules["mixer"], sys.modules["general"]
    studio.windows.caption = "Other.flp - FL Studio 21"
    mixer._track_volume[3], general.undo, general.steps, general.level = 0.8, [], 0, 1
    out = studio("undo_last")
    assert out["undone"] is None and "Another project" in out["message"]
    assert mixer._track_volume[3] == 0.8


def test_saving_under_a_new_name_keeps_undo(studio):  # noqa: F811
    sys.modules["general"].did(lambda: None)
    sys.modules["general"].did(lambda: None)
    studio("set_track", track=3, volume_db=-6)
    studio.windows.caption = "Song v2.flp - FL Studio 21"
    assert studio("undo_last")["ok"]
