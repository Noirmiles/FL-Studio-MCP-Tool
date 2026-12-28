"""The tools that work on the whole project, presets, written music and plans of steps."""
import json
import re
import struct
import sys
import zlib
from pathlib import Path

import anyio
import numpy as np
import pytest
from mcp import Client

from fltune import compose, export, mcp_server, mix_notes, shape
from fltune.export import Exporter
from fltune.fl_client import ParamInfo
from fltune.fl_menus import FLMenus, MenuError
from fltune.picture import Picture
from fltune.plugin_adder import PluginAdder
from fltune.presets import PresetLibrary
from fltune.project_file import saved_with
from tests.fake_fl_windows import project_file
from tests.fake_plugin_database import FakePicker
from tests.test_mcp_server import Caller, fl, mixer  # noqa: F401
from tests.test_menus_and_playlist import DirectClient, studio  # noqa: F401
from tests.fake_fl_windows import FakeWindows


def module(name):
    return sys.modules[name]


# --- FL's own functions ---

def test_reading_never_changes(studio):  # noqa: F811
    assert "setTrackName" in studio("fl_api_read", module="mixer")["functions"]
    assert studio("fl_api_read", module="mixer", function="getTrackName", args=[1]) == {"result": "Kick"}
    for name in ("setTrackName", "muteTrack", "linkTrackToChannel", "getUndone; x"):
        assert "fl_api_call" in studio.error("fl_api_read", module="mixer", function=name, args=[1, "x"]) or ";" in name
    assert mixer().getTrackName(1) == "Kick"


def test_api_call_says_whether_undo_works(studio):  # noqa: F811
    assert studio("fl_api_call", module="mixer", function="setTrackName", args=[1, "Boom"]) == {
        "result": None, "undo_last_can_revert": False}
    module("channels").grid = {(1, 0, 0)}
    assert studio("fl_api_call", module="patterns", function="clearPattern", args=[1])["undo_last_can_revert"]
    studio("undo_last")
    assert module("channels").grid == {(1, 0, 0)}


def test_api_never_saves(studio):  # noqa: F811
    for command in (92, 93, 92.0):
        assert "can't be used" in studio.error("fl_api_call", module="transport", function="globalTransport", args=[command, 1])
    assert "has no" in studio.error("fl_api_call", module="general", function="__class__")


# --- the project ---

def test_get_project(studio):  # noqa: F811
    out = studio("get_project")
    assert out["title"] == "My Song" and out["author"] is None and out["window_title"] == "Song.flp - FL Studio 21"
    assert out["channels"] == 2 and out["named_mixer_tracks"] == 3 and out["beats_per_bar"] == 4


def test_check_project(studio):  # noqa: F811
    rack = module("channels")
    mixer()._soloed.add(2)
    mixer()._track_volume[1] = 1.0
    rack.target.update({0: 0, 1: 0})
    found = {f["problem"]: f for f in studio("check_project")["found"]}
    assert any("go straight to the master" in p for p in found)
    assert found["Bass is soloed"]["fix"] == {"tool": "set_track", "arguments": {"track": 2, "soloed": False}}
    assert any("Kick's fader" in p for p in found)
    assert any("Pro-Q 3" in p and "no channel" in p for p in found)


def test_check_project_finds_boosts_that_fight(studio):  # noqa: F811
    plugins, rack = module("plugins"), module("channels")
    for track, hz in ((1, "400Hz"), (2, "430Hz")):
        plugins._chains[track] = {0: ("Fruity Parametric EQ 2", 36)}
        for i, (name, shown) in enumerate((("Band 3 level", "4.0dB"), ("Band 3 freq", hz))):
            plugins._param_names[track, 0, i] = name
            plugins._displays[track, 0, i] = lambda v, shown=shown: shown
        rack.target[track - 1] = track
    problems = [f["problem"] for f in studio("check_project")["found"]]
    assert any("Kick and Bass are both turned up around 41" in p for p in problems)


def test_set_tracks(studio):  # noqa: F811
    before = dict(mixer()._track_volume)
    out = studio("set_tracks", tracks=[1, 2], volume_change_db=-2, pan=-0.5, muted=True)
    assert out["muted_now"] == [1, 2] and [t["pan"] for t in out["tracks"]] == [-0.5, -0.5]
    assert out["tracks"][0]["volume_db"] == pytest.approx(-2.5, abs=0.1)
    studio("undo_last")
    assert not mixer()._muted and mixer()._track_volume[1] == pytest.approx(before[1])
    assert "no mixer track 500" in studio.error("set_tracks", tracks=[500], muted=True)
    assert "goes alone" in studio.error("set_tracks", tracks=[1], clear_solo_and_mute=True)
    assert "Pass tracks" in studio.error("set_tracks", tracks=[1])


def test_only_these_tracks_keeps_their_group(studio):  # noqa: F811
    mixer()._routes = {(1, 4): 1.0, (4, 0): 1.0, (2, 0): 1.0, (3, 0): 1.0, (1, 2): 1.0}
    mixer()._route_send_levels[1, 2] = 0.0          # only a sidechain
    mixer()._track_names[4] = "Drums"
    assert studio("set_tracks", tracks=[1], only=True)["muted_now"] == [2, 3]
    studio("undo_last")
    assert studio("set_tracks", tracks=[4], only=True)["muted_now"] == [2, 3]      # a group keeps what plays into it
    assert studio("set_tracks", clear_solo_and_mute=True)["muted_now"] == []


def test_group_tracks(studio):  # noqa: F811
    routes = dict(mixer()._routes)
    out = studio("group_tracks", tracks=[1, 2], name="Low end")
    group = out["group_track"]
    assert group == 4 and mixer().getTrackName(4) == "Low end"
    assert {(1, 4), (2, 4), (4, 0)} <= set(mixer()._routes) and (1, 0) not in mixer()._routes
    studio("undo_last")
    assert set(mixer()._routes) == set(routes) and mixer().getTrackName(4) == "Track 4"


def test_groups_never_go_in_circles(studio):  # noqa: F811
    mixer()._routes[1, 2] = 1.0
    assert "circles" in studio.error("group_tracks", tracks=[2, 3], name="x", group_track=1)


# --- patterns ---

def test_edit_pattern(studio):  # noqa: F811
    module("channels").grid = {(1, 0, 0), (3, 0, 4)}
    assert studio("edit_pattern", pattern=3, length_steps=64)["steps"] == 64
    studio("edit_pattern", pattern=3, loop_channel=2, loop_steps=3)
    assert module("patterns").loops == {(3, 1): 3}
    studio("undo_last", steps=2)
    assert module("patterns").loops == {(3, 1): 0} and module("patterns").getPatternLength(3) == 16
    studio("edit_pattern", pattern=1, clear=True)
    assert module("channels").grid == {(3, 0, 4)}
    studio("undo_last")
    assert (1, 0, 0) in module("channels").grid
    assert "no pattern 9" in studio.error("edit_pattern", pattern=9, clear=True)
    assert "both" in studio.error("edit_pattern", pattern=1, loop_steps=3)


def test_edit_pattern_in_an_older_fl(studio, monkeypatch):  # noqa: F811
    monkeypatch.delattr(type(module("patterns")), "clearPattern")
    assert "This version" in studio.error("edit_pattern", pattern=1, clear=True, length_steps=32)
    assert module("patterns").getPatternLength(1) == 16


# --- presets ---

@pytest.fixture
def presets(tmp_path, fl):  # noqa: F811
    root, database = tmp_path / "Patches", tmp_path / "db"
    for path, plugin in (("Plugin presets/Generators/Sytrus/Pad/Warm.fst", "Sytrus"),
                         ("Plugin presets/Effects/Fruity Limiter/For drums.fst", "Fruity Limiter"),
                         ("Plugin presets/VST/Serum/Warm bass.fst", "Serum"), ("Channel presets/Bass/Sub.fst", "")):
        file = root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(plugin)
    database.mkdir()
    client = DirectClient(bridge_dir=tmp_path)
    client.script = fl
    menus = FLMenus(client, FakeWindows(), pace=0.05)
    call = Caller(mcp_server.build_server(
        client, require_wake=False, menus=menus, preset_files=PresetLibrary(lambda: [root], {"Serum": "instrument"}.get),
        adder=PluginAdder(client, database, FakePicker(database), load_timeout_s=0.6, pace=0.05)))
    call.root = root
    return call


def test_find_and_add_presets(presets):
    out = presets("find_presets", query="warm")
    assert [(p["name"], p["plugin"], p["folder"]) for p in out["presets"]] == [("Warm", "Sytrus", "Pad"), ("Warm bass", "Serum", None)]
    added = presets("add_preset", path=out["presets"][0]["path"], track=7)
    assert (added["added"], added["channel"], added["name"]) == ("Sytrus", 3, "Warm") and module("channels").target[2] == 7
    limiter = presets("find_presets", query="drums", kind="effect")["presets"][0]
    assert "mixer track" in presets.error("add_preset", path=limiter["path"])
    assert presets("add_preset", path=limiter["path"], track=5) == {
        "added": "Fruity Limiter", "preset": "For drums", "track": 5, "slot": 1}


def test_only_known_files_are_loaded(presets, tmp_path):
    other = tmp_path / "secret.fst"
    other.write_text("x")
    for path in (str(other), r"\\server\share\x.fst"):
        assert "find_presets" in presets.error("add_preset", path=path)


def test_list_presets(studio):  # noqa: F811
    module("plugins").__dict__["presets"] = {(3, 0): [f"Tone {i}" for i in range(250)]}
    out = studio("list_presets", track=3, slot=1, name_contains="tone 24")
    assert out["presets"][:2] == ["Tone 24", "Tone 240"] and out["count"] == out["looked_at"] == 250
    assert studio("list_presets", track=3, slot=1, limit=2)["looked_at"] == 100


# --- sound ---

def _params(*rows):
    return [ParamInfo(index=i, name=name, value=value, display=shown) for i, (name, value, shown) in enumerate(rows)]


def test_shape_picks_the_right_knobs():
    synth = _params(("Filter 1 - High", 0, "0%"), ("Filter 1 - Cutoff frequency", 0.4, "40%"), ("Cutoff envelope amount", 0.5, "0%"),
                    ("Band 1 freq", 0.5, "500Hz"), ("Mix", 1.0, "100%"), ("Reverb on", 0, "Off"), ("Pitch decay", 0.2, "20%"))
    assert [m.name for m in shape.plan(synth, "brighter", 0.1)] == ["Filter 1 - Cutoff frequency"]
    assert shape.plan(synth, "darker", 0.1)[0].to == pytest.approx(0.3)
    assert shape.plan(synth, "wetter", 0.1) == [] and shape.plan(synth, "longer", 0.1) == []       # at its end; a pitch


def test_shape_sound(studio):  # noqa: F811
    plugins = module("plugins")
    plugins._param_names[3, 2, 4] = "Drive"
    plugins._displays[3, 2, 4] = lambda v: f"{v:.2f}"
    assert studio("shape_sound", goal="dirtier", track=3, slot=3, preview=True)["would_turn"][0]["to"] == 0.12
    assert plugins._param_state.get((3, 2, 4)) is None
    assert studio("shape_sound", goal="dirtier", track=3, slot=3)["turned"][0]["after"] == "0.12"
    studio("undo_last")
    assert plugins._param_state[3, 2, 4] == 0
    assert "No knob" in studio.error("shape_sound", goal="wider", track=3, slot=3)


# --- writing music ---

@pytest.mark.parametrize("scale", compose.SCALES)
def test_everything_stays_in_the_scale(scale):
    inside = {(9 + s) % 12 for s in compose.SCALES[scale]}
    notes = compose.melody(f"A {scale}", ["i"], 8, seed=3)
    assert {n.pitch % 12 for n in notes} <= inside
    assert all(0 <= n.start < 32 and n.start + n.length <= 32.001 for n in notes) and notes[-1].pitch % 12 == 9


def test_chords():
    assert compose.chord("V7", 0, "major") == (7, (0, 4, 7, 10)) and compose.chord("bVII", 0, "minor") == (10, (0, 4, 7))
    assert compose.chord("ii°", 9, "minor") == (11, (0, 3, 6)) and compose.chord("VI", 9, "minor")[0] == 5
    notes = compose.chords("C major", ["I", "V", "vi", "IV"], 4)
    bars = [sorted(n.pitch % 12 for n in notes if n.start == b * 4) for b in range(4)]
    assert set(bars[1]) == {7, 11, 2} and set(bars[2]) == {9, 0, 4}
    for bad in ("H", "", "viii"):
        with pytest.raises(ValueError, match="not a chord"):
            compose.chord(bad, 0, "major")
    with pytest.raises(ValueError, match="not a key"):
        compose.parse_key("H minor")
    assert compose.parse_key("f# m") == (6, "minor") and compose.parse_key("Bb bhairav") == (10, "raga bhairav")


@pytest.mark.parametrize("style", compose.DRUMS)
def test_drums_fit_the_step_grid(style):
    for part in compose.drums(style, 4)["parts"].values():
        assert len(part["steps"]) == len(part["velocity"]) == 64 and set(part["steps"]) <= {"x", "."}
        assert [c == "x" for c in part["steps"]] == [v is not None for v in part["velocity"]]


def test_same_seed_same_idea():
    assert compose.bass("E minor", [], 4, style="walking", seed=2) == compose.bass("E minor", [], 4, style="walking", seed=2)
    assert compose.melody("E minor", [], 4, seed=1) != compose.melody("E minor", [], 4, seed=2)


def test_compose_tool(studio):  # noqa: F811
    assert studio("compose", part="bass", key="A minor", bars=1)["notes"][0]["note"] == "A3"
    assert "both channel and name" in studio.error("compose", part="bass", channel=1)
    assert "set_steps" in studio.error("compose", part="drums", channel=1, name="Kick")
    assert "no drum style" in studio.error("compose", part="drums", style="polka")


# --- plans, and looking without touching ---

def test_plan_checks_everything_first(studio):  # noqa: F811
    good = {"tool": "set_track", "arguments": {"track": 1, "pan": 0.5}}
    for bad, why in (({"tool": "nope"}, "no tool nope"), ({"tool": "run_plan", "arguments": {"steps": []}}, "no tool run_plan"),
                     ({"tool": "set_track", "arguments": {"track": 1, "loud": 1}}, "no loud"),
                     ({"tool": "set_track", "arguments": {"track": "x"}}, "track")):
        out = studio("run_plan", steps=[good, bad])
        assert out["ran"] == 0 and out["problems"][0]["step"] == 2 and why in out["problems"][0]["problem"]
    assert mixer().getTrackPan(1) == 0
    assert studio("run_plan", steps=[good], check_only=True) == {"ok": True, "ran": 0, "problems": []}


def test_plan_stops_and_can_be_undone(studio):  # noqa: F811
    steps = [{"tool": "set_track", "arguments": {"track": t, "pan": 0.5}} for t in (1, 2, 900, 3)]
    out = studio("run_plan", steps=steps)
    assert (out["ok"], out["ran"], out["failed_step"], len(out["steps_left"])) == (False, 2, 3, 2)
    assert mixer().getTrackPan(2) == 0.5 and mixer().getTrackPan(3) == 0
    studio(out["to_undo_all"]["tool"], **out["to_undo_all"]["arguments"])
    assert mixer().getTrackPan(1) == mixer().getTrackPan(2) == 0


def test_changes_switched_off(studio):  # noqa: F811
    studio("allow_changes", allowed=False)
    for name, args in (("set_track", {"track": 1, "pan": 1}), ("undo_last", {}),
                       ("fl_api_call", {"module": "mixer", "function": "setTrackName", "args": [1, "x"]})):
        assert "switched off" in studio.error(name, **args)
    assert studio("run_plan", steps=[{"tool": "set_track", "arguments": {"track": 1, "pan": 1}}])["ran"] == 0
    assert studio("get_track", track=1)["pan"] == 0 and studio("transport", action="play")
    studio("allow_changes", allowed=True)
    assert studio("set_track", track=1, pan=1)


def test_the_ai_cant_unlock_a_locked_server(tmp_path, fl, monkeypatch):  # noqa: F811
    monkeypatch.setenv("FLTUNE_READ_ONLY", "1")
    client = DirectClient(bridge_dir=tmp_path)
    client.script = fl
    call = Caller(mcp_server.build_server(client, require_wake=False, menus=FLMenus(client, FakeWindows(), pace=0.05)))
    assert "FLTUNE_READ_ONLY" in call.error("allow_changes", allowed=True)
    assert "FLTUNE_READ_ONLY" in call.error("set_track", track=1, pan=1)


def test_resources(studio):  # noqa: F811
    async def go():
        async with Client(studio.server) as c:
            found = [str(r.uri) for r in (await c.list_resources()).resources]
            return found, (await c.read_resource("fl://mixer")).contents[0].text
    found, text = anyio.run(go)
    assert "fl://project" in found and json.loads(text)["tracks"][1]["name"] == "Kick"


# --- pictures ---

def test_png_is_a_real_picture():
    data = bytes([10, 20, 200, 0]) * (400 * 100)
    png = Picture(400, 100, data).png(longest=200)
    assert png[:8] == b"\x89PNG\r\n\x1a\n" and struct.unpack(">2I", png[16:24]) == (200, 50)
    body = png[png.index(b"IDAT") + 4:]
    assert zlib.decompress(body[:-16])[:4] == bytes([0, 200, 20, 10])


def test_look_at_fl(studio, monkeypatch):  # noqa: F811
    asked = []
    monkeypatch.setattr(type(studio.windows), "look", lambda self, w: asked.append(w) or Picture(2, 2, bytes(16)), raising=False)
    monkeypatch.setattr("time.sleep", lambda s: None)
    result = studio.raw("look_at_fl", window="mixer")
    assert result.content[0].type == "image" and module("ui").shown == 0
    studio.raw("look_at_fl", track=3, slot=1)
    assert asked == ["mixer", "Pro-Q 3"]
    monkeypatch.setattr(type(studio.windows), "look", lambda self, w: None, raising=False)
    assert "isn't open" in studio.error("look_at_fl", window="playlist")


def test_show_in_fl(studio):  # noqa: F811
    studio("show_in_fl", window="playlist", message="Look at bar 9")
    assert module("ui").focused == 2 and module("ui").hint == "Look at bar 9"
    assert "what to show" in studio.error("show_in_fl")


# --- finished files ---

@pytest.fixture
def song(tmp_path):
    import soundfile
    rate = 22050
    t = np.arange(rate * 32) / rate
    y = 0.2 * np.sin(2 * np.pi * 440 * t) + np.where(t > 16, 0.3 * np.sin(2 * np.pi * 60 * t), 0)
    path = tmp_path / "Rendered" / "Song" / "Song.wav"
    path.parent.mkdir(parents=True)
    soundfile.write(str(path), np.column_stack([y, y]).astype("float32"), rate)
    return path


def test_review_export(studio, song):  # noqa: F811
    out = studio("review_export", path=str(song), tempo=120, bars_per_part=4)
    assert [p["bar"] for p in out["parts"]] == [1, 5, 9, 13]
    assert out["parts"][0]["low_end_percent"] < 5 < 50 < out["parts"][3]["low_end_percent"]
    assert out["parts"][3]["level_db"] > out["parts"][0]["level_db"]
    assert any("quieter" in f["problem"] for f in studio("review_export", path=str(song), target="club")["fix"])


def test_newest_exports_first(tmp_path, song):
    exporter = Exporter(None, None, folder=tmp_path / "Rendered")
    (tmp_path / "Rendered" / "notes.mid").write_bytes(b"x")
    assert exporter.recent() == [song]


class _Process:
    code = None
    def poll(self): return self.code


def test_export_a_closed_project(tmp_path, fl, monkeypatch):  # noqa: F811
    project = tmp_path / "Old Song.flp"
    project.write_bytes(project_file([]))
    windows, started = FakeWindows(), []
    windows.running = lambda: False
    menus = FLMenus(None, windows, pace=0.05)
    process = _Process()
    monkeypatch.setattr(export.subprocess, "Popen", lambda args, **kw: started.append(args) or process)
    exporter = Exporter(None, menus, folder=tmp_path / "Rendered", program=lambda version: Path(f"FL{version}.exe"))
    render = exporter.start_file(str(project))
    assert started[0][:3] == [f"FL{saved_with(project)}.exe", "/R", "/Ewav"] and started[0][4] == str(project)
    assert exporter.busy() and render.files() == []
    (render.folder / "Old Song.wav").write_bytes(b"x")
    process.code = 0
    assert not exporter.busy() and [p.name for p in render.files()] == ["Old Song.wav"]
    windows.running = lambda: True
    for path, why in ((str(project), "is open"), (r"\\server\x.flp", "network"), (str(tmp_path / "no.flp"), "no project file")):
        with pytest.raises(MenuError, match=why):
            exporter.start_file(path)


def test_program_for_a_project(tmp_path, monkeypatch):
    for name in ("FL Studio 21", "FL Studio 2026"):
        (tmp_path / name / "Data" / "Patches" / "Packs").mkdir(parents=True)
        (tmp_path / name / "FL64.exe").write_bytes(b"")
    monkeypatch.setattr(export, "browser_folders", lambda: [tmp_path / "FL Studio 21" / "Data" / "Patches" / "Packs"])
    monkeypatch.setattr(export, "file_major", lambda path: 26 if "2026" in path else 21)
    used = {v: export.installed_fl(v).parent.name for v in (20, 21, 24, 26, 30, None)}
    assert used == {20: "FL Studio 21", 21: "FL Studio 21", 24: "FL Studio 2026", 26: "FL Studio 2026",
                    30: "FL Studio 2026", None: "FL Studio 21"}


# --- the notes ---

@pytest.mark.parametrize("query, words", [("snare attack", "10–30 ms"), ("rap vocal serial compression", "1176"),
                                          ("streaming normalization", "-14 LUFS")])
def test_the_long_guides_are_searched(query, words):
    found = mix_notes.search(query)
    assert any("guides/" in r["source"] and words in r["text"] for r in found)


def test_sources_arent_advice():
    assert not any(re.search(r": Sources", heading) for _, heading, _ in mix_notes._bundled())


def test_a_picker_that_isnt_ready_gets_enter_again(presets, monkeypatch):
    """As FL does the first time after it starts."""
    pressed = []
    real = FakePicker.press

    def press(self, key):
        pressed.append(key)
        if len(pressed) > 2:
            real(self, key)
    monkeypatch.setattr(FakePicker, "press", press)
    path = presets("find_presets", query="warm", plugin="Sytrus")["presets"][0]["path"]
    assert presets("add_preset", path=path)["channel"] == 3 and len(pressed) == 3
