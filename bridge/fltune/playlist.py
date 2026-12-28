"""Reads and edits the playlist.

FL Studio's scripts can't see clips. Two things together can:

- The saved project file has every clip, with its pattern and exact length
  (fltune/project_file.py). It may be older than what is on screen.
- Moving the mouse over the playlist makes FL's hint bar say where the pointer
  is and, on a clip, where that starts and how long it is. Those moves are
  posted to the playlist's window, so the real mouse is left alone.

So reading starts from the file, adds the edits made here since, and checks
against the screen if anything else in the project has changed. Every edit
looks at the spot first and again afterwards. Projects are never saved from
here: that is the user's decision.
"""
from __future__ import annotations

import re
import time
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Callable, Iterable, Optional

from fltune import project_file
from fltune.fl_client import FLClient, SongState
from fltune.fl_menus import Child, FLMenus, FLWindow, MenuError
from fltune.project_file import AUTOMATION, Clip, Project, ProjectFileError  # noqa: F401

MAX_BAR = 5000
MAX_SCAN_S = 45.0
_HINT = re.compile(r"(\d+):(\d+):(\d+)(?: for (\d+):(\d+):(\d+))?\s*$")
_EMPTY = Project(ppq=96)


@dataclass(frozen=True)
class Spot:
    """What the hint bar says about a place in the playlist, in ticks."""
    at: int                     # the pointer, or the start of the clip under it
    length: Optional[int]       # None where there is no clip


@dataclass
class Song:
    clips: list[Clip]
    project: Project
    state: SongState
    file: Optional[Path] = None
    checked: bool = False       # compared with the screen just now
    complete: bool = True       # False if some of it couldn't be compared
    notes: list[str] = field(default_factory=list)


@dataclass
class _View:
    form: Child
    left: int                   # x of the first pixel of the grid
    right: int
    top: int                    # y of the first track
    bottom: int
    start: int = 0              # tick at `left`
    per_pixel: float = 1.0      # ticks


class Playlist:
    _TRIES = 4
    _EDGE = 24                  # pixels: far enough from a neighbour's edge not to grab it
    _DELETE_SPACE = {30: 8, 45: 14}     # by MIDI scripting version: FL 21.2.3, FL 2026
    _DRAW, _MUTE, _SLICE = 0, 3, 5      # places in the menu's list of tools

    def __init__(self, client: FLClient, menus: FLMenus, projects: Optional[Path] = None,
                 recent: Callable[[], Iterable[Path]] = project_file.recent_projects) -> None:
        self._client, self._menus, self._window = client, menus, menus.window
        self._projects = projects if projects is not None else client.bridge_dir.parents[2] / "Projects"
        self._recent = recent
        self._known: Optional[tuple[tuple, list[Clip], str]] = None     # file, clips, FL's undo position
        self._seen: dict[tuple, set[Clip]] = {}     # by file and place: names clips again after an undo
        self._files: set[tuple] = set()             # those whose clips are in _seen
        self._view: Optional[_View] = None
        self._home = 0.0            # ticks per pixel before we zoomed
        self._in_the_way: Optional[int] = None      # what the user's mouse rests on, if FL keeps telling about that

    # --- reading ---------------------------------------------------------

    def _saved(self) -> tuple[Optional[Path], Project, list[str]]:
        name = project_file.file_name(self._window.project_title())
        if name is None:
            return None, _EMPTY, ["This project was never saved, so clips can be found but not named. "
                                  "Saving it in FL Studio (Ctrl+S) fixes that."]
        rack = [c.name for c in self._client.get_channels()]
        problem = f"{name} couldn't be found, so clips can't be named. Saving it in FL Studio (Ctrl+S) usually fixes that."
        first = longer = None
        places = [*project_file.opened_with(self._window.command_line()), *self._recent()]
        for path in project_file.locate(name, self._projects, places):
            try:
                project = project_file.read(path)
            except ProjectFileError as exc:
                problem = f"{name} couldn't be read: {exc}."
                continue
            saved = [project.channels.get(i, "").strip() for i in range(len(project.channels))]
            if saved == [n.strip() for n in rack]:
                return path, project, []
            if saved == [n.strip() for n in rack[:len(saved)]]:
                longer = longer or (path, project)
            first = first or (path, project)
        if longer:      # channels were added at the end; the ones in the file are still right
            return (*longer, [])
        if first:       # channels were added since it was saved, or it is another project with that name
            return (*first, [f"The channel rack differs from the saved {name}."])
        return None, _EMPTY, [problem]

    def read(self, check: bool = False) -> Song:
        """The arrangement as it is now. `check` compares it with the screen even if nothing changed."""
        state = self._client.get_song_state()
        path, project, notes = self._saved()
        key = self._key(path, project)
        clips = list(project.arrangement.clips)
        current = path is not None and not state.changed and not notes
        if self._known and self._known[0] == key and (state.changed or path is None):
            clips = list(self._known[1])
            current = self._known[2] == self._stamp(state)
        song = Song(clips, project, state, path, notes=notes)
        if check or not current:
            self._check(song, key)
        self._remember(key, song.clips, state)
        return song

    def _stamp(self, state: SongState) -> str:
        """Tells whether something changed. FL's undo position alone doesn't: after an
        undo and another change it reads the same as before."""
        return f"{state.undo} {state.length} {self._client.count_channels()}"

    def forget(self) -> None:
        """Something was undone, so look at the screen before trusting the clips we had."""
        if self._known:
            self._known = (*self._known[:2], "")

    def _key(self, path: Optional[Path], project: Project) -> tuple:
        """Names this version of the file. The first time, its clips are noted."""
        key = (str(path), path.stat().st_mtime_ns if path else 0)
        if key not in self._files:
            self._files.add(key)
            for clip in project.arrangement.clips:
                self._seen.setdefault((key, clip.track, clip.start, clip.length), set()).add(clip)
        return key

    def _remember(self, key: tuple, clips: list[Clip], state: SongState) -> None:
        self._known = (key, list(clips), self._stamp(state))
        for clip in clips:
            if clip.pattern is not None or clip.channel is not None:
                self._seen.setdefault((key, clip.track, clip.start, clip.length), set()).add(clip)

    def _check(self, song: Song, key: tuple) -> None:
        """Look at the playlist itself, and correct `song` where it differs."""
        self._show()
        bar = song.state.ticks_per_bar
        last_track = max((c.track for c in song.clips), default=0) + 3
        end = song.state.length + 1
        names = self._client.get_playlist_tracks(500)
        # A track FL calls something else than "Track 7" is probably used.
        last_track = max([last_track] + [i for i, n in enumerate(names, 1) if n.strip() != f"Track {i}"][-1:])
        deadline = time.monotonic() + MAX_SCAN_S
        seen: list[Clip] = []
        done = 0
        while done < min(last_track, 500) and time.monotonic() < deadline:
            done += 1
            here = self._scan(done, end, bar, song.clips)
            seen += here
            if here:    # without a file, the clips found are what tells how far to look
                last_track = max(last_track, done + (3 if song.file else 8))
        known = {(c.track, c.start, c.length): c for c in song.clips}

        def name(c: Clip) -> Clip:
            # Not on the list we had, so moved or put back by an undo. Only name
            # it if just one clip was ever at this place.
            before = self._seen.get((key, c.track, c.start, c.length), set())
            return known.get((c.track, c.start, c.length)) or (next(iter(before)) if len(before) == 1 else c)
        found = [name(c) for c in seen]
        found += [c for c in song.clips if c.track > done]
        song.checked, song.complete = True, done >= last_track
        if not song.complete:
            song.notes.append(f"Only tracks 1 to {done} were compared with the screen.")
        if song.file and any(c.pattern is None and c.channel is None for c in found):
            song.notes.append("Clips without a name are newer than the saved project. Saving it in FL Studio "
                              "(Ctrl+S) tells which pattern they are.")
        song.clips[:] = sorted(found, key=lambda c: (c.start, c.track))

    def _scan(self, track: int, end: int, bar: int, expected: list[Clip]) -> list[Clip]:
        """The clips on one track, by moving along it."""
        # Look inside every clip we expect, and once in every bar for new ones.
        found: dict[int, Clip] = {}
        beat = bar // 4 or 1
        spots = sorted({c.start + min(c.length // 2, beat) for c in expected if c.track == track}
                       | set(range(beat // 2, end, bar)))
        reached = -1
        for tick in spots:
            if tick < reached:
                continue
            spot = self._look(track, tick)
            if spot.length:
                found[spot.at] = Clip(spot.at, spot.length, track)
                reached = spot.at + spot.length
        return list(found.values())

    # --- finding places on the screen ------------------------------------

    def _show(self) -> None:
        self._menus.ready()
        self._client.show_window("playlist")
        form = None
        for _ in range(6):              # until it has stopped moving
            self._menus.wait(0.05)
            before, form = form, self._window.child("TEventEditForm", "Playlist")
            if form is not None and form == before:
                break
        corner = self._window.child("TWPControl", parent=form.handle) if form else None
        if form is None or corner is None:
            raise MenuError("FL Studio's playlist couldn't be found. Nothing was changed. "
                            "Make sure FL Studio isn't minimized, then try again.")
        self._names = self._client.get_playlist_tracks(500)
        self._view = _View(form, corner.right - form.left, form.width - 30, corner.bottom - form.top,
                           form.height - 12)
        self._rows: dict[int, int] = {}
        self._height = 0            # of a row
        self._in_the_way = None
        self._scroll(1)
        self._home = self._view.per_pixel

    def _hint(self, x: int, y: int) -> str:
        """What FL's hint bar says about this place.

        While the user's mouse rests on the playlist, Windows can tell FL so again at
        any moment, even if it doesn't move. An answer that fits the mouse's own place
        is only believed when asking again keeps giving it."""
        handle = self._view.form.handle

        def ask(x: int, y: int) -> str:
            for _ in range(100):
                with self._window.without_mouse(self._in_the_way):
                    self._window.hover(handle, x, y)
                    text = self._client.get_hint().strip()
                if not text.startswith("Saving "):      # FL's own backup, every few minutes
                    break
                self._menus.wait(0.1)
            return text
        for _ in range(6):
            self._said = ask(x, y)
            mouse = self._window.pointer(handle)
            if mouse is None or self._said != ask(*mouse):
                break
        return self._said

    def _again(self, attempt: int) -> None:
        """Before each try to read a place. While the mouse rests on some controls, like an
        automation clip's in the channel rack, FL tells about those and nothing else."""
        self._menus.wait(0.3 * attempt)
        if attempt:
            under = self._window.under_mouse()
            self._in_the_way = under if under != self._view.form.handle else None

    def _spot(self, x: int, y: int) -> Optional[Spot]:
        found = _HINT.match(self._hint(x, y))
        if not found:
            return None
        bar, step, tick, bars, steps, ticks = (None if g is None else int(g) for g in found.groups())
        per_step, per_bar = self._ppq // 4, self._bar
        return Spot((bar - 1) * per_bar + (step - 1) * per_step + tick,
                    None if bars is None else bars * per_bar + steps * per_step + ticks)

    def _scroll(self, bar: int) -> None:
        """Put this bar at the left edge, and measure how wide a tick is."""
        state = self._client.get_song_state()
        self._ppq, self._bar = state.ppq, state.ticks_per_bar
        view = self._view
        self._client.scroll_playlist(bar=bar)
        self._measure()

    def _measure(self) -> None:
        view = self._view
        for attempt in range(self._TRIES):
            self._again(attempt)
            first, last = self._still()
            if first and last and not first.length and last.at > first.at:
                break
        else:
            raise MenuError("FL Studio's playlist couldn't be read. Nothing was changed. Leave the mouse "
                            "still for a moment and try again.")
        view.start, view.per_pixel = first.at, (last.at - first.at) / (view.right - view.left)

    def _x(self, tick: int, room: int = 0) -> int:
        """The pixel for this tick, scrolled into view with `room` pixels to its right."""
        view = self._view
        x = view.left + round((tick - view.start) / view.per_pixel)
        if not view.left <= x <= view.right - room:
            self._scroll(tick // self._bar + 1)
            x = view.left + round((tick - view.start) / view.per_pixel)
        return x

    def _still(self) -> tuple[Optional[Spot], Optional[Spot]]:
        """The first and last place in view, once FL has stopped gliding there."""
        view, y = self._view, self._view.top - 10       # the ruler, where no clip gets in the way
        seen, same = (None, None), 0
        for _ in range(40):
            self._menus.wait(0.04)
            now = (self._spot(view.left, y), self._spot(view.right, y))
            same = same + 1 if now == seen and None not in now else 0
            if same == 2:
                break
            seen = now
        return seen

    def _zoom(self, by: int) -> None:
        """A step in (1) or out (-1), of the same size: FL's own steps out are half as big."""
        for _ in range(1 if by > 0 else 2):
            self._client.scroll_playlist(zoom=by)
        self._measure()

    def _zoom_back(self) -> None:
        """About the width of a bar the user had. FL can't be told a zoom, only steps."""
        view, before = self._view, 0.0
        while view and self._home and view.per_pixel != before and not 0.9 < view.per_pixel / self._home < 1.1:
            before = view.per_pixel
            self._zoom(1 if view.per_pixel > self._home else -1)

    def _at_exactly(self, tick: int) -> Optional[int]:
        """The pixel for exactly this tick in the current view, if there is one."""
        view = self._view
        x = view.left + round((tick - view.start) / view.per_pixel)
        for near in (x, x - 1, x + 1, x - 2, x + 2):
            if view.left <= near <= view.right:
                spot = self._spot(near, view.top - 10)
                if spot and spot.at == tick:
                    return near
        return None

    def _exact_x(self, tick: int) -> int:
        """The pixel where the pointer is on exactly this tick."""
        for attempt in range(5):
            self._x(tick, 2 * self._EDGE)
            found = self._at_exactly(tick)
            if found is not None:
                return found
            if attempt:         # a bar at the left edge is always exact; other places may need zoom
                self._zoom(1)
            self._scroll(tick // self._bar + 1)
        raise MenuError(f"The playlist can't be pointed at exactly bar {tick / self._bar + 1:g}. Nothing was "
                        "changed there.")

    def _y(self, track: int) -> int:
        """Where the names of a track's clips are, scrolled into view. Lower down, an audio
        clip has handles for its fades and volume."""
        for attempt in range(self._TRIES):      # a hint about something else can come in between
            if track in self._rows:
                break
            self._again(attempt)
            self._client.scroll_playlist(track=track)
            self._menus.wait(0.05)
            self._find_rows()
        if track not in self._rows:
            raise MenuError(f"Playlist track {track} couldn't be found on the screen. Nothing was changed there.")
        return self._rows[track]

    def _find_rows(self) -> None:
        """Read the track names beside the grid to learn which row is which."""
        view, names = self._view, self._names
        x, step = view.left - 45, 8

        def name(y: int) -> str:
            return self._hint(x, y)
        first = name(view.top + 4)
        height = next((y - view.top for y in range(view.top + 4 + step, view.bottom, step)
                       if name(y) != first), None)
        self._rows = {}
        if height is None:
            return
        for _ in range(step):       # back to the last pixel of the first row
            if name(view.top + height - 1) == first:
                break
            height -= 1
        count = (view.bottom - view.top) // height
        samples = {row: name(view.top + row * height + height // 2) for row in range(0, count, max(1, count // 4))}
        tops = [top for top in range(len(names))
                if all(top + row < len(names) and names[top + row].strip() == text for row, text in samples.items())]
        self._height = height
        if len(tops) == 1:
            self._rows = {tops[0] + 1 + row: view.top + row * height + min(6, height // 3) for row in range(count)}

    def _look(self, track: int, tick: int) -> Spot:
        for attempt in range(self._TRIES):
            self._again(attempt)
            spot = self._spot(self._x(tick), self._y(track))
            if spot is not None:
                break
            self._rows = {}         # the rows may have been misread too
        else:
            raise MenuError(f"FL Studio's hint bar shows something else ({self._said[:60]!r}). Leave the mouse still "
                            "for a moment and try again.")
        return spot

    # --- editing ---------------------------------------------------------

    def edit(self, remove: list[Clip], add: list[tuple[Clip, Optional[Clip]]]) -> Song:
        """Take clips out, then put clips in. `add` is (where, clip to copy); without
        one to copy, the pattern named in `where` is placed at its own length.

        If a step fails, those before it stay."""
        song = self.read()
        self._show()
        selected = None
        try:
            for clip in remove:
                self._remove(clip)
                song.clips.remove(clip)
                self._keep(song)
            if add:
                self._pencil()
            # From right to left, so a new clip is never up against the last one.
            for where, source in sorted(add, key=lambda a: -a[0].start):
                if source is None and where.pattern is not None:
                    was = self._client.select_pattern(where.pattern).before
                    selected = was if selected is None else selected
                song.clips.append(self._place(where, source))
                song.clips.sort(key=lambda c: (c.start, c.track))
                self._keep(song)
        finally:
            self._zoom_back()
            if selected is not None:
                self._client.select_pattern(int(selected))
            self._keep(song)
        return song

    def _keep(self, song: Song) -> None:
        state = self._client.get_song_state()
        key = (str(song.file), song.file.stat().st_mtime_ns if song.file else 0)
        self._remember(key, song.clips, state)

    def _remove(self, clip: Clip) -> None:
        middle = clip.start + clip.length // 2
        self._there(clip)
        self._window.right_click(self._view.form.handle, self._x(middle), self._y(clip.track))
        if self._look(clip.track, middle).length == clip.length:
            raise MenuError(f"FL Studio didn't remove the clip on track {clip.track} at bar "
                            f"{clip.start / self._bar + 1:g}.")

    def _tool(self, number: int) -> None:
        self._client.open_menu("playlist")
        self._menus.choose(FLWindow.HOME, *[FLWindow.DOWN] * number)
        self._menus.until(lambda: not self._window.menu_open(), 2)      # it would take the next click
        self._menus.wait(0.2)

    def _pencil(self) -> None:
        self._tool(self._DRAW)

    def _there(self, clip: Clip) -> None:
        """Make sure a clip is still where we think it is."""
        spot = self._look(clip.track, clip.start + clip.length // 2)
        if (spot.at, spot.length) != (clip.start, clip.length):
            raise MenuError(f"The clip on track {clip.track} at bar {clip.start / self._bar + 1:g} isn't there "
                            "any more. Read the playlist again.")

    def _apart(self, pixels: Iterable[int], by: int, on: Callable[[int], bool] = lambda x: True) -> Optional[tuple[int, int]]:
        """One of these pixels, and the pixel exactly `by` ticks from it. FL moves
        things by the distance dragged."""
        for x in pixels:
            spot = self._spot(x, self._view.top - 10)
            to_x = self._at_exactly(spot.at + by) if spot else None
            if to_x is not None and on(x):
                return x, to_x
        return None

    def _together(self, clip: Clip, ticks: list[int], find: Callable[[], Optional[tuple[int, int]]]) -> tuple[int, int]:
        """Bring a clip that is wide enough to grab and these ticks into one view, and
        zoom until `find` gives the pixels to press at and let go at."""
        view = self._view
        first, last = min(ticks), max(ticks)
        for _ in range(12):
            self._scroll(first // self._bar + 1)
            fits = (last - view.start) / view.per_pixel <= view.right - view.left
            wide = clip.length / view.per_pixel >= 2 * self._EDGE
            found = find() if fits and wide else None
            if found is not None:
                return found
            if not fits and not wide:
                break
            self._zoom(1 if fits else -1)
        raise MenuError(f"Bars {first / self._bar + 1:g} and {last / self._bar + 1:g} can't be pointed at exactly in "
                        "one view. Do it in smaller steps, or use whole bars or beats.")

    def _pixel(self, tick: int) -> int:
        return self._view.left + round((tick - self._view.start) / self._view.per_pixel)

    def _now(self, wanted: Clip, what: str) -> Clip:
        """The clip after a change, or an error that says what FL made of it."""
        spot = self._look(wanted.track, wanted.start + wanted.length // 2)
        if (spot.at, spot.length) == (wanted.start, wanted.length):
            return wanted
        found = ("nothing" if spot.length is None else
                 f"a clip from bar {spot.at / self._bar + 1:g} to {(spot.at + spot.length) / self._bar + 1:g}")
        raise MenuError(f"FL Studio didn't {what} the clip as asked: on track {wanted.track} there is now {found}.")

    def _trim(self, clip: Clip, start: int, end: int) -> Clip:
        """Move a clip's edges. What it plays stays where it was in the song."""
        for edge, to, wanted in ((clip.end, end, replace(clip, length=end - clip.start)),
                                 (clip.start, start, replace(clip, start=start, length=end - start))):
            if to == edge:
                continue
            y = self._y(clip.track)

            def on_clip(x: int) -> bool:
                spot = self._spot(x, y)
                return spot is not None and spot.at == clip.start and spot.length is not None

            def grab() -> Optional[tuple[int, int]]:
                """The clip's first or last pixel, and where to drag it."""
                x = self._pixel(edge)
                return self._apart([x - 1, x - 2, x] if edge == clip.end else [x, x + 1], to - edge, on_clip)
            what = "trim the end of" if edge == clip.end else "trim the start of"
            self._window.drag(self._view.form.handle, *self._together(clip, [max(0, min(edge, to) - 1), max(edge, to)], grab), y)
            self._menus.wait(0.2)
            clip = self._now(wanted, what)
        return clip

    def _move(self, clip: Clip, start: int, track: int) -> Clip:
        def grab() -> Optional[tuple[int, int]]:
            x = self._pixel(clip.start) + self._EDGE        # past the icon, which opens a menu
            return self._apart(range(x, x + 12), start - clip.start)
        self._y(min(clip.track, track))
        if not {clip.track, track} <= self._rows.keys():
            raise MenuError(f"Tracks {clip.track} and {track} are too far apart to drag a clip between. Copy it with "
                            "edit_playlist and remove the old one.")
        width = min(clip.length, 4 * self._bar)
        x, to_x = self._together(clip, [clip.start, clip.start + width, start, start + width], grab)
        self._window.drag(self._view.form.handle, x, to_x, self._rows[clip.track], to_y=self._rows[track])
        self._menus.wait(0.2)
        return self._now(replace(clip, start=start, track=track), "move")

    def _split(self, clip: Clip, at: int) -> tuple[Clip, Clip]:
        def cut() -> Optional[tuple[int, int]]:
            x = self._at_exactly(at)
            return None if x is None or x < self._view.left + self._EDGE else (x, x)
        y = self._y(clip.track)
        x, _ = self._together(clip, [max(0, at - self._bar), at], cut)     # FL cuts wrongly at the very left
        self._tool(self._SLICE)
        try:
            self._window.drag(self._view.form.handle, x, x, y, to_y=y + self._height // 2)
            self._menus.wait(0.2)
        finally:
            self._pencil()
        left, right = replace(clip, length=at - clip.start), replace(clip, start=at, length=clip.end - at)
        return self._now(left, "split"), self._now(right, "split")

    def _mute(self, clip: Clip, muted: bool) -> Clip:
        middle = clip.start + clip.length // 2
        before = self._client.get_song_state().undo
        self._tool(self._MUTE)
        try:
            self._window.click(self._view.form.handle, self._x(middle), self._y(clip.track))
            done = self._menus.until(lambda: self._client.get_song_state().undo != before, 1)
        finally:
            self._pencil()
        if not done:
            raise MenuError(f"FL Studio didn't {'mute' if muted else 'unmute'} the clip.")
        return replace(clip, muted=muted)

    def change(self, clip: Clip, trim: Optional[tuple[int, int]] = None, move: Optional[tuple[int, int]] = None,
               split: Iterable[int] = (), mute: Optional[bool] = None) -> None:
        """Change one clip: new edges, then a new place (tick, track), then cuts, then mute.

        Call between `begin` and `finish`. If a step fails, those before it stay."""
        song = self._editing
        self._there(clip)

        def swap(old: Clip, *new: Clip) -> None:
            song.clips.remove(old)
            song.clips.extend(new)
            song.clips.sort(key=lambda c: (c.start, c.track))
            self._keep(song)
        if trim is not None:
            new = self._trim(clip, *trim)
            swap(clip, new)
            clip = new
        if move is not None and move != (clip.start, clip.track):
            new = self._move(clip, *move)
            swap(clip, new)
            clip = new
        parts = [clip]
        for at in sorted(split):
            old = parts.pop()
            new = self._split(old, at)
            swap(old, *new)
            parts += new
        for part in parts if mute is not None else ():
            if part.muted != mute:
                swap(part, self._mute(part, mute))

    def begin(self) -> Song:
        self._editing = self.read()
        self._show()
        self._pencil()
        return self._editing

    def finish(self) -> None:
        self._zoom_back()
        self._keep(self._editing)

    def select(self, start: int, end: int) -> None:
        """Select this stretch of the song on all tracks, or with -1, -1 nothing."""
        self.loop(start, end)

    def adopt(self, song: Song, channel: int, start: int) -> Clip:
        """Find the clip FL just made for a channel: it starts here, on a track that was free."""
        self._show()
        used = {c.track for c in song.clips if c.start <= start < c.end}
        try:
            for track in range(1, max((c.track for c in song.clips), default=0) + 5):
                if track in used:
                    continue
                spot = self._look(track, start + self._bar // 4)
                if spot.length and spot.at == start:
                    clip = Clip(start, spot.length, track, channel=channel)
                    song.clips.append(clip)
                    song.clips.sort(key=lambda c: (c.start, c.track))
                    self._keep(song)
                    return clip
        finally:
            self._zoom_back()
        raise MenuError("FL Studio made the automation clip, but it couldn't be found in the playlist.")

    def loop(self, start: int, end: int) -> None:
        """Make FL play only this stretch of the song, over and over. -1, -1 for all of it."""
        if self._client.select_time(start, end):
            return              # FL 21's scripts can't, so there it is done on the screen
        self._show()
        if start < 0:
            self._clear_time()
        else:
            self._select_time(start, end)
            self._zoom_back()

    def same_clips(self) -> None:
        """Something was just changed that isn't a clip, so there is no need to look again."""
        if self._known and self._known[2]:
            self._known = (*self._known[:2], self._stamp(self._client.get_song_state()))

    def renumber_patterns(self, number: int, by: int = 1) -> None:
        """Patterns from this number on have another number now."""
        def moved(c: Clip) -> Clip:
            return replace(c, pattern=c.pattern + by) if c.pattern is not None and c.pattern >= number else c
        path, project, _ = self._saved()
        key = self._key(path, project)
        if not self._known or self._known[0] != key:        # the file has the old numbers
            self._known = (key, list(project.arrangement.clips), "")
        self._known = (key, [moved(c) for c in self._known[1]], self._known[2])
        self._seen = {place: {moved(c) for c in clips} for place, clips in self._seen.items()}

    def _place(self, where: Clip, source: Optional[Clip]) -> Clip:
        form = self._view.form.handle
        if source is not None:      # clicking a clip makes it the one the pencil draws
            middle = source.start + source.length // 2
            spot = self._look(source.track, middle)
            if (spot.at, spot.length) != (source.start, source.length):
                raise MenuError(f"The clip to copy, on track {source.track} at bar "
                                f"{source.start / self._bar + 1:g}, isn't there any more. Read the playlist again.")
            self._window.click(form, self._x(middle), self._y(source.track))
        at = f"track {where.track} at bar {where.start / self._bar + 1:g}"
        y, x = self._y(where.track), self._exact_x(where.start)
        here = self._spot(x + self._EDGE, y)
        if here is None or here.length:
            raise MenuError(f"There is already a clip on {at}. Remove it first, or use another track.")
        # Press a little to the right, where no other clip's edge is, then slide back.
        self._window.drag(form, x + self._EDGE, x, y)
        self._menus.wait(0.05)
        spot = self._spot(x + self._EDGE, y)
        if spot is None or not spot.length:
            raise MenuError(f"FL Studio didn't place a clip on {at}.")
        placed = replace(where, start=spot.at, length=spot.length)
        if spot.at != where.start:
            self._window.right_click(form, x + self._EDGE, y)
            raise MenuError(f"FL Studio put the clip on {at} in the wrong place, so it was taken out again. "
                            "Turn the playlist's snap off and try again.")
        return placed

    def _select_time(self, start: int, end: int) -> None:
        if self._client.select_time(start, end):
            return
        # FL 21's scripts can't, so drag along the ruler with Ctrl. Not from the very
        # left of the view, where FL gets the length wrong.
        view = self._view
        for _ in range(12):
            self._scroll(max(1, start // self._bar))
            a, b = self._at_exactly(start), self._at_exactly(end)
            if a is not None and b is not None:
                self._window.drag(view.form.handle, a, b, view.top - 10, "ctrl")
                self._menus.wait(0.15)
                if self._client.selected_time() == (start, end):
                    return
            before = view.per_pixel
            self._zoom(-1)      # until it fits and is exact
            if view.per_pixel == before:
                break
        self._clear_time()
        self._zoom_back()
        raise MenuError("Those bars couldn't be selected in the playlist. Nothing was changed. "
                        "Try fewer bars at a time.")

    def _clear_time(self) -> None:
        """With bars selected, FL would only play those."""
        if not self._client.select_time(-1, -1):
            view = self._view
            x = view.left + 5
            self._window.drag(view.form.handle, x, x, view.top - 10, "ctrl")

    def insert_space(self, bar: int, bars: int) -> Song:
        """Move everything from this bar on (counted from 1) later, by whole bars."""
        song = self.read()
        self._show()
        start, length = (bar - 1) * self._bar, bars * self._bar
        crossing = [c for c in song.clips if c.start < start < c.end]
        if crossing:
            c = crossing[0]
            raise MenuError(f"The clip on track {c.track} from bar {c.start / self._bar + 1:g} goes on past bar "
                            f"{bar}, so nothing was moved. Choose a bar where no clip is cut.")
        self._edit_menu(start, start + length, ord("I"))
        moved = [replace(c, start=c.start + length) if c.start >= start else c for c in song.clips]
        self._shifted(song, moved, start + length)
        return song

    def remove_space(self, bar: int, bars: int) -> Song:
        """Take these bars out, with what is in them, and close the gap."""
        song = self.read()
        self._show()
        start, end = (bar - 1) * self._bar, (bar - 1 + bars) * self._bar
        for c in song.clips:
            if c.start < start < c.end or c.start < end < c.end:
                raise MenuError(f"The clip on track {c.track} from bar {c.start / self._bar + 1:g} crosses the edge of "
                                "those bars, so nothing was removed. Split it there with edit_clips first.")
        # Counted from the end of the menu. The entry above or below does something
        # else entirely, so don't guess for a version nobody has looked at.
        place = self._DELETE_SPACE.get(self._client.get_info().get("api_version"))
        if place is None:
            raise MenuError("Removing bars isn't supported in this version of FL Studio yet. Nothing was changed. "
                            "Remove the clips with edit_playlist and move the later ones with edit_clips.")
        self._edit_menu(start, end, *[FLWindow.UP] * place)
        left = [replace(c, start=c.start - (end - start)) if c.start >= end else c
                for c in song.clips if not start <= c.start < end]
        gone = next((c for c in song.clips if start <= c.start < end), None)
        if gone is not None:        # what is there now: nothing, or a clip that moved up
            tick = gone.start + gone.length // 2
            now = next((c for c in left if c.track == gone.track and c.start <= tick < c.end), None)
            if self._look(gone.track, tick).length != (now.length if now else None):
                raise MenuError("FL Studio didn't remove those bars. Read the playlist again before going on.")
        self._shifted(song, left, start)
        return song

    def _edit_menu(self, start: int, end: int, *keys: int) -> None:
        """Use the playlist's Edit menu on a stretch of the song."""
        self._select_time(start, end)
        self._client.open_menu("playlist")
        # Home is the draw tool, Right is Tools, Up is Edit, Right opens it
        self._menus.choose(FLWindow.HOME, FLWindow.RIGHT, FLWindow.UP, FLWindow.RIGHT, *keys)
        self._menus.wait(0.4)
        self._menus.close_menu()
        self._clear_time()
        self._zoom_back()

    def _shifted(self, song: Song, clips: list[Clip], start: int) -> None:
        """Check that the clips from `start` on are where they should be now."""
        probe = next((c for c in clips if c.start >= start), None)
        if probe is not None:
            spot = self._look(probe.track, probe.start + probe.length // 2)
            if (spot.at, spot.length) != (probe.start, probe.length):
                raise MenuError("FL Studio didn't move the clips. Read the playlist again before going on.")
        song.clips[:] = clips
        self._keep(song)
