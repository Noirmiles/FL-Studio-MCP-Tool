"""Sidechain, deleting, cloning and the playlist: the real tools and FL script,
with simulated FL windows."""
import json
import sys
from dataclasses import replace

import pytest

from fltune.fl_menus import FLWindow
from fltune import mcp_server
from fltune.fl_client import FLClient, FLClientError, undo_steps
from fltune.fl_menus import FLMenus
from fltune.playlist import Playlist
from tests.fake_fl_windows import BAR, BUTTONS, FakeWindows, project_file
from tests.test_mcp_server import Caller, fl, mixer  # noqa: F401

SONG = [(1, 0, 2 * BAR, 1), (2, 2 * BAR, BAR, 3), (2, 4 * BAR + 48, BAR, 1)]


class DirectClient(FLClient):
    """Calls the FL script without files in between, which has its own tests."""
    script = None

    def _request(self, payload):
        answer = json.loads(json.dumps(self.script._dispatch(json.loads(json.dumps(payload)))))
        if answer["status"] != "ok":
            raise FLClientError(answer["message"])
        return answer


class Studio(Caller):
    def __init__(self, tmp_path, script, clips=SONG, saved=True):
        self.projects = tmp_path / "Projects"
        self.projects.mkdir()
        self.file = self.projects / "Song.flp"
        self.client = DirectClient(bridge_dir=tmp_path)
        self.client.script = script
        self.windows = FakeWindows(clips, "Song.flp - FL Studio 21" if saved else "FL Studio 21")
        if saved:
            self.save()
        menus = FLMenus(self.client, self.windows, pace=0.05)
        self.playlist = Playlist(self.client, menus, self.projects, recent=lambda: [])
        super().__init__(mcp_server.build_server(self.client, require_wake=False, menus=menus, playlist=self.playlist))

    def save(self):
        self.file.write_bytes(project_file(self.windows.clips, sys.modules["channels"].names,
                                           [(1, "Beat"), (3, "Drop")]))
        sys.modules["general"].changed = 0

    def bars(self, view=None):
        view = view or self("get_playlist")
        return [(c["track"], c["bar"], c["bars"], c["name"]) for c in view["clips"]]


@pytest.fixture
def studio(tmp_path, fl):  # noqa: F811
    sys.modules["patterns"].names.update({1: "Beat", 3: "Drop"})
    return Studio(tmp_path, fl)


AS_SAVED = [(1, 1, 2, "Beat"), (2, 3, 1, "Drop"), (2, 5.125, 1, "Beat")]


# --- reading ---

def test_a_saved_project_is_read_from_its_file(studio):
    out = studio("get_playlist")
    assert studio.bars(out) == AS_SAVED and out["length_bars"] == 5.125
    assert out["compared_with_screen"] is False and "notes" not in out


def test_the_screen_agrees_with_the_file(studio):
    out = studio("get_playlist", check_screen=True)
    assert studio.bars(out) == AS_SAVED and out["compared_with_screen"] is True


@pytest.mark.parametrize("mouse", [(400, 200), (180, 200)], ids=["on a clip", "on the track names"])
def test_a_mouse_resting_on_the_playlist_does_not_matter(studio, mouse):
    studio.windows.mouse = mouse
    out = studio("get_playlist", check_screen=True)
    assert studio.bars(out) == AS_SAVED and out["compared_with_screen"] is True


def test_a_mouse_resting_on_a_control_fl_keeps_telling_about_does_not_matter(studio):
    studio.windows.stuck_on = 77
    assert studio.bars(studio("get_playlist", check_screen=True)) == AS_SAVED
    assert studio.windows.off is None


@pytest.mark.parametrize("was_off", [False, True])
def test_what_the_mouse_rests_on_is_always_switched_on_again(was_off):
    class User32:
        calls = []

        def EnableWindow(self, hwnd, on):
            self.calls.append((hwnd.value, on))
            return was_off
    window = FLWindow.__new__(FLWindow)
    window._user32 = user32 = User32()
    user32.calls = []
    with window.without_mouse(None):
        pass
    assert user32.calls == []
    with pytest.raises(ValueError), window.without_mouse(77):
        raise ValueError
    assert user32.calls == [(77, False)] + ([] if was_off else [(77, True)])    # one that was off stays off


def test_fl_saving_a_backup_meanwhile_does_not_matter(studio):
    studio.windows.saving = 30
    assert studio.bars(studio("get_playlist", check_screen=True)) == AS_SAVED and not studio.windows.saving


def test_an_undone_clip_is_forgotten_even_if_fl_counts_the_same(studio, monkeypatch):
    # Undo and then any other change bring FL's undo position back to where it was.
    studio("edit_playlist", add=[{"pattern": 3, "track": 3, "bar": 1}])
    real = studio.client.get_song_state
    there = real().undo
    assert studio("undo_last")["ok"]
    monkeypatch.setattr(studio.client, "get_song_state", lambda: replace(real(), undo=there))
    assert studio.bars() == AS_SAVED


def test_clips_the_user_added_or_removed_since_saving_are_noticed(studio):
    w = studio.windows
    w.change([c for c in w.clips if c[0] != 1] + [(3, 6 * BAR, BAR, 3)])
    out = studio("get_playlist")
    assert studio.bars(out) == [(2, 3, 1, "Drop"), (2, 5.125, 1, "Beat"), (3, 7, 1, None)]
    assert out["compared_with_screen"] is True and "Ctrl+S" in out["notes"][0]


def test_a_project_that_was_never_saved_is_read_from_the_screen(tmp_path, fl):  # noqa: F811
    s = Studio(tmp_path, fl, SONG + [(9, 30 * BAR, BAR, 1)], saved=False)
    out = s("get_playlist")
    assert [c[:3] for c in s.bars(out)] == [c[:3] for c in AS_SAVED] + [(9, 31, 1)]
    assert "never saved" in out["notes"][0]


def test_another_project_with_the_same_name_is_not_mistaken_for_this_one(studio):
    other = studio.projects / "old"
    other.mkdir()
    (other / "Song.flp").write_bytes(project_file([(1, 0, BAR, 3)], ["Piano"]))
    assert studio.bars() == AS_SAVED


# --- editing ---

def test_an_intro_is_one_undo_step_per_call(studio):
    before = list(studio.windows.clips)
    out = studio("insert_bars", bar=1, bars=4)
    assert studio.bars(out) == [(t, b + 4, n, name) for t, b, n, name in AS_SAVED]
    assert sys.modules["arrangement"].selected == (-1, -1)     # or FL would only play the intro
    out = studio("edit_playlist", add=[{"track": 3, "bar": 1, "pattern": 1, "times": 4}])
    assert studio.bars(out)[:4] == [(3, n, 1, "Beat") for n in (1, 2, 3, 4)]
    assert studio.windows.tool == "pencil" and sys.modules["patterns"].number == 1
    for _ in range(2):
        assert studio("undo_last")["ok"]
    assert studio.windows.clips == before
    assert studio.bars() == AS_SAVED


def test_copying_a_clip_keeps_its_length(studio):
    out = studio("edit_playlist", add=[{"track": 4, "bar": 3.5, "copy_track": 1, "copy_bar": 1}])
    assert (4, 3.5, 2, "Beat") in studio.bars(out)
    assert (4, 2.5 * BAR, 2 * BAR, 1) in studio.windows.clips


def test_a_clip_can_be_swapped_for_another(studio):
    out = studio("edit_playlist", remove=[{"track": 2, "bar": 3}], add=[{"track": 2, "bar": 3, "pattern": 1}])
    assert (2, 3, 1, "Beat") in studio.bars(out) and (2, 3, 1, "Drop") not in studio.bars(out)
    assert studio("undo_last")["ok"] and sorted(studio.windows.clips) == sorted(SONG)


@pytest.mark.parametrize("edit, says", [
    ({"add": [{"track": 1, "bar": 2.5, "pattern": 1}]}, "overlap"),
    ({"add": [{"track": 5, "bar": 1, "pattern": 1}, {"track": 5, "bar": 1.5, "pattern": 1}]}, "overlap"),
    ({"add": [{"track": 5, "bar": 1, "pattern": 7}]}, "empty or doesn't exist"),
    ({"add": [{"track": 5, "bar": 1}]}, "either pattern, or copy_track"),
    ({"remove": [{"track": 5, "bar": 1}]}, "no clip on track 5"),
    ({}, "Pass clips"),
])
def test_impossible_edits_change_nothing(studio, edit, says):
    assert says in studio.error("edit_playlist", **edit)
    assert studio.windows.clips == SONG


def test_bars_are_not_inserted_in_the_middle_of_a_clip(studio):
    assert "Choose a bar where no clip is cut" in studio.error("insert_bars", bar=2, bars=4)
    assert studio.windows.clips == SONG


def test_fl_21_selects_bars_on_the_ruler(studio, monkeypatch):
    monkeypatch.delattr(type(sys.modules["arrangement"]), "selectionSet")
    out = studio("insert_bars", bar=3, bars=8)
    assert studio.bars(out) == [AS_SAVED[0], (2, 11, 1, "Drop"), (2, 13.125, 1, "Beat")]
    assert sys.modules["arrangement"].selected == (-1, -1)


def test_at_the_left_of_the_view_fl_21_selects_too_little(studio, monkeypatch):
    monkeypatch.delattr(type(sys.modules["arrangement"]), "selectionSet")
    studio("loop_bars", bar=3, bars=2)
    assert sys.modules["arrangement"].selected == (2 * BAR, 4 * BAR)


# --- changing clips ---

def undone(studio):
    """Undo gives back the arrangement that was saved, in the project and in what we report."""
    studio("undo_last")
    assert sorted(studio.windows.clips) == sorted(SONG)
    return studio.bars(studio("get_playlist", check_screen=True)) == AS_SAVED


@pytest.mark.parametrize("change, clips", [
    (dict(track=1, bar=1, trim_end=2), [(1, 1, 1, "Beat"), *AS_SAVED[1:]]),
    (dict(track=1, bar=1, trim_start=1.5), [(1, 1.5, 1.5, "Beat"), *AS_SAVED[1:]]),
    (dict(track=1, bar=2, trim_start=2, trim_end=4), [(1, 2, 2, "Beat"), *AS_SAVED[1:]]),
    (dict(track=1, bar=1, move_to_bar=8), [*AS_SAVED[1:], (1, 8, 2, "Beat")]),
    (dict(track=1, bar=1, move_to_track=4), [(4, 1, 2, "Beat"), *AS_SAVED[1:]]),
    (dict(track=2, bar=3, move_to_bar=1, move_to_track=3), [AS_SAVED[0], (3, 1, 1, "Drop"), AS_SAVED[2]]),
    (dict(track=1, bar=1, split_at=[2, 1.25]), [(1, 1, .25, "Beat"), (1, 1.25, .75, "Beat"), (1, 2, 1, "Beat"),
                                               *AS_SAVED[1:]]),
    # trimmed, then moved, then cut
    (dict(track=1, bar=1, trim_end=2, move_to_bar=2, split_at=[2.5]),
     [(1, 2, .5, "Beat"), (1, 2.5, .5, "Beat"), *AS_SAVED[1:]]),
])
def test_changing_a_clip_and_undoing_it(studio, change, clips):
    assert studio.bars(studio("edit_clips", changes=[change])) == clips
    assert studio.bars(studio("get_playlist", check_screen=True)) == clips
    assert studio.windows.tool == "pencil"
    assert undone(studio)


def test_looping_a_piece_of_a_clip(studio):
    studio("edit_clips", changes=[dict(track=1, bar=1, split_at=[2]), dict(track=1, bar=1, move_to_track=3)])
    out = studio("edit_playlist", add=[dict(track=3, bar=2, copy_track=3, copy_bar=1, times=3)])
    assert [c for c in studio.bars(out) if c[0] == 3] == [(3, n, 1, "Beat") for n in (1, 2, 3, 4)]
    studio("undo_last")
    assert undone(studio)


def test_muting_a_clip(studio):
    out = studio("edit_clips", changes=[dict(track=1, bar=1, muted=True)])
    assert out["clips"][0]["muted"] and studio.windows.muted == [SONG[0]]
    studio("edit_clips", changes=[dict(track=1, bar=1, muted=True)])        # it already is
    assert studio.windows.muted == [SONG[0]]
    studio("edit_clips", changes=[dict(track=1, bar=1, muted=False)])
    assert studio.windows.muted == []


@pytest.mark.parametrize("change, says", [
    (dict(track=5, bar=1, muted=True), "no clip on track 5"),
    (dict(track=1, bar=1, trim_start=3), "end before it starts"),
    (dict(track=1, bar=1, split_at=[3]), "inside the clip"),
    (dict(track=2, bar=3, trim_end=6), "overlap another"),
    (dict(track=1, bar=1, move_to_track=2, move_to_bar=2), "overlap another"),
    (dict(track=1, bar=1, move_to_track=200), "too far apart"),
])
def test_impossible_changes_change_nothing(studio, change, says):
    assert says in studio.error("edit_clips", changes=[change])
    assert studio.windows.clips == SONG


def test_a_clip_fl_did_not_move_is_an_error(studio):
    studio.windows.stuck = True
    said = studio.error("edit_clips", changes=[dict(track=1, bar=1, move_to_bar=8)])
    assert "didn't move" in said and "Something was changed" not in said


def test_changes_before_a_failed_one_can_be_undone(studio):
    said = studio.error("edit_clips", changes=[dict(track=1, bar=1, trim_end=2), dict(track=9, bar=1, muted=True)])
    assert "Change 2" in said and "undo_last" in said
    assert undone(studio)


@pytest.mark.parametrize("version", [30, 45])
def test_removing_bars(studio, monkeypatch, version):
    monkeypatch.setattr(sys.modules["general"], "getVersion", lambda: version)
    out = studio("remove_bars", bar=3, bars=2)
    assert studio.bars(out) == [AS_SAVED[0], (2, 3.125, 1, "Beat")]
    assert sys.modules["arrangement"].selected == (-1, -1)
    assert undone(studio)


def test_bars_are_not_removed_from_an_unknown_version_or_through_a_clip(studio, monkeypatch):
    assert "isn't supported in this version" in studio.error("remove_bars", bar=3, bars=2)
    assert "crosses the edge" in studio.error("remove_bars", bar=2, bars=1)
    assert studio.windows.clips == SONG


def test_looping_bars_and_playing_everything_again(studio):
    studio("loop_bars", bar=3, bars=2)
    fl_transport = sys.modules["transport"]
    assert sys.modules["arrangement"].selected == (2 * BAR, 4 * BAR)
    assert (fl_transport.loop_mode, fl_transport.position) == (1, 2 * BAR)
    studio("loop_bars")
    assert sys.modules["arrangement"].selected == (-1, -1)


def test_jumping_to_a_marker(studio):
    for bar, name in ((5, "Drop"), (1, "Intro"), (3, "Pre-drop")):
        studio("add_marker", bar=bar, name=name)
    ticks = studio.client.get_song_state().ticks_per_bar if hasattr(studio, "client") else 384
    for name, bar in (("drop", 5), ("intro", 1), ("pre", 3)):
        assert studio("transport", action="go_to", marker=name)["mode"] == "song"
        assert sys.modules["transport"].position == (bar - 1) * ticks
    assert "Intro, Pre-drop, Drop" in studio.error("transport", action="go_to", marker="Verse")
    assert "without a bar" in studio.error("transport", action="go_to", marker="Drop", bar=2)


def test_markers(studio):
    studio("add_marker", bar=5, name="Drop")
    assert studio("add_marker", bar=1, name="Intro") == {"markers": ["Intro", "Drop"]}
    assert "already" in studio.error("add_marker", bar=5, name="Again")
    studio("undo_last")
    assert studio("get_markers") == {"markers": ["Drop"]}


def test_cloning_a_pattern_keeps_later_clips_right(studio):
    out = studio("clone_pattern", pattern=1, new_name="Beat B")
    assert (out["new_pattern"], out["selected"]) == (2, 2)
    assert [(p["pattern"], p["name"]) for p in out["patterns"]] == [(1, "Beat"), (2, "Beat B"), (4, "Drop")]
    assert [c["pattern"] for c in studio("get_playlist")["clips"]] == [1, 4, 1]
    studio("undo_last")
    studio("undo_last")
    assert [c["pattern"] for c in studio("get_playlist")["clips"]] == [1, 3, 1]
    assert studio("get_patterns")["selected"] == 1


def test_cloning_while_an_empty_pattern_is_selected(studio):
    studio("select_pattern", pattern=2)
    assert studio("clone_pattern", pattern=1)["selected"] == 2
    studio("undo_last")
    assert studio("get_patterns")["selected"] == 2


def test_presets(studio):
    names = ["Default", "Drum bus", "Drum compression", "Master"]
    sys.modules["plugins"].__dict__["presets"] = {(3, 0): names}
    at = dict(track=3, slot=1)
    assert studio("choose_preset", **at)["preset"] == "Drum bus"
    assert studio("choose_preset", **at, step="previous")["preset"] == "Default"
    assert studio("choose_preset", **at, name="master")["preset"] == "Master"
    studio("undo_last")
    assert names[0] == "Default"
    said = studio.error("choose_preset", **at, name="Vocal")
    assert "Drum compression" in said and "undo_last" in said
    assert "no presets" in studio.error("choose_preset", track=3, slot=3)


# --- effects and channels ---

def test_removing_an_effect_and_undoing_it(studio):
    out = studio("remove_effect", track=3, slot=1, plugin="pro-q 3")
    assert out["removed"] == "Pro-Q 3" and out["plugins"] == [{"slot": 3, "plugin": "bx_glue"}]
    assert studio("undo_last")["ok"]
    assert [p["plugin"] for p in studio("get_track", track=3)["plugins"]] == ["Pro-Q 3", "bx_glue"]


def test_the_wrong_effect_is_not_removed(studio):
    assert "holds Pro-Q 3, not Limiter" in studio.error("remove_effect", track=3, slot=1, plugin="Limiter")


@pytest.mark.parametrize("wrong", [range(1, 85), range(7, 12), range(8, 9), range(20, 30), range(40, 44)])
def test_a_hint_about_something_else_does_not_matter(studio, wrong):
    studio.windows.wrong = wrong
    out = studio("get_playlist", check_screen=True)
    assert studio.bars(out) == AS_SAVED


def test_an_effect_with_a_menu_of_its_own_is_removed_from_its_title(studio):
    studio.windows.own_menu = True      # Edison
    studio.windows.in_front = "Pro-Q 3  \ue5a0 (Vocals)\ue5ff"
    assert studio("remove_effect", track=3, slot=1, plugin="Pro-Q 3")["removed"] == "Pro-Q 3"


@pytest.mark.parametrize("title", ["Pro-Q 3 (Track 4)", "bx_glue (Vocals)"])
def test_another_plugins_window_in_front_is_left_alone(studio, title):
    studio.windows.in_front = title     # the one we want is detached
    used = []
    click = studio.windows.click
    studio.windows.click = lambda hwnd, x, y: used.append(hwnd) or click(hwnd, x, y)
    assert studio("remove_effect", track=3, slot=1, plugin="Pro-Q 3")["removed"] == "Pro-Q 3"
    assert used == []


def test_a_channel_still_opening_does_not_get_another_one_deleted(studio, monkeypatch):
    # A big plugin selects itself late, so a click on the row above seems to be the right one.
    rack = sys.modules["channels"].names
    rack.append("Massive X")
    real, asked = studio.client.selected_channels, []

    def selected():
        asked.append(1)
        return [2] if len(asked) <= 2 else real()
    monkeypatch.setattr(studio.client, "selected_channels", selected)
    monkeypatch.setattr(type(studio.windows), "drag", _off_by_one(type(studio.windows).drag, asked))
    assert studio("remove_channel", channel=3, name="Massive X")["channels"] == ["Kick", "Clap"]
    assert rack == ["Kick", "Clap"]


def _off_by_one(drag, asked):
    """Early clicks land on the row above."""
    def changed(self, hwnd, x, to_x, y, shift="", to_y=None):
        return drag(self, hwnd, x, to_x, y - 31 if hwnd == BUTTONS and len(asked) <= 2 else y, shift, to_y)
    return changed


def test_a_menu_that_does_nothing_is_an_error(studio):
    studio.windows.ignore = True
    assert "Nothing was changed" in studio.error("remove_effect", track=3, slot=1, plugin="Pro-Q 3")
    assert "didn't clone Kick" in studio.error("clone_channel", channel=1, name="Kick")


def test_cloning_and_removing_channels(studio):
    rack = sys.modules["channels"].names
    assert studio("clone_channel", channel=1, name="Kick")["new_channel"]["channel"] == 2
    assert rack == ["Kick", "Kick #2", "Clap"]
    assert studio("remove_channel", channel=3, name="Clap")["channels"] == ["Kick", "Kick #2"]
    for _ in range(2):
        assert studio("undo_last")["ok"]
    assert rack == ["Kick", "Clap"]


def test_undo_goes_back_past_our_changes_but_not_past_the_users(studio):
    general, rack = sys.modules["general"], sys.modules["channels"].names
    studio("clone_channel", channel=1, name="Kick")
    general.did(lambda: None)       # by hand
    out = studio("undo_last")
    assert not out["ok"] and "changed since" in out["problems"][0]
    assert rack == ["Kick", "Kick #2", "Clap"]


# --- sidechain ---

LIMITER_NAMES = {8: "Comp threshold", 9: "Comp ratio", 10: "Comp knee", 11: "Comp attack time", 12: "Comp release time"}


@pytest.fixture
def limiter(studio):
    p = sys.modules["plugins"]
    p._chains[2] = {0: ("Fruity Limiter", 18)}
    p._param_names.update({(2, 0, i): name for i, name in LIMITER_NAMES.items()})
    p._displays.update({(2, 0, 8): lambda v: f"{-60 + 60 * v:.1f}dB",
                        (2, 0, 9): lambda v: f"{1 + (v - .5) * 38:.1f}:1" if v >= .5 else f"1:{1 + (.5 - v) * 38:.1f}",
                        (2, 0, 10): lambda v: f"{-100 + 200 * v:.0f}%",
                        (2, 0, 11): lambda v: f"{400 * v:.2f}ms", (2, 0, 12): lambda v: f"{4000 * v:.2f}ms"})
    return studio


def test_sidechain(limiter):
    out = limiter("sidechain", trigger_track=1, track=2)
    assert out["all_ok"] and out["limiter_added"] is False and out["trigger_send"] == "silent"
    assert out["settings"]["comp ratio"] == "6.0:1" and out["settings"]["comp threshold"] == "-24.0dB"
    assert limiter.windows.sidechain == out["sidechain_input"] == 1
    assert mixer()._route_send_levels[(1, 2)] == 0
    limiter("undo_last")
    assert (1, 2) not in mixer()._routes


def test_sidechain_leaves_an_audible_send_alone(limiter):
    limiter("set_send", from_track=1, to_track=2, level=0.5)
    assert "already audible" in limiter("sidechain", trigger_track=1, track=2)["trigger_send"]
    assert mixer()._route_send_levels[(1, 2)] == 0.5


def test_sidechain_refuses_impossible_settings(studio):
    assert "its own trigger" in studio.error("sidechain", trigger_track=2, track=2)
    assert "ratio must be between" in studio.error("sidechain", trigger_track=1, track=2, ratio=50)


@pytest.mark.parametrize("before, after, steps", [
    ("1/5@5", "1/6@6", 1), ("3/5@5", "1/4@4", 1), ("1/100@99", "1/100@2", 3), ("1/4@4", "2/4@4", 3)])
def test_undo_steps(before, after, steps):
    assert undo_steps(before, after) == steps
