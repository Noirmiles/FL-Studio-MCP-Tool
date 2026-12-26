"""Piano-roll notes: the real FL script and the real generated piano-roll
script, against a simulated piano roll."""
import importlib.util
import sys
from pathlib import Path

import pytest

from fltune import mcp_server
from fltune.fl_client import FLClient
from fltune.piano_roll import (
    MAX_NOTES, SCRIPT_NAME, Note, PianoRoll, PianoRollError, parse_reply, pitch_name, pitch_number,
)
from tests.fake_fl_filesystem import FakeFLFilesystem
from tests.fake_piano_roll import FL21, FL2026, FakeRoll
from tests.fixtures.fake_fl_modules import install_fakes, uninstall_fakes
from tests.test_mcp_server import Caller


@pytest.fixture(params=[FL21, FL2026])
def roll(request, tmp_path, monkeypatch):
    install_fakes()
    path = Path(__file__).parent.parent / "fltune" / "fl" / "device_fltune.py"
    spec = importlib.util.spec_from_file_location("device_fltune", path)
    fl = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fl)
    if request.param == FL21:       # the app tells them apart by how FL answers
        monkeypatch.setattr(FLClient, "over_midi", property(lambda self: True))
    bridge, scripts = tmp_path / "bridge", tmp_path / "scripts"
    window = FakeRoll(scripts, request.param)
    with FakeFLFilesystem(bridge, lambda req: fl._dispatch(req)):
        client = FLClient(bridge_dir=bridge, timeout_s=2.0)
        window.roll = PianoRoll(client, scripts, window, reply_timeout_s=0.6, pace=0.3)
        window.call = Caller(mcp_server.build_server(client, require_wake=False, roll=window.roll))
        window.name = client.get_channels()[0].name
        window.name2 = client.get_channels()[1].name
        yield window
    uninstall_fakes()


def note(pitch, start, length=1, **more):
    return dict(pitch=pitch, start=start, length=length, **more)


def starts(out):
    return [(n["pitch"], n["start"]) for n in out["notes"]]


def test_a_chord_is_written_read_and_undone(roll):
    out = roll.call("write_notes", channel=1, name=roll.name,
                    notes=[note("C5", 0, 2), note("Eb5", 0, 2, velocity=0.5), note(67, 1.5, 0.25, slide=True)])
    assert (out["count_before"], out["count"], out["pattern"]) == (0, 3, 1)
    assert [(n.number, n.time, n.length) for n in roll.notes()] == [(60, 0, 192), (63, 0, 192), (67, 144, 24)]
    assert [n["note"] for n in out["notes"]] == ["C5", "D#5", "G5"]
    assert roll.call("get_notes", channel=1)["notes"][2]["slide"] is True
    assert roll.call("undo_last")["ok"] and roll.notes() == []


def test_add_keeps_and_replace_clears(roll):
    roll.call("write_notes", channel=1, name=roll.name, notes=[note(60, 0)])
    assert starts(roll.call("write_notes", channel=1, name=roll.name, notes=[note(62, 1)])) == [(60, 0), (62, 1)]
    out = roll.call("write_notes", channel=1, name=roll.name, notes=[note(64, 2)], mode="replace")
    assert (out["count_before"], starts(out)) == (2, [(64, 2)])
    assert roll.call("write_notes", channel=1, name=roll.name, notes=[], mode="replace")["count"] == 0
    roll.call("undo_last"), roll.call("undo_last")
    assert starts(roll.call("get_notes", channel=1)) == [(60, 0), (62, 1)]


def test_each_channel_has_its_own_notes_and_reading_twice_works(roll):
    roll.call("write_notes", channel=2, name=roll.name2, notes=[note(60, 0)])
    assert roll.call("get_notes", channel=1)["count"] == 0
    assert roll.call("get_notes", channel=2)["count"] == roll.call("get_notes", channel=2)["count"] == 1


def test_edit_moves_only_the_chosen_notes(roll):
    roll.call("write_notes", channel=1, name=roll.name, notes=[note(60, 0.05), note(62, 1.05), note(64, 4.05)])
    out = roll.call("edit_notes", channel=1, name=roll.name, transpose=12, quantize=0.25, velocity_scale=0.5, to_beat=4)
    assert out["changed"] == 2 and starts(out)[:2] == [(72, 0), (74, 1)]
    assert out["notes"][0]["velocity"] == 0.39 and out["notes"][2]["pitch"] == 64
    roll.call("undo_last")
    assert [n.number for n in roll.notes()] == [60, 62, 64]


def test_edit_keeps_what_the_user_set_on_a_note(roll):
    roll.call("write_notes", channel=1, name=roll.name, notes=[note(60, 0)])
    n = roll.notes()[0]
    n.pan, n.color, n.porta, n.group, n.muted = 0.25, 7, True, 3, True
    roll.call("edit_notes", channel=1, name=roll.name, transpose=-1)
    n = roll.notes()[0]
    assert (n.number, n.pan, n.color, n.porta, n.group, n.muted) == (59, 0.25, 7, True, 3, True)


def test_humanize_stays_close_and_half_strength_goes_halfway(roll):
    roll.call("write_notes", channel=1, name=roll.name, notes=[note(60, 1.125)])
    assert roll.call("edit_notes", channel=1, name=roll.name, quantize=1, strength=0.5)["notes"][0]["start"] == 1.0625
    out = roll.call("edit_notes", channel=1, name=roll.name, humanize=1)["notes"][0]
    assert abs(out["start"] - 1.0625) < 0.05 and 0.66 < out["velocity"] < 0.91


def test_undo_returns_to_the_pattern_it_changed(roll):
    roll.call("write_notes", channel=1, name=roll.name, notes=[note(60, 0)])
    sys.modules["patterns"].jumpToPattern(2)        # by hand, so not an undo step
    assert roll.call("undo_last")["ok"]
    assert roll.notes(pattern=1) == [] and sys.modules["patterns"].patternNumber() == 2


@pytest.mark.parametrize("args, why", [
    (dict(name="Other", notes=[note(60, 0)]), "Nothing was changed"),
    (dict(notes=[note("H5", 0)]), "is not a note"),
    (dict(notes=[note(128, 0)]), "is not a note"),
    (dict(notes=[]), "at least one note"),
    (dict(notes=[note(60, -1)]), "greater than or equal to 0"),
    (dict(notes=[note(60, 0, 0)]), "greater than 0"),
    (dict(notes=[note(60, i) for i in range(MAX_NOTES + 1)]), "too many"),
])
def test_bad_input_changes_nothing(roll, args, why):
    assert why in roll.call.error("write_notes", **{"channel": 1, "name": roll.name, **args})
    assert roll.notes() == [] and roll.call("undo_last")["undone"] is None


def test_transposing_out_of_range_changes_nothing(roll):
    roll.call("write_notes", channel=1, name=roll.name, notes=[note(120, 0)])
    assert "out of range" in roll.call.error("edit_notes", channel=1, name=roll.name, transpose=12)
    assert roll.notes()[0].number == 120


def test_other_scripts_with_the_same_letter_are_not_run(roll):
    for name in ("Fifths", "FL Chords", "Frost"):
        (roll.scripts / f"{name}.pyscript").parent.mkdir(exist_ok=True)
        (roll.scripts / f"{name}.pyscript").write_text("pass")
    roll.roll.read(0, roll.name)
    assert set(roll.ran) == {SCRIPT_NAME}


def test_an_unexpected_menu_is_closed_without_choosing(roll):
    sys.modules["ui"].first_tool = "Save the project"
    with pytest.raises(PianoRollError, match="isn't the one expected. Nothing was changed"):
        roll.roll.read(0, roll.name)
    assert roll.ran == [] and not roll.menu_open()


def test_an_open_message_stops_it_first(roll):
    roll.dialog = "Save changes?"
    with pytest.raises(PianoRollError, match="Save changes"):
        roll.roll.read(0, roll.name)
    assert roll.dialog == "Save changes?" and roll.ran == []


def test_a_script_error_keeps_the_old_notes_and_closes_the_message(roll):
    roll.call("write_notes", channel=1, name=roll.name, notes=[note(60, 0)])
    with pytest.raises(PianoRollError, match="showed a message"):
        roll.roll.write(0, roll.name, [Note(61, 0, 96), Note("sixty", 0, 96)])
    assert [n.number for n in roll.notes()] == [60] and roll.dialog is None


def test_a_lost_reply_is_read_again(roll):
    lose = [True]

    def after_run():
        if lose and lose.pop():
            sys.modules["ui"].hint = "Main volume"
            for f in roll.scripts.glob("*.txt"):
                f.unlink()
    roll.after_run = after_run
    assert roll.roll.write(0, roll.name, [Note(60, 0, 96)]).notes[0].number == 60
    assert len(roll.ran) == 2 and len(roll.notes()) == 1


def test_nothing_is_left_behind(roll):
    roll.call("write_notes", channel=1, name=roll.name, notes=[note(60, 0)])
    left = list(roll.scripts.iterdir())
    assert [p.name for p in left] == [f"{SCRIPT_NAME}.pyscript"]
    exec(left[0].read_text(), {})       # running it by hand does nothing
    assert "60" not in left[0].read_text()


def test_note_names_follow_fl():
    assert (pitch_name(60), pitch_name(0), pitch_name(127)) == ("C5", "C0", "G10")
    assert [pitch_number(p) for p in (60, "60", "C5", "f#4", "Bb3", "Cb5")] == [60, 60, 60, 54, 46, 59]


def test_part_of_a_reply_is_not_a_reply():
    assert parse_reply("T|96|60,0,96", "T") is None and parse_reply("X|96||end", "T") is None
    assert parse_reply("T|96||end", "T") == (96, ())
