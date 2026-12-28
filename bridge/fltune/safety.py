"""Safety layer: snapshot / write / read back / changelog / undo for FL writes.

Every write the app makes goes through SafetyLayer, which records what the
value was before, so the last change can be put back with one click.

Lives on the app side: the FL control surface can't delete or replace
files, and it only runs when woken. The snapshot itself is taken inside FL
though — each write op reports the value it found `before` it wrote — so
snapshot, write and read-back cost one round trip instead of three.

Undo works in groups. All writes made while a group is open (one accepted
suggestion) are undone together, newest first; a write outside any group
(a manual slider edit) is its own undo step. The log keeps the last
MAX_ENTRIES writes in memory and is deliberately not saved to disk: values
recorded against one project must not be replayed into another after a
restart.

Undoing an added plugin switches the effect off or mutes the instrument's
channel, and says so: the user may have worked on it since. Changes made in
FL's menus and playlist are taken back with FL's own undo, but only while they
are still the last thing on its list.

Not undoable: transport, step_param, and any write whose `before` FL
couldn't report (an older control surface script).

Modelled on safety.py from flstudio-mcp
(https://github.com/rosasynthesiz/flstudio-mcp), used under the MIT License:

    MIT License

    Copyright (c) 2026 rosasynthesiz

    Permission is hereby granted, free of charge, to any person obtaining a copy
    of this software and associated documentation files (the "Software"), to deal
    in the Software without restriction, including without limitation the rights
    to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
    copies of the Software, and to permit persons to whom the Software is
    furnished to do so, subject to the following conditions:

    The above copyright notice and this permission notice shall be included in all
    copies or substantial portions of the Software.

    THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
    IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
    FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
    AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
    LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
    OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
    SOFTWARE.
"""
from __future__ import annotations

import re
import threading
import time
from collections import deque
from dataclasses import dataclass, field, replace
from typing import Callable, Optional

from fltune.curves import (
    Choice, CurveSet, Physical, canonical_unit, default_curves, parse_display,
)
from fltune.fl_client import (
    FLClient, FLClientError, ParamBatch, ParamWriteResult, WriteEcho, Look, Setting, Steps, undo_steps,
)
from fltune.fl_menus import MenuError
from fltune.piano_roll import Note, PianoRoll, PianoRollError, Score
from fltune.seek import SPOTS, Memory, close_enough, entries_of, pick, seek

MAX_ENTRIES = 50

# FL refreshes a plugin's display string a beat after setParamValue;
# reading sooner returns the previous text. Measured 2026-08-08 (see
# tools/dial.py): 0.15 s is enough, 0.25 s leaves margin.
SETTLE_S = 0.25
_DISPLAY_POLL_S = 0.004
_STILL_S = 0.03         # a text that is the same after this long won't change again
_IGNORED = 0.02         # a value this far off that didn't move at all was ignored

# A real-unit write counts as on target when the plugin's display is
# within 5% of it, or within 0.5 of it for values near zero (dB).
_TARGET_TOLERANCE = 0.05
_TARGET_TOLERANCE_ABS = 0.5

# A restored param counts as back in place when FL reads it within this of
# the recorded value (normalized 0..1).
_RESTORE_TOLERANCE = 0.005

INSTRUMENT_SLOT = -1    # FL's slot number for the instrument on a channel

# Undo leaves the plugin there, silent.
_LEFT_BEHIND = {
    "add_effect": "The effect was switched off, not removed. Use remove_effect to delete it.",
    "add_instrument": "The instrument's channel was muted, not removed. Use remove_channel "
                      "to delete it.",
}

# Two values closer than this are "no change" and not worth an undo step.
_NOOP_EPSILON = 1e-6


class ChangeLog:
    """Rolling log of the last MAX_ENTRIES writes. Thread-safe: the FL
    worker thread appends, the GUI thread opens groups and reads."""

    def __init__(self, max_entries: int = MAX_ENTRIES) -> None:
        self._lock = threading.Lock()
        self._dq: deque = deque(maxlen=max_entries)
        self._next_group = 0
        self._open: Optional[tuple[int, str]] = None  # (group id, label)

    def begin_group(self, label: str) -> None:
        """Writes logged from now until end_group() undo as one step."""
        with self._lock:
            self._next_group += 1
            self._open = (self._next_group, label)

    def end_group(self) -> None:
        with self._lock:
            self._open = None

    def append(self, entry: dict, label: str) -> None:
        """Log one write. `label` names it when no group is open."""
        with self._lock:
            if self._open is not None:
                group, label = self._open
            else:
                self._next_group += 1
                group = self._next_group
            self._dq.append(dict(entry, group=group, label=label, ts=time.time()))

    def pop_last_group(self) -> list[dict]:
        """Remove and return the newest undo step, newest write first."""
        with self._lock:
            if not self._dq:
                return []
            group = self._dq[-1]["group"]
            entries = []
            while self._dq and self._dq[-1]["group"] == group:
                entries.append(self._dq.pop())
            return entries

    def peek_label(self) -> Optional[str]:
        """Label of the step Undo would revert, or None if the log is empty."""
        with self._lock:
            return self._dq[-1]["label"] if self._dq else None

    def clear(self) -> None:
        with self._lock:
            self._dq.clear()

    def newest_group(self) -> int:
        with self._lock:
            return self._next_group

    def groups_since(self, group: int) -> int:
        """How many undo steps were logged after that one."""
        with self._lock:
            return len({e["group"] for e in self._dq if e["group"] > group})

    def recent(self, n: int = 10) -> list[dict]:
        with self._lock:
            return list(self._dq)[-n:]

    def __len__(self) -> int:
        with self._lock:
            return len(self._dq)


@dataclass(frozen=True)
class UndoResult:
    label: str                 # what was undone; "" when there was nothing
    restored: int = 0          # writes put back
    problems: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)   # what the user may want to finish by hand

    @property
    def ok(self) -> bool:
        return bool(self.label) and not self.problems


def _changed(before: Optional[float], after: float) -> bool:
    return before is not None and abs(before - after) > _NOOP_EPSILON


_NO_RANGE = ("FL Studio doesn't know this control's range right now, usually because that part of the plugin "
             "is switched off. It was set back. Turn that part on first")


class AbsurdValue(ValueError):
    """A control went far outside of any real range."""


def out_of_range(display: str) -> bool:
    """Whether this can't be a real setting. Distructor's unused modules take raw
    numbers instead of 0 to 1, so one percent of a turn there gives +86 dB."""
    if "/" in display:              # "96 dB/oct" is a filter's slope
        return False
    for unit, most in (("dB", 80), ("%", 100_000)):
        shown = parse_display(display, unit)
        if shown and shown[1] == unit and shown[0] > most:
            return True
    return False


class _Knob:
    """One control of one plugin, turned while watching what the plugin shows."""

    def __init__(self, client: FLClient, track, slot, plugin: str, index: int, settle_s: float) -> None:
        self._client, self._at = client, {"track": track, "slot": slot}
        self._plugin, self._index, self._settle_s = plugin, index, settle_s
        self._showing = ""

    def read(self) -> tuple[float, str]:
        params = self._client.get_params([self._index], **self._at).params
        if not params:
            raise FLClientError(f"param [{self._index}] could not be read")
        self._showing = params[0].display
        return params[0].value, params[0].display

    def write(self, value: float) -> None:
        result = self._client.set_params([(self._index, value)], expect_plugin=self._plugin or None,
                                         **self._at).results[0]
        if not result.ok:
            raise FLClientError(result.error)

    def still(self, display: str) -> bool:
        """Whether it goes on showing this. Some plugins' text runs after the setting."""
        time.sleep(min(_STILL_S, self._settle_s))
        return self.read()[1] == display

    def turn(self, value: float) -> tuple[float, str]:
        """Set it, then wait for the display, which follows some ms later."""
        old, last, again = self._showing, None, False
        self.write(value)
        begun = time.monotonic()
        end = begun + self._settle_s
        while True:
            time.sleep(min(_DISPLAY_POLL_S, self._settle_s))
            now = self.read()
            # Changed, and the same twice in a row; or it won't change.
            if now[1] != old and now[1] == last or time.monotonic() >= end:
                if out_of_range(now[1]):
                    raise AbsurdValue(f"it went to {now[1].strip()}. {_NO_RANGE}")
                return now
            if not again and now[1] == old and time.monotonic() >= begun + self._settle_s / 2:
                again = True        # Waves plugins may keep the old text until told twice
                self.write(value)
            last = now[1]


def _off_target(want: Optional[Physical], display: str) -> str:
    """'' when the plugin shows what was asked for (or we can't tell);
    otherwise a message saying what it shows instead."""
    if not isinstance(want, Physical):
        return ""
    want_unit, mult = canonical_unit(want.unit)
    shown = parse_display(display, want_unit)
    if shown is None:
        return ""
    value, unit = shown
    if unit and unit.lower() != want_unit.lower():
        return ""   # display is in some other unit; nothing to compare
    target = want.target * mult
    tolerance = max(abs(target) * _TARGET_TOLERANCE, _TARGET_TOLERANCE_ABS)
    if abs(value - target) <= tolerance:
        return ""
    return f"wanted {want.target:g} {want.unit}, plugin shows {display.strip()}"


def _where(track: Optional[int], slot: Optional[int]) -> str:
    if slot == INSTRUMENT_SLOT:
        return f"channel {(track or 0) + 1}"
    return f"track {track} slot {(slot or 0) + 1}"


def _other_project(before: tuple[str, str], now: tuple[str, str]) -> bool:
    """FL doesn't tell scripts that it opened a project, but its undo list starts over
    then. Saving under another name changes the name and keeps the list."""
    def length(undo: str) -> int:
        found = re.search(r"/(\d+)", undo)
        return int(found[1]) if found else 0
    if before[0] == now[0]:
        return length(before[1]) > 1 and length(now[1]) <= 1
    return before[1] != now[1] or length(now[1]) <= 1


class SafetyLayer:
    """FLClient's write methods, with every reversible change logged."""

    def __init__(
        self,
        client: FLClient,
        log: Optional[ChangeLog] = None,
        curves: Optional[CurveSet] = None,
        settle_s: float = SETTLE_S,
        roll: Optional[PianoRoll] = None,
        project_name: Callable[[], str] = lambda: "",
    ) -> None:
        self._client = client
        self._piano_roll = roll
        self._log = log if log is not None else ChangeLog()
        self._fl_undo: Optional[str] = None     # where FL's undo list stood after our last change
        self._project_name = project_name
        self._seen: Optional[tuple[str, str]] = None    # the project's name and FL's undo list, last time
        self.lost_undo = False                  # steps were dropped because another project was opened
        self._others = 0                        # how often someone else changed something in between
        self._curves = curves if curves is not None else default_curves()
        self._settle_s = settle_s
        self._memory = Memory()
        # Cleared when FL answers "unknown op" to set_params: the installed
        # script predates batching, so single writes go out un-snapshotted.
        self._batch_supported = True

    @property
    def log(self) -> ChangeLog:
        return self._log

    # --- plugin params --------------------------------------------------

    def set_params(
        self,
        writes: list[tuple],
        track: Optional[int] = None,
        slot: Optional[int] = None,
        settle: bool = False,
    ) -> ParamBatch:
        """Write a batch. Each write is (index, value) with a normalized
        float, or (index, Physical) to ask in real units; those are
        converted through the plugin's calibrated curve first, and a write
        with no usable curve fails on its own without stopping the rest.

        With `settle`, wait for FL to refresh its display strings and
        re-read them, so `display` is what the plugin shows now, and a
        real-unit write that landed off target is reported as failed."""
        if any(isinstance(v, (Physical, Choice)) for _, v in writes):
            return self._set_params_physical(writes, track, slot, settle)
        batch = self._write_logged(writes, track, slot)
        return self._insist(self._take_back_absurd(self._settled(batch, {})), writes) if settle else batch

    def _take_back_absurd(self, batch: ParamBatch) -> ParamBatch:
        """Undo writes that made a control show something like +107 dB, and report them."""
        bad = [r for r in batch.results if r.ok and r.before is not None and out_of_range(r.display)]
        if not bad:
            return batch
        self._client.set_params([(r.index, r.before) for r in bad], track=batch.track, slot=batch.slot,
                                expect_plugin=batch.plugin_name or None)
        return replace(batch, results=[
            replace(r, ok=False, value=r.before, error=f"it went to {r.display.strip()}. {_NO_RANGE}")
            if r in bad else r for r in batch.results])

    def _insist(self, batch: ParamBatch, writes: list[tuple[int, float]]) -> ParamBatch:
        """Write again what the plugin ignored, as Auto-Tune Pro does for a
        moment after it loads. What it still ignores is reported as failed."""
        def ignored(b: ParamBatch) -> list[int]:
            return [i for i, (r, (_, wanted)) in enumerate(zip(b.results, writes))
                    if r.ok and r.before is not None and abs(r.value - r.before) < _NOOP_EPSILON
                    and abs(wanted - r.value) > _IGNORED]
        again = ignored(batch)
        if not again:
            return batch
        time.sleep(self._settle_s * 2)
        retried = self._settled(self._client.set_params(
            [writes[i] for i in again], track=batch.track, slot=batch.slot,
            expect_plugin=batch.plugin_name or None), {})
        results = list(batch.results)
        for i, r in zip(again, retried.results):
            results[i] = replace(r, before=batch.results[i].before)
        batch = replace(batch, results=results)
        for i in ignored(batch):
            results[i] = replace(results[i], ok=False, error=f"the plugin kept its setting ({results[i].display.strip()})")
        return batch

    def _set_params_physical(self, writes, track, slot, settle) -> ParamBatch:
        wanted = {i: v for i, v in writes if isinstance(v, (Physical, Choice))}
        info = self._client.get_params(sorted(wanted), track=track, slot=slot)
        names = {p.index: p.name for p in info.params}
        plugin = info.plugin_name or ""

        rejected: dict[int, ParamWriteResult] = {}   # position -> failure
        by_display: list[int] = []      # positions with no curve
        plain: list[tuple[int, float]] = []
        for pos, (index, value) in enumerate(writes):
            if not isinstance(value, (Physical, Choice)):
                plain.append((index, value))
                continue
            try:
                if index not in names:
                    raise ValueError(f"param [{index}] could not be read")
                if isinstance(value, Choice):
                    by_display.append(pos)
                    continue
                if self._curves.find(plugin, names[index]) is None:
                    by_display.append(pos)
                    continue
                plain.append((index, self._curves.to_norm(plugin, names[index], value)))
            except ValueError as exc:
                rejected[pos] = ParamWriteResult(index=index, ok=False, error=str(exc))

        if plain:
            batch = self._write_logged(plain, info.track, info.slot)
            if settle:
                batch = self._take_back_absurd(self._settled(batch, wanted))
        else:
            batch = ParamBatch(track=info.track, slot=info.slot, plugin_name=plugin, results=[])

        for pos in by_display:
            index, value = writes[pos]
            look_for = self._choose if isinstance(value, Choice) else self._seek
            rejected[pos] = look_for(info.track, info.slot, plugin, index, value)
        done = iter(batch.results)
        merged = [rejected[pos] if pos in rejected else next(done) for pos in range(len(writes))]
        return replace(batch, results=merged)

    def _seek(self, track, slot, plugin: str, index: int, want: Physical) -> ParamWriteResult:
        """Turn a knob until the plugin shows the wanted value.

        Works on any plugin whose display is a number. Goes there from the
        current setting in small steps, so the sound never jumps far past the
        target. Logged as one write."""
        def fail(message: str) -> ParamWriteResult:
            return ParamWriteResult(index=index, ok=False, error=message)

        knob = _Knob(self._client, track, slot, plugin, index, self._settle_s)
        start, display = knob.read()
        unit, mult = canonical_unit(want.unit)
        shown = parse_display(display, unit)
        at, goal, control = start, want.target * mult, (plugin, index, unit)

        def turn(setting: float) -> tuple[float, str]:
            value, text = knob.turn(setting)
            seen = parse_display(text, unit)
            if seen is not None:
                self._memory.note(control, setting, seen[0])
            return value, text

        def off() -> str:
            """Why it can't be set in this unit, if so."""
            if shown is None:
                return f"it shows {display.strip() or 'nothing'}, not a number; give a value from 0 to 1, or a choice"
            if shown[1] and shown[1].lower() != unit.lower():
                return f"it shows {display.strip()}, which is in {shown[1]}, not {want.unit}"
            return ""
        try:
            near = self._memory.near(control, goal) if shown is not None and not off() else None
            if near:                    # it was here before, so go straight there
                setting, low, high = near
                value, text = turn(setting)
                seen = parse_display(text, unit)
                margin = close_enough(goal)
                if seen is not None and abs(seen[0] - goal) <= margin and knob.still(text):
                    self._log_turn(track, slot, plugin, index, start, value)
                    return ParamWriteResult(index=index, ok=True, value=value, display=text, before=start)
                if seen is not None and low - margin <= seen[0] <= high + margin:
                    at, display, shown = setting, text, seen
                else:
                    self._memory.forget(control)
                    display = knob.turn(start)[1]
                    shown = parse_display(display, unit)
            # The text can still be that of an earlier setting (Waves Curves), or from before
            # another control turned this one off (Serato Sample). The search would then start
            # from a wrong idea, or not at all.
            if shown is not None and not off():
                display = turn(at)[1]
                shown = parse_display(display, unit)
            # A filter that is off shows "Off", and a number anywhere else.
            for spot in (0.5, 0.25, 0.75, 0.9, 0.1) if shown is None and display.strip() else ():
                at, elsewhere = turn(spot)
                shown = parse_display(elsewhere, unit)
                if shown is not None:
                    display = turn(at)[1]
                    shown = parse_display(display, unit)
                    break
            if off():
                if at != start:
                    knob.write(start)
                return fail(off())
            value, display = seek(turn, at, display, goal, unit)
            if not knob.still(display):
                value, display = turn(value)
                shown = parse_display(display, unit)
                if shown is not None and abs(shown[0] - goal) > close_enough(goal):
                    value, display = seek(turn, value, display, goal, unit)
        except AbsurdValue as exc:
            knob.write(start)
            return fail(str(exc))
        except FLClientError:
            knob.write(start)
            raise
        self._log_turn(track, slot, plugin, index, start, value)
        miss = _off_target(want, display)
        return ParamWriteResult(index=index, ok=not miss, value=value, display=display, before=start,
                                error=f"{miss}, the closest it gets" if miss else "")

    def _log_turn(self, track, slot, plugin: str, index: int, before: float, after: float) -> None:
        if _changed(before, after):
            self._log.append(
                {"op": "set_params", "track": track, "slot": slot, "plugin_name": plugin,
                 "items": [{"index": index, "before": before, "after": after}]},
                label=f"1 param(s) on {plugin or 'plugin'} ({_where(track, slot)})")

    def _choose(self, track, slot, plugin: str, index: int, want: Choice) -> ParamWriteResult:
        """Pick a menu entry by name. Logged as one write."""
        knob = _Knob(self._client, track, slot, plugin, index, self._settle_s)
        start, _ = knob.read()
        found = None
        try:
            entries = entries_of(knob.turn, want.text)
            found = pick(entries, want.text)
        except AbsurdValue as exc:
            return ParamWriteResult(index=index, ok=False, error=str(exc))
        finally:
            if found is None:
                knob.write(start)
        if found is None:
            return ParamWriteResult(index=index, ok=False, error=(
                f"it has no single choice called {want.text!r}. It shows: {', '.join(list(entries)[:40]) or 'nothing'}"))
        # Some plugins show the choice where it was put, and then jump to the one before
        # (Diva). So look again a moment later, and try places around it.
        for step in (0, 1, -1, 2, -2, 3, -3):
            at = entries[found] + step / SPOTS
            if not 0 <= at <= 1:
                continue
            knob.turn(at)
            time.sleep(self._settle_s / 2)
            value, display = knob.read()
            if display.strip() == found:
                break
        else:
            knob.write(start)
            return ParamWriteResult(index=index, ok=False, error=f"the plugin shows {display.strip()}, not {found}")
        self._log_turn(track, slot, plugin, index, start, value)
        return ParamWriteResult(index=index, ok=True, value=value, display=display, before=start)

    def choices(self, track: int, slot: int, plugin: str, index: int) -> dict[str, float]:
        """Every text a control can show, and a setting that gives it. Leaves it where it was."""
        knob = _Knob(self._client, track, slot, plugin, index, self._settle_s)
        start, _ = knob.read()
        try:
            return entries_of(knob.turn)
        finally:
            knob.write(start)

    def _settled(self, batch: ParamBatch, wanted: dict) -> ParamBatch:
        """Re-read the written params once FL's display strings caught up."""
        indices = sorted({r.index for r in batch.results if r.ok})
        if not indices:
            return batch
        time.sleep(self._settle_s)
        try:
            info = self._client.get_params(indices, track=batch.track, slot=batch.slot)
        except FLClientError:
            return batch   # older script: keep the same-tick read-back
        fresh = {p.index: p for p in info.params}
        # The text may be an old one that stays until the value is written twice.
        # Only for numbers: writing twice could press a button twice.
        same = [(r.index, fresh[r.index].value) for r in batch.results
                if r.ok and r.before is not None and r.index in fresh and _changed(r.before, r.value)
                and r.display == fresh[r.index].display and parse_display(r.display)]
        if same:
            try:
                self._client.set_params(same, track=batch.track, slot=batch.slot,
                                        expect_plugin=batch.plugin_name or None)
                time.sleep(self._settle_s / 2)
                info = self._client.get_params([i for i, _ in same], track=batch.track, slot=batch.slot)
                fresh.update({p.index: p for p in info.params})
            except FLClientError:
                pass
        results = []
        for r in batch.results:
            p = fresh.get(r.index) if r.ok else None
            if p is None:
                results.append(r)
                continue
            r = replace(r, value=p.value, display=p.display)
            miss = _off_target(wanted.get(r.index), p.display)
            results.append(replace(r, ok=False, error=miss) if miss else r)
        return replace(batch, results=results)

    def _write_logged(self, writes, track, slot) -> ParamBatch:
        batch = self._client.set_params(writes, track=track, slot=slot)
        items = [
            {"index": r.index, "before": r.before, "after": r.value}
            for r, (_, wanted) in zip(batch.results, writes)
            # Both: some report the new value late, and some switches read backwards.
            if r.ok and (_changed(r.before, float(wanted)) or _changed(r.before, r.value))
        ]
        if items:
            where = _where(batch.track, batch.slot)
            self._log.append(
                {
                    "op": "set_params",
                    "track": batch.track,
                    "slot": batch.slot,
                    "plugin_name": batch.plugin_name,
                    "items": items,
                },
                label=f"{len(items)} param(s) on {batch.plugin_name or 'plugin'} ({where})",
            )
        return batch

    def set_param(
        self,
        param_index: int,
        value: float,
        track: Optional[int] = None,
        slot: Optional[int] = None,
    ) -> None:
        """Single write, sent as a one-entry batch so FL snapshots it."""
        if not (0.0 <= value <= 1.0):
            raise ValueError(f"value must be in [0.0, 1.0], got {value}")
        if self._batch_supported:
            try:
                batch = self.set_params([(param_index, value)], track=track, slot=slot)
            except FLClientError as exc:
                if "unknown op" not in str(exc):
                    raise
                self._batch_supported = False
            else:
                result = batch.results[0]
                if not result.ok:
                    raise FLClientError(result.error or "FL rejected the write")
                return
        self._client.set_param(param_index, value, track=track, slot=slot)

    # --- mixer -----------------------------------------------------------

    def _record(self, op: str, target: dict, wanted: float, echo: WriteEcho, label: str) -> None:
        if _changed(echo.before, wanted):
            self._log.append(
                dict(target, op=op, before=echo.before, after=wanted), label=label
            )

    def set_track_volume(self, track: int, value: float) -> None:
        echo = self._client.set_track_volume(track, value)
        self._record("set_track_volume", {"track": track}, value, echo, f"volume on track {track}")

    def set_track_volume_db(self, track: int, db: float) -> None:
        start, value = self._fade(
            db, lambda v: self._client.set_track_volume(track, v),
            lambda: next((t.volume, t.volume_db) for t in self._client.get_all_tracks() if t.idx == track))
        self._record("set_track_volume", {"track": track}, value, WriteEcho(before=start, after=value),
                     f"volume on track {track}")

    def set_channel_volume_db(self, channel: int, db: float, name: str) -> None:
        def read():
            c = self._client.get_channel_rack()[channel]
            return c.volume, c.volume_db
        start, value = self._fade(
            db, lambda v: self._client.set_channel(channel, "volume", v, name), read)
        self._record("set_channel", {"channel": channel, "what": "volume", "channel_name": name},
                     value, WriteEcho(before=start, after=value), f"volume on channel {channel + 1}")

    def _fade(self, db: float, write: Callable, read: Callable) -> tuple[float, float]:
        """Move a fader until FL says it is at `db`. Gives (start, end), 0 to 1."""
        def shown(level: Optional[float]) -> str:
            return "-200 dB" if level is None else f"{level} dB"    # None: all the way down

        def turn(value: float) -> tuple[float, str]:
            write(value)
            end = time.monotonic() + self._settle_s
            while True:
                now, level = read()
                if abs(now - value) < 0.0005 or time.monotonic() >= end:
                    return now, shown(level)
                time.sleep(0.005)       # FL 21 reports the new position a little late

        start, level = read()
        value, text = seek(turn, start, shown(level), db)
        reached = parse_display(text)[0]
        if abs(reached - db) > 0.1:
            write(start)
            raise ValueError(f"the fader only goes to {reached:g} dB, so it was left alone")
        return start, value

    def set_track_pan(self, track: int, value: float) -> None:
        echo = self._client.set_track_pan(track, value)
        self._record("set_track_pan", {"track": track}, value, echo, f"pan on track {track}")

    def mute_track(self, track: int, on: bool) -> None:
        echo = self._client.mute_track(track, on)
        self._record("mute_track", {"track": track}, float(bool(on)), echo, f"mute on track {track}")

    def solo_track(self, track: int, on: bool) -> None:
        echo = self._client.solo_track(track, on)
        self._record("solo_track", {"track": track}, float(bool(on)), echo, f"solo on track {track}")

    def route_track(self, src: int, dst: int, on: bool) -> None:
        echo = self._client.route_track(src, dst, on)
        self._record(
            "route_track", {"src": src, "dst": dst, "level": echo.level_before},
            float(bool(on)), echo,
            f"route {src} → {dst}",
        )

    def set_route_send_level(self, src: int, dst: int, value: float) -> None:
        echo = self._client.set_route_send_level(src, dst, value)
        self._record(
            "set_route_send_level", {"src": src, "dst": dst}, value, echo,
            f"send level {src} → {dst}",
        )

    # --- plugins ---------------------------------------------------------

    def set_effect_enabled(self, track: int, slot: int, on: bool, plugin_name: str) -> WriteEcho:
        echo = self._client.set_effect_enabled(track, slot, on, plugin_name)
        self._record(
            "set_effect_enabled", {"track": track, "slot": slot, "plugin_name": plugin_name},
            float(bool(on)), echo,
            f"{plugin_name} {'on' if on else 'off'} (track {track} slot {slot + 1})",
        )
        return echo

    # --- channel rack ----------------------------------------------------

    def set_channel(self, channel: int, what: str, value: float, name: str) -> WriteEcho:
        echo = self._client.set_channel(channel, what, value, name)
        self._record("set_channel", {"channel": channel, "what": what, "channel_name": name},
                     float(value), echo, f"{what} on channel {channel + 1}")
        return echo

    def set_steps(self, channel: int, steps: str, name: str) -> Steps:
        done = self._client.set_steps(channel, steps, name)
        if done.before != done.steps:
            self._log.append({"op": "set_steps", "channel": channel, "channel_name": name,
                              "pattern": done.pattern, "before": done.before},
                             label=f"steps of {name} in pattern {done.pattern}")
        return done

    def set_tempo(self, bpm: float) -> WriteEcho:
        echo = self._client.set_tempo(bpm)
        self._record("set_tempo", {}, bpm, echo, f"tempo to {bpm:g}")
        return echo

    def select_pattern(self, number: int) -> WriteEcho:
        echo = self._client.select_pattern(number)
        self._record("select_pattern", {}, number, echo, f"selected pattern {number}")
        return echo

    def set_look(self, kind: str, index: int, name: Optional[str], color: Optional[int],
                 expect_name: str) -> tuple[Look, Look]:
        before, after = self._client.set_look(kind, index, name, color, expect_name)
        if before != after:
            self._log.append({"op": "set_look", "kind": kind, "index": index, "after": after.name,
                              "before": [before.name, before.color]},
                             label=f"name or color of {kind} {before.name}")
        return before, after

    def control(self, what: str, label: str, index: int = 0, part: int = 0, value: Optional[float] = None,
                hz: Optional[float] = None, plugin: Optional[str] = None) -> Setting:
        done = self._client.control(what, index, part, value, hz, plugin)
        if _changed(done.before, done.after if value is None else value):
            self._log.append({"op": "control", "what": what, "index": index, "part": part,
                              "plugin_name": plugin, "before": done.before}, label=label)
        return done

    def step_details(self, channel: int, detail: str, values: list[Optional[int]], name: str) -> tuple[int, list, list]:
        pattern, before, after = self._client.step_details(channel, detail, len(values), name, values)
        if before != after:
            self._log.append({"op": "step_details", "channel": channel, "channel_name": name, "detail": detail,
                              "pattern": pattern, "before": before},
                             label=f"{detail} of {name.strip()}'s steps in pattern {pattern}")
        return pattern, before, after

    @property
    def _roll(self) -> PianoRoll:
        if self._piano_roll is None:
            self._piano_roll = PianoRoll(self._client)
        return self._piano_roll

    def read_notes(self, channel: int, name: str) -> Score:
        return self._roll.read(channel, name)

    def write_notes(self, channel: int, name: str, before: Score, notes: list[Note]) -> Score:
        """Replace a channel's notes. `before` is what read_notes just gave."""
        entry = {"op": "write_notes", "channel": channel, "channel_name": name,
                 "pattern": before.pattern, "before": before.notes}
        label = f"notes of {name} in pattern {before.pattern}"
        try:
            after = self._roll.write(channel, name, notes)
        except PianoRollError as exc:
            if "Nothing was changed" not in str(exc):   # it may have been, so undo must cover it
                self._log.append(entry, label=label)
            raise
        if after.notes != before.notes:
            self._log.append(entry, label=label)
        return after

    def _restore_notes(self, entry: dict) -> None:
        selected = self._client.select_pattern(entry["pattern"]).before
        try:
            self._roll.write(entry["channel"], entry["channel_name"], entry["before"])
        finally:
            if selected and selected != entry["pattern"]:
                self._client.select_pattern(int(selected))

    def record_added_effect(self, track: int, slot: int, plugin_name: str) -> None:
        self._log.append({"op": "add_effect", "track": track, "slot": slot, "plugin_name": plugin_name},
                         label=f"added {plugin_name} (track {track} slot {slot + 1})")

    def record_added_instrument(self, channel: int, channel_name: str) -> None:
        self._log.append({"op": "add_instrument", "channel": channel, "channel_name": channel_name},
                         label=f"added {channel_name.strip()} (channel {channel + 1})")

    def record_fl_steps(self, label: str, before: str, after: str,
                        undone: Optional[Callable[[], None]] = None) -> bool:
        """A change that FL's own undo list can take back, by where that stood
        before and after. False if nothing was added to it. `undone` is called
        when it was taken back."""
        steps = undo_steps(before, after)
        if steps:
            self._log.append({"op": "fl_steps", "before": before, "others": self._others,
                              "undone": undone}, label=label)
        return bool(steps)

    def record_action(self, label: str, back: Callable[[], object]) -> None:
        """A change that calling `back` reverts."""
        self._log.append({"op": "action", "back": back}, label=label)

    def before_change(self) -> None:
        """Notice whether the user changed anything since our last change."""
        now = self._where()
        if self._fl_undo is None or now != self._fl_undo:
            self._others += 1

    def check_project(self) -> None:
        """Drop our steps if another project was opened since."""
        self._where()

    def after_change(self) -> None:
        self._fl_undo = self._where()

    def _where(self) -> Optional[str]:
        """Where FL's undo list stands. Forgets our steps if they belong to another
        project: put back there, the old values would land on whatever has that number."""
        try:
            undo = self._client.get_song_state().undo
        except FLClientError:
            return None
        now = (self._project_name(), undo)
        if self._seen is not None and _other_project(self._seen, now):
            self.lost_undo = self.lost_undo or len(self._log) > 0
            self._log.clear()
        self._seen = now
        return undo

    # --- undo ------------------------------------------------------------

    def undo_last(self) -> UndoResult:
        """Put back the newest undo step. Entries leave the log even when a
        restore fails, so one bad entry can't block the ones behind it."""
        entries = self._log.pop_last_group()
        if not entries:
            return UndoResult(label="")
        restored = 0
        problems: list[str] = []
        notes: list[str] = []
        for entry in entries:
            try:
                n, issues = self._restore(entry)
            except (FLClientError, MenuError, PianoRollError, ValueError) as exc:
                problems.append(f"{entry['label']}: {exc}")
                continue
            restored += n
            problems.extend(issues)
            if entry["op"] in _LEFT_BEHIND and n:
                notes.append(_LEFT_BEHIND[entry["op"]])
        return UndoResult(label=entries[0]["label"], restored=restored, problems=problems, notes=notes)

    def _restore(self, entry: dict) -> tuple[int, list[str]]:
        """Replay one entry's `before` values straight through the client
        (an undo is not itself logged). Returns (writes restored, problems)."""
        op = entry["op"]
        if op == "set_params":
            # A param written twice goes back to its oldest recorded value.
            oldest: dict[int, float] = {}
            for item in entry["items"]:
                oldest.setdefault(item["index"], item["before"])
            writes = list(oldest.items())
            batch = self._client.set_params(
                writes, track=entry["track"], slot=entry["slot"],
                expect_plugin=entry["plugin_name"] or None,
            )
            if any(r.ok and abs(r.value - before) > _RESTORE_TOLERANCE
                   for r, (_, before) in zip(batch.results, writes)):
                batch = self._settled(batch, {})        # some plugins report a new value late
            if len(writes) > 1:         # one control may have moved another, like a sync switch
                time.sleep(self._settle_s)
                now = {p.index: p.value for p in self._client.get_params(
                    list(oldest), track=entry["track"], slot=entry["slot"]).params}
                moved = [(i, v) for i, v in writes if i in now and abs(now[i] - v) > _RESTORE_TOLERANCE]
                if moved:
                    fixed = {r.index: r for r in self._client.set_params(
                        moved, track=entry["track"], slot=entry["slot"],
                        expect_plugin=entry["plugin_name"] or None).results}
                    batch = replace(batch, results=[fixed.get(r.index, r) for r in batch.results])
            # Fruity Scratcher's Mute reads 1 after writing 0, and the other way round.
            turned = [(r.index, 1.0 - before) for r, (_, before) in zip(batch.results, writes)
                      if r.ok and before in (0.0, 1.0) and abs(r.value - (1.0 - before)) <= _RESTORE_TOLERANCE]
            if turned:
                fixed = {r.index: r for r in self._client.set_params(
                    turned, track=entry["track"], slot=entry["slot"],
                    expect_plugin=entry["plugin_name"] or None).results}
                batch = replace(batch, results=[fixed.get(r.index, r) for r in batch.results])
            issues = []
            for r, (index, before) in zip(batch.results, writes):
                if not r.ok:
                    issues.append(f"param [{index}]: {r.error}")
                elif abs(r.value - before) > _RESTORE_TOLERANCE:
                    issues.append(
                        f"param [{index}] reads {r.value:.3f} after restoring {before:.3f}"
                    )
            return len(writes) - len(issues), issues
        if op == "fl_steps":
            # FL's list also has our later mixer changes, and their undoing. Going
            # back past those is fine; going back past the user's work is not.
            if entry["others"] != self._others:
                raise ValueError("the project was changed since. Use Edit > Undo in FL Studio instead")
            now = self._client.get_song_state().undo
            self._client.undo_steps(undo_steps(entry["before"], now), now)
            if entry["undone"] is not None:
                entry["undone"]()
            return 1, []
        if op == "add_effect":
            self._client.set_effect_enabled(entry["track"], entry["slot"], False, entry["plugin_name"])
            return 1, []
        if op == "add_instrument":
            self._client.mute_channel(entry["channel"], True, entry["channel_name"])
            return 1, []
        if op == "action":
            entry["back"]()
            return 1, []
        if op == "write_notes":
            self._restore_notes(entry)
            return 1, []
        before = entry["before"]
        if op == "set_steps":
            self._client.set_steps(entry["channel"], before, entry["channel_name"], entry["pattern"])
        elif op == "control":
            self._client.control(entry["what"], entry["index"], entry["part"], before,
                                 expect_plugin=entry["plugin_name"])
        elif op == "step_details":
            self._client.step_details(entry["channel"], entry["detail"], len(before), entry["channel_name"],
                                      before, entry["pattern"])
        elif op == "set_channel":
            self._client.set_channel(entry["channel"], entry["what"], before, entry["channel_name"])
        elif op == "set_tempo":
            self._client.set_tempo(before)
        elif op == "select_pattern":
            self._client.select_pattern(before)
        elif op == "set_look":
            self._client.set_look(entry["kind"], entry["index"], *before, expect_name=entry["after"])
        elif op == "set_effect_enabled":
            self._client.set_effect_enabled(entry["track"], entry["slot"], bool(before), entry["plugin_name"])
        elif op == "set_track_volume":
            self._client.set_track_volume(entry["track"], before)
        elif op == "set_track_pan":
            self._client.set_track_pan(entry["track"], before)
        elif op == "mute_track":
            self._client.mute_track(entry["track"], bool(before))
        elif op == "solo_track":
            self._client.solo_track(entry["track"], bool(before))
        elif op == "route_track":
            self._client.route_track(entry["src"], entry["dst"], bool(before))
            if before and entry.get("level") is not None:
                self._client.set_route_send_level(entry["src"], entry["dst"], entry["level"])
        elif op == "set_route_send_level":
            self._client.set_route_send_level(entry["src"], entry["dst"], before)
        else:
            raise ValueError(f"no restore for op {op!r}")
        return 1, []
