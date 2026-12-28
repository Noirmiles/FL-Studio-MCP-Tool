"""Chopping a song in Serato Sample, whose slicer buttons count every change of value."""
import sys

import pytest

from fltune import serato
from fltune.fl_menus import Child
from fltune.picture import Picture
from tests.test_menus_and_playlist import studio  # noqa: F401
from tests.test_mcp_server import fl, mixer  # noqa: F401

NAMES = [serato.SEEK, serato.DOWN, serato.UP, serato.SET, serato.MODE, serato.BPM]
MODES = ["Key Shift Pad", "Random", "Slicer", "Find Samples", "Serato DJ"]
FORM_AT, INSIDE = 90, 91


class Sampler:
    """The plugin and its window."""

    def __init__(self, plugins):
        self.size, self.pads, self.song, self.at, self.opened = 6, None, None, None, True
        self.values = {i: 0.0 for i in range(6)}
        plugins._channel_plugins.append(serato.PLUGIN)
        self.plugins, self.where = plugins, (len(sys.modules["channels"].names), -1)
        sys.modules["channels"].names.append("Serato Sample  ")
        plugins._param_names.update({(*self.where, i): n for i, n in enumerate(NAMES)})
        plugins._displays.update({(*self.where, i): lambda v, i=i: self.text(i, v) for i in range(6)})
        plugins._param_state.update({(*self.where, i): 0.0 for i in range(6)})

    def text(self, i, v):
        if NAMES[i] == serato.MODE:
            return MODES[round(v * 4)] + " "
        return "96 bpm " if NAMES[i] == serato.BPM else f"{v:.2f} "

    def write(self, i, value):
        changed, self.values[i] = self.values[i] != value, value
        name = NAMES[i]
        if not changed or self.song is None:
            return
        if name in (serato.UP, serato.DOWN):
            self.size = min(8, max(0, self.size + (1 if name == serato.UP else -1)))
        elif name == serato.SET and MODES[round(self.values[4] * 4)] == "Slicer":
            self.pads, self.at = 32, self.values[0]

    def picture(self):
        data = bytearray(826 * 700 * 4)

        def dot(x, y, blue, green, red):
            at = (y * 826 + x) * 4
            data[at:at + 3] = bytes((blue, green, red))
        if self.song is None:
            for x in range(287, 540):
                dot(x, 222, 40, 150, 190)
        for i in range(self.pads or 0):
            for y in range(12):
                for x in range(60):
                    dot(14 + i % 8 * 101 + x, 539 + i // 8 * 40 + y, 0, 60, 160)
        return Picture(826, 700, bytes(data))


@pytest.fixture
def sampler(studio, monkeypatch):  # noqa: F811
    plugins, windows = sys.modules["plugins"], studio.windows
    s = Sampler(plugins)
    write = type(plugins).setParamValue

    def set_value(self, value, index, track, slot):
        write(self, value, index, track, slot)
        if (track, slot) == s.where:
            s.write(index, value)
    monkeypatch.setattr(type(plugins), "setParamValue", set_value)
    children = windows.children
    form = Child(FORM_AT, "TPluginForm", "Serato Sample  (Master)", 0, 0, 826, 700)
    windows.children = lambda parent=None: (
        [Child(INSIDE, "Qt630QWindowIcon", "Sample", 5, 26, 821, 695)] if parent == FORM_AT else
        [form, *children(parent)] if parent is None else children(parent))
    windows.look = lambda name: s.picture() if s.opened else None

    def click(hwnd, x, y):
        assert hwnd == INSIDE and 282 < x < 535 and 196 < y < 249, "this isn't the Load button"
        windows.dialog = lambda path: setattr(s, "song", path.name)
    windows.click = click
    s.channel = s.where[0] + 1
    return s


@pytest.fixture
def song(tmp_path):
    path = tmp_path / "Song.mp3"
    path.write_bytes(b"x")
    return str(path)


@pytest.mark.parametrize("up, down", [(0.0, 0.0), (1.0, 0.0), (0.0, 1.0), (1.0, 1.0)])
@pytest.mark.parametrize("beats", [0.0625, 1, 16])
def test_a_song_is_loaded_and_its_beats_put_on_the_pads(studio, sampler, song, beats, up, down):  # noqa: F811
    sampler.values[NAMES.index(serato.UP)], sampler.values[NAMES.index(serato.DOWN)] = up, down
    out = studio("chop_sample", channel=sampler.channel, name="Serato Sample", file=song, beats=beats)
    assert sampler.song == "Song.mp3" and serato.SIZES[sampler.size] == beats and sampler.at == 0
    assert out == {"channel": sampler.channel, "beats_per_pad": beats, "sample_tempo": "96 bpm", "pads_filled": 32,
                   "notes": "36 to 67", "loaded": "Song.mp3"}


def test_slicing_what_is_loaded_from_further_in(studio, sampler):  # noqa: F811
    sampler.song = "Mine.wav"
    assert studio("chop_sample", channel=sampler.channel, name="Serato Sample", start_percent=25)["pads_filled"] == 32
    assert (sampler.song, sampler.at) == ("Mine.wav", 0.25)


def test_what_is_refused(studio, sampler, song):  # noqa: F811
    at = {"channel": sampler.channel, "name": "Serato Sample"}
    assert "needs a loaded sample" in studio.error("chop_sample", **at)
    assert "beats must be one of 1/16" in studio.error("chop_sample", **at, beats=3)
    assert "not Serato Sample" in studio.error("chop_sample", channel=1, name="Kick")
    assert "isn't a sound file" in studio.error("chop_sample", **at, file=song[:-3] + "txt")
    sampler.song = "Mine.wav"
    assert "already holds a sample" in studio.error("chop_sample", **at, file=song) and sampler.song == "Mine.wav"
    sampler.opened = False
    assert "couldn't be seen" in studio.error("chop_sample", **at, file=song)
    assert "check the pads" in studio("chop_sample", **at)["note"]
