"""MCP server: lets Claude and other MCP clients work on an FL Studio mix.

Run with `python -m fltune.mcp_server` (stdio). A thin layer over FLClient and
SafetyLayer. Everything reversible goes through SafetyLayer, and one tool
call is one undo step. stdout belongs to the protocol; log to stderr.

Callers see FL's own numbering: slots 1-10, and pan from -1 to 1.
"""
import functools
import logging
import math
import random
import re
import sys
import threading
import time
from dataclasses import replace
from pathlib import Path
from typing import Any, Callable, Literal, Optional

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import BaseModel, Field

from fltune import error_log, mix_notes, samples, setup_command, status
from fltune.automation import MAX_POINTS, Automation, shaped
from fltune.curves import Physical
from fltune.export import Exporter, Render
from fltune.fl_client import ChannelStrip, FLClient, FLClientError, TrackInfo
from fltune.fl_files import Point
from fltune.fl_menus import LIMITER, FLMenus, MenuError
from fltune.mix_check import LevelWatch, check as check_levels
from fltune.piano_roll import MAX_NOTES, Note, PianoRoll, PianoRollError, Score, pitch_name, pitch_number
from fltune.playlist import MAX_BAR, Playlist, Song
from fltune.plugin_adder import PluginAddError, PluginAdder
from fltune.plugin_library import (
    EFFECT, INSTRUMENT, Plugin, PluginLibrary, database_dir, engineer_gear as gear_in_notes, engineers_using,
)
from fltune.project_file import AUTOMATION, Clip
from fltune.safety import INSTRUMENT_SLOT, SafetyLayer

SCRIPT_VERSION = 10   # must match fltune/fl/device_fltune.py
MAX_WAV_SECONDS = 600
EXPORT_WAIT_S = 40      # AI apps give up on a tool that takes much longer
EQ_BANDS = ("low", "mid", "high")
_DEFAULT_NAME = re.compile(r"^(Insert|Track) \d+$")

_NO_PORT = (
    "The FLTune-Midi port was not found. Start loopMIDI, make sure it has a port "
    "named FLTune-Midi, then restart FL Studio."
)
_OLD_SCRIPT = (
    "The FLTune Support script in FL Studio is out of date. Restart FL Studio "
    "to load the new one. If that doesn't help, run: fl-studio-mcp-tool setup"
)

INSTRUCTIONS = """\
Tools for mixing in FL Studio. Call fl_status first if anything fails.

- Read before you write: get_mixer, then get_track, then get_plugin_params.
- Track 0 is the Master. Slots are numbered 1-10, as in FL Studio.
- volume and send level are fader positions from 0 to 1. Prefer volume_db, which
  is exact: "3 dB quieter" is the current volume_db minus 3. Pan is -1 (left) to
  1 (right).
- Plugin values are 0 to 1. To set what the plugin shows instead, pass a unit
  (Hz, dB, ms, %): the knob is turned until the display matches. Displays without
  a unit ("35") count as the unit you pass.
- Instruments sit in the channel rack: get_channels, then get_plugin_params and
  set_plugin_params with channel instead of track and slot.
- Melodies and chords: get_notes, write_notes and edit_notes work on one channel in
  the selected pattern. Positions are in beats from 0. FL Studio calls middle C
  (60) C5, one octave higher than most programs. Drums are easier with set_steps.
- "What's wrong with my mix?": watch_levels start, let the song play, then
  watch_levels finish. It starts playback, so say so first.
- Each changing call is one undo step. undo_last restores the values from before
  the change, even if the user has since moved the same control by hand.
- You cannot hear the mix. analyze_audio gives measurements only; ask the user
  how a change sounds, and make small changes they can judge.
- To add a plugin: find_plugins by what it should do ("remove clicks"), prefer a
  specific tool over a general one, then add_effect or add_instrument with the
  exact name. Add one or two at a time and read the new plugin's parameters
  before changing them. Don't add what a plugin already on the track can do.
- remove_effect and remove_channel delete. Ask first unless the user asked for it.
- The arrangement: get_playlist, then edit_playlist and insert_bars. For an intro,
  insert_bars(1, 4), then loop a part's clips there. To play that part through other
  effects only in the intro: clone_channel, give the copy its own mixer track,
  write its notes into a new pattern, and place that pattern.
- New sounds: find_samples searches the user's own sample folders, then add_sample puts
  one-shots in the channel rack (for set_steps and write_notes) and place_audio puts a
  loop, vocal or effect in the playlist. Offer a few choices by name; you can't hear them.
- Knobs that move during the song (filter sweeps, fades, risers) are automation:
  automate, then get_automation and edit_automation. For a build-up into a drop, end the
  sweep on the drop's bar and add a point there with hold that jumps back.
- To check a mix without the user playing it: export_song, then analyze_audio with the
  file's path. Exports go to a new folder and never replace a file.
- Samples and audio clips in the playlist: edit_clips trims, splits, moves and mutes any clip. To loop
  part of one, split it at both ends, then copy the piece with edit_playlist. It can't
  separate stems; in FL Studio that is Extract stems from sample in the clip's menu.
- loop_bars repeats a few bars while the user judges a change; clear it afterwards.
- For a quick tone change set_track_eq needs no plugin. For groove, use set_swing and
  set_step_details.
- "Pump" or "duck to the kick" is sidechain. Trigger it from the kick's own mixer
  track; a whole drum bus also ducks on hats and snares.
- Never save the project yourself. If get_playlist asks for a save, ask the user.
- If something keeps failing, offer get_error_report for a bug report.
- The order of effects matters: new ones go in the next free slot, after the
  others. Repair tools belong first, so tell the user when one should be moved.
"""

_READ = ToolAnnotations(readOnlyHint=True, openWorldHint=False)
_WRITE = ToolAnnotations(readOnlyHint=False, destructiveHint=False, openWorldHint=False)
_DELETE = ToolAnnotations(readOnlyHint=False, destructiveHint=True, openWorldHint=False)
EXPECTED = (FLClientError, MenuError, PianoRollError, PluginAddError, ValueError)     # these explain themselves


class ParamChange(BaseModel):
    index: int = Field(ge=0, description="Parameter index from get_plugin_params")
    value: float = Field(description="0 to 1, or a real value when unit is given")
    unit: Optional[str] = Field(None, description="Hz, kHz, dB, ms, s or %; omit for 0 to 1")


class AutomationPoint(BaseModel):
    bar: float = Field(ge=1, le=MAX_BAR, description="Where in the song: 1 is the start, 1.25 one beat later in 4/4")
    value: float = Field(description="0 to 1 (pan: -1 to 1), or a real value when unit is given")
    unit: Optional[str] = Field(None, description="Hz, kHz, dB, ms, s or %, as in set_plugin_params; dB for volume")
    curve: float = Field(0, ge=-1, le=1, description="Bend of the line that ends here: above 0 it moves early, below 0 late")
    hold: bool = Field(False, description="Stay at the last value until this bar, then jump")


class ClipAt(BaseModel):
    track: int = Field(ge=1, le=500, description="Playlist track, from 1")
    bar: float = Field(ge=1, le=MAX_BAR, description="Any place inside the clip; its starting bar is best")


class AddClip(BaseModel):
    track: int = Field(ge=1, le=500, description="Playlist track to put it on, from 1")
    bar: float = Field(ge=1, le=MAX_BAR, description="Where it starts: 1 is the start of the song, 1.25 one beat later in 4/4")
    pattern: Optional[int] = Field(None, ge=1, description="Number of the pattern to place, or")
    copy_track: Optional[int] = Field(None, ge=1, description="playlist track of a clip to copy, with its length and trim")
    copy_bar: Optional[float] = Field(None, ge=1, description="and its starting bar")
    times: int = Field(1, ge=1, le=64, description="How many in a row, end to end")


class ClipChange(BaseModel):
    track: int = Field(ge=1, le=500, description="Playlist track of the clip, from 1")
    bar: float = Field(ge=1, le=MAX_BAR, description="Any place inside the clip; its starting bar is best")
    trim_start: Optional[float] = Field(None, ge=1, le=MAX_BAR, description="Bar where it should start; the sound stays in place")
    trim_end: Optional[float] = Field(None, ge=1, le=MAX_BAR, description="Bar where it should end")
    move_to_bar: Optional[float] = Field(None, ge=1, le=MAX_BAR, description="Drag it so it starts here, after trimming")
    move_to_track: Optional[int] = Field(None, ge=1, le=500, description="Drag it to this playlist track")
    split_at: list[float] = Field(default_factory=list, max_length=32, description="Bars to cut it at, after trimming and moving")
    muted: Optional[bool] = Field(None, description="Silence the clip, or bring it back")


class NoteChange(BaseModel):
    pitch: int | str = Field(description='0 to 127, or a name as FL Studio writes it: "C5" is middle C (60)')
    start: float = Field(ge=0, le=8000, description="Beats from the start of the pattern; the first beat is 0")
    length: float = Field(gt=0, le=8000, description="Length in beats: 1 is a quarter note in 4/4")
    velocity: float = Field(0.78, ge=0, le=1)
    slide: bool = False


def _notes_view(score: Score, limit: int = MAX_NOTES) -> dict:
    def beats(ticks: int) -> float:
        return round(ticks / score.ppq, 4)
    notes = sorted(score.notes, key=lambda n: (n.time, n.number))
    return {"pattern": score.pattern, "count": len(notes), "notes": [
        {"pitch": n.number, "note": pitch_name(n.number), "start": beats(n.time), "length": beats(n.length),
         "velocity": round(n.velocity or 0, 3), **({"slide": True} if n.slide else {}),
         **({"muted": True} if n.muted else {})} for n in notes[:limit]]}


def _finite(value: Any) -> Any:
    """Silence measures as -inf, which JSON can't carry."""
    if isinstance(value, dict):
        return {k: _finite(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_finite(v) for v in value]
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def _track_view(t: TrackInfo) -> dict:
    return {
        "track": t.idx, "name": t.name, "volume": round(t.volume, 4), "volume_db": t.volume_db,
        "pan": round(t.pan * 2 - 1, 4), "muted": t.muted, "soloed": t.soloed,
    }


def _channel_view(c: ChannelStrip) -> dict:
    return {
        "channel": c.index + 1, "name": c.name, "instrument": c.plugin_name or None,
        "volume": None if c.volume is None else round(c.volume, 4), "volume_db": c.volume_db,
        "pan": None if c.pan is None else round(c.pan, 4),
        "muted": c.muted, "soloed": c.soloed, "mixer_track": c.mixer_track,
    }


def _bars(steps: str) -> str:
    """'x...x...x...x...' as groups of four, which are easier to count."""
    return " ".join(steps[i:i + 4] for i in range(0, len(steps), 4))


def _capture_and_analyze(seconds: float) -> dict:
    """Record on a helper thread: WASAPI loopback delivers nothing at all
    while the output is silent, so the read would otherwise never return."""
    from fltune.audio.analyzer import analyze_wav
    from fltune.audio.capture import capture_loopback
    box: dict = {}
    abandoned = threading.Event()

    def record() -> None:
        try:
            box["path"] = capture_loopback(duration_s=seconds)
            if abandoned.is_set():
                Path(box["path"]).unlink(missing_ok=True)
        except Exception as exc:  # noqa: BLE001
            box["error"] = exc

    worker = threading.Thread(target=record, daemon=True)
    worker.start()
    worker.join(seconds + 5)
    if worker.is_alive():
        abandoned.set()
        raise ToolError("No sound reached the default Windows output. Check that FL "
                        "Studio plays through it (not through an ASIO-only device).")
    if "error" in box:
        raise ToolError(f"Recording failed: {box['error']}")
    try:
        return analyze_wav(box["path"])
    finally:
        Path(box["path"]).unlink(missing_ok=True)


def _analyze_file(wav_path: str) -> dict:
    import soundfile
    from fltune.audio.analyzer import analyze_wav
    path = Path(wav_path)
    if path.suffix.lower() != ".wav" or not path.is_file():
        raise ToolError(f"Not a WAV file: {wav_path}")
    if soundfile.info(str(path)).duration > MAX_WAV_SECONDS:
        raise ToolError(f"WAV is longer than {MAX_WAV_SECONDS // 60} minutes")
    return analyze_wav(path)


def _plugin_view(p: Plugin) -> dict:
    view = {"name": p.name, "for": list(p.jobs), "vendor": p.vendor}
    engineers = engineers_using(p)
    return {**view, "in_notes_about": engineers} if engineers else view


def build_server(client: Optional[FLClient] = None, require_wake: bool = True,
                 library: Optional[PluginLibrary] = None,
                 adder: Optional[PluginAdder] = None, roll: Optional[PianoRoll] = None,
                 menus: Optional[FLMenus] = None, playlist: Optional[Playlist] = None,
                 sounds: Optional[samples.SampleLibrary] = None, exporter: Optional[Exporter] = None) -> MCPServer:
    client = client if client is not None else FLClient()
    library = library if library is not None else PluginLibrary(database_dir(client.bridge_dir))
    adder = adder if adder is not None else PluginAdder(client, library.database)
    menus = menus if menus is not None else FLMenus(client)
    playlist = playlist if playlist is not None else Playlist(client, menus)
    sounds = sounds if sounds is not None else samples.SampleLibrary()
    exporter = exporter if exporter is not None else Exporter(client, menus)
    automation = Automation(client, menus, playlist)
    safety = SafetyLayer(client, roll=roll)
    lock = threading.Lock()   # tools run on worker threads; FL gets one at a time
    automated: set[int] = set()     # channels of the automation clips we made
    watch: list[dict] = []      # the running level watch, and whether it started playback
    server = MCPServer("fl-studio-mcp-tool", title="FL Tune Support",
                       instructions=INSTRUCTIONS, log_level="WARNING")

    def check_wake() -> None:
        if require_wake and not client.ensure_wake():
            raise ToolError(_NO_PORT)

    def explain(exc: Exception) -> ToolError:
        return ToolError(_OLD_SCRIPT if "unknown op" in str(exc) else str(exc))

    def tool(annotations: ToolAnnotations, uses_fl: bool = True) -> Callable:
        def wrap(fn: Callable) -> Callable:
            @functools.wraps(fn)
            def run(*args, **kwargs):
                try:
                    if not uses_fl:
                        return fn(*args, **kwargs)
                    with lock:
                        check_wake()
                        if annotations is _READ:
                            return fn(*args, **kwargs)
                        safety.before_change()
                        try:
                            return fn(*args, **kwargs)
                        finally:
                            safety.after_change()
                except ToolError as exc:
                    error_log.failed(fn.__name__, kwargs, exc, expected=True)
                    raise
                except Exception as exc:  # noqa: BLE001
                    error_log.failed(fn.__name__, kwargs, exc, isinstance(exc, EXPECTED))
                    raise explain(exc) from exc
            return server.tool(annotations=annotations)(run)
        return wrap

    def find_track(track: int) -> TrackInfo:
        for t in client.get_all_tracks():
            if t.idx == track:
                return t
        raise ToolError(f"There is no mixer track {track}")

    def find_plugin(track: int, slot: int) -> str:
        for s in client.get_track_chain(track):
            if s.slot == slot - 1:
                return s.plugin_name
        raise ToolError(f"Track {track} slot {slot} is empty")

    def find_channel(channel: int) -> ChannelStrip:
        rack = client.get_channel_rack()
        if not 1 <= channel <= len(rack):
            raise ToolError(f"There is no channel {channel}; the channel rack has {len(rack)}")
        return rack[channel - 1]

    def named_channel(channel: int, name: str) -> ChannelStrip:
        found = find_channel(channel)
        if found.name.strip().lower() != name.strip().lower():
            raise ToolError(f"Channel {channel} is {found.name}, not {name}. Nothing was changed.")
        return found

    def locate(track: Optional[int], slot: Optional[int], channel: Optional[int]) -> tuple[int, int, str, dict]:
        """Where a plugin is: FL's own track and slot, its name, and how to say it."""
        if channel is not None:
            if track is not None or slot is not None:
                raise ToolError("Pass either channel, or track and slot")
            name = find_channel(channel).plugin_name
            if not name:
                raise ToolError(f"Channel {channel} has no instrument plugin")
            return channel - 1, INSTRUMENT_SLOT, name, {"channel": channel}
        if track is None or slot is None:
            raise ToolError("Pass track and slot for an effect, or channel for an instrument")
        return track, slot - 1, find_plugin(track, slot), {"track": track, "slot": slot}

    def installed(name: str, kind: str) -> Plugin:
        plugin = library.get(name, kind)
        if plugin is None:
            close = [p.name for p in library.search(name, kind)[:5]]
            hint = f" Similar: {', '.join(close)}." if close else " Use find_plugins to search."
            raise ToolError(f"There is no {kind} named {name!r} in FL Studio's plugin list.{hint}")
        return plugin

    def unit_range(name: str, value: float) -> None:
        if not 0.0 <= value <= 1.0:
            raise ToolError(f"{name} must be between 0 and 1, got {value}")

    def decibels(volume_db: float, volume: Optional[float]) -> None:
        if volume is not None:
            raise ToolError("Pass volume or volume_db, not both")
        if not -100 <= volume_db <= 20:
            raise ToolError(f"volume_db must be between -100 and 20, got {volume_db}. For silence, mute.")

    def run_group(label: str, steps: list[tuple[str, Callable[[], None]]]) -> list[str]:
        """Run the writes as one undo step; say what was done if one fails."""
        done: list[str] = []
        safety.log.begin_group(label)
        try:
            for name, step in steps:
                try:
                    step()
                except (FLClientError, ValueError) as exc:
                    applied = (f" Already applied: {', '.join(done)}. Use undo_last to "
                               "revert that." if done else " Nothing was changed.")
                    raise ToolError(f"{name} failed: {explain(exc)}.{applied}") from exc
                done.append(name)
        finally:
            safety.log.end_group()
        return done

    def settled(read: Callable[[], dict], wanted: dict) -> dict:
        """What FL shows once it caught up: FL 21 takes some ms to report a change."""
        deadline = time.monotonic() + 0.5
        while True:
            now = read()
            if time.monotonic() > deadline or all(
                    v is None or now[k] is not None and abs(now[k] - v) < 0.002 for k, v in wanted.items()):
                return now
            time.sleep(0.02)

    def named_plugin(track: int, slot: int, plugin: str) -> str:
        actual = find_plugin(track, slot)
        if actual.strip().lower() != plugin.strip().lower():
            raise ToolError(f"Track {track} slot {slot} holds {actual}, not {plugin}. Nothing was changed.")
        return actual

    def patterns_view() -> dict:
        selected, found = client.get_patterns()
        return {"selected": selected,
                "patterns": [{"pattern": p.number, "name": p.name, "steps": p.steps} for p in found]}

    def eq_view(track: int) -> dict:
        def band(part: int) -> dict:
            gain, freq, width = (client.control(what, track, part) for what in ("eq_gain", "eq_freq", "eq_width"))
            return {"gain_db": gain.after / 100, "freq": freq.shown, "width_percent": round(width.after / 655.36)}
        return {name: band(part) for part, name in enumerate(EQ_BANDS)}

    def image_view(track: int) -> dict:
        def now(what: str) -> float:
            return client.control(what, track).after
        return {"stereo_separation": round(now("stereo"), 3), "swap_channels": bool(now("swap")),
                "invert_polarity": bool(now("invert")), "effects_on": bool(now("effects"))}

    # --- reading ---------------------------------------------------------

    @tool(_READ, uses_fl=False)
    def fl_status() -> dict[str, Any]:
        """Check the connection to FL Studio and say how to fix it if it is down."""
        def down(problem: str) -> dict:
            return {"connected": False, "problem": problem}
        with lock:
            if not client.bridge_dir.exists():
                return down("The FLTune Support script is not installed. Open FL "
                            "Studio once so it makes its folders, run fl-studio-mcp-tool setup, "
                            "then restart FL Studio.")
            if require_wake and not client.ensure_wake():
                return down(_NO_PORT)
            try:
                info = client.get_info()
            except FLClientError as exc:
                if "unknown op" in str(exc):
                    return down(_OLD_SCRIPT)
                return down(f"{exc} In FL Studio, open Options > MIDI settings, enable the "
                            "FLTune-Midi input and set its controller type to FLTune Support. "
                            "In FL Studio 21, also give the FLTune-Midi output the same port "
                            "number as that input.")
            if info.get("script_version") != SCRIPT_VERSION:
                return down(_OLD_SCRIPT)
            return {"connected": True, "midi_api_version": info.get("api_version"),
                    "can_set_send_levels": bool(info.get("send_levels")),
                    "tempo": client.get_tempo()}

    @tool(_READ)
    def get_mixer(include_unused: bool = False) -> dict[str, Any]:
        """Tempo, playback and every mixer track's name, volume, pan, mute and solo.

        Tracks that still have FL's default name and settings are left out and
        counted; pass include_unused to list them too."""
        state = client.get_mixer_state()
        views = [_track_view(t) for t in state.tracks]
        shown = [
            v for v in views
            if include_unused or v["track"] in (0, state.focused_track)
            or not _DEFAULT_NAME.match(v["name"]) or v["pan"] or v["muted"] or v["soloed"]
            or abs(v["volume"] - 0.8) > 0.001
        ]
        return {"tempo": state.tempo, "playing": state.is_playing,
                "selected_track": state.focused_track, "tracks": shown,
                "unused_tracks_hidden": len(views) - len(shown)}

    @tool(_READ)
    def get_track(track: int) -> dict[str, Any]:
        """One mixer track: its settings, plugins by slot, sends, stereo image and built-in EQ."""
        view = _track_view(find_track(track))
        view["plugins"] = [
            {"slot": s.slot + 1, "plugin": s.plugin_name, "param_count": s.param_count}
            for s in client.get_track_chain(track)
        ]
        view["sends"] = [
            {"to_track": r.dst, "level": round(r.level, 4) if r.level_known else None}
            for r in client.get_routing(track)
        ]
        return {**view, **image_view(track), "eq": eq_view(track)}

    @tool(_READ)
    def get_channels() -> dict[str, Any]:
        """The channel rack: each channel's name, instrument, volume, pan, mute,
        solo and the mixer track it plays through."""
        return {"channels": [_channel_view(c) for c in client.get_channel_rack()]}

    @tool(_READ)
    def get_patterns() -> dict[str, Any]:
        """The patterns in use, with their length in steps (16 are one bar in 4/4), and which one is selected."""
        return patterns_view()

    @tool(_READ)
    def get_steps(channel: int, steps: int = 16) -> dict[str, Any]:
        """A channel's step sequencer in the selected pattern: x is on, . is off.

        16 steps are one bar in 4/4. Notes in the piano roll aren't steps."""
        found = find_channel(channel)
        got = client.get_steps(channel - 1, steps)
        return {"channel": channel, "name": found.name, "pattern": got.pattern,
                "pattern_name": got.pattern_name, "steps": _bars(got.steps)}

    @tool(_READ)
    def get_plugin_params(track: Optional[int] = None, slot: Optional[int] = None,
                          channel: Optional[int] = None, name_contains: str = "",
                          limit: int = 100) -> dict[str, Any]:
        """A plugin's parameters: index, name, value (0 to 1) and displayed text.

        Pass track and slot for an effect, or channel for an instrument. Large
        plugins have hundreds; narrow them with name_contains."""
        at, fl_slot, _, where = locate(track, slot, channel)
        info = client.get_selected_plugin(track=at, slot=fl_slot)
        wanted = name_contains.strip().lower()
        found = [p for p in info.params if wanted in p.name.lower()]
        return {
            "plugin": info.plugin_name, **where,
            "params": [{"index": p.index, "name": p.name, "value": round(p.value, 5),
                        "display": p.display} for p in found[:max(1, limit)]],
            "matching": len(found),
        }

    @tool(_READ, uses_fl=False)
    def find_plugins(query: str = "", kind: Literal["effect", "instrument"] = "effect",
                     limit: int = 12, rescan: bool = False) -> dict[str, Any]:
        """Search the user's installed plugins by job, name or maker.

        Say what the plugin should do ("remove clicks", "warm tape", "de-esser").
        Without a query, counts the plugins for each job. in_notes_about names the
        engineers whose bundled notes mention that plugin or the hardware it copies.
        rescan reads FL Studio's list again; if a new plugin is still missing, the
        user has to run Find installed plugins in FL's Plugin Manager."""
        plugins = library.rescan() if rescan else library.plugins()
        if not plugins:
            raise ToolError(f"FL Studio's plugin list wasn't found in {library.database}. Open FL "
                            "Studio's Plugin Manager and click Find installed plugins.")
        if not query.strip():
            return {"kind": kind, "installed": len(library.families(kind)),
                    "by_job": library.job_counts(kind)}
        found = library.search(query, kind)
        return {"plugins": [_plugin_view(p) for p in found[:max(1, limit)]], "matching": len(found),
                "jobs_to_search": library.jobs_matching(query, kind)}

    @tool(_READ, uses_fl=False)
    def engineer_gear(engineer: str) -> dict[str, Any]:
        """Gear named in the bundled notes about a well-known engineer, and which of
        the user's plugins match it.

        A match is the same plugin or a model of the same hardware. Read the note:
        it may say what the engineer avoids."""
        name, gear = gear_in_notes(library, engineer)
        return {"engineer": name, "gear": gear}

    # --- changing --------------------------------------------------------

    @tool(_WRITE)
    def set_plugin_params(plugin: str, changes: list[ParamChange], track: Optional[int] = None,
                          slot: Optional[int] = None, channel: Optional[int] = None) -> dict[str, Any]:
        """Change several parameters of one plugin at once, and read them back.

        Pass track and slot for an effect, or channel for an instrument. `plugin` is
        the name shown there; nothing is written if another plugin is there now.
        One undo step."""
        if not changes:
            raise ToolError("changes must not be empty")
        for c in changes:
            if c.unit is None:
                unit_range(f"value for parameter {c.index}", c.value)
            elif not math.isfinite(c.value):
                raise ToolError(f"value for parameter {c.index} must be a number")
        at, fl_slot, actual, where = locate(track, slot, channel)
        if actual.strip().lower() != plugin.strip().lower():
            place = " ".join(f"{k} {v}" for k, v in where.items()).capitalize()
            raise ToolError(f"{place} holds {actual}, not {plugin}. Nothing was changed.")
        safety.log.begin_group(f"{len(changes)} setting(s) on {actual}")
        try:
            batch = safety.set_params(
                [(c.index, c.value if c.unit is None else Physical(c.value, c.unit))
                 for c in changes],
                track=at, slot=fl_slot, settle=True,
            )
        finally:
            safety.log.end_group()
        return {
            "plugin": actual, "all_ok": all(r.ok for r in batch.results),
            "results": [
                {"index": r.index, "ok": True, "before": r.before,
                 "value": round(r.value, 5), "display": r.display} if r.ok
                else {"index": r.index, "ok": False, "error": r.error}
                for r in batch.results
            ],
        }

    @tool(_WRITE)
    def add_effect(track: int, plugin: str) -> dict[str, Any]:
        """Add an installed effect to a mixer track, in the next free slot.

        `plugin` is a name from find_plugins. FL Studio's plugin picker opens for a
        moment, and the plugin's own window may open. Large plugins can take half a
        minute. One undo step, which switches the effect off."""
        chosen = installed(plugin, EFFECT)
        find_track(track)
        try:
            added = adder.add_effect(chosen, track)
        except PluginAddError as exc:
            raise ToolError(str(exc)) from exc
        safety.record_added_effect(track, added.slot, added.plugin_name)
        return {"added": added.plugin_name, "track": track, "slot": added.slot + 1,
                "plugins": [{"slot": s.slot + 1, "plugin": s.plugin_name}
                            for s in client.get_track_chain(track)]}

    @tool(_WRITE)
    def add_instrument(plugin: str) -> dict[str, Any]:
        """Add an installed instrument to the channel rack.

        `plugin` is a name from find_plugins with kind "instrument". One undo step,
        which mutes the new channel."""
        chosen = installed(plugin, INSTRUMENT)
        try:
            added = adder.add_instrument(chosen)
        except PluginAddError as exc:
            raise ToolError(str(exc)) from exc
        safety.record_added_instrument(added.channel, client.get_channels()[added.channel].name)
        return {"added": added.plugin_name or chosen.name, "channel": added.channel + 1}

    @tool(_WRITE)
    def set_effect_enabled(track: int, slot: int, plugin: str, enabled: bool) -> dict[str, Any]:
        """Switch one effect on or off, for example to compare with and without it.

        `plugin` is the name get_track shows for that slot. One undo step."""
        actual = find_plugin(track, slot)
        if actual.strip().lower() != plugin.strip().lower():
            raise ToolError(f"Track {track} slot {slot} holds {actual}, not {plugin}. "
                            "Nothing was changed.")
        echo = safety.set_effect_enabled(track, slot - 1, enabled, actual)
        return {"plugin": actual, "was_enabled": bool(echo.before), "enabled": bool(echo.after)}

    @tool(_WRITE)
    def set_track(track: int, volume: Optional[float] = None, pan: Optional[float] = None,
                  muted: Optional[bool] = None, soloed: Optional[bool] = None,
                  volume_db: Optional[float] = None, stereo_separation: Optional[float] = None,
                  swap_channels: Optional[bool] = None, invert_polarity: Optional[bool] = None,
                  effects_on: Optional[bool] = None) -> dict[str, Any]:
        """Change a mixer track's volume (volume_db, or volume from 0 to 1), pan
        (-1 to 1), mute, solo or stereo image.

        stereo_separation is FL's knob from -1 to 1: below 0 is wider, 1 is mono.
        effects_on False bypasses all of the track's effects, to compare. get_track shows
        these. Only what you pass changes. One undo step."""
        steps: list[tuple[str, Callable[[], None]]] = []
        if volume is not None:
            unit_range("volume", volume)
            steps.append(("volume", lambda: safety.set_track_volume(track, volume)))
        if volume_db is not None:
            decibels(volume_db, volume)
            steps.append(("volume", lambda: safety.set_track_volume_db(track, volume_db)))
        if pan is not None:
            if not -1.0 <= pan <= 1.0:
                raise ToolError(f"pan must be between -1 and 1, got {pan}")
            steps.append(("pan", lambda: safety.set_track_pan(track, (pan + 1) / 2)))
        if muted is not None:
            steps.append(("mute", lambda: safety.mute_track(track, muted)))
        if soloed is not None:
            steps.append(("solo", lambda: safety.solo_track(track, soloed)))
        if stereo_separation is not None and not -1.0 <= stereo_separation <= 1.0:
            raise ToolError(f"stereo_separation must be between -1 and 1, got {stereo_separation}")
        for what, label, value in (("stereo", "stereo separation", stereo_separation), ("swap", "left and right", swap_channels),
                                   ("invert", "polarity", invert_polarity), ("effects", "effects", effects_on)):
            if value is not None:
                steps.append((label, functools.partial(safety.control, what, f"{label} on track {track}", track,
                                                       value=float(value))))
        if not steps:
            raise ToolError("Pass at least one setting to change")
        before = _track_view(find_track(track))
        names = ", ".join(name for name, _ in steps)
        run_group(f"{names} on track {track} ({before['name']})", steps)
        after = settled(lambda: _track_view(find_track(track)),
                        {"volume": volume, "pan": pan, "muted": muted, "soloed": soloed})
        return {"before": before, "after": after, **(image_view(track) if len(steps) > sum(
            v is not None for v in (volume, volume_db, pan, muted, soloed)) else {})}

    @tool(_WRITE)
    def set_track_eq(track: int, band: Literal["low", "mid", "high"], gain_db: Optional[float] = None,
                     freq_hz: Optional[float] = None, width_percent: Optional[float] = None) -> dict[str, Any]:
        """Set one band of the small equalizer every mixer track has, without adding a plugin.

        low and high are shelves, mid is a bell. gain_db is -18 to 18. Good for a quick
        tone change; for exact work add Fruity Parametric EQ 2. One undo step."""
        part = EQ_BANDS.index(band)
        find_track(track)
        for name, value, low, high in (("gain_db", gain_db, -18, 18), ("freq_hz", freq_hz, 10, 16000),
                                       ("width_percent", width_percent, 0, 100)):
            if value is not None and not low <= value <= high:
                raise ToolError(f"{name} must be between {low} and {high}, got {value}")
        steps: list[tuple[str, Callable[[], None]]] = []
        label = f"{band} EQ on track {track}"
        if freq_hz is not None:
            steps.append(("frequency", lambda: safety.control("eq_freq", label, track, part, hz=freq_hz)))
        if width_percent is not None:
            steps.append(("width", lambda: safety.control("eq_width", label, track, part, value=round(width_percent * 655.36))))
        if gain_db is not None:
            steps.append(("gain", lambda: safety.control("eq_gain", label, track, part, value=round(gain_db * 100))))
        if not steps:
            raise ToolError("Pass gain_db, freq_hz or width_percent")
        before = eq_view(track)[band]
        run_group(label, steps)
        return {"track": track, "band": band, "before": before, "after": eq_view(track)[band]}

    @tool(_WRITE)
    def set_effect_mix(track: int, slot: int, plugin: str, percent: float) -> dict[str, Any]:
        """Set how much of an effect is mixed in: 0 is dry, 100 is all of it. One undo step.

        This is the knob beside the slot in the mixer. `plugin` is the name get_track shows."""
        actual = named_plugin(track, slot, plugin)
        if not 0 <= percent <= 100:
            raise ToolError(f"percent must be between 0 and 100, got {percent}")
        done = safety.control("slot_mix", f"mix of {actual} (track {track} slot {slot})", track, slot - 1,
                              value=round(percent * 128), plugin=actual)
        now = settled(lambda: {"mix": client.control("slot_mix", track, slot - 1, expect_plugin=actual).after / 128},
                      {"mix": round(percent * 128) / 128})
        return {"plugin": actual, "before_percent": round(done.before / 128, 1), "percent": round(now["mix"], 1)}

    @tool(_WRITE)
    def choose_preset(step: Literal["next", "previous"] = "next", name: Optional[str] = None,
                      track: Optional[int] = None, slot: Optional[int] = None,
                      channel: Optional[int] = None) -> dict[str, Any]:
        """Load another preset of a plugin: the next, the previous, or one by name.

        Replaces the plugin's settings. Looking for a name loads presets one after
        another, so do it while nothing plays. Only presets FL Studio knows count: many
        VST plugins keep theirs to themselves. One undo step."""
        at, fl_slot, plugin, where = locate(track, slot, channel)
        before, count = client.preset(at, fl_slot, plugin)
        if count < 1:
            raise ToolError(f"{plugin} has no presets FL Studio can reach. Nothing was changed.")

        def go() -> str:
            client.preset(at, fl_slot, plugin, 1 if step == "next" else -1)
            menus.wait(0.12)        # the name follows a moment later
            return client.preset(at, fl_slot, plugin)[0]

        def change() -> str:
            now = go()
            tried = [now]
            while name is not None and name.strip().lower() not in now.lower():
                if len(tried) >= min(count, 200):
                    raise MenuError(f"{plugin} has no preset called {name}. It has: {', '.join(dict.fromkeys(tried))}.")
                now = go()
                tried.append(now)
            return now
        now = fl_edit(f"preset of {plugin}", change)
        return {"plugin": plugin, **where, "before": before or None, "preset": now, "presets": count}

    @tool(_WRITE)
    def set_channel(channel: int, name: str, volume: Optional[float] = None, pan: Optional[float] = None,
                    muted: Optional[bool] = None, soloed: Optional[bool] = None,
                    mixer_track: Optional[int] = None, volume_db: Optional[float] = None,
                    pitch_cents: Optional[int] = None) -> dict[str, Any]:
        """Change a channel's volume (volume_db, or volume from 0 to 1), pan (-1 to 1),
        mute, solo, pitch or the mixer track it plays through.

        pitch_cents: 100 is a semitone up. FL Studio limits it to the channel's pitch
        range, usually 2 semitones.

        `name` is the name get_channels shows for it; nothing is written if another
        channel is there now. Only what you pass changes. One undo step."""
        if volume is not None:
            unit_range("volume", volume)
        if volume_db is not None:
            decibels(volume_db, volume)
        if pan is not None and not -1.0 <= pan <= 1.0:
            raise ToolError(f"pan must be between -1 and 1, got {pan}")
        before = find_channel(channel)
        if before.name.strip().lower() != name.strip().lower():
            raise ToolError(f"Channel {channel} is {before.name}, not {name}. Nothing was changed.")
        if mixer_track is not None:
            find_track(mixer_track)
        wanted = {"volume": volume, "pan": pan, "mute": muted, "solo": soloed, "mixer_track": mixer_track}
        steps = [(what, functools.partial(safety.set_channel, channel - 1, what,
                                          int(v) if isinstance(v, bool) else v, before.name))
                 for what, v in wanted.items() if v is not None]
        if volume_db is not None:
            steps.append(("volume", lambda: safety.set_channel_volume_db(channel - 1, volume_db, before.name)))
        if pitch_cents is not None:
            limit = 100 * int(client.control("pitch_range", channel - 1).after)
            if abs(pitch_cents) > limit:
                raise ToolError(f"This channel's pitch knob goes to {limit} cents either way. Nothing was changed.")
            steps.append(("pitch", lambda: safety.control("pitch", f"pitch of channel {channel}", channel - 1,
                                                          value=pitch_cents)))
        if not steps:
            raise ToolError("Pass at least one setting to change")
        run_group(f"{', '.join(what for what, _ in steps)} on channel {channel} ({before.name})", steps)
        after = settled(lambda: _channel_view(find_channel(channel)),
                        {"volume": volume, "pan": pan, "muted": muted, "soloed": soloed,
                         "mixer_track": mixer_track})
        pitch = {} if pitch_cents is None else {"pitch_cents": int(client.control("pitch", channel - 1).after)}
        return {"before": _channel_view(before), "after": {**after, **pitch}}

    @tool(_WRITE)
    def set_tempo(bpm: float) -> dict[str, Any]:
        """Set the project's tempo, 10 to 522 BPM."""
        if not 10 <= bpm <= 522:
            raise ToolError(f"The tempo must be between 10 and 522 BPM, got {bpm}")
        echo = safety.set_tempo(bpm)
        return {"before": echo.before, "after": settled(
            lambda: {"tempo": client.get_mixer_state().tempo}, {"tempo": bpm})["tempo"]}

    @tool(_WRITE)
    def set_swing(percent: float) -> dict[str, Any]:
        """Set the step sequencer's swing for the whole project, 0 to 100. One undo step."""
        if not 0 <= percent <= 100:
            raise ToolError(f"percent must be between 0 and 100, got {percent}")
        done = safety.control("swing", f"swing to {percent:g}%", value=round(percent * 1.28))
        return {"before_percent": round(done.before / 1.28, 1), "percent": round(done.after / 1.28, 1)}

    @tool(_WRITE)
    def clone_pattern(pattern: int, new_name: Optional[str] = None) -> dict[str, Any]:
        """Copy a pattern with all its notes and steps, for a variation. One undo step.

        The copy comes right after it and is selected. Patterns after that move up a
        number, and their clips in the playlist go with them."""
        if new_name is not None and not 0 < len(new_name.strip()) <= 60:
            raise ToolError("new_name must be 1 to 60 characters")
        selected, before = client.get_patterns()[0], client.get_song_state().undo

        def undone() -> None:
            playlist.renumber_patterns(pattern + 2, -1)
            client.select_pattern(selected)

        def change() -> None:
            client.clone_pattern(pattern)
            if not menus.until(lambda: client.get_song_state().undo != before, 2):
                raise MenuError("FL Studio didn't clone the pattern.")
            playlist.renumber_patterns(pattern + 1)
            client.select_pattern(pattern + 1)
        fl_edit(f"cloned pattern {pattern}", change, undone)
        if new_name:
            client.set_look("pattern", pattern + 1, new_name.strip())
        return {"cloned": pattern, "new_pattern": pattern + 1, **patterns_view()}

    @tool(_WRITE)
    def select_pattern(pattern: int) -> dict[str, Any]:
        """Select a pattern by number, so set_steps works on it. A number that
        isn't in use starts a new, empty pattern."""
        echo = safety.select_pattern(pattern)
        return {"before": int(echo.before or 0), "selected": client.get_patterns()[0]}

    @tool(_WRITE)
    def rename(kind: Literal["track", "channel", "pattern", "playlist_track"], number: int, name: str,
               new_name: Optional[str] = None, color: Optional[str] = None) -> dict[str, Any]:
        """Rename or color a mixer track, channel, pattern or playlist track. One undo step.

        `name` is its current name; nothing is written if it is called something else.
        color is "#RRGGBB"."""
        if new_name is None and color is None:
            raise ToolError("Pass new_name, color or both")
        if color is not None and not re.fullmatch(r"#?[0-9a-fA-F]{6}", color.strip()):
            raise ToolError(f'color must look like "#FF8800", got {color!r}')
        if new_name is not None and not 0 < len(new_name.strip()) <= 60:
            raise ToolError("new_name must be 1 to 60 characters")
        before, after = safety.set_look(
            kind, number - 1 if kind == "channel" else number, new_name and new_name.strip(),
            None if color is None else int(color.strip().lstrip("#"), 16), name)
        return {side: {"name": look.name, "color": f"#{look.color:06X}"}
                for side, look in (("before", before), ("after", after))}

    @tool(_WRITE)
    def set_steps(channel: int, name: str, steps: str) -> dict[str, Any]:
        """Program a channel's step sequencer in the selected pattern, for drums.

        `steps` is x for on and . for off; spaces are ignored. 16 steps are one bar in
        4/4, so "x... x... x... x..." is a kick on every beat. Steps past the end of
        your text stay as they are. `name` is the name get_channels shows. One undo step."""
        text = "".join(steps.lower().split()).replace("-", ".").replace("|", "")
        if not text or text.strip("x."):
            raise ToolError("steps may only contain x, . and spaces")
        found = named_channel(channel, name)
        done = safety.set_steps(channel - 1, text, found.name)
        return {"channel": channel, "name": found.name, "pattern": done.pattern,
                "pattern_name": done.pattern_name, "before": _bars(done.before), "after": _bars(done.steps)}

    @tool(_WRITE)
    def set_step_details(channel: int, name: str, detail: Literal["velocity", "pan", "pitch"],
                         values: list[Optional[float]]) -> dict[str, Any]:
        """Set the velocity, pan or pitch of each step that is on, for groove. One undo step.

        One value per step from the first; null leaves a step alone, and steps that are
        off are skipped. velocity is 0 to 1 (new steps have 0.79), pan -1 to 1, pitch in
        semitones from the channel's own note. Works in the selected pattern."""
        low, high, middle, scale = {"velocity": (0, 1, 0, 127), "pan": (-1, 1, 64, 63), "pitch": (-60, 60, 60, 1)}[detail]
        if not 1 <= len(values) <= 512:
            raise ToolError("Pass 1 to 512 values")
        if any(v is not None and not low <= v <= high for v in values):
            raise ToolError(f"{detail} must be between {low} and {high}")
        found = named_channel(channel, name)
        pattern, before, after = safety.step_details(
            channel - 1, detail, [None if v is None else round(middle + v * scale) for v in values], found.name)
        if all(v is None for v in after):
            raise ToolError("None of these steps are on. Use set_steps first. Notes in the piano roll aren't steps.")

        def view(raw: list) -> list:
            return [None if v is None else round((v - middle) / scale, 2) for v in raw]
        return {"channel": channel, "name": found.name, "pattern": pattern, "detail": detail,
                "before": view(before), "after": view(after)}

    @tool(_WRITE)
    def play_note(channel: int, name: str, pitch: int | str = 60, velocity: float = 0.8,
                  seconds: float = 0.5) -> dict[str, Any]:
        """Play one note on a channel so the user can hear it. Nothing is recorded or changed."""
        unit_range("velocity", velocity)
        if not 0.05 <= seconds <= 5:
            raise ToolError("seconds must be between 0.05 and 5")
        found, note = named_channel(channel, name), pitch_number(pitch)
        client.play_note(channel - 1, note, max(1, round(velocity * 127)), found.name)
        try:
            time.sleep(seconds)
        finally:
            client.play_note(channel - 1, note, 0, found.name)
        return {"channel": channel, "name": found.name, "played": pitch_name(note)}

    @tool(_WRITE)
    def get_notes(channel: int, limit: int = 500) -> dict[str, Any]:
        """Read a channel's piano-roll notes in the selected pattern.

        start and length are in beats. The piano roll opens in FL Studio, and its menu
        shows for a moment."""
        return _notes_view(safety.read_notes(channel - 1, find_channel(channel).name), max(1, limit))

    @tool(_WRITE)
    def write_notes(channel: int, name: str, notes: list[NoteChange],
                    mode: Literal["add", "replace"] = "add") -> dict[str, Any]:
        """Write a melody, bassline or chords into a channel's piano roll, in the selected pattern.

        Notes with the same start make a chord. "add" keeps the notes that are there;
        "replace" clears the channel's notes in this pattern first. `name` is the name
        get_channels shows. Use select_pattern first for a new pattern. One undo step."""
        if not notes and mode == "add":
            raise ToolError('Pass at least one note, or mode "replace" to clear the channel')
        found = named_channel(channel, name)
        pitches = [pitch_number(n.pitch) for n in notes]
        before = safety.read_notes(channel - 1, found.name)
        new = [Note(pitch, round(n.start * before.ppq), max(1, round(n.length * before.ppq)), n.velocity,
                    slide=n.slide) for pitch, n in zip(pitches, notes)]
        kept = list(before.notes) if mode == "add" else []
        after = safety.write_notes(channel - 1, found.name, before, kept + new)
        return {"channel": channel, "name": found.name, "count_before": len(before.notes), **_notes_view(after)}

    @tool(_WRITE)
    def edit_notes(channel: int, name: str, transpose: int = 0, quantize: Optional[float] = None,
                   strength: float = 1.0, velocity_scale: float = 1.0, humanize: float = 0.0,
                   from_beat: float = 0.0, to_beat: Optional[float] = None) -> dict[str, Any]:
        """Change the notes a channel already has in the selected pattern. One undo step.

        transpose is in semitones (12 is an octave). quantize moves note starts to a grid
        in beats (0.25 is a sixteenth in 4/4), all the way at strength 1. humanize, 0 to 1,
        loosens timing and velocity a little. Only notes that start from from_beat up to,
        but not including, to_beat are changed."""
        if quantize is not None and not 0.01 <= quantize <= 64:
            raise ToolError("quantize must be between 0.01 and 64 beats")
        unit_range("strength", strength)
        unit_range("humanize", humanize)
        if not 0 <= velocity_scale <= 10:
            raise ToolError("velocity_scale must be between 0 and 10")
        found = named_channel(channel, name)
        before = safety.read_notes(channel - 1, found.name)
        ppq = before.ppq

        def edited(n: Note) -> Note:
            if n.time < from_beat * ppq or to_beat is not None and n.time >= to_beat * ppq:
                return n
            start = float(n.time)
            if quantize is not None:
                grid = quantize * ppq
                start += (math.floor(start / grid + 0.5) * grid - start) * strength
            start += random.uniform(-0.04, 0.04) * humanize * ppq
            velocity = (n.velocity or 0) * velocity_scale * (1 + random.uniform(-0.15, 0.15) * humanize)
            return replace(n, number=n.number + transpose, time=max(0, round(start)),
                           velocity=min(1.0, max(0.0, velocity)))
        notes = [edited(n) for n in before.notes]
        if any(not 0 <= n.number <= 127 for n in notes):
            raise ToolError(f"Transposing by {transpose} would move notes out of range. Nothing was changed.")
        changed = sum(a != b for a, b in zip(before.notes, notes))
        if not changed:
            return {"channel": channel, "name": found.name, "changed": 0, **_notes_view(before)}
        after = safety.write_notes(channel - 1, found.name, before, notes)
        return {"channel": channel, "name": found.name, "changed": changed, **_notes_view(after)}

    @tool(_WRITE)
    def set_send(from_track: int, to_track: int, enabled: bool = True,
                 level: Optional[float] = None) -> dict[str, Any]:
        """Route one mixer track to another, set its send level (0 to 1), or remove it.

        One undo step."""
        if from_track == to_track:
            raise ToolError("A track can't be sent to itself")
        if level is not None:
            unit_range("level", level)
            if not enabled:
                raise ToolError("level can't be set while removing the send")
        find_track(from_track)
        find_track(to_track)
        steps = [("routing", lambda: safety.route_track(from_track, to_track, enabled))]
        if level is not None:
            steps.append(("send level", lambda: safety.set_route_send_level(
                from_track, to_track, level)))
        run_group(f"send {from_track} to {to_track}", steps)
        return {"from_track": from_track, "sends": [
            {"to_track": r.dst, "level": round(r.level, 4) if r.level_known else None}
            for r in client.get_routing(from_track)]}

    @tool(_WRITE)
    def transport(action: Literal["play", "stop", "go_to"], bar: Optional[float] = None,
                  mode: Optional[Literal["song", "pattern"]] = None) -> dict[str, Any]:
        """Start or stop playback, or jump to a bar.

        With play or go_to, `bar` is where to go: 1 is the start. `mode` song plays the
        playlist, pattern only the selected pattern."""
        if action == "go_to" and bar is None:
            raise ToolError("Pass the bar to go to")
        if bar is not None and not 1 <= bar <= MAX_BAR:
            raise ToolError(f"bar must be between 1 and {MAX_BAR}")
        if action == "stop":
            client.transport_stop()
        if mode is not None:
            client.control("song_mode", value=int(mode == "song"))
        if bar is not None:
            client.control("position", value=round((bar - 1) * client.get_song_state().ticks_per_bar))
        if action == "play":
            client.transport_play()
        return {"action": action, "mode": "song" if client.control("song_mode").after else "pattern"}

    @tool(_WRITE)
    def sidechain(trigger_track: int, track: int, threshold_db: float = -24, ratio: float = 6,
                  knee_percent: float = 30, attack_ms: float = 2, release_ms: float = 160) -> dict[str, Any]:
        """Make `track` duck whenever `trigger_track` (usually the kick) plays, with Fruity Limiter.

        Adds a Fruity Limiter to `track` unless it has one, sends the trigger there
        silently, sets it as the sidechain input, and sets the compressor. For a
        bigger pump: lower threshold, higher ratio (up to 20). Match release_ms to the
        tempo so the sound is back before the next hit. Call again to change the
        settings. One undo step, though the plugin itself stays."""
        if trigger_track == track:
            raise ToolError("A track can't be its own trigger")
        for name, value, low, high in (("threshold_db", threshold_db, -60, 0), ("ratio", ratio, 1, 20),
                                       ("knee_percent", knee_percent, -100, 100), ("attack_ms", attack_ms, 0, 1000),
                                       ("release_ms", release_ms, 0, 2000)):
            if not low <= value <= high:
                raise ToolError(f"{name} must be between {low} and {high}, got {value}")
        find_track(trigger_track)
        find_track(track)

        def limiter() -> Optional[int]:
            return next((s.slot for s in client.get_track_chain(track) if s.plugin_name == LIMITER), None)
        safety.log.begin_group(f"sidechain {trigger_track} to {track}")
        try:
            slot = limiter()
            added = slot is None
            if added:
                try:
                    slot = adder.add_effect(installed(LIMITER, EFFECT), track).slot
                except PluginAddError as exc:
                    raise ToolError(str(exc)) from exc
                safety.record_added_effect(track, slot, LIMITER)
            sent = next((r for r in client.get_routing(trigger_track) if r.dst == track), None)
            if sent is None:
                safety.route_track(trigger_track, track, True)
                safety.set_route_send_level(trigger_track, track, 0.0)
            number = menus.set_sidechain(track, slot, trigger_track)
            index = {p.name.strip().lower(): p for p in client.get_selected_plugin(track, slot).params}
            wanted = {"comp threshold": (threshold_db, "dB"), "comp ratio": (ratio, ""), "comp knee": (knee_percent, "%"),
                      "comp attack time": (attack_ms, "ms"), "comp release time": (release_ms, "ms")}
            if any(name not in index for name in wanted):
                raise ToolError("Fruity Limiter's compressor settings couldn't be found. The sidechain itself is set.")
            if ratio > 1 and index["comp ratio"].value < 0.55:      # below the middle it expands instead
                safety.set_params([(index["comp ratio"].index, 0.55)], track=track, slot=slot)
            batch = safety.set_params([(index[name].index, Physical(*value)) for name, value in wanted.items()],
                                      track=track, slot=slot, settle=True)
        finally:
            safety.log.end_group()
        return {"track": track, "trigger_track": trigger_track, "slot": slot + 1, "limiter_added": added,
                "sidechain_input": number, "trigger_send": "already audible, left as it was"
                if sent is not None and sent.level > 0 else "silent",
                "settings": {name: r.display.strip() for name, r in zip(wanted, batch.results)},
                "all_ok": all(r.ok for r in batch.results)}

    def fl_edit(label: str, change: Callable[[], Any], undone: Optional[Callable[[], None]] = None) -> Any:
        """Make a change with FL's menus, as one undo step."""
        before = client.get_song_state().undo
        try:
            result = change()
        except (MenuError, PluginAddError, FLClientError) as exc:
            changed = safety.record_fl_steps(f"part of: {label}", before, client.get_song_state().undo)
            raise ToolError(f"{exc}" + (" Something was changed; undo_last reverts it." if changed else "")) from exc
        safety.record_fl_steps(label, before, client.get_song_state().undo, undone)
        return result

    @tool(_DELETE)
    def remove_effect(track: int, slot: int, plugin: str) -> dict[str, Any]:
        """Delete an effect from a mixer track. To only silence it, use set_effect_enabled.

        `plugin` is the name get_track shows for that slot. One undo step, which
        brings the effect back with its settings."""
        actual = named_plugin(track, slot, plugin)
        fl_edit(f"removed {actual} (track {track} slot {slot})",
                lambda: menus.remove_effect(track, slot - 1, actual))
        return {"removed": actual, "track": track, "plugins": [
            {"slot": s.slot + 1, "plugin": s.plugin_name} for s in client.get_track_chain(track)]}

    @tool(_DELETE)
    def remove_channel(channel: int, name: str) -> dict[str, Any]:
        """Delete a channel and its notes in every pattern. Ask the user first.

        `name` is what get_channels shows there. Channels below it move up one. One
        undo step, which brings it back."""
        found = named_channel(channel, name)
        fl_edit(f"removed channel {found.name.strip()}", lambda: menus.remove_channel(channel - 1, found.name))
        return {"removed": found.name.strip(), "channels": [c.name.strip() for c in client.get_channels()]}

    @tool(_WRITE)
    def clone_channel(channel: int, name: str) -> dict[str, Any]:
        """Copy a channel: same instrument or sample with the same settings, without notes.

        Useful to play one part through other effects: clone it, give the copy its own
        mixer track with set_channel, and write the notes there. One undo step."""
        found = named_channel(channel, name)
        at = fl_edit(f"cloned channel {found.name.strip()}", lambda: menus.clone_channel(channel - 1, found.name))
        return {"cloned": found.name.strip(), "new_channel": _channel_view(client.get_channel_rack()[at])}

    # --- playlist --------------------------------------------------------

    def song_view(song: Song) -> dict:
        names = {p.number: p.name for p in client.get_patterns()[1]}
        rack = client.get_channels()
        bar = song.state.ticks_per_bar

        def channel_name(i: int) -> str:
            return (song.project.channels.get(i) or (rack[i].name if i < len(rack) else "")).strip()

        def view(c: Clip) -> dict:
            out: dict[str, Any] = {"track": c.track, "bar": round(c.start / bar + 1, 4), "bars": round(c.length / bar, 4)}
            if c.pattern is not None:
                out.update(pattern=c.pattern, name=names.get(c.pattern, f"Pattern {c.pattern}"))
            elif c.channel is not None:
                kind = "automation" if c.channel in song.project.automation or c.channel in automated else "audio"
                out.update(kind=kind, channel=c.channel + 1, name=channel_name(c.channel))
            else:
                out["name"] = None
            return {**out, "muted": True} if c.muted else out
        tracks = {t: n for t, n in sorted(song.project.arrangement.track_names.items()) if n}
        return {"length_bars": round(max((c.end for c in song.clips), default=0) / bar, 4),
                "clips": [view(c) for c in song.clips],
                **({"named_tracks": tracks} if tracks else {}),
                **({"notes": song.notes} if song.notes else {})}

    @tool(_READ)
    def get_playlist(check_screen: bool = False) -> dict[str, Any]:
        """The song's arrangement: every clip with its track, starting bar, length and name.

        Bars count from 1; bar 2.5 is halfway through bar 2. Read this before
        edit_playlist. It uses the saved project; if anything changed since, it also
        looks at the playlist in FL Studio, which can take up to a minute.
        `check_screen` does that in any case."""
        song = playlist.read(check=check_screen)
        return {**song_view(song), "compared_with_screen": song.checked}

    @tool(_DELETE)
    def edit_playlist(add: Optional[list[AddClip]] = None, remove: Optional[list[ClipAt]] = None) -> dict[str, Any]:
        """Take clips out of the playlist and put clips in, as one undo step.

        Removals happen first, so a clip is moved by removing it and adding it
        elsewhere. A clip to copy (copy_track, copy_bar) must not be removed in the same
        call. To make room at the start or in the middle, use insert_bars. A free track
        is safest for new parts: a spot that already has a clip is refused."""
        add, remove = add or [], remove or []
        if not add and not remove:
            raise ToolError("Pass clips to add or remove")
        song = playlist.read()
        bar = song.state.ticks_per_bar

        def clip_at(track: int, at: float) -> Clip:
            tick = round((at - 1) * bar)
            found = next((c for c in song.clips if c.track == track and c.start <= tick < c.end), None)
            if found is None:
                raise ToolError(f"There is no clip on track {track} at bar {at:g}. Nothing was changed.")
            return found
        going = list(dict.fromkeys(clip_at(r.track, r.bar) for r in remove))
        patterns = {p.number: p for p in client.get_patterns()[1]}
        coming: list[tuple[Clip, Optional[Clip]]] = []
        for a in add:
            source = None
            if (a.pattern is None) == (a.copy_track is None or a.copy_bar is None):
                raise ToolError("Each clip to add needs either pattern, or copy_track and copy_bar. Nothing was changed.")
            if a.pattern is not None:
                if a.pattern not in patterns:
                    raise ToolError(f"Pattern {a.pattern} is empty or doesn't exist. Nothing was changed.")
                steps = patterns[a.pattern].steps or 16
                length = max(1, math.ceil(steps * song.state.ppq / 4 / bar)) * bar
                new = Clip(0, length, a.track, pattern=a.pattern)
            else:
                source = clip_at(a.copy_track, a.copy_bar)
                if source in going:
                    raise ToolError("A clip can't be copied and removed in the same call. Nothing was changed.")
                new = replace(source, track=a.track, muted=False)
            for i in range(a.times):
                coming.append((replace(new, start=round((a.bar - 1) * bar) + i * new.length), source))
        if len(coming) + len(going) > 200:
            raise ToolError("That is more than 200 clips. Do it in smaller parts.")
        there = [c for c in song.clips if c not in going]
        for new, _ in coming:
            other = next((c for c in there if c.track == new.track and c.start < new.end and new.start < c.end), None)
            if other is not None:
                raise ToolError(f"A clip at bar {new.start / bar + 1:g} on track {new.track} would overlap the one at "
                                f"bar {other.start / bar + 1:g}. Nothing was changed. Use another track.")
            there.append(new)
        return song_view(fl_edit(f"{len(coming)} clip(s) added, {len(going)} removed",
                                 lambda: playlist.edit(going, coming)))

    @tool(_WRITE)
    def edit_clips(changes: list[ClipChange]) -> dict[str, Any]:
        """Trim, move, split or mute clips in the playlist, audio and pattern clips alike.

        All changes are one undo step. Trimming keeps the rest of the clip in time. To
        loop two bars of a sample: split it at both ends (split_at), then copy that piece
        with edit_playlist and `times`. Places on whole bars and beats work best. Each
        change refers to the clips as the ones before it in the list left them."""
        if not 1 <= len(changes) <= 100:
            raise ToolError("Pass 1 to 100 changes")

        def apply() -> Song:
            song = playlist.begin()
            bar = song.state.ticks_per_bar

            def tick(at: float) -> int:
                return round((at - 1) * bar)
            try:
                for n, c in enumerate(changes, 1):
                    clip = next((k for k in song.clips if k.track == c.track and k.start <= tick(c.bar) < k.end), None)
                    if clip is None:
                        raise MenuError(f"Change {n}: there is no clip on track {c.track} at bar {c.bar:g}.")
                    start = clip.start if c.trim_start is None else tick(c.trim_start)
                    end = clip.end if c.trim_end is None else tick(c.trim_end)
                    if start >= end:
                        raise MenuError(f"Change {n}: the clip would end before it starts.")
                    place = (start if c.move_to_bar is None else tick(c.move_to_bar), c.move_to_track or clip.track)
                    cuts = [tick(at) for at in c.split_at]
                    if any(not place[0] < at < place[0] + end - start for at in cuts):
                        raise MenuError(f"Change {n}: split_at must be inside the clip.")
                    for track, a, b in ((clip.track, start, end), (place[1], place[0], place[0] + end - start)):
                        if any(k is not clip and k.track == track and k.start < b and a < k.end for k in song.clips):
                            raise MenuError(f"Change {n}: the clip would overlap another one on track {track}.")
                    try:
                        playlist.change(clip, trim=(start, end), move=place, split=cuts, mute=c.muted)
                    except MenuError as exc:
                        raise MenuError(f"Change {n}: {exc}") from exc
            finally:
                playlist.finish()
            return song
        return song_view(fl_edit(f"{len(changes)} clip change(s)", apply))

    @tool(_DELETE)
    def remove_bars(bar: int, bars: int) -> dict[str, Any]:
        """Cut bars out of the song on all playlist tracks, and close the gap. One undo step.

        Clips inside them are deleted; a clip that crosses their edge has to be split
        there first with edit_clips."""
        if not 1 <= bar <= MAX_BAR or not 1 <= bars <= 256:
            raise ToolError("bar must be 1 or more, and bars between 1 and 256")
        return song_view(fl_edit(f"removed {bars} bar(s) from bar {bar}", lambda: playlist.remove_space(bar, bars)))

    @tool(_WRITE)
    def loop_bars(bar: Optional[int] = None, bars: int = 4) -> dict[str, Any]:
        """Make FL Studio repeat these bars of the song while it plays. Without `bar`, play all of it again.

        For judging a change in one part. The song itself doesn't change."""
        if bar is not None and (not 1 <= bar <= MAX_BAR or not 1 <= bars <= 256):
            raise ToolError("bar must be 1 or more, and bars between 1 and 256")
        size = client.get_song_state().ticks_per_bar
        if bar is None:
            playlist.loop(-1, -1)
            return {"looping": None}
        playlist.loop((bar - 1) * size, (bar - 1 + bars) * size)
        client.control("song_mode", value=1)
        client.control("position", value=(bar - 1) * size)
        return {"looping": {"bar": bar, "bars": bars}}

    @tool(_READ)
    def get_markers() -> dict[str, Any]:
        """The names of the playlist's time markers (Verse, Drop, ...), in order."""
        return {"markers": client.get_markers()}

    @tool(_WRITE)
    def add_marker(bar: int, name: str) -> dict[str, Any]:
        """Add a time marker to the playlist, such as Verse, Chorus or Drop. One undo step."""
        if not 1 <= bar <= MAX_BAR or not 0 < len(name.strip()) <= 60:
            raise ToolError("bar must be 1 or more, and the name 1 to 60 characters")

        def change() -> None:
            count = len(client.get_markers())
            client.add_marker((bar - 1) * client.get_song_state().ticks_per_bar, name.strip())
            if not menus.until(lambda: len(client.get_markers()) > count, 2):
                raise MenuError("FL Studio didn't add the marker. There may be one at that bar already.")
        fl_edit(f"marker {name.strip()} at bar {bar}", change)
        return {"markers": client.get_markers()}

    @tool(_WRITE)
    def set_playlist_track(track: int, muted: Optional[bool] = None, soloed: Optional[bool] = None) -> dict[str, Any]:
        """Mute or solo a whole playlist track. One undo step. To name or color it, use rename."""
        steps = [(what, functools.partial(safety.control, f"playlist_{what}", f"{what} on playlist track {track}", track,
                                          value=int(value)))
                 for what, value in (("mute", muted), ("solo", soloed)) if value is not None]
        if not steps:
            raise ToolError("Pass muted or soloed")
        run_group(f"{' and '.join(w for w, _ in steps)} on playlist track {track}", steps)
        return {"track": track, "muted": bool(client.control("playlist_mute", track).after),
                "soloed": bool(client.control("playlist_solo", track).after)}

    @tool(_WRITE)
    def insert_bars(bar: int, bars: int) -> dict[str, Any]:
        """Move everything in the playlist from `bar` on later by `bars` bars, on all tracks.

        insert_bars(1, 4) leaves four empty bars at the start for an intro. One undo step."""
        if not 1 <= bar <= MAX_BAR or not 1 <= bars <= 256:
            raise ToolError("bar must be 1 or more, and bars between 1 and 256")
        return song_view(fl_edit(f"inserted {bars} bar(s) at bar {bar}", lambda: playlist.insert_space(bar, bars)))

    # --- sounds ----------------------------------------------------------

    @tool(_READ, uses_fl=False)
    def find_samples(query: str, limit: int = 15, refresh: bool = False) -> dict[str, Any]:
        """Search the sounds in FL Studio's browser: the user's own sample folders and FL's packs.

        Every word is looked for in the file's name and its folders, so "snare trap" finds
        snares in a trap kit. `refresh` looks for files added since the first search, which
        can take some seconds with many samples."""
        found, total = sounds.search(query, max(1, min(50, limit)), refresh)
        return {"matches": total, "samples": [
            {"name": s.path.name, "folder": s.folder, "path": str(s.path),
             **({"seconds": s.seconds} if s.seconds is not None else {})} for s in found]}

    def new_channel(path: str, clip: bool, mixer_track: Optional[int]) -> int:
        """Load a sound, and give its channel, from 0."""
        try:
            channel = adder.add_sound(samples.usable(path), clip=clip).channel
        finally:
            menus.show_all_channels()
        if mixer_track is not None:
            client.set_channel(channel, "mixer_track", mixer_track, client.get_channels()[channel].name)
        return channel

    @tool(_WRITE)
    def add_sample(paths: list[str], mixer_track: Optional[int] = None) -> dict[str, Any]:
        """Load sounds into the channel rack, one sampler channel each. For drum hits and other
        one-shots that set_steps or write_notes will play; pass several for a whole kit.

        `paths` come from find_samples. For a loop or a long sound use place_audio. One undo
        step, which takes them out again."""
        if not 1 <= len(paths) <= 16:
            raise ToolError("Pass 1 to 16 paths")
        for path in paths:
            samples.usable(path)
        if mixer_track is not None:
            find_track(mixer_track)
        menus.show_all_channels()
        made = fl_edit(f"loaded {len(paths)} sample(s)", lambda: [new_channel(p, False, mixer_track) for p in paths])
        rack = client.get_channel_rack()
        return {"added": [_channel_view(rack[i]) for i in made]}

    @tool(_WRITE)
    def place_audio(path: str, track: int, bar: float, mixer_track: Optional[int] = None) -> dict[str, Any]:
        """Put a sound file in the playlist as an audio clip: a loop, vocal, vinyl noise or riser.

        `path` comes from find_samples. `track` is a playlist track, best a free one. The clip
        plays at its own speed and has its full length; trim or split it with edit_clips and
        repeat it with edit_playlist. Give it a mixer track to put effects on it. One undo step."""
        if not 1 <= bar <= MAX_BAR or not 1 <= track <= 500:
            raise ToolError("bar must be 1 or more, and track between 1 and 500")
        samples.usable(path)
        if mixer_track is not None:
            find_track(mixer_track)
        menus.show_all_channels()
        song = playlist.read()
        start = round((bar - 1) * song.state.ticks_per_bar)
        if any(c.track == track and c.start <= start < c.end for c in song.clips):
            raise ToolError(f"There is already a clip on track {track} at bar {bar:g}. Nothing was changed. "
                            "Use another track.")

        def place() -> tuple[int, Song]:
            made = new_channel(path, True, mixer_track)
            playlist.same_clips()
            return made, playlist.edit([], [(Clip(start, 0, track, channel=made), None)])
        channel, song = fl_edit(f"placed {Path(path).name}", place)
        clip = next(c for c in song.clips if c.channel == channel)
        size = song.state.ticks_per_bar
        covered = [c for c in song.clips if c is not clip and c.track == track and clip.start < c.start < clip.end]
        return {"channel": _channel_view(client.get_channel_rack()[channel]),
                "clip": {"track": track, "bar": round(clip.start / size + 1, 4), "bars": round(clip.length / size, 4)},
                **({"note": f"It overlaps the clip at bar {covered[0].start / size + 1:g} on that track. Trim it with "
                            "edit_clips."} if covered else {})}

    # --- automation ------------------------------------------------------

    def curve_view(channel: int, points: list[Point]) -> dict:
        size = client.get_song_state()
        beats = size.ticks_per_bar / size.ppq
        return {"channel": channel + 1, "name": client.get_channels()[channel].name.strip(), "points": [
            {"bars_in": round(p.beat / beats, 4), "value": round(p.value, 4),
             **({"curve": round(p.curve, 3)} if p.curve else {}), **({"hold": True} if p.hold else {})} for p in points]}

    def automation_channel(channel: int, name: str) -> int:
        found = named_channel(channel, name)
        if client.channel_kind(channel - 1) != AUTOMATION:
            raise ToolError(f"Channel {channel}, {found.name.strip()}, isn't an automation clip. Nothing was changed.")
        return channel - 1

    @tool(_WRITE)
    def automate(points: list[AutomationPoint], track: Optional[int] = None, slot: Optional[int] = None,
                 channel: Optional[int] = None, parameter: Optional[int] = None,
                 setting: Optional[Literal["volume", "pan"]] = None) -> dict[str, Any]:
        """Make a setting move by itself during the song, with a new automation clip in the playlist.

        What to move is either `parameter` (an index from get_plugin_params) of the effect at
        track and slot or of the instrument on a channel, or `setting` of a mixer track or
        channel. `points` are at least two places in the song with the value there; between
        them it moves in a line. For a filter that opens over 4 bars: bar 1 at 200 Hz, bar 5 at
        18000 Hz. After the last point the setting stays there. One undo step."""
        if not 2 <= len(points) <= MAX_POINTS or len({p.bar for p in points}) < 2:
            raise ToolError("Pass at least two points at different bars")
        if (parameter is None) == (setting is None):
            raise ToolError("Pass either parameter, or setting")
        points = sorted(points, key=lambda p: p.bar)
        size = client.get_song_state()
        first = math.floor(points[0].bar)
        last = max(first + 1, math.ceil(points[-1].bar))
        safety.log.begin_group("automation")
        try:
            values, touch, what = (_plugin_values(points, track, slot, channel, parameter) if parameter is not None
                                   else _fader_values(points, track, channel, setting))
            beats = size.ticks_per_bar / size.ppq
            curve = shaped([Point((p.bar - first) * beats, v, p.curve, p.hold) for p, v in zip(points, values)],
                           (last - first) * beats)
            made, clip = fl_edit(f"automation of {what}", lambda: automation.create(
                touch, (first - 1) * size.ticks_per_bar, (last - 1) * size.ticks_per_bar, curve))
        finally:
            safety.log.end_group()
        automated.add(made)
        return {"automates": what, "clip": {"track": clip.track, "bar": first, "bars": last - first},
                **curve_view(made, curve)}

    def _plugin_values(points, track, slot, channel, parameter) -> tuple[list[float], Callable[[], None], str]:
        """The points' values from 0 to 1, a way to change the setting, and its name."""
        at, fl_slot, name, _ = locate(track, slot, channel)
        values = []
        for p in points:
            if p.unit is None:
                unit_range(f"The value at bar {p.bar:g}", p.value)
                values.append(p.value)
                continue
            # The plugin itself says where the knob is for this many Hz.
            result = safety.set_params([(parameter, Physical(p.value, p.unit))], track=at, slot=fl_slot,
                                       settle=True).results[0]
            if not result.ok:
                raise ToolError(f"The value at bar {p.bar:g} couldn't be set: {result.error}. No automation was made.")
            values.append(result.value)

        def touch() -> None:        # FL only counts it as tweaked if it moves
            for value in (values[0] + (0.01 if values[0] < 0.5 else -0.01), values[0]):
                result = safety.set_params([(parameter, value)], track=at, slot=fl_slot, settle=False).results[0]
                if not result.ok:
                    raise MenuError(f"Parameter {parameter} of {name} couldn't be changed: {result.error}.")
        return values, touch, f"parameter {parameter} of {name.strip()}"

    def _fader_values(points, track, channel, setting) -> tuple[list[float], Callable[[], None], str]:
        if (track is None) == (channel is None):
            raise ToolError("Pass either track or channel, with setting")
        name = find_track(track).name if track is not None else find_channel(channel).name

        def write(value: float) -> None:
            if track is None:
                safety.set_channel(channel - 1, setting, value, name)
            elif setting == "volume":
                safety.set_track_volume(track, value)
            else:
                safety.set_track_pan(track, (value + 1) / 2)

        def level() -> float:
            return find_track(track).volume if track is not None else find_channel(channel).volume
        values = []
        for p in points:
            if setting == "pan":
                if p.unit is not None or not -1 <= p.value <= 1:
                    raise ToolError("pan is between -1 and 1, without a unit")
                values.append((p.value + 1) / 2)
            elif p.unit is None:
                unit_range(f"The value at bar {p.bar:g}", p.value)
                values.append(p.value)
            elif p.unit.lower() != "db":
                raise ToolError("volume is 0 to 1, or in dB")
            else:
                decibels(p.value, None)
                if track is not None:
                    safety.set_track_volume_db(track, p.value)
                else:
                    safety.set_channel_volume_db(channel - 1, p.value, name)
                values.append(level())

        def touch() -> None:
            start = values[0] * 2 - 1 if setting == "pan" else values[0]
            write(start + (0.01 if start < 0.5 else -0.01))
            write(start)
        return values, touch, f"{setting} of {name.strip()}"

    @tool(_WRITE)
    def get_automation(channel: int, name: str) -> dict[str, Any]:
        """The curve of an automation clip. They are in the channel rack, so get_channels lists them.

        `bars_in` counts from the start of the clip, and values are 0 to 1."""
        at = automation_channel(channel, name)
        return curve_view(at, automation.read(at))

    @tool(_WRITE)
    def edit_automation(channel: int, name: str, points: list[AutomationPoint]) -> dict[str, Any]:
        """Give an automation clip a new curve. This replaces all of its points.

        Here `bar` counts inside the clip: 1 is where it starts. Values are 0 to 1, as
        get_automation shows them. All places where the clip is used change, and the last
        point sets its length. One undo step."""
        if not 2 <= len(points) <= MAX_POINTS or any(p.unit is not None for p in points):
            raise ToolError("Pass at least two points, without units")
        for p in points:
            unit_range(f"The value at bar {p.bar:g}", p.value)
        at = automation_channel(channel, name)
        size = client.get_song_state()
        beats = size.ticks_per_bar / size.ppq
        new = shaped([Point((p.bar - 1) * beats, p.value, p.curve, p.hold) for p in points], 0)
        if new[-1].beat <= 0:
            raise ToolError("The points need different bars")
        before = automation.read(at)
        automation.write(at, new)
        safety.record_action(f"automation curve of {name.strip()}", lambda: automation.write(at, before))
        return curve_view(at, new)

    # --- export ----------------------------------------------------------

    def export_view(render: Render) -> dict:
        if not exporter.finished(EXPORT_WAIT_S):
            if exporter.asking():
                return {"status": "waiting", "folder": str(render.folder), "next": "FL Studio shows a message about the "
                        "export. Ask the user to read and answer it, then call export_status."}
            return {"status": "exporting", "folder": str(render.folder), "next": "Call export_status until it is done."}
        if render.mode is not None:
            try:
                client.control("song_mode", value=render.mode)
                render.mode = None
            except FLClientError:
                pass        # FL can be busy for a moment after an M4A; the files are there
        files = [{"path": str(p), "megabytes": round(p.stat().st_size / 1e6, 2)} for p in render.files()]
        if not files:
            raise ToolError("FL Studio closed its export window without writing a file. It may have been cancelled.")
        return {"status": "done", "folder": str(render.folder), "files": files}

    @tool(_WRITE)
    def export_song(name: str, formats: Optional[list[Literal["wav", "mp3", "ogg", "flac", "m4a"]]] = None,
                    per_mixer_track: bool = False, what: Literal["song", "pattern"] = "song") -> dict[str, Any]:
        """Export the song to sound files, into a new folder in FL Studio's Audio > Rendered folder.

        `per_mixer_track` also writes one WAV per mixer track in use, for mixing elsewhere.
        "pattern" exports only the selected pattern. Playback stops, and FL Studio can't be
        used meanwhile. Quality is as last chosen in FL Studio's own export window. A long
        song or an m4a isn't done at once: then call export_status. The project isn't saved or changed."""
        chosen = list(dict.fromkeys(formats or ["wav"]))
        mode = client.control("song_mode").after
        render = exporter.start(name, chosen, per_mixer_track, what == "song")
        render.mode = mode
        return export_view(render)

    @tool(_READ, uses_fl=False)
    def export_status() -> dict[str, Any]:
        """Whether the last export_song is done, and the files it wrote."""
        if exporter.running is None:
            raise ToolError("Nothing was exported yet. Use export_song.")
        return export_view(exporter.running)

    # --- undo ------------------------------------------------------------

    @tool(_READ, uses_fl=False)
    def recent_changes(limit: int = 10) -> dict[str, Any]:
        """Changes made through this server that undo_last can still revert, newest first."""
        steps: dict[int, dict] = {}
        for entry in reversed(safety.log.recent(50)):
            step = steps.setdefault(entry["group"], {"change": entry["label"], "writes": 0})
            step["writes"] += len(entry.get("items", [None]))
        return {"changes": list(steps.values())[:max(1, limit)]}

    @tool(_WRITE)
    def undo_last() -> dict[str, Any]:
        """Undo the newest change made through this server. Call again to go further back."""
        result = safety.undo_last()
        if not result.label:
            return {"undone": None, "message": "There is nothing to undo"}
        return {"undone": result.label, "ok": result.ok, "writes_restored": result.restored,
                "problems": result.problems, "notes": result.notes, "next_undo": safety.log.peek_label()}

    @tool(_READ, uses_fl=False)
    def get_error_report() -> dict[str, Any]:
        """Versions and the latest errors as text, for a bug report on GitHub.

        Offer this when something keeps failing. Show it to the user to check and post
        themselves at https://github.com/Noirmiles/FL-Studio-MCP-Tool/issues"""
        facts: list[tuple[str, Any]] = []
        with lock:
            try:
                facts = [(f"FL {k}", v) for k, v in client.get_info().items() if k.endswith("_version")]
            except (FLClientError, OSError) as exc:
                facts = [("FL Studio", f"not answering: {exc}")]
        return {"report": error_log.report(client.bridge_dir, facts)}

    # --- measuring and notes ---------------------------------------------

    @tool(_WRITE, uses_fl=False)
    def watch_levels(action: Literal["start", "finish"]) -> dict[str, Any]:
        """Find level problems by watching every mixer track while the song plays.

        start plays the song if it isn't playing, and returns at once. Call finish
        when enough has played; it stops the playback it started, and gives each
        track's highest level in dB, loudest first, with problems and suggestions."""
        if action == "start":
            if watch:
                watch.pop()["watch"].finish()

            def read():
                with lock:
                    return client.get_peaks()
            with lock:
                check_wake()
                was_playing = client.get_peaks().playing
                if not was_playing:
                    client.transport_play()
            watch.append({"watch": LevelWatch(read).start(), "started": not was_playing})
            return {"watching": True, "started_playback": not was_playing}
        if not watch:
            raise ToolError("Nothing is being watched. Call watch_levels with start first.")
        last = watch.pop()
        last["watch"].finish()
        with lock:
            state = client.get_mixer_state()
            if last["started"] and state.is_playing:
                client.transport_stop()
        seen: LevelWatch = last["watch"]
        if not seen.samples:
            raise ToolError(seen.problem or "FL Studio didn't play, so there was nothing to measure.")
        return {"seconds_watched": round(seen.seconds, 1), **check_levels(state, seen.highest)}

    @tool(_READ, uses_fl=False)
    def analyze_audio(seconds: float = 8.0, wav_path: Optional[str] = None) -> dict[str, Any]:
        """Measure loudness, frequency balance, transients and stereo width.

        Records 4 to 16 seconds of EVERYTHING playing on the default Windows
        output, not only FL Studio, then deletes the recording. FL Studio must
        already be playing. Pass wav_path to measure an exported WAV instead."""
        if wav_path is not None:
            return _finite(_analyze_file(wav_path))
        if not 4.0 <= seconds <= 16.0:
            raise ToolError(f"seconds must be between 4 and 16, got {seconds}")
        with lock:
            check_wake()
            state = client.get_mixer_state()
            if not state.is_playing:
                raise ToolError("FL Studio is not playing. Start playback first.")
        # The project's real tempo; estimated_bpm is only a guess from the sound.
        return {"project_tempo": state.tempo, **_finite(_capture_and_analyze(seconds))}

    @tool(_READ, uses_fl=False)
    def search_mix_notes(query: str, limit: int = 3) -> dict[str, Any]:
        """Search the bundled mixing notes: techniques, genres, engineers and plugins."""
        return {"results": mix_notes.search(query, limit=max(1, min(10, limit)))}

    return server


def main() -> None:
    if sys.platform != "win32":
        sys.exit("FL Studio MCP Tool only works on Windows.")
    args = sys.argv[1:]
    if args == ["setup"]:
        sys.exit(setup_command.run())
    if args == ["--version"]:
        print(error_log.version())
        return
    if args:
        sys.exit("Run without arguments to start the server, or with: setup, --version")
    logging.basicConfig(stream=sys.stderr, level=logging.WARNING)
    client = FLClient()
    try:
        if status.update_script(client.bridge_dir):
            logging.getLogger(__name__).warning("Installed the FL Studio script. Restart FL Studio to load it.")
    except OSError as exc:      # FL Studio isn't set up yet; fl_status says what to do
        logging.getLogger(__name__).warning("The FL Studio script wasn't installed: %s", exc)
    error_log.start(client.bridge_dir)
    build_server(client).run("stdio")


if __name__ == "__main__":
    main()
