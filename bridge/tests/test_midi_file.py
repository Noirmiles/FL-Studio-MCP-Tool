"""MIDI files: written, read back, and damaged ones refused."""
import mido
import pytest

from fltune import midi_file
from fltune.midi_file import FileNote, Part

NOTES = (FileNote(60, 0, 1, 0.8), FileNote(60, 1, 0.5, 0.4), FileNote(67, 1.25, 2, 1.0))


def test_round_trip(tmp_path):
    path = tmp_path / "a.mid"
    midi_file.write(path, 130, [Part("Bäss", False, NOTES), Part("Drums", True, NOTES[:1])])
    tempo, parts = midi_file.read(str(path))
    assert tempo == pytest.approx(130, abs=0.01)
    assert [(p.name, p.drums, len(p.notes)) for p in parts] == [("Bäss", False, 3), ("Drums", True, 1)]
    for sent, got in zip(NOTES, parts[0].notes):
        assert (got.pitch, got.start, got.length) == (sent.pitch, sent.start, sent.length)
        assert got.velocity == pytest.approx(sent.velocity, abs=0.005)
    with pytest.raises(FileExistsError):
        midi_file.write(path, 130, [])


def test_one_track_with_two_channels_and_a_note_that_never_ends(tmp_path):
    file = mido.MidiFile(ticks_per_beat=480)
    file.tracks.append(mido.MidiTrack([
        mido.Message("note_on", channel=0, note=60, velocity=64), mido.Message("note_on", channel=9, note=36, velocity=127),
        mido.Message("note_on", channel=9, note=36, velocity=0, time=240), mido.MetaMessage("end_of_track", time=720)]))
    file.save(tmp_path / "b.mid")
    tempo, parts = midi_file.read(str(tmp_path / "b.mid"))
    assert tempo is None
    assert [(p.name, p.drums, p.notes[0].length) for p in parts] == [
        ("Track 1 (channel 1)", False, 2), ("Track 1 (channel 10)", True, 0.5)]


@pytest.mark.parametrize("path, says", [
    (r"\\server\share\a.mid", "network"), ("//server/a.mid", "network"), ("a.mid", "full path"),
    ("{}/broken.mid", "can be read"), ("{}/none.mid", "no MIDI file"), ("{}/song.flp", "no MIDI file")])
def test_what_is_refused(tmp_path, path, says):
    (tmp_path / "broken.mid").write_bytes(b"MThd nonsense")
    (tmp_path / "song.flp").write_bytes(b"FLhd")
    with pytest.raises(ValueError, match=says):
        midi_file.read(path.format(tmp_path))
