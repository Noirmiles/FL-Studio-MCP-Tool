"""Loading sounds, automation clips and exporting: the real tools and FL script,
with simulated FL windows."""
import sys

import pytest

from fltune import mcp_server
from fltune.export import Exporter
from fltune.fl_menus import FLMenus
from fltune.playlist import Playlist
from fltune.plugin_adder import PluginAdder
from fltune.samples import SampleLibrary
from tests.fake_fl_windows import FakeWindows
from tests.fake_plugin_database import FakePicker, add_plugin
from tests.test_mcp_server import Caller, fl, mixer  # noqa: F401
from tests.test_menus_and_playlist import SONG, DirectClient, Studio


class Room(Studio):
    def __init__(self, tmp_path, script):
        self.projects = tmp_path / "Projects"
        self.projects.mkdir()
        self.file = self.projects / "Song.flp"
        self.client = DirectClient(bridge_dir=tmp_path)
        self.client.script = script
        self.windows = FakeWindows(SONG, "Song.flp - FL Studio 21")
        self.save()
        self.database = tmp_path / "db"
        add_plugin(self.database, "Kick Machine", kind="Generators", favorite=True)
        self.sounds, self.rendered = tmp_path / "Sounds", tmp_path / "Rendered"
        for name in ("Kick.wav", "Snare #1.wav", "Vinyl loop.mp3"):
            (self.sounds / name).parent.mkdir(exist_ok=True)
            (self.sounds / name).write_bytes(b"")
        self.picker = FakePicker(self.database)
        menus = FLMenus(self.client, self.windows, pace=0.05)
        Caller.__init__(self, mcp_server.build_server(
            self.client, require_wake=False, menus=menus,
            playlist=Playlist(self.client, menus, self.projects, recent=lambda: []),
            adder=PluginAdder(self.client, self.database, self.picker, load_timeout_s=0.6, pace=0.05),
            sounds=SampleLibrary(lambda: [self.sounds]), exporter=Exporter(self.client, menus, self.rendered)))

    def path(self, name): return str(self.sounds / name)


@pytest.fixture
def room(tmp_path, fl):  # noqa: F811
    sys.modules["patterns"].names.update({1: "Beat", 3: "Drop"})
    sys.modules["plugins"]._chains[2] = {1: ("Reverb", 6)}
    return Room(tmp_path, fl)


def rack(): return [n.strip() for n in sys.modules["channels"].names]


# --- sounds ---

def test_a_kit_is_loaded_and_taken_out_again(room):
    found = room("find_samples", query="kick")["samples"]
    assert [f["name"] for f in found] == ["Kick.wav"]
    out = room("add_sample", paths=[found[0]["path"], room.path("Snare #1.wav")], mixer_track=3)
    assert [(c["channel"], c["name"].strip(), c["mixer_track"]) for c in out["added"]] == [
        (3, "Kick   #2", 3), (4, "Snare 1", 3)]
    assert sys.modules["channels"].sounds == {2: room.path("Kick.wav"), 3: room.path("Snare #1.wav")}
    assert list(room.database.rglob("FL Tune Support*")) == []
    undone = room("undo_last")
    assert undone["ok"] and rack() == ["Kick", "Clap"]


def test_nothing_is_loaded_if_one_file_is_wrong(room):
    assert "no file" in room.error("add_sample", paths=[room.path("Kick.wav"), room.path("gone.wav")])
    assert "network" in room.error("place_audio", path=r"\\evil\share\a.wav", track=9, bar=1)
    assert rack() == ["Kick", "Clap"]


def test_audio_is_placed_in_the_playlist(room):
    out = room("place_audio", path=room.path("Vinyl loop.mp3"), track=9, bar=2, mixer_track=5)
    assert out["clip"] == {"track": 9, "bar": 2, "bars": 1} and out["channel"]["mixer_track"] == 5
    # FL hides the other channels from scripts after this, which must not last.
    assert [c["name"].strip() for c in room("get_channels")["channels"]] == ["Kick", "Clap", "Vinyl loop"]
    clip = next(c for c in room("get_playlist")["clips"] if c["track"] == 9)
    assert (clip["kind"], clip["channel"], clip["name"]) == ("audio", 3, "Vinyl loop")
    assert room("undo_last")["ok"]
    assert rack() == ["Kick", "Clap"] and sorted(room.windows.clips) == sorted(SONG)


def test_audio_is_not_placed_on_another_clip(room):
    assert "already a clip" in room.error("place_audio", path=room.path("Kick.wav"), track=1, bar=2)
    assert rack() == ["Kick", "Clap"]


# --- automation ---

RISE = [{"bar": 3, "value": 0.2}, {"bar": 5, "value": 0.9}, {"bar": 5, "value": 0.2, "hold": True},
        {"bar": 6.5, "value": 0.4, "curve": 0.5}]


@pytest.mark.parametrize("own_menu", [False, True])       # as Edison has
def test_a_knob_is_automated_and_undone(room, own_menu):
    room.windows.own_menu = own_menu
    out = room("automate", track=2, slot=2, parameter=1, points=RISE)
    assert out["clip"] == {"track": 1, "bar": 3, "bars": 4} and out["channel"] == 3
    assert [(p["bars_in"], p["value"]) for p in out["points"]] == [(0, 0.2), (2, 0.9), (2, 0.2), (3.5, 0.4), (4, 0.4)]
    assert room("get_automation", channel=3, name="Reverb - Size")["points"] == out["points"]
    assert sys.modules["arrangement"].selected == (-1, -1) and sys.modules["channels"].only is None
    clip = next(c for c in room("get_playlist")["clips"] if c.get("kind"))
    assert (clip["kind"], clip["name"]) == ("automation", "Reverb - Size")
    assert room("undo_last")["ok"]
    assert rack() == ["Kick", "Clap"] and sorted(room.windows.clips) == sorted(SONG)


def test_a_submenu_the_mouse_opened_is_closed_first(room):
    room.windows.pops_open = True
    room("automate", setting="volume", track=2, points=[{"bar": 1, "value": 0.2}, {"bar": 2, "value": 0.8}])
    assert not room.windows.pops_open and not room.windows.submenu


@pytest.mark.parametrize("where", [{"track": 3}, {"channel": 1}])
def test_volume_is_automated(room, where):
    out = room("automate", setting="volume", points=[{"bar": 1, "value": 0.2}, {"bar": 2, "value": 0.7}], **where)
    assert [p["value"] for p in out["points"]] == [0.2, 0.7]


def test_pan_is_minus_one_to_one(room):
    out = room("automate", track=3, setting="pan", points=[{"bar": 1, "value": -1}, {"bar": 2, "value": 0.5}])
    assert [p["value"] for p in out["points"]] == [0, 0.75]


def test_a_curve_is_replaced_and_restored(room):
    before = room("automate", track=2, slot=2, parameter=1, points=RISE)["points"]
    out = room("edit_automation", channel=3, name="Reverb - Size",
               points=[{"bar": 1, "value": 1}, {"bar": 3, "value": 0, "curve": -0.5}])
    assert out["points"] == [{"bars_in": 0, "value": 1}, {"bars_in": 2, "value": 0, "curve": -0.5}]
    assert room("undo_last")["ok"]
    assert room("get_automation", channel=3, name="Reverb - Size")["points"] == before


@pytest.mark.parametrize("args, says", [
    ({"track": 2, "slot": 2, "parameter": 1, "points": RISE[:1]}, "two points"),
    ({"track": 2, "slot": 2, "parameter": 1, "points": RISE[1:3]}, "two points"),
    ({"track": 2, "points": RISE}, "either parameter, or setting"),
    ({"track": 2, "channel": 1, "setting": "volume", "points": RISE}, "either track or channel"),
    ({"track": 2, "slot": 5, "parameter": 1, "points": RISE}, "slot 5 is empty"),
    ({"track": 2, "setting": "volume", "points": [{"bar": 1, "value": 3}, {"bar": 2, "value": 0}]}, "between 0 and 1"),
])
def test_impossible_automation_changes_nothing(room, args, says):
    assert says in room.error("automate", **args)
    assert rack() == ["Kick", "Clap"] and room.windows.clips == SONG


def test_fl_not_making_a_clip_is_reported(room):
    room.windows.ignore = True
    assert "didn't make an automation clip" in room.error("automate", track=2, slot=2, parameter=1, points=RISE)
    assert sys.modules["arrangement"].selected == (-1, -1)


def test_a_curve_fl_ignored_is_reported(room):
    room("automate", track=2, slot=2, parameter=1, points=RISE)
    room.windows.stuck = True
    assert "didn't take the automation curve" in room.error(
        "edit_automation", channel=3, name="Reverb - Size", points=[{"bar": 1, "value": 1}, {"bar": 3, "value": 0}])


def test_only_automation_clips_have_a_curve(room):
    assert "isn't an automation clip" in room.error("get_automation", channel=1, name="Kick")


# --- exporting ---

def test_exports_go_to_new_folders_with_the_right_switches(room):
    out = room("export_song", name="My: song?")
    assert out["status"] == "done" and out["files"][0]["path"] == str(room.rendered / "My song" / "My song.wav")
    room("export_song", name="My song", formats=["mp3"], per_mixer_track=True, what="pattern")
    room("export_song", name="My song")
    assert room.windows.exported == [("My song.wav", True, [(16, 134)]), ("My song.wav", False, [(70, 134), (197, 423)]),
                                     ("My song.wav", True, [(16, 134)])]
    assert sorted(p.name for p in room.rendered.iterdir()) == ["My song", "My song 2", "My song 3"]
    assert room("export_status")["folder"].endswith("My song 3")
    assert sys.modules["transport"].loop_mode == 0      # as it was


def test_nothing_is_exported_with_the_wrong_switches(room):
    room.windows.stuck = True
    assert "didn't react" in room.error("export_song", name="Song", formats=["mp3"])
    assert room.windows.export is None and not room.windows.exported and not list(room.rendered.iterdir())


def test_a_long_export_is_followed_up(room, monkeypatch):
    monkeypatch.setattr(mcp_server, "EXPORT_WAIT_S", 0)
    keep = room.windows.click_inside
    room.windows.click_inside = lambda hwnd, x, y: None if (x, y) == (392, 587) else keep(hwnd, x, y)
    assert room("export_song", name="Song")["status"] == "exporting"
    assert "still exporting" in room.error("export_song", name="Song")
    room.windows.asked = True
    assert "Ask the user" in room("export_status")["next"]
    room.windows.asked = False
    assert sys.modules["transport"].loop_mode == 1
    keep(0, 392, 587)
    assert room("export_status")["status"] == "done"
    assert sys.modules["transport"].loop_mode == 0      # as it was


def test_a_midi_file_is_never_made(room):
    room.windows.remembered.add((230, 134))     # left on in FL's own window
    room("export_song", name="Song")
    assert room.windows.exported == [("Song.wav", True, [(16, 134)])]


def test_status_without_an_export(room):
    assert "Nothing was exported" in room.error("export_status")
