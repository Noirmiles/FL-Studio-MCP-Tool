"""The files we write for FL Studio, and finding the user's sounds."""
import wave

import pytest

from fltune.fl_files import AUDIO_CLIP, Point, curve_file, read_curve, sound_preset
from fltune.picture import Picture
from fltune.project_file import _events
from fltune.samples import SampleLibrary, usable


def test_a_sound_preset_names_the_file_in_unicode(tmp_path):
    sound = tmp_path / ("été " + "x" * 90 + ".wav")
    data = sound_preset(sound, AUDIO_CLIP)
    assert data[:4] == b"FLhd" and data[14:18] == b"FLdt"
    events = dict(_events(data, 22))
    assert events[196].decode("utf-16-le") == str(sound) + "\0" and events[21] == AUDIO_CLIP
    assert int(events[199].split(b".")[0]) >= 12        # older ones are read as one byte a letter


def test_a_curve_as_fl_studio_saved_it():
    # Saved by FL Studio 21: a flat line over 72.33 beats.
    saved = bytes.fromhex("0400000003000000020000000000000000000000000000e01912e33f0000000000000000"
                          "0000006055155240000000e01912e33f0000000000000002"
                          "01000000ffffffffffffffffffffffffffffffff80000000800000000000000080000000")
    points = read_curve(saved)
    assert [round(p.beat, 2) for p in points] == [0, 72.33] and points[0].value == pytest.approx(0.596, abs=0.001)
    written = curve_file(points)
    assert len(written) == len(saved) and written[:12] == saved[:12] and written[-36:] == saved[-36:]


def test_curves_survive_writing_and_reading():
    points = [Point(0, 0.1), Point(8, 0.9, 0.5), Point(8, 0.25, 0, True), Point(12.5, 1.0, -0.5)]
    assert read_curve(curve_file(points)) == points


@pytest.mark.parametrize("data", [b"", curve_file([Point(0, 0), Point(4, 1)])[:40], b"\x03" + bytes(80)])
def test_a_curve_that_cannot_be_followed_is_refused(data):
    with pytest.raises(ValueError):
        read_curve(data)


def picture(rows):
    return Picture(4, len(rows), b"".join(bytes([light] * 16) for light in rows))


def test_the_highlighted_menu_row_is_what_changed():
    assert picture([9, 9, 80, 80, 9]).changed_rows(picture([9, 9, 9, 9, 9]), 0, 4) == (2, 3)
    assert picture([9, 9]).changed_rows(picture([9, 9]), 0, 4) is None
    assert picture([9, 9]).changed_rows(picture([9]), 0, 4) is None
    assert picture([9, 200]).light(1, 1) == 200


@pytest.fixture
def library(tmp_path):
    for name in ("Trap Kit/Snares/Snare 01.wav", "Trap Kit/Kick.wav", "Vinyl/crackle loop.mp3",
                 "Trap Kit/Snares/notes.txt", "Rock/Snare.flac"):
        path = tmp_path / "Sounds" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"")
    with wave.open(str(tmp_path / "Sounds/Trap Kit/Kick.wav"), "wb") as f:
        f.setnchannels(1), f.setsampwidth(2), f.setframerate(1000), f.writeframes(bytes(1000))
    return SampleLibrary(lambda: [tmp_path / "Sounds", tmp_path / "gone"]), tmp_path / "Sounds"


def names(library, query):
    return [s.path.name for s in library.search(query, 10)[0]]


def test_search_looks_at_names_and_folders(library):
    lib, _ = library
    assert names(lib, "snare trap") == ["Snare 01.wav"]
    assert names(lib, "snare") == ["Snare.flac", "Snare 01.wav"]        # the closest name first
    assert names(lib, "VINYL noise") == ["crackle loop.mp3"]            # not every word fits
    assert names(lib, "piano") == [] and len(names(lib, "")) == 4
    kick = lib.search("kick", 1)[0][0]
    assert kick.seconds == 0.5 and kick.folder == "Sounds\\Trap Kit"
    assert lib.search("snare 01", 1)[0][0].seconds is None              # not really a WAV file


def test_new_files_show_up_after_a_refresh(library):
    lib, root = library
    assert names(lib, "clap") == []
    (root / "Clap.wav").write_bytes(b"")
    assert names(lib, "clap") == [] and lib.search("clap", 5, refresh=True)[1] == 1


@pytest.mark.parametrize("path, says", [
    (r"\\server\share\a.wav", "network"), ("//server/share/a.wav", "network"), (r"\\?\C:\a.wav", "network"),
    (r"C:\nothing\here.wav", "no file"), (r"C:\Windows\win.ini", "isn't a sound"), ("Kick.wav", "no file"),
])
def test_only_sounds_on_this_computer_are_loaded(path, says):
    with pytest.raises(ValueError, match=says):
        usable(path)
