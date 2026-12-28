"""More MCP tools: the whole project at once, presets, writing music, FL's own scripting
functions, and plans of several steps. mcp_server.py has the others and calls register()."""
import functools
import json
import re
import time
from types import SimpleNamespace
from typing import Any, Callable, Literal, Optional

from mcp.server.mcpserver import Image
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import BaseModel, Field, ValidationError

from fltune import compose as music, mac, presets, project_check, shape
from fltune.fl_client import FLClientError
from fltune.fl_menus import MenuError
from fltune.project_check import UNNAMED

Module = Literal["mixer", "channels", "patterns", "playlist", "plugins", "transport", "general", "arrangement", "ui", "device"]
WINDOWS = {"mixer": 0, "channel_rack": 1, "playlist": 2, "piano_roll": 3, "browser": 4}
# Functions that only look, by how their names start. Everything else may change something.
_LOOKS = re.compile(r"^(get|is|channelCount$|channelNumber$|selectedChannel$|trackCount$|trackNumber$|pattern(Number|Count|Max)$|"
                    r"currentTime|selection(Start|End|IsActive)$|liveSelection|safeToEdit$|dispatchReceiverCount$|"
                    r"liveBlockNumToTime$|liveTimeToBlockNum$|remoteFindEventValue$|findEventID$)")
MAX_PLAN = 40


class PlanStep(BaseModel):
    tool: str = Field(description="Name of one of the other tools")
    arguments: dict[str, Any] = Field(default_factory=dict)


def register(s: SimpleNamespace) -> None:
    client, safety, menus, tool = s.client, s.safety, s.menus, s.tool
    READ, WRITE, DELETE = s.READ, s.WRITE, s.DELETE

    def api(module: str, function: str, *args: object, default: Any = None) -> Any:
        """A function not every FL Studio has."""
        try:
            return client.api(module, function, *args)
        except FLClientError as exc:
            if "has no" in str(exc):
                return default
            raise

    # --- FL's scripting --------------------------------------------------

    @tool(READ)
    def fl_api_read(module: Literal["mixer", "channels", "patterns", "playlist", "plugins", "transport", "general",
                                    "arrangement", "ui", "device", "midi"],
                    function: Optional[str] = None, args: Optional[list[Any]] = None, starts_with: str = "") -> dict[str, Any]:
        """Read anything FL Studio's MIDI scripting can tell, for what no other tool covers.

        Without function, lists the module's functions; module midi lists constants, so narrow
        it with starts_with ("REC_", "FPT_"). With function, calls it if it only reads. FL counts
        channels and effect slots from 0, mixer tracks from 0 (the master), patterns from 1;
        for an instrument in the plugins module pass its channel, then slot -1."""
        if function is None:
            names = client.api_names(module, starts_with)
            return {"module": module, "constants" if module == "midi" else "functions": names}
        if not _LOOKS.match(function):
            raise ToolError(f"{function} may change something. Use fl_api_call for it.")
        return {"result": client.api(module, function, *(args or []))}

    @tool(DELETE)
    def fl_api_call(module: Module, function: str, args: Optional[list[Any]] = None) -> dict[str, Any]:
        """Call any function of FL Studio's MIDI scripting, for what no other tool covers.

        Prefer another tool if there is one: those check names and values and always undo.
        Here undo_last works only if FL Studio put the change in its own undo history, which
        the answer says. fl_api_read lists the functions. Wrong numbers can do something else
        than you meant, so read the state first. It can't save the project."""
        before = client.get_song_state().undo
        try:
            result = client.api(module, function, *(args or []))
        except FLClientError as exc:
            message = menus.window.message()
            if not message:
                raise
            raise ToolError(f"FL Studio is asking something ({message}). Ask the user to answer it in FL Studio.") from exc
        time.sleep(0.15)        # FL adds to its history a moment later
        undoable = safety.record_fl_steps(f"{module}.{function}", before, client.get_song_state().undo)
        return {"result": result, "undo_last_can_revert": undoable}

    # --- the project -----------------------------------------------------

    @tool(READ)
    def get_project() -> dict[str, Any]:
        """The open project at a glance: name, title, FL version, tempo, length, and how much is in it."""
        song, state = client.get_song_state(), client.get_mixer_state()
        used = [t for t in state.tracks if t.idx and not UNNAMED.fullmatch(t.name)]
        about = {key: api("general", f"getProject{key.capitalize()}", default="") or None for key in ("title", "author", "genre")}
        return {"window_title": menus.window.project_title() or None, **about,
                "fl_studio": api("ui", "getVersion", default="") or None, "tempo": state.tempo,
                "unsaved_changes": song.changed, "ticks_per_beat": song.ppq,
                "beats_per_bar": round(song.ticks_per_bar / song.ppq, 3),
                "bars": round(song.length / song.ticks_per_bar, 2) if song.ticks_per_bar else None,
                "playing": state.is_playing, "channels": client.count_channels(), "patterns": len(client.get_patterns()[1]),
                "named_mixer_tracks": len(used), "effects": len(client.get_all_plugins()), "markers": client.get_markers()}

    def eq_boosts(track: int) -> list[tuple[float, float]]:
        """(Hz, dB) of the bands turned up in Fruity Parametric EQ 2."""
        for effect in client.get_track_chain(track):
            if effect.plugin_name != project_check.EQ:
                continue
            shown = {p.name.lower(): p.display for p in client.get_selected_plugin(track=track, slot=effect.slot).params[:36]}
            out = []
            for band in range(1, 8):
                hz = re.match(r"\s*([\d.]+)\s*(k?)hz", shown.get(f"band {band} freq", ""), re.I)
                db = re.match(r"\s*(-?[\d.]+)\s*db", shown.get(f"band {band} level", ""), re.I)
                if hz and db and float(db[1]) >= 1 and float(hz[1]):
                    out.append((float(hz[1]) * (1000 if hz[2] else 1), float(db[1])))
            return out
        return []

    @tool(READ)
    def check_project() -> dict[str, Any]:
        """Look for common mix problems without playing anything, with a fix for each.

        Finds channels that skip the mixer, tracks shared by different sounds, effects nothing
        plays into, forgotten solos and mutes, missing groups, and equalizers that boost the same
        place. Nothing is changed. Show the user what it finds before using a fix. For levels
        that are too loud use watch_levels; for the sound itself analyze_audio or review_export."""
        tracks = client.get_all_tracks()
        rack = client.get_channel_rack()
        everything = client.get_all_plugins()
        chains = {t.idx: client.get_track_chain(t.idx) for t in tracks if any(e.track == t.idx for e in everything)}
        busy = {c.mixer_track for c in rack if c.mixer_track is not None} | set(chains)
        busy |= {t.idx for t in tracks if not UNNAMED.fullmatch(t.name)}
        routes = {i: client.get_routing(i) for i in sorted(busy) if i}
        found = project_check.check([t for t in tracks if t.idx in busy or t.idx == 0], rack, chains, routes, eq_boosts)
        return {"checked": {"tracks": len(busy), "channels": len(rack), "effects": len(everything)}, "found": found}

    @tool(WRITE)
    def set_tracks(tracks: Optional[list[int]] = None, volume_change_db: Optional[float] = None,
                   pan: Optional[float] = None, muted: Optional[bool] = None, only: bool = False,
                   effects_on: Optional[bool] = None, color: Optional[str] = None,
                   clear_solo_and_mute: bool = False) -> dict[str, Any]:
        """Change several mixer tracks at once, as one undo step: "drums down 2 dB", "only the vocals".

        tracks are mixer track numbers. volume_change_db moves each fader by that much, so their
        balance stays. only mutes every other track, but not the groups they play through.
        clear_solo_and_mute makes the whole mix audible again and needs no tracks. color is "#RRGGBB"."""
        state = client.get_all_tracks()
        known = {t.idx: t for t in state}
        chosen = list(dict.fromkeys(tracks or []))
        missing = [i for i in chosen if i not in known]
        if missing:
            raise ToolError(f"There is no mixer track {missing[0]}")
        settings = (volume_change_db, pan, muted, effects_on, color)
        if clear_solo_and_mute and (chosen or only or any(v is not None for v in settings)):
            raise ToolError("clear_solo_and_mute goes alone")
        if not clear_solo_and_mute and (not chosen or not only and all(v is None for v in settings)):
            raise ToolError("Pass tracks and what to change, or clear_solo_and_mute")
        if pan is not None and not -1 <= pan <= 1:
            raise ToolError(f"pan must be between -1 and 1, got {pan}")
        if color is not None and not re.fullmatch(r"#?[0-9a-fA-F]{6}", color.strip()):
            raise ToolError(f'color must look like "#FF8800", got {color!r}')
        steps: list[tuple[str, Callable[[], object]]] = []

        def do(what: str, i: int, fn: Callable, *args: object, **kwargs: object) -> None:
            steps.append((f"{what} on track {i}", functools.partial(fn, *args, **kwargs)))
        if clear_solo_and_mute:
            for t in state:
                if t.soloed:
                    do("solo off", t.idx, safety.solo_track, t.idx, False)
            for t in state:
                if t.muted:
                    do("mute off", t.idx, safety.mute_track, t.idx, False)
        if volume_change_db is not None:
            for i in chosen:
                now = known[i].volume_db
                if now is None:
                    raise ToolError(f"{known[i].name}'s fader is all the way down, so it can't be moved by dB")
                if now + volume_change_db > 5.6:
                    raise ToolError(f"{known[i].name} would go past the top of its fader. Nothing was changed.")
                do("volume", i, safety.set_track_volume_db, i, round(now + volume_change_db, 2))
        for i in chosen:
            if pan is not None:
                do("pan", i, safety.set_track_pan, i, (pan + 1) / 2)
            if muted is not None and known[i].muted != muted:
                do("mute", i, safety.mute_track, i, muted)
            if effects_on is not None:
                do("effects", i, safety.control, "effects", f"effects on track {i}", i, value=float(effects_on))
            if color is not None:
                do("color", i, safety.set_look, "track", i, None, int(color.strip().lstrip("#"), 16), known[i].name)
        still_heard: list[int] = []
        if only:
            played = {c.mixer_track for c in client.get_channel_rack()}
            # a send at zero is a sidechain, which isn't heard
            routes = {t.idx: [r.dst for r in client.get_routing(t.idx) if r.level > 0 or not r.level_known] for t in state
                      if t.idx and (t.idx in played or t.idx in chosen or not UNNAMED.fullmatch(t.name))}
            keep, look = set(), list(chosen)
            while look:                 # what they play into
                i = look.pop()
                if i not in keep:
                    keep.add(i)
                    look += routes.get(i, [])
            inside = set(chosen)        # and, for a group, what plays into it
            while True:
                more = {i for i, to in routes.items() if inside & set(to)} - inside
                if not more:
                    break
                inside |= more
            still_heard = sorted((keep | inside) - set(chosen) - {0})
            for i in routes:
                if i not in keep | inside and not known[i].muted:
                    do("mute", i, safety.mute_track, i, True)
            for i in sorted(keep | inside):
                if i and known[i].muted:
                    do("mute off", i, safety.mute_track, i, False)
        if steps:
            s.run_group("solo and mute cleared" if clear_solo_and_mute else f"{len(chosen)} track{'' if len(chosen) == 1 else 's'}", steps)
        after = {t.idx: t for t in client.get_all_tracks()}
        show = chosen or [t.idx for t in state if t.soloed or t.muted]
        return {"writes": len(steps), "tracks": [s.track_view(after[i]) for i in show],
                "muted_now": [i for i, t in after.items() if t.muted and i],
                **({"left_on_because_they_are_connected": still_heard} if still_heard else {})}

    @tool(WRITE)
    def group_tracks(tracks: list[int], name: str, group_track: Optional[int] = None) -> dict[str, Any]:
        """Send several mixer tracks through one group track, so they can be mixed as one. One undo step.

        They stop playing straight into the master; the group does that for them. Without
        group_track the first unused track after them is taken and gets the name."""
        chosen = list(dict.fromkeys(tracks))
        if len(chosen) < 2 or 0 in chosen:
            raise ToolError("Pass at least two tracks, without the master")
        if not 0 < len(name.strip()) <= 60:
            raise ToolError("name must be 1 to 60 characters")
        all_tracks = {t.idx: t for t in client.get_all_tracks()}
        for i in chosen:
            if i not in all_tracks:
                raise ToolError(f"There is no mixer track {i}")
        if group_track is None:
            taken = {c.mixer_track for c in client.get_channel_rack()} | {e.track for e in client.get_all_plugins()}
            free = [i for i, t in all_tracks.items() if i and i not in taken and re.fullmatch(r"(Insert|Track) \d+", t.name)]
            group_track = next((i for i in free if i > max(chosen)), free[0] if free else None)
            if group_track is None:
                raise ToolError("There is no unused mixer track. Pass group_track.")
        if group_track in chosen or group_track not in all_tracks or group_track == 0:
            raise ToolError("group_track must be another track than the ones to group")
        seen, look = set(), [group_track]
        while look:
            i = look.pop()
            if i in chosen:
                raise ToolError(f"Track {group_track} already plays into track {i}, so this would go in circles.")
            if i and i not in seen:
                seen.add(i)
                look += [r.dst for r in client.get_routing(i)]
        steps: list[tuple[str, Callable[[], object]]] = []
        if all_tracks[group_track].name != name.strip():
            steps.append(("name", lambda: safety.set_look("track", group_track, name.strip(), None, all_tracks[group_track].name)))
        if not any(r.dst == 0 for r in client.get_routing(group_track)):
            steps.append(("group to master", lambda: safety.route_track(group_track, 0, True)))
        for i in chosen:
            steps.append((f"track {i} to the group", functools.partial(safety.route_track, i, group_track, True)))
            if any(r.dst == 0 for r in client.get_routing(i)):
                steps.append((f"track {i} off the master", functools.partial(safety.route_track, i, 0, False)))
        s.run_group(f"group {name.strip()}", steps)
        return {"group_track": group_track, "name": name.strip(),
                "tracks": [{"track": i, "name": all_tracks[i].name, "plays_into": [r.dst for r in client.get_routing(i)]} for i in chosen]}

    # --- patterns --------------------------------------------------------

    @tool(DELETE)
    def edit_pattern(pattern: int, length_steps: Optional[int] = None, clear: bool = False,
                     loop_channel: Optional[int] = None, loop_steps: Optional[int] = None) -> dict[str, Any]:
        """Set a pattern's length, empty it, or loop one channel's steps inside it. One undo step each.

        16 steps are one bar in 4/4. loop_steps repeats the first steps of loop_channel through the
        whole pattern (0 turns it off), so a 3-step hat can run against a 16-step kick. length and
        clear need FL Studio 2026. Name and color: rename. New: select_pattern. Copy: clone_pattern."""
        selected, found = client.get_patterns()
        if pattern not in {p.number for p in found} | {selected}:
            raise ToolError(f"There is no pattern {pattern}")
        if length_steps is None and not clear and loop_steps is None:
            raise ToolError("Pass length_steps, clear, or loop_channel with loop_steps")
        if length_steps is not None and not 1 <= length_steps <= 8192:
            raise ToolError("length_steps must be between 1 and 8192")
        if (loop_channel is None) != (loop_steps is None):
            raise ToolError("Pass both loop_channel and loop_steps")
        if loop_steps is not None and not 0 <= loop_steps <= 512:
            raise ToolError("loop_steps must be between 0 and 512")
        has = client.api_names("patterns")
        needed = [("clearPattern", clear), ("setPatternLength", length_steps is not None), ("setChannelLoop", loop_steps is not None)]
        if any(wanted and name not in has for name, wanted in needed):
            raise ToolError("This version of FL Studio can't do that from outside. Nothing was changed. "
                            'To empty one channel, use write_notes with mode "replace" and no notes.')
        if loop_channel is not None:
            s.find_channel(loop_channel)
        if clear and not mac.WINDOWS:       # FL asks first, and nothing there can answer
            raise ToolError(mac.NOT_YET.format("Emptying a pattern"))
        if clear:
            def empty() -> None:
                before = client.get_song_state().undo
                menus.during(lambda: client.api("patterns", "clearPattern", pattern), lambda busy: menus.until(
                    lambda: menus.window.answer_ok() or not busy(), 4))
                if not menus.until(lambda: client.get_song_state().undo != before, 2):
                    raise MenuError("FL Studio didn't empty the pattern.")
            s.fl_edit(f"emptied pattern {pattern}", empty)
        if length_steps is not None:
            old = int(client.api("patterns", "getPatternLength", pattern))
            client.api("patterns", "setPatternLength", pattern, length_steps)
            safety.record_action(f"length of pattern {pattern}", lambda: client.api("patterns", "setPatternLength", pattern, old))
        if loop_steps is not None:
            if selected != pattern:
                client.select_pattern(pattern)
            old_loop = int(client.api("patterns", "getChannelLoopStyle", pattern, loop_channel - 1))

            def loop(steps: int) -> None:
                if client.get_patterns()[0] != pattern:
                    client.select_pattern(pattern)
                client.api("patterns", "setChannelLoop", loop_channel - 1, steps)
            loop(loop_steps)
            safety.record_action(f"looped steps of channel {loop_channel}", lambda: loop(max(0, old_loop)))
        return {"pattern": pattern, "steps": int(client.api("patterns", "getPatternLength", pattern)), **s.patterns_view()}

    # --- presets ---------------------------------------------------------

    @tool(READ)
    def list_presets(track: Optional[int] = None, slot: Optional[int] = None, channel: Optional[int] = None,
                     name_contains: str = "", limit: int = 100) -> dict[str, Any]:
        """The names of a loaded plugin's presets, without changing it. Then use choose_preset.

        Pass track and slot for an effect, or channel for an instrument. Many VST plugins keep
        their presets to themselves; for those try find_presets."""
        at, fl_slot, plugin, where = s.locate(track, slot, channel)
        now, count = client.preset(at, fl_slot, plugin)
        wanted, limit = name_contains.strip().lower(), max(1, limit)
        found: list[str] = []
        looked = 0
        while looked < count and len(found) < limit:        # FL takes a second for a hundred
            names = client.preset_names(at, fl_slot, plugin, looked)
            if not names:
                break
            looked += len(names)
            found += [n.strip() for n in names if n.strip() and wanted in n.lower()]
        return {"plugin": plugin, **where, "current": now or None, "count": count, "looked_at": looked, "presets": found[:limit]}

    @tool(READ, uses_fl=False)
    def find_presets(query: str = "", plugin: str = "", kind: Optional[Literal["effect", "instrument"]] = None,
                     limit: int = 20, refresh: bool = False) -> dict[str, Any]:
        """Search the preset files that came with FL Studio and the ones the user saved: "warm pad", "808", "choir".

        Best for instrument sounds. For mixing, set the plugin up from search_mix_notes instead: an effect
        preset is made for someone else's recording.

        plugin narrows it to one plugin ("Harmor"). add_preset loads one. refresh looks again for new files."""
        found, total = s.presets.search(query, plugin.strip(), kind, max(1, min(60, limit)), refresh)
        return {"matches": total, "presets": [
            {"name": p.name, "plugin": p.plugin or None, "kind": p.kind, "folder": p.folder or None, "path": str(p.path)} for p in found]}

    @tool(WRITE)
    def add_preset(path: str, track: Optional[int] = None) -> dict[str, Any]:
        """Add a plugin that is already set up, from a preset file find_presets gave.

        An instrument goes on a new channel. For an effect pass the mixer track to put it on.
        FL Studio's plugin picker opens for a moment. One undo step, which silences it."""
        preset = s.presets.get(path)
        if preset.kind == presets.EFFECT:
            if track is None:
                raise ToolError("This is an effect: pass the mixer track to put it on")
            s.find_track(track)
            added = s.adder.add_preset(preset.path, preset.kind, track)
            safety.record_added_effect(track, added.slot, added.plugin_name)
            return {"added": added.plugin_name, "preset": preset.name, "track": track, "slot": added.slot + 1}
        menus.show_all_channels()
        added = s.adder.add_preset(preset.path, preset.kind)
        name = client.get_channels()[added.channel].name
        safety.record_added_instrument(added.channel, name)
        if track is not None:
            client.set_channel(added.channel, "mixer_track", track, name)
        return {"added": added.plugin_name or preset.name, "preset": preset.name, "channel": added.channel + 1, "name": name.strip()}

    # --- sound -----------------------------------------------------------

    @tool(WRITE)
    def shape_sound(goal: Literal["brighter", "darker", "warmer", "dirtier", "cleaner", "wider", "narrower", "wetter", "drier",
                                  "longer", "shorter", "punchier", "softer", "more movement", "less movement"],
                    amount: Literal["a little", "some", "a lot"] = "some", track: Optional[int] = None,
                    slot: Optional[int] = None, channel: Optional[int] = None, preview: bool = False) -> dict[str, Any]:
        """Change how a plugin sounds in one word, on any instrument or effect. One undo step.

        It picks the knobs by their names, such as the filter cutoff for "brighter", and tells
        you which it turned. preview only says what it would turn. For exact values use
        set_plugin_params. Ask the user to listen: names don't always say what a knob does."""
        at, fl_slot, plugin, where = s.locate(track, slot, channel)
        params = client.get_selected_plugin(track=at, slot=fl_slot).params
        moves = shape.plan(params, goal, shape.AMOUNTS[amount])
        if not moves:
            raise ToolError(f"No knob in {plugin} is clearly for {goal}. Look at get_plugin_params, or use set_track_eq or another "
                            "effect. Nothing was changed.")
        if preview:
            return {"plugin": plugin, **where, "would_turn": [
                {"index": m.index, "name": m.name, "from": round(m.value, 4), "to": round(m.to, 4)} for m in moves]}
        safety.log.begin_group(f"{goal}: {plugin}")
        try:
            batch = safety.set_params([(m.index, m.to) for m in moves], track=at, slot=fl_slot, settle=True)
        finally:
            safety.log.end_group()
        shown = {p.index: p.display for p in params}
        return {"plugin": plugin, **where, "all_ok": all(r.ok for r in batch.results), "turned": [
            {"index": m.index, "name": m.name, "before": shown[m.index], "after": r.display if r.ok else r.error}
            for m, r in zip(moves, batch.results)]}

    # --- writing music ---------------------------------------------------

    @tool(WRITE)
    def compose(part: Literal["chords", "melody", "bass", "drums"], key: str = "C minor", bars: int = 4,
                progression: Optional[list[str]] = None, style: Optional[str] = None, octave: Optional[int] = None,
                density: float = 0.5, seed: int = 1, channel: Optional[int] = None, name: Optional[str] = None,
                mode: Literal["add", "replace"] = "add") -> dict[str, Any]:
        """Write chords, a melody, a bassline or drums in any key and style.

        key is a note and a scale: major, minor, modes, pentatonics, blues, ragas and maqamat among
        others ("D dorian", "C raga bhairav"; quarter tones are rounded). progression has Roman numerals, one a
        bar: ["ii7", "V7", "Imaj7"]. style is for bass (roots, eighths, offbeat, bounce, 808, octaves,
        walking) and drums (house, trap, drill, boom bap, lofi, neo soul, disco house, reggaeton, afrobeats,
        drum and bass, uk garage, jersey club, techno, rock, funk). Use the same key and progression for parts that
        belong together; another seed gives another idea. octave counts as FL does: C5 is middle C.
        Pass channel and its name to write the notes into the selected pattern, as one undo step.
        Drums come back as steps for set_steps and set_step_details, one channel each. You can also
        write your own notes with write_notes, which often suits the song better."""
        if not 1 <= bars <= 32:
            raise ToolError("bars must be between 1 and 32")
        if not 0 <= density <= 1:
            raise ToolError("density must be between 0 and 1")
        if octave is not None and not 1 <= octave <= 9:
            raise ToolError("octave must be between 1 and 9")
        if (channel is None) != (name is None):
            raise ToolError("Pass both channel and name, or neither")
        if part == "drums":
            if channel is not None:
                raise ToolError("Drums go on several channels: call this without channel, then set_steps for each")
            return music.drums((style or "house").lower(), bars, seed)
        chords = progression or []
        if part == "chords":
            notes = music.chords(key, chords, bars, octave=octave or 5)
        elif part == "melody":
            notes = music.melody(key, chords, bars, octave=octave or 6, density=density, seed=seed)
        else:
            notes = music.bass(key, chords, bars, octave=octave or 3, style=(style or "roots").lower(), seed=seed)
        new = [s.NoteChange(pitch=n.pitch, start=n.start, length=n.length, velocity=n.velocity) for n in notes if n.pitch <= 127]
        if channel is None:
            return {"key": key, "bars": bars, "notes": [
                {"pitch": n.pitch, "note": s.pitch_name(n.pitch), "start": n.start, "length": n.length, "velocity": round(n.velocity, 2)} for n in new]}
        found = s.named_channel(channel, name)
        return {"key": key, "bars": bars, **s.add_notes(channel, found.name, new, mode)}

    # --- several steps ---------------------------------------------------

    def problem_with(step: PlanStep) -> Optional[str]:
        known = s.server._tool_manager.get_tool(step.tool)
        if known is None or step.tool == "run_plan":
            return f"There is no tool {step.tool} to use in a plan"
        extra = set(step.arguments) - set(known.parameters.get("properties", {}))
        if extra:
            return f"{step.tool} has no {', '.join(sorted(extra))}"
        try:
            known.fn_metadata.arg_model.model_validate(step.arguments)
        except ValidationError as exc:
            return f"{step.tool}: " + "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors()[:3])
        return None

    @s.server.tool(annotations=DELETE)
    async def run_plan(steps: list[PlanStep], check_only: bool = False) -> dict[str, Any]:
        """Do several steps in one go: each is one of the other tools with its arguments.

        All steps are checked first, and nothing runs if one is wrong. It stops at the first step
        that fails and gives back the steps that are left, to fix and pass again. Numbers a step
        makes up as it goes, such as a new channel's, aren't known beforehand: end the plan there.
        check_only checks without changing anything; show the user a long plan before running it."""
        if not 1 <= len(steps) <= MAX_PLAN:
            raise ToolError(f"Pass 1 to {MAX_PLAN} steps")
        problems = [{"step": i, "problem": p} for i, step in enumerate(steps, 1) if (p := problem_with(step))]
        if problems or check_only:
            return {"ok": not problems, "ran": 0, "problems": problems}
        first_group = safety.log.newest_group()
        done: list[dict] = []
        failed: dict[str, Any] = {}
        for i, step in enumerate(steps, 1):
            try:
                result = await s.server.call_tool(step.tool, step.arguments)
            except Exception as exc:  # noqa: BLE001
                failed = {"failed_step": i, "error": str(exc), "steps_left": [x.model_dump() for x in steps[i - 1:]]}
                break
            told = getattr(result, "structured_content", None)
            text = json.dumps(told, ensure_ascii=False) if told is not None else "done"
            done.append({"step": i, "tool": step.tool, "result": told if len(text) <= 1500 else text[:1500] + "..."})
        undo = safety.log.groups_since(first_group)
        return {"ok": not failed, "ran": len(done), "done": done, **failed,
                **({"to_undo_all": {"tool": "undo_last", "arguments": {"steps": undo}}} if undo else {})}

    @tool(READ, uses_fl=False)
    def allow_changes(allowed: bool) -> dict[str, Any]:
        """Switch changes to the project off or on. While off, every tool that changes something refuses.

        Use it when the user only wants advice or is afraid of changes. Switch it on again only
        when the user asks for a change."""
        if allowed and s.limits["locked"]:
            raise ToolError(s.locked)
        s.limits["read_only"] = not allowed
        return {"changes_allowed": allowed}

    # --- seeing and showing ----------------------------------------------

    @tool(READ)
    def look_at_fl(window: Literal["everything", "mixer", "channel_rack", "playlist", "piano_roll", "browser", "message"] = "everything",
                   track: Optional[int] = None, slot: Optional[int] = None, channel: Optional[int] = None) -> Image:
        """A picture of FL Studio, or of one of its windows, for what the other tools can't read.

        Useful for plugins that draw their settings, or to see a message that blocks FL. For a plugin
        pass track and slot, or channel; its window opens. Only FL Studio is in the picture, never
        the rest of the screen. FL must not be minimized."""
        shown: str = window
        if (track, slot, channel) != (None, None, None):
            at, fl_slot, shown, _ = s.locate(track, slot, channel)
            if channel is None:
                client.focus_plugin(at, fl_slot, shown)
            else:
                name = s.find_channel(channel).name
                client.show_channel(at, name)
                shown = name.strip()
            time.sleep(0.6)         # plugins draw themselves a moment later
        elif window in WINDOWS:
            client.api("ui", "showWindow", WINDOWS[window])
            client.api("ui", "setFocused", WINDOWS[window])
            time.sleep(0.3)
        shot = menus.window.look(shown)
        if shot is None:
            raise ToolError(f"FL Studio's {shown.replace('_', ' ')} isn't open."
                            if window != "everything" else "FL Studio's window couldn't be seen. Make sure it isn't minimized.")
        return Image(data=shot.png(), format="png")

    @tool(WRITE)
    def show_in_fl(window: Optional[Literal["mixer", "channel_rack", "playlist", "piano_roll", "browser"]] = None,
                   track: Optional[int] = None, slot: Optional[int] = None, channel: Optional[int] = None,
                   message: Optional[str] = None) -> dict[str, Any]:
        """Bring something up in FL Studio for the user to look at: a window, a mixer track, or a plugin.

        Pass window, or track (with slot to open that effect), or channel to open its instrument.
        message shows a short text in FL's hint bar. Nothing in the project changes."""
        if window is None and track is None and channel is None and message is None:
            raise ToolError("Pass what to show")
        if window is not None:
            client.api("ui", "showWindow", WINDOWS[window])
            client.api("ui", "setFocused", WINDOWS[window])
        if channel is not None:
            client.show_channel(channel - 1, s.find_channel(channel).name)
        elif slot is not None:
            at, fl_slot, plugin, _ = s.locate(track, slot, None)
            client.focus_plugin(at, fl_slot, plugin)
        elif track is not None:
            s.find_track(track)
            client.focus_mixer(track)
        if message is not None:
            client.api("ui", "setHintMsg", message.strip()[:120])
        return {"shown": window or ({"channel": channel} if channel is not None else {"track": track, "slot": slot} if track is not None else "message")}

    # --- finished files --------------------------------------------------

    @tool(READ, uses_fl=False)
    def review_export(path: Optional[str] = None, target: Literal["streaming", "club", "mastering", "video", "podcast"] = "streaming",
                      tempo: Optional[float] = None, bars_per_part: int = 8, beats_per_bar: int = 4) -> dict[str, Any]:
        """Measure an exported song as a whole and part by part, and say what to fix for its target.

        Without path it takes the newest file in FL Studio's Rendered folder, and lists the others.
        With the song's tempo, parts are counted in bars from its start, to match with get_playlist. To check
        a revision against the version before, use compare_reference with both files."""
        from fltune.audio import review
        from fltune.audio.analyzer import analyze_wav
        from fltune.audio.files import sound_file
        if tempo is not None and not 10 <= tempo <= 522:
            raise ToolError(f"The tempo must be between 10 and 522 BPM, got {tempo}")
        if not 1 <= bars_per_part <= 64 or not 1 <= beats_per_bar <= 16:
            raise ToolError("bars_per_part must be 1 to 64 and beats_per_bar 1 to 16")
        others: list[str] = []
        if path is None:
            newest = s.exporter.recent()
            if not newest:
                raise ToolError("There is no export yet. Use export_song, or pass a path.")
            path, others = str(newest[0]), [str(p) for p in newest[1:11]]
        file = sound_file(path)
        whole = analyze_wav(file)
        parts = review.sections(file, tempo, bars_per_part, beats_per_bar)
        return s.finite({"path": str(file), "target": target, "loudness": whole["loudness"], "stereo": whole["stereo"],
                         "balance_db": whole["spectrum"]["frequency_bands_db"], "warnings": whole.get("warnings", []),
                         "fix": review.findings(whole, parts, target), "parts": parts,
                         **({"other_exports": others} if others else {})})

    @tool(READ, uses_fl=False)
    def export_project(path: str) -> dict[str, Any]:
        """Export a saved project file (.flp) to WAV without opening it by hand. FL Studio must be closed.

        FL Studio starts by itself, exports into a new folder in Rendered and closes again. If it
        isn't done at once, call export_status. A project saved in pattern mode exports only that
        pattern. For the project that is open now use export_song."""
        return s.export_view(s.exporter.start_file(path))

    # --- what an app can read without being asked ------------------------

    def resource(name: str) -> Callable[[], str]:
        def read() -> str:
            return json.dumps(s.read_resource(name), ensure_ascii=False)
        return read

    for uri, reader, text in (("fl://status", "fl_status", "Whether FL Studio is connected"),
                              ("fl://project", "get_project", "The open project at a glance"),
                              ("fl://mixer", "get_mixer", "Mixer tracks in use"),
                              ("fl://channels", "get_channels", "The channel rack"),
                              ("fl://patterns", "get_patterns", "The patterns in use"),
                              ("fl://markers", "get_markers", "Time markers in the playlist")):
        s.server.resource(uri, name=reader, description=text, mime_type="application/json")(resource(reader))
