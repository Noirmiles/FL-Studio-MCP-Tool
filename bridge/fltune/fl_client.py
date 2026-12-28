"""MIDI-triggered file-IPC client for the FL Studio control surface.

Architecture:
  1. App writes request.<uuid>.json into the bridge directory
  2. App sends a MIDI wake message to FLTune-Midi (loopMIDI virtual port)
  3. FL's OnMidiMsg fires, the script drains pending request files,
     dispatches each, writes response.<uuid>.json
  4. App polls for the response file matching its uuid

The MIDI wake is required because FL Studio's MIDI scripting subsystem
only fires script hooks in response to MIDI traffic — OnIdle is never
called for our script.

"""
from __future__ import annotations

import json
import logging
import os
import re
import sys
import threading
import time
import uuid
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Optional

from fltune import fl_folder
from fltune.sysex_link import SysExLink

_log = logging.getLogger(__name__)


def _get_midi():
    if sys.platform == "darwin":
        from fltune import midi_mac
        return midi_mac
    from fltune import midi_out
    return midi_out


def undo_head(undo: str) -> tuple[int, int]:
    """The newest change still in place, and the length of FL's undo list."""
    level, count, position = (int(n) for n in re.split("[/@]", undo))
    return position - (level - 1), count


def undo_steps(before: str, after: str) -> int:
    """How many changes FL added to its undo list between two positions."""
    (a, _), (b, count) = undo_head(before), undo_head(after)
    return b - a if b >= a else b - a + count   # a full list starts over at 0


def _shown(name: str, display: str) -> str:
    """Distructor shows "Module 1: Mix volume: 50%". Without the name, that's 50%."""
    return display[len(name) + 1:].strip() if name.strip() and display.startswith(name + ":") else display


class FLClientError(Exception):
    """Raised for any failure talking to the FL bridge."""


@dataclass(frozen=True)
class ParamInfo:
    index: int
    name: str
    value: float
    display: str = ""


@dataclass(frozen=True)
class ParamWriteResult:
    """One entry of a set_params batch, as FL reported it."""
    index: int
    ok: bool
    value: float = 0.0      # read back from FL after the whole batch was written
    display: str = ""
    error: str = ""
    before: Optional[float] = None  # value just before the write; None = unknown


@dataclass(frozen=True)
class ParamBatch:
    """A set_params response: the target FL resolved plus per-write results."""
    track: Optional[int]
    slot: Optional[int]
    plugin_name: str
    results: list[ParamWriteResult]


@dataclass(frozen=True)
class WriteEcho:
    """What FL reported around a mixer write. Toggles use 0.0 / 1.0. Both
    are None when the installed script predates before/after reporting."""
    before: Optional[float] = None
    after: Optional[float] = None
    level_before: Optional[float] = None   # route_track only


def _opt_float(v) -> Optional[float]:
    return None if v is None else float(v)


@dataclass(frozen=True)
class PluginInfo:
    track: Optional[int]
    slot: Optional[int]
    plugin_name: Optional[str]
    params: list[ParamInfo]
    track_name: str = ""


@dataclass(frozen=True)
class TrackInfo:
    idx: int
    name: str
    volume: float       # 0.0 .. 1.0
    pan: float          # 0.0 .. 1.0 (0.5 = centered)
    muted: bool
    soloed: bool
    volume_db: Optional[float] = None


@dataclass(frozen=True)
class SlotInfo:
    slot: int
    plugin_name: str
    param_count: int


@dataclass(frozen=True)
class LoadedEffect:
    track: int
    slot: int
    plugin_name: str
    shown_name: str = ""    # the name on the mixer slot, which the user can change


@dataclass(frozen=True)
class ChannelInfo:
    name: str
    plugin_name: str        # "" for sampler and audio channels
    index: int = 0


@dataclass(frozen=True)
class ChannelStrip:
    """One channel-rack channel. None where FL couldn't say."""
    index: int
    name: str
    plugin_name: str
    volume: Optional[float]     # 0.0 .. 1.0
    pan: Optional[float]        # -1.0 .. 1.0
    muted: bool
    soloed: bool
    mixer_track: Optional[int]
    volume_db: Optional[float] = None


@dataclass(frozen=True)
class SongState:
    changed: bool               # since the project was last saved
    undo: str                   # where FL's undo list stands, such as "1/5@5"
    ppq: int
    ticks_per_bar: int
    length: int                 # where the last clip ends, in ticks


@dataclass(frozen=True)
class Steps:
    pattern: int
    pattern_name: str
    steps: str              # "x..." : x is on
    before: str = ""


@dataclass(frozen=True)
class Pattern:
    number: int
    name: str
    steps: Optional[int]


@dataclass(frozen=True)
class Look:
    """A track's, channel's or pattern's name and colour (0xRRGGBB)."""
    name: str
    color: int


@dataclass(frozen=True)
class Setting:
    """One setting around a write, as FL counts it, and how FL shows it now."""
    before: float
    after: float
    shown: str = ""


@dataclass(frozen=True)
class Peaks:
    levels: list[float]     # by mixer track, on FL's meter scale (see mix_check.to_db); silent tracks at the end are left out
    playing: bool
    position: float         # 0.0 .. 1.0 through the song or pattern


@dataclass(frozen=True)
class RoutingInfo:
    src: int
    dst: int
    level: float        # 0.0 .. 1.0
    level_known: bool = True   # False when FL can't report send levels


@dataclass(frozen=True)
class MixerState:
    focused_track: int
    is_playing: bool
    tempo: float
    tracks: list[TrackInfo]
    master_chain: list[SlotInfo]
    routing: list[RoutingInfo]


# Default port name for the wake MIDI port. Windows MIDI typically
# appends " 0" or " 1" to the loopMIDI port name. We match by prefix.
DEFAULT_WAKE_PORT_PREFIX = "FLTune-Midi"
_REWAKE_S = 0.5
_ASK_AGAIN_S = 0.25     # over MIDI, how long to wait for an answer before asking again
_ANSWERS_ONCE = 13      # from this script version, a repeated request isn't done twice

# How long to wait for FL to answer over MIDI before using files instead.
_PROBE_TIMEOUT_S = 1.0


def _default_bridge_dir() -> Path:
    override = os.environ.get("FLTUNE_BRIDGE_DIR")
    if override:
        return Path(override)
    return fl_folder.user_data() / "Settings" / "Hardware" / "FLTune Support"


class FLClient:
    def __init__(
        self,
        bridge_dir: Optional[Path] = None,
        timeout_s: float = 5.0,
        poll_interval_s: float = 0.002,
        wake_port_prefix: Optional[str] = None,
    ):
        self._bridge_dir = Path(bridge_dir) if bridge_dir else _default_bridge_dir()
        self._timeout = timeout_s
        self._poll = poll_interval_s
        self._wake_port_prefix = (
            wake_port_prefix
            or os.environ.get("FLTUNE_WAKE_PORT")
            or DEFAULT_WAKE_PORT_PREFIX
        )
        # Lazily resolved on first wake. None = unresolved; False = disabled
        # (we couldn't find the port, but proceed without waking — useful
        # for tests that use a mock that doesn't need waking).
        self._wake_port_name: Optional[str] = None
        self._wake_disabled = False
        # The MIDI output port stays open across requests so we don't pay
        # the open-close cost on every send (opening can fail under rapid
        # fire when the auto-refresh poll overlaps a slider edit). Lazily
        # opened by _send_wake.
        self._wake_port_handle = None
        # SysEx link, once FL has answered over it. Looked for again after
        # any timeout, since the user may have switched FL versions.
        self._link = None
        self._answers_once = False
        self._link_checked = False
        self._link_lock = threading.Lock()

    @property
    def bridge_dir(self) -> Path:
        return self._bridge_dir

    @property
    def over_midi(self) -> bool:
        """True once FL Studio has answered over MIDI rather than files."""
        return self._link is not None

    def wake_port(self) -> Optional[str]:
        """The FLTune-Midi port's full name if it exists right now."""
        return self._find_wake_port(_get_midi())

    def get_info(self) -> dict:
        """{"script_version", "api_version"}. Raises FLClientError with
        "unknown op" when the installed script predates this op."""
        return self._request({"op": "get_info"})

    def get_selected_plugin(
        self, track: Optional[int] = None, slot: Optional[int] = None
    ) -> PluginInfo:
        payload: dict = {"op": "get_selected_plugin"}
        if track is not None:
            payload["track"] = track
        if slot is not None:
            payload["slot"] = slot
        resp = self._request(payload)
        try:
            return PluginInfo(
                track=resp.get("track"),
                slot=resp.get("slot"),
                plugin_name=resp.get("plugin_name"),
                params=[
                    ParamInfo(
                        index=p["index"],
                        name=p["name"],
                        value=p["value"],
                        display=_shown(p["name"], p.get("display", "")),  # back-compat
                    )
                    for p in resp.get("params", [])
                ],
                track_name=resp.get("track_name", ""),
            )
        except (TypeError, KeyError, ValueError) as exc:
            raise FLClientError(f"FL returned unexpected response shape: {exc}") from exc

    def set_param(
        self,
        param_index: int,
        value: float,
        track: Optional[int] = None,
        slot: Optional[int] = None,
    ) -> None:
        if not (0.0 <= value <= 1.0):
            raise ValueError(f"value must be in [0.0, 1.0], got {value}")
        payload: dict = {
            "op": "set_param",
            "param_index": int(param_index),
            "value": float(value),
        }
        if track is not None:
            payload["track"] = track
        if slot is not None:
            payload["slot"] = slot
        # A freshly-loaded plugin can report "Plugin not valid" for a beat
        # while FL finishes instantiating it. Retry briefly before failing —
        # this is what makes automated chain-building reliable.
        last: Optional[FLClientError] = None
        for attempt in range(4):
            try:
                self._request(payload)
                return
            except FLClientError as exc:
                if "not valid" not in str(exc).lower():
                    raise
                last = exc
                time.sleep(0.25 * (attempt + 1))
        raise last if last else FLClientError("set_param failed")

    def set_params(
        self,
        writes: list[tuple[int, float]],
        track: Optional[int] = None,
        slot: Optional[int] = None,
        expect_plugin: Optional[str] = None,
    ) -> ParamBatch:
        """Write several params on one plugin and read them back, in a
        single round trip. `results` holds one entry per write, in order.

        Unlike set_param, an out-of-range value is not rejected here: FL
        reports it as that entry's error so the rest of the batch still
        applies. With `expect_plugin`, FL refuses the whole batch unless
        that plugin is the one in the slot."""
        if not writes:
            raise ValueError("writes must not be empty")
        payload: dict = {
            "op": "set_params",
            "writes": [
                {"param_index": int(index), "value": float(value)}
                for index, value in writes
            ],
        }
        if track is not None:
            payload["track"] = track
        if slot is not None:
            payload["slot"] = slot
        if expect_plugin:
            payload["expect_plugin"] = expect_plugin
        resp = self._request(payload)
        try:
            results = [
                ParamWriteResult(
                    index=int(r["param_index"]),
                    ok=r["status"] == "ok",
                    value=float(r.get("value", 0.0)),
                    display=str(r.get("display", "")),
                    error=str(r.get("message", "")),
                    before=_opt_float(r.get("before")),
                )
                for r in resp["results"]
            ]
            batch = ParamBatch(
                track=resp.get("track", track),
                slot=resp.get("slot", slot),
                plugin_name=str(resp.get("plugin_name") or ""),
                results=results,
            )
        except (TypeError, KeyError, ValueError, AttributeError) as exc:
            raise FLClientError(f"FL returned unexpected set_params shape: {exc}") from exc
        if len(results) != len(writes):
            raise FLClientError(
                f"FL returned {len(results)} results for {len(writes)} writes"
            )
        return batch

    def get_params(
        self,
        indices: list[int],
        track: Optional[int] = None,
        slot: Optional[int] = None,
    ) -> PluginInfo:
        """Read name, value and display for just these params. Indices FL
        could not read are missing from the result."""
        if not indices:
            raise ValueError("indices must not be empty")
        payload: dict = {"op": "get_params", "indices": [int(i) for i in indices]}
        if track is not None:
            payload["track"] = track
        if slot is not None:
            payload["slot"] = slot
        resp = self._request(payload)
        try:
            return PluginInfo(
                track=resp.get("track"),
                slot=resp.get("slot"),
                plugin_name=resp.get("plugin_name"),
                params=[
                    ParamInfo(
                        index=int(p["index"]),
                        name=str(p.get("name", "")),
                        value=float(p["value"]),
                        display=_shown(str(p.get("name", "")), str(p.get("display", ""))),
                    )
                    for p in resp["params"]
                ],
            )
        except (TypeError, KeyError, ValueError) as exc:
            raise FLClientError(f"FL returned unexpected get_params shape: {exc}") from exc

    def step_param(
        self,
        param_index: int,
        direction: int,
        track: Optional[int] = None,
        slot: Optional[int] = None,
    ) -> tuple[float, str, bool]:
        """Walk the param in `direction` (+1 or -1) until its display changes.
        Returns (new_value, new_display, changed)."""
        if direction not in (-1, 1):
            raise ValueError(f"direction must be -1 or +1, got {direction}")
        payload: dict = {
            "op": "step_param",
            "param_index": int(param_index),
            "direction": int(direction),
        }
        if track is not None:
            payload["track"] = track
        if slot is not None:
            payload["slot"] = slot
        resp = self._request(payload)
        try:
            return (
                float(resp["value"]),
                str(resp.get("display", "")),
                bool(resp.get("changed", False)),
            )
        except (TypeError, KeyError, ValueError) as exc:
            raise FLClientError(f"FL returned unexpected step_param shape: {exc}") from exc

    def get_all_tracks(self) -> list[TrackInfo]:
        resp = self._request({"op": "get_all_tracks"})
        try:
            return [
                TrackInfo(
                    idx=int(t["idx"]),
                    name=str(t["name"]),
                    volume=float(t["volume"]),
                    pan=float(t["pan"]),
                    muted=bool(t["muted"]),
                    soloed=bool(t["soloed"]),
                    volume_db=_opt_float(t.get("volume_db")),
                )
                for t in resp.get("tracks", [])
            ]
        except (TypeError, KeyError, ValueError) as exc:
            raise FLClientError(f"FL returned unexpected get_all_tracks shape: {exc}") from exc

    def get_track_chain(self, track: int) -> list[SlotInfo]:
        resp = self._request({"op": "get_track_chain", "track": int(track)})
        try:
            return [
                SlotInfo(
                    slot=int(s["slot"]),
                    plugin_name=str(s["plugin_name"]),
                    param_count=int(s["param_count"]),
                )
                for s in resp.get("slots", [])
            ]
        except (TypeError, KeyError, ValueError) as exc:
            raise FLClientError(f"FL returned unexpected get_track_chain shape: {exc}") from exc

    def get_routing(self, track: int) -> list[RoutingInfo]:
        resp = self._request({"op": "get_routing", "track": int(track)})
        try:
            return [
                RoutingInfo(
                    src=int(r["src"]),
                    dst=int(r["dst"]),
                    level=float(r["level"]),
                    level_known=bool(r.get("level_known", False)),
                )
                for r in resp.get("sends", [])
            ]
        except (TypeError, KeyError, ValueError) as exc:
            raise FLClientError(f"FL returned unexpected get_routing shape: {exc}") from exc

    def get_tempo(self) -> float:
        resp = self._request({"op": "get_tempo"})
        try:
            return float(resp["tempo"])
        except (TypeError, KeyError, ValueError) as exc:
            raise FLClientError(f"FL returned unexpected get_tempo shape: {exc}") from exc

    def get_mixer_state(self) -> MixerState:
        resp = self._request({"op": "get_mixer_state"})
        try:
            return MixerState(
                focused_track=int(resp["focused_track"]),
                is_playing=bool(resp["is_playing"]),
                tempo=float(resp["tempo"]),
                tracks=[
                    TrackInfo(
                        idx=int(t["idx"]),
                        name=str(t["name"]),
                        volume=float(t["volume"]),
                        pan=float(t["pan"]),
                        muted=bool(t["muted"]),
                        soloed=bool(t["soloed"]),
                        volume_db=_opt_float(t.get("volume_db")),
                    )
                    for t in resp.get("tracks", [])
                ],
                master_chain=[
                    SlotInfo(
                        slot=int(s["slot"]),
                        plugin_name=str(s["plugin_name"]),
                        param_count=int(s["param_count"]),
                    )
                    for s in resp.get("master_chain", [])
                ],
                routing=[
                    RoutingInfo(
                        src=int(r["src"]),
                        dst=int(r["dst"]),
                        level=float(r["level"]),
                    level_known=bool(r.get("level_known", False)),
                    )
                    for r in resp.get("routing", [])
                ],
            )
        except (TypeError, KeyError, ValueError) as exc:
            raise FLClientError(f"FL returned unexpected get_mixer_state shape: {exc}") from exc

    # --- Mixer + transport write ops (Phase 3, Task 5) -----------------
    # All raise FLClientError (or ValueError for local validation) on
    # failure. The mixer writes return what FL saw before and after.

    def _write(self, payload: dict) -> WriteEcho:
        resp = self._request(payload)
        try:
            return WriteEcho(
                before=_opt_float(resp.get("before")),
                after=_opt_float(resp.get("after")),
                level_before=_opt_float(resp.get("level_before")),
            )
        except (TypeError, ValueError) as exc:
            raise FLClientError(f"FL returned unexpected {payload['op']} shape: {exc}") from exc

    def set_track_volume(self, track: int, value: float) -> WriteEcho:
        if not (0.0 <= value <= 1.0):
            raise ValueError(f"value must be in [0.0, 1.0], got {value}")
        return self._write({
            "op": "set_track_volume",
            "track": int(track),
            "value": float(value),
        })

    def set_track_pan(self, track: int, value: float) -> WriteEcho:
        if not (0.0 <= value <= 1.0):
            raise ValueError(f"value must be in [0.0, 1.0], got {value}")
        return self._write({
            "op": "set_track_pan",
            "track": int(track),
            "value": float(value),
        })

    def mute_track(self, track: int, on: bool) -> WriteEcho:
        return self._write({
            "op": "mute_track",
            "track": int(track),
            "on": 1 if on else 0,
        })

    def solo_track(self, track: int, on: bool) -> WriteEcho:
        return self._write({
            "op": "solo_track",
            "track": int(track),
            "on": 1 if on else 0,
        })

    def route_track(self, src: int, dst: int, on: bool) -> WriteEcho:
        return self._write({
            "op": "route_track",
            "src": int(src),
            "dst": int(dst),
            "on": 1 if on else 0,
        })

    def set_route_send_level(self, src: int, dst: int, value: float) -> WriteEcho:
        if not (0.0 <= value <= 1.0):
            raise ValueError(f"value must be in [0.0, 1.0], got {value}")
        return self._write({
            "op": "set_route_send_level",
            "src": int(src),
            "dst": int(dst),
            "value": float(value),
        })

    def select_track(self, track: int) -> int:
        """Focus a mixer track. Returns the track FL reports as focused.

        UI automation that clicks the mixer's FX-slot column MUST call this
        first — that column reflects the *selected* track, so clicking it
        without selecting the target edits the wrong track.
        """
        resp = self._request({"op": "select_track", "track": int(track)})
        try:
            return int(resp.get("track", track))
        except (TypeError, ValueError):
            return track

    # --- adding plugins (see fltune/plugin_adder.py) ------------------------

    def get_all_plugins(self) -> list[LoadedEffect]:
        """Every effect on every mixer track."""
        resp = self._request({"op": "get_all_plugins"})
        try:
            return [LoadedEffect(int(t), int(s), str(name), str(shown))
                    for t, s, name, shown in resp["plugins"]]
        except (TypeError, KeyError, ValueError) as exc:
            raise FLClientError(f"FL returned unexpected get_all_plugins shape: {exc}") from exc

    def get_channels(self) -> list[ChannelInfo]:
        """The channel rack, top to bottom."""
        resp = self._request({"op": "get_channels"})
        try:
            return [ChannelInfo(str(name), str(plugin), i)
                    for i, (name, plugin) in enumerate(resp["channels"])]
        except (TypeError, KeyError, ValueError) as exc:
            raise FLClientError(f"FL returned unexpected get_channels shape: {exc}") from exc

    def count_channels(self) -> int:
        """All of them, including those the channel rack's filter hides."""
        return int(self._request({"op": "get_channels"})["count"])

    def channel_kind(self, channel: int) -> int:
        """0 sampler, 2 generator, 3 layer, 4 audio clip, 5 automation clip."""
        return int(self._request({"op": "get_channels"})["kinds"][channel])

    def show_channel(self, channel: int, expect_name: str) -> None:
        """Open a channel's own window."""
        self._request({"op": "close_editor", "channel": int(channel), "expect_name": expect_name, "open": True})

    def focus_mixer(self, track: int) -> None:
        self._request({"op": "focus_mixer", "track": int(track)})

    def open_picker(self, track: Optional[int] = None) -> None:
        """Open FL's plugin picker: effects for `track`, or instruments."""
        payload: dict = {"op": "open_picker"}
        if track is not None:
            payload["track"] = int(track)
        self._request(payload)

    def set_effect_enabled(self, track: int, slot: int, on: bool,
                           expect_plugin: Optional[str] = None) -> WriteEcho:
        payload = {"op": "set_effect_enabled", "track": int(track), "slot": int(slot),
                   "on": 1 if on else 0}
        if expect_plugin:
            payload["expect_plugin"] = expect_plugin
        # FL can ignore this just after it loaded the plugin, so check and retry.
        first = echo = self._write(payload)
        for attempt in range(5):
            if echo.after == float(bool(on)):
                return replace(echo, before=first.before)
            time.sleep(0.2 * (attempt + 1))
            echo = self._write(payload)
        raise FLClientError(f"FL Studio didn't switch the effect {'on' if on else 'off'}")

    def mute_channel(self, channel: int, on: bool, expect_name: str) -> WriteEcho:
        return self._write({"op": "mute_channel", "channel": int(channel), "on": 1 if on else 0,
                            "expect_name": expect_name})

    # --- menus and the playlist (see fltune/fl_menus.py and fltune/playlist.py) -

    def focus_plugin(self, track: int, slot: int, expect_plugin: str) -> None:
        self._request({"op": "focus_plugin", "track": int(track), "slot": int(slot),
                       "expect_plugin": expect_plugin})

    def show_window(self, window: str) -> None:
        """`window` is channel_rack or playlist."""
        self._request({"op": "show_window", "window": window})

    def open_menu(self, window: str, track: Optional[int] = None, slot: Optional[int] = None) -> None:
        """Open the playlist's menu, or with window "plugin" that effect's."""
        payload: dict = {"op": "open_menu", "window": window}
        if track is not None and slot is not None:
            payload.update(track=int(track), slot=int(slot))
        self._request(payload)

    def select_channel(self, channel: int, expect_name: str) -> list[int]:
        return self._request({"op": "select_channel", "channel": int(channel),
                              "expect_name": expect_name})["selected"]

    def selected_channels(self) -> list[int]:
        return self._request({"op": "select_channel"})["selected"]

    def close_editor(self, channel: int) -> None:
        self._request({"op": "close_editor", "channel": int(channel)})

    def get_song_state(self) -> SongState:
        resp = self._request({"op": "get_song_state"})
        try:
            return SongState(bool(resp["changed"]), str(resp["undo"]), int(resp["ppq"]), int(resp["ticks_per_bar"]),
                             max(0, int(resp["length"])))
        except (TypeError, KeyError, ValueError) as exc:
            raise FLClientError(f"FL returned unexpected get_song_state shape: {exc}") from exc

    def get_playlist_tracks(self, count: int) -> list[str]:
        return [str(n) for n in self._request({"op": "get_playlist_tracks", "count": int(count)})["names"]]

    def scroll_playlist(self, bar: Optional[int] = None, track: Optional[int] = None, zoom: int = 0) -> None:
        payload: dict = {"op": "scroll_playlist", "zoom": int(zoom)}
        if bar is not None:
            payload["bar"] = int(bar)
        if track is not None:
            payload["track"] = int(track)
        self._request(payload)

    def select_time(self, start: int, end: int) -> bool:
        """Select a stretch of the song, in ticks; -1, -1 for none. False if this FL's scripts can't."""
        return bool(self._request({"op": "select_time", "start": int(start), "end": int(end)})["done"])

    def selected_time(self) -> tuple[int, int]:
        start, end = self._request({"op": "select_time"})["selected"]
        return int(start), int(end)

    def undo_steps(self, steps: int, expect: str) -> str:
        """Take back FL's last changes, unless its undo list has moved on from `expect`."""
        for _ in range(steps):
            self._request({"op": "undo_step", "expect": expect})
            deadline = time.monotonic() + 3
            while (now := self.get_song_state().undo) == expect:
                if time.monotonic() > deadline:
                    raise FLClientError("FL Studio didn't undo the change")
                time.sleep(0.03)
            expect = now
        return expect

    # --- single settings -------------------------------------------------

    def control(self, what: str, index: int = 0, part: int = 0, value: Optional[float] = None,
                hz: Optional[float] = None, expect_plugin: Optional[str] = None) -> Setting:
        """Read a setting the script knows by name, and change it if a value is given."""
        payload: dict = {"op": "control", "what": what, "index": int(index), "part": int(part)}
        for key, v in (("value", value), ("hz", hz), ("expect_plugin", expect_plugin)):
            if v is not None:
                payload[key] = v
        resp = self._request(payload)
        return Setting(float(resp["before"]), float(resp["after"]), str(resp.get("shown", "")))

    def step_details(self, channel: int, detail: str, count: int, expect_name: str,
                     values: Optional[list[Optional[int]]] = None,
                     expect_pattern: Optional[int] = None) -> tuple[int, list, list]:
        """Pattern, and a value for each step that is on: before and after."""
        payload: dict = {"op": "step_details", "channel": int(channel), "detail": detail, "count": int(count),
                         "expect_name": expect_name}
        for key, v in (("values", values), ("expect_pattern", expect_pattern)):
            if v is not None:
                payload[key] = v
        resp = self._request(payload)
        return int(resp["pattern"]), list(resp["before"]), list(resp["after"])

    def time_signature(self, beats: int, beat_value: int) -> None:
        """FL Studio 2026 only."""
        self._request({"op": "time_signature", "beats": int(beats), "beat_value": int(beat_value)})

    def playback_speed(self, speed: float) -> None:
        self._request({"op": "playback_speed", "speed": float(speed)})

    def armed_tracks(self) -> dict[int, str]:
        """Each armed mixer track, and the file it records to."""
        return {int(track): str(path) for track, path in self._request({"op": "armed_tracks"})["tracks"]}

    def step_history(self, redo: bool) -> bool:
        """One step in FL's own undo history. False if there was nothing to undo or redo."""
        before = self.get_song_state().undo
        self._request({"op": "step_history", "redo": bool(redo)})
        deadline = time.monotonic() + 1.5
        while self.get_song_state().undo == before:
            if time.monotonic() > deadline:
                return False
            time.sleep(0.03)
        return True

    def get_markers(self) -> list[str]:
        return [str(n) for n in self._request({"op": "get_markers"})["names"]]

    def add_marker(self, at: int, name: str) -> None:
        self._request({"op": "add_marker", "at": int(at), "name": name})

    def clone_pattern(self, number: int) -> None:
        self._request({"op": "clone_pattern", "pattern": int(number)})

    def preset(self, track: int, slot: int, expect_plugin: str, step: Optional[int] = None) -> tuple[str, int]:
        """The preset's name, which FL updates a moment late, and how many there are."""
        payload: dict = {"op": "preset", "track": int(track), "slot": int(slot), "expect_plugin": expect_plugin}
        if step is not None:
            payload["step"] = step
        resp = self._request(payload)
        return str(resp["name"]), int(resp["count"])

    def preset_names(self, track: int, slot: int, expect_plugin: str, first: int) -> list[str]:
        """The names of up to a hundred presets from `first` on, without loading any."""
        return [str(n) for n in self._request({"op": "preset_names", "track": int(track), "slot": int(slot),
                                               "expect_plugin": expect_plugin, "first": int(first)})["names"]]

    def play_note(self, channel: int, note: int, velocity: int, expect_name: str) -> None:
        """Velocity 0 lets the note go."""
        self._request({"op": "play_note", "channel": int(channel), "note": int(note),
                       "velocity": int(velocity), "expect_name": expect_name})

    # --- channel rack ----------------------------------------------------

    def api(self, module: str, function: str, *args: object) -> object:
        """Call one of FL Studio's own scripting functions."""
        return self._request({"op": "api", "module": module, "function": function, "args": list(args)}).get("result")

    def api_names(self, module: str, starts_with: str = "") -> object:
        """A module's functions, or the constants in `midi` with their values."""
        got = self._request({"op": "api", "module": module, "starts_with": starts_with})
        return got["constants"] if module == "midi" else got["functions"]

    def get_channel_rack(self) -> list[ChannelStrip]:
        resp = self._request({"op": "get_channel_rack"})
        try:
            return [ChannelStrip(i, str(name), str(plugin), _opt_float(volume), _opt_float(pan),
                                 bool(muted), bool(soloed), None if target is None else int(target), _opt_float(db))
                    for i, (name, plugin, volume, pan, muted, soloed, target, db)
                    in enumerate(resp["channels"])]
        except (TypeError, KeyError, ValueError) as exc:
            raise FLClientError(f"FL returned unexpected get_channel_rack shape: {exc}") from exc

    def set_channel(self, channel: int, what: str, value: float,
                    expect_name: Optional[str] = None) -> WriteEcho:
        """`what` is volume, pan, mute, solo or mixer_track."""
        payload = {"op": "set_channel", "channel": int(channel), "what": what, "value": value}
        if expect_name is not None:
            payload["expect_name"] = expect_name
        return self._write(payload)

    def get_steps(self, channel: int, count: int) -> Steps:
        return self._steps({"op": "get_steps", "channel": int(channel), "count": int(count)})

    def set_steps(self, channel: int, steps: str, expect_name: Optional[str] = None,
                  expect_pattern: Optional[int] = None) -> Steps:
        payload: dict = {"op": "set_steps", "channel": int(channel), "steps": steps}
        if expect_name is not None:
            payload["expect_name"] = expect_name
        if expect_pattern is not None:
            payload["expect_pattern"] = int(expect_pattern)
        return self._steps(payload)

    def _steps(self, payload: dict) -> Steps:
        resp = self._request(payload)
        try:
            return Steps(int(resp["pattern"]), str(resp.get("pattern_name", "")),
                         str(resp["after"] if "after" in resp else resp["steps"]),
                         str(resp.get("before", "")))
        except (TypeError, KeyError, ValueError) as exc:
            raise FLClientError(f"FL returned unexpected {payload['op']} shape: {exc}") from exc

    def set_tempo(self, bpm: float) -> WriteEcho:
        return self._write({"op": "set_tempo", "bpm": float(bpm)})

    def get_patterns(self) -> tuple[int, list[Pattern]]:
        """The selected pattern's number, and the patterns in use."""
        resp = self._request({"op": "get_patterns"})
        try:
            return int(resp["selected"]), [
                Pattern(int(number), str(name), None if steps is None else int(steps)) for number, name, steps in resp["patterns"]]
        except (TypeError, KeyError, ValueError) as exc:
            raise FLClientError(f"FL returned unexpected get_patterns shape: {exc}") from exc

    def select_pattern(self, number: int) -> WriteEcho:
        return self._write({"op": "select_pattern", "pattern": int(number)})

    def set_look(self, kind: str, index: int, name: Optional[str] = None, color: Optional[int] = None,
                 expect_name: Optional[str] = None) -> tuple[Look, Look]:
        """Name or colour a "track", "channel", "pattern" or "playlist_track". Gives (before, after)."""
        payload: dict = {"op": "set_look", "kind": kind, "index": int(index)}
        for key, value in (("name", name), ("color", color), ("expect_name", expect_name)):
            if value is not None:
                payload[key] = value
        resp = self._request(payload)
        try:
            before, after = (Look(str(n), int(c)) for n, c in (resp["before"], resp["after"]))
            return before, after
        except (TypeError, KeyError, ValueError) as exc:
            raise FLClientError(f"FL returned unexpected set_look shape: {exc}") from exc

    # --- piano roll ------------------------------------------------------

    def open_piano_roll(self, channel: int, expect_name: str) -> int:
        """Show a channel's notes; gives the number of the selected pattern."""
        resp = self._request({"op": "open_piano_roll", "channel": int(channel), "expect_name": expect_name})
        try:
            return int(resp["pattern"])
        except (TypeError, KeyError, ValueError) as exc:
            raise FLClientError(f"FL returned unexpected open_piano_roll shape: {exc}") from exc

    def open_piano_menu(self) -> None:
        self._request({"op": "open_piano_menu"})

    def get_hint(self) -> str:
        return str(self._request({"op": "get_hint"}).get("hint", ""))

    def get_peaks(self) -> Peaks:
        resp = self._request({"op": "get_peaks"})
        try:
            return Peaks([float(p) for p in resp["peaks"]], bool(resp["playing"]), float(resp["position"]))
        except (TypeError, KeyError, ValueError) as exc:
            raise FLClientError(f"FL returned unexpected get_peaks shape: {exc}") from exc

    def transport_play(self) -> None:
        self._request({"op": "transport_play"})

    def transport_stop(self) -> None:
        self._request({"op": "transport_stop"})

    def transport_record(self, on: bool) -> None:
        self._request({"op": "transport_record", "on": 1 if on else 0})

    def _find_link(self):
        """The SysEx link if FL answers over it, else None (use files)."""
        with self._link_lock:
            if self._link_checked:
                return self._link
            self._link_checked = True
            midi = _get_midi()
            try:
                port = self._find_wake_port(midi)
                if not port or port not in midi.get_input_names():
                    return None
                link = SysExLink(midi, port)
            except OSError as exc:
                _log.warning("Cannot listen on the MIDI port: %s", exc)
                return None
            # get_info changes nothing, so it is safe to send as a probe.
            probe = uuid.uuid4().hex
            text = json.dumps({"op": "get_info", "id": probe})
            try:
                answer = link.request(probe[:8], text, _PROBE_TIMEOUT_S, _PROBE_TIMEOUT_S * 0.4)
                info = json.loads(answer) if answer else None
            except (OSError, ValueError):
                info = None
            if info:
                self._answers_once = info.get("script_version", 0) >= _ANSWERS_ONCE
                self._link = link
            else:
                link.close()
            return self._link

    def _drop_link(self) -> None:
        with self._link_lock:
            link, self._link, self._link_checked = self._link, None, False
        if link is not None:
            link.close()

    def _request_sysex(self, link, payload: dict) -> dict:
        req_id = uuid.uuid4().hex
        # FL 21 loses a message now and then. Asking again is safe for readings, and for
        # changes once FL's script knows not to do the same request twice.
        again = self._answers_once or str(payload.get("op", "")).startswith("get_")
        try:
            raw = link.request(req_id[:8], json.dumps(dict(payload, id=req_id)), self._timeout,
                               _ASK_AGAIN_S if again else None)
        except OSError as exc:
            self._drop_link()
            raise FLClientError(f"Could not send to FL Studio over MIDI: {exc}") from exc
        if raw is None:
            self._drop_link()
            raise FLClientError(
                f"Timed out after {self._timeout}s waiting for FL response over MIDI. "
                "The change may still have been made; read it back before retrying."
            )
        try:
            resp = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise FLClientError(f"FL returned malformed JSON: {exc}") from exc
        return self._checked(resp, req_id)

    @staticmethod
    def _checked(resp: dict, req_id: str) -> dict:
        if resp.get("id") != req_id:
            raise FLClientError(
                f"Response id mismatch: expected {req_id}, got {resp.get('id')}"
            )
        if resp.get("status") != "ok":
            raise FLClientError(resp.get("message", "FL returned non-ok status"))
        return resp

    def _request(self, payload: dict) -> dict:
        link = self._find_link()
        if link is not None:
            return self._request_sysex(link, payload)

        if not self._bridge_dir.exists():
            raise FLClientError(
                f"FL Studio bridge directory does not exist: {self._bridge_dir}. "
                "Is the FLTune Support control surface installed and enabled in FL Studio?"
            )

        # UUID4 hex: 32 hex chars, matches the FL-side _VALID_ID regex
        req_id = uuid.uuid4().hex
        payload = dict(payload)
        payload["id"] = req_id

        req_path = self._bridge_dir / f"request.{req_id}.json"
        req_tmp = self._bridge_dir / f"request.{req_id}.json.tmp"
        resp_path = self._bridge_dir / f"response.{req_id}.json"

        try:
            req_tmp.write_text(json.dumps(payload), encoding="utf-8")
            os.replace(req_tmp, req_path)
        except OSError as exc:
            self._safe_unlink(req_tmp)
            raise FLClientError(f"Could not write request file: {exc}") from exc

        # Wake FL. Failures here are non-fatal — if no MIDI port is set
        # up (e.g. running against the test mock), we still poll for a
        # response and time out gracefully if nothing answers.
        self._send_wake(req_id)

        deadline = time.monotonic() + self._timeout
        rewake = time.monotonic() + _REWAKE_S
        soon = time.monotonic() + 0.25
        try:
            while time.monotonic() < deadline:
                if resp_path.exists():
                    return self._read_response(resp_path, req_id)
                if time.monotonic() > rewake:
                    # FL couldn't open the request (Windows can lock a new file
                    # for a moment). It never runs the same request twice.
                    self._send_wake(req_id)
                    rewake += _REWAKE_S
                # FL answers most requests within a few ms. Look less often while it is busy.
                time.sleep(self._poll if time.monotonic() < soon else max(self._poll, 0.02))
            self._drop_link()
            raise FLClientError(
                f"Timed out after {self._timeout}s waiting for FL response. "
                "Is FL Studio running with the FLTune Support control surface enabled?"
            )
        finally:
            self._safe_unlink(req_path)

    def _send_wake(self, req_id: str) -> None:
        """Send a tiny MIDI message to wake the FL control surface script.

        Any message works; we use a Control Change so the script can
        choose to ignore it without it being interpreted as a note.
        """
        if self._wake_disabled:
            return
        midi = _get_midi()

        if self._wake_port_name is None:
            self._wake_port_name = self._find_wake_port(midi)
            if self._wake_port_name is None:
                # No FLTune-Midi port found. Disable wakes for the rest
                # of the client's life so we don't spam logs.
                self._wake_disabled = True
                return

        # CC 1 (mod wheel), value 1, channel 16. Arbitrary — the FL
        # script ignores the data and just uses the message as a trigger
        # to scan the bridge dir.
        msg = (0xBF, 1, 1)

        # Persistent port: open once, reuse for every wake. If the send
        # fails because the port handle went stale, drop it and reopen
        # once. Two failures in a row = give up on wakes for this session.
        for attempt in range(2):
            if self._wake_port_handle is None:
                try:
                    self._wake_port_handle = midi.open_output(self._wake_port_name)
                except (OSError, IOError, ValueError):
                    self._wake_port_handle = None
                    if attempt == 1:
                        self._wake_disabled = True
                    continue
            try:
                self._wake_port_handle.send_short(*msg)
                return
            except (OSError, IOError, ValueError):
                # Handle went stale — close it, loop will reopen.
                try:
                    self._wake_port_handle.close()
                except Exception:  # noqa: BLE001
                    pass
                self._wake_port_handle = None
        self._wake_disabled = True

    def ensure_wake(self) -> bool:
        """True when the wake port is there. Unlike _send_wake, looks again
        after an earlier failure, so a long-running client recovers once
        loopMIDI is started."""
        if self._wake_port_handle is not None and not self._wake_disabled:
            return True
        name = self._find_wake_port(_get_midi())
        self._wake_port_name = name
        self._wake_disabled = name is None
        return name is not None

    def close(self) -> None:
        """Release the held MIDI ports. Safe to call multiple times."""
        self._drop_link()
        if self._wake_port_handle is not None:
            try:
                self._wake_port_handle.close()
            except Exception:  # noqa: BLE001
                pass
            self._wake_port_handle = None

    def _find_wake_port(self, midi) -> Optional[str]:
        try:
            outputs = midi.get_output_names()
        except Exception:  # noqa: BLE001
            return None
        # Case-insensitive: loopMIDI keeps whatever case the user typed
        # ("FLTune-MIDI" per older setup docs vs our "FLTune-Midi" default), and
        # a mismatch would silently cost the full timeout on every request.
        prefix = self._wake_port_prefix.casefold()
        for name in outputs:
            if name.casefold().startswith(prefix):
                return name
        _log.warning(
            "No MIDI output port starting with %r (available: %s). FL wake "
            "disabled; every request will wait for the %.1fs timeout.",
            self._wake_port_prefix, ", ".join(outputs) or "none", self._timeout,
        )
        return None

    def _read_response(self, resp_path: Path, req_id: str) -> dict:
        # FL can't os.replace, so we may catch the response file mid-write.
        # The FL script terminates a complete response with a newline; we
        # retry briefly if the body is missing it, or if Windows won't let us
        # open the file while it is being written.
        raw, locked = "", None
        for _ in range(200):  # ~200ms of retries at 1ms each
            try:
                raw, locked = resp_path.read_text(encoding="utf-8"), None
            except OSError as exc:
                locked = exc
            if raw.endswith("\n"):
                break
            time.sleep(0.001)
        if locked is not None and not raw:
            self._safe_unlink(resp_path)
            raise FLClientError(f"Could not read response file: {locked}") from locked

        # Best-effort cleanup. FL can't delete this file, so the app must.
        self._safe_unlink(resp_path)

        if not raw:
            raise FLClientError("FL wrote an empty response file")

        try:
            resp = json.loads(raw)
        except json.JSONDecodeError as exc:
            # FL can write the same response more than once (e.g. the control
            # surface is bound to two MIDI inputs, so two script instances
            # answer the same request). That yields a file holding several
            # concatenated JSON objects: "{...}\n{...}\n". Decode just the
            # first complete object and carry on — they're identical.
            try:
                resp, _end = json.JSONDecoder().raw_decode(raw.lstrip())
            except (json.JSONDecodeError, ValueError):
                raise FLClientError(f"FL returned malformed JSON: {exc}") from exc

        return self._checked(resp, req_id)

    @staticmethod
    def _safe_unlink(path: Path) -> None:
        try:
            path.unlink(missing_ok=True)
        except OSError:
            pass
