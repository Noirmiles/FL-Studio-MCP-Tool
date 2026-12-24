"""MCP server: lets Claude and other MCP clients work on an FL Studio mix.

Run with `python -m app.mcp_server` (stdio). A thin layer over FLClient and
SafetyLayer. Everything reversible goes through SafetyLayer, and one tool
call is one undo step. stdout belongs to the protocol; log to stderr.

Callers see FL's own numbering: slots 1-10, and pan from -1 to 1.
"""
import functools
import logging
import math
import re
import sys
import threading
import time
from pathlib import Path
from typing import Any, Callable, Literal, Optional

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import BaseModel, Field

from app import mix_notes
from app.curves import Physical
from app.fl_client import FLClient, FLClientError, TrackInfo
from app.plugin_adder import PluginAddError, PluginAdder
from app.plugin_library import (
    EFFECT, INSTRUMENT, Plugin, PluginLibrary, database_dir, engineer_gear as gear_in_notes, engineers_using,
)
from app.safety import SafetyLayer

SCRIPT_VERSION = 6   # must match fl/device_fltune.py
MAX_WAV_SECONDS = 600
_DEFAULT_NAME = re.compile(r"^(Insert|Track) \d+$")

_NO_PORT = (
    "The FLTune-Midi port was not found. Start loopMIDI, make sure it has a port "
    "named FLTune-Midi, then restart FL Studio."
)
_OLD_SCRIPT = (
    "The FLTune Support script in FL Studio is out of date. Run install.ps1 in the "
    "bridge folder, then restart FL Studio."
)

INSTRUCTIONS = """\
Tools for mixing in FL Studio. Call fl_status first if anything fails.

- Read before you write: get_mixer, then get_track, then get_plugin_params.
- Track 0 is the Master. Slots are numbered 1-10, as in FL Studio.
- Volume and send level are fader positions from 0 to 1, not dB; about 0.8 is
  FL's default. Pan is -1 (left) to 1 (right).
- Plugin values are 0 to 1. Pass a unit (Hz, dB, ms, %) only for plugins with a
  calibrated curve. Otherwise set a value, read the returned display, and adjust.
- Each changing call is one undo step. undo_last restores the values from before
  the change, even if the user has since moved the same control by hand.
- You cannot hear the mix. analyze_audio gives measurements only; ask the user
  how a change sounds, and make small changes they can judge.
- To add a plugin: find_plugins by what it should do ("remove clicks"), prefer a
  specific tool over a general one, then add_effect or add_instrument with the
  exact name. Add one or two at a time and read the new plugin's parameters
  before changing them. Don't add what a plugin already on the track can do.
- An added plugin can't be removed from here. undo_last switches it off, and the
  user can delete it in FL Studio.
- The order of effects matters: new ones go in the next free slot, after the
  others. Repair tools belong first, so tell the user when one should be moved.
"""

_READ = ToolAnnotations(readOnlyHint=True, openWorldHint=False)
_WRITE = ToolAnnotations(readOnlyHint=False, destructiveHint=False, openWorldHint=False)


class ParamChange(BaseModel):
    index: int = Field(ge=0, description="Parameter index from get_plugin_params")
    value: float = Field(description="0 to 1, or a real value when unit is given")
    unit: Optional[str] = Field(None, description="Hz, kHz, dB, ms, s or %; omit for 0 to 1")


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
        "track": t.idx, "name": t.name, "volume": round(t.volume, 4),
        "pan": round(t.pan * 2 - 1, 4), "muted": t.muted, "soloed": t.soloed,
    }


def _capture_and_analyze(seconds: float) -> dict:
    """Record on a helper thread: WASAPI loopback delivers nothing at all
    while the output is silent, so the read would otherwise never return."""
    from app.audio.analyzer import analyze_wav
    from app.audio.capture import capture_loopback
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
    from app.audio.analyzer import analyze_wav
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
                 adder: Optional[PluginAdder] = None) -> MCPServer:
    client = client if client is not None else FLClient()
    library = library if library is not None else PluginLibrary(database_dir(client.bridge_dir))
    adder = adder if adder is not None else PluginAdder(client, library.database)
    safety = SafetyLayer(client)
    lock = threading.Lock()   # tools run on worker threads; FL gets one at a time
    server = MCPServer("fltune-support", title="FL Tune Support",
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
                        return fn(*args, **kwargs)
                except ToolError:
                    raise
                except Exception as exc:  # noqa: BLE001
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

    # --- reading ---------------------------------------------------------

    @tool(_READ, uses_fl=False)
    def fl_status() -> dict[str, Any]:
        """Check the connection to FL Studio and say how to fix it if it is down."""
        def down(problem: str) -> dict:
            return {"connected": False, "problem": problem}
        with lock:
            if not client.bridge_dir.exists():
                return down("The FLTune Support script is not installed. Run install.ps1 "
                            "in the bridge folder, then restart FL Studio.")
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
        """One mixer track: its settings, plugins by slot, and sends."""
        view = _track_view(find_track(track))
        view["plugins"] = [
            {"slot": s.slot + 1, "plugin": s.plugin_name, "param_count": s.param_count}
            for s in client.get_track_chain(track)
        ]
        view["sends"] = [
            {"to_track": r.dst, "level": round(r.level, 4) if r.level_known else None}
            for r in client.get_routing(track)
        ]
        return view

    @tool(_READ)
    def get_plugin_params(track: int, slot: int, name_contains: str = "",
                          limit: int = 100) -> dict[str, Any]:
        """A plugin's parameters: index, name, value (0 to 1) and displayed text.

        Large plugins have hundreds; narrow them with name_contains."""
        find_plugin(track, slot)
        info = client.get_selected_plugin(track=track, slot=slot - 1)
        wanted = name_contains.strip().lower()
        found = [p for p in info.params if wanted in p.name.lower()]
        return {
            "plugin": info.plugin_name, "track": track, "slot": slot,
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
    def set_plugin_params(track: int, slot: int, plugin: str,
                          changes: list[ParamChange]) -> dict[str, Any]:
        """Change several parameters of one plugin at once, and read them back.

        `plugin` is the name get_track shows for that slot; nothing is written if
        another plugin is there now. One undo step."""
        if not changes:
            raise ToolError("changes must not be empty")
        for c in changes:
            if c.unit is None:
                unit_range(f"value for parameter {c.index}", c.value)
            elif not math.isfinite(c.value):
                raise ToolError(f"value for parameter {c.index} must be a number")
        actual = find_plugin(track, slot)
        if actual.strip().lower() != plugin.strip().lower():
            raise ToolError(f"Track {track} slot {slot} holds {actual}, not {plugin}. "
                            "Nothing was changed.")
        batch = safety.set_params(
            [(c.index, c.value if c.unit is None else Physical(c.value, c.unit))
             for c in changes],
            track=track, slot=slot - 1, settle=True,
        )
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
                  muted: Optional[bool] = None, soloed: Optional[bool] = None) -> dict[str, Any]:
        """Change a mixer track's volume (0 to 1), pan (-1 to 1), mute or solo.

        Only what you pass changes. One undo step."""
        steps: list[tuple[str, Callable[[], None]]] = []
        if volume is not None:
            unit_range("volume", volume)
            steps.append(("volume", lambda: safety.set_track_volume(track, volume)))
        if pan is not None:
            if not -1.0 <= pan <= 1.0:
                raise ToolError(f"pan must be between -1 and 1, got {pan}")
            steps.append(("pan", lambda: safety.set_track_pan(track, (pan + 1) / 2)))
        if muted is not None:
            steps.append(("mute", lambda: safety.mute_track(track, muted)))
        if soloed is not None:
            steps.append(("solo", lambda: safety.solo_track(track, soloed)))
        if not steps:
            raise ToolError("Pass at least one of volume, pan, muted or soloed")
        before = _track_view(find_track(track))
        names = ", ".join(name for name, _ in steps)
        run_group(f"{names} on track {track} ({before['name']})", steps)
        # FL 21 takes a few ms to report a new mute; the limit is generous.
        deadline = time.monotonic() + 1.0
        after = _track_view(find_track(track))
        while muted is not None and after["muted"] != muted and time.monotonic() < deadline:
            time.sleep(0.02)
            after = _track_view(find_track(track))
        return {"before": before, "after": after}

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
            if not client.get_info().get("send_levels"):
                raise ToolError("This FL Studio version can't change send levels from a "
                                "script. Nothing was changed. Turn the send on without a "
                                "level, then set its level in the mixer with desktop "
                                "control if you have it, or ask the user to.")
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
    def transport(action: Literal["play", "stop"]) -> dict[str, Any]:
        """Start or stop playback in FL Studio."""
        client.transport_play() if action == "play" else client.transport_stop()
        return {"action": action}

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

    # --- measuring and notes ---------------------------------------------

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
    logging.basicConfig(stream=sys.stderr, level=logging.WARNING)
    build_server().run("stdio")


if __name__ == "__main__":
    main()
