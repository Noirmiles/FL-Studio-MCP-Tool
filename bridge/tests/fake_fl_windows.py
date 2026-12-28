"""FL Studio's windows, as far as fl_menus and playlist use them: the playlist
with its hint bar, the channel rack, an effect's window, and their menus."""
import struct
import sys
from contextlib import contextmanager

from fltune.fl_files import Point, curve_file, read_curve
from fltune.fl_menus import Child, FLWindow
from fltune.picture import Picture
from tests.fake_plugin_database import add_channel

BAR, LEFT, TOP, ROW = 384, 279, 69, 56
FORM, CORNER, RACK, BUTTONS, LIMITER, PANEL, MAIN_MENU, RACK_TITLE, EDITOR, CURVE, STRIP, EXPORT, PLUGIN_TITLE, OWN_MENU = range(1, 15)
QUESTION = 50
MENU_ROWS = 24


def project_file(clips, channels=("Kick", "Clap"), patterns=()) -> bytes:
    """An FL 21 project. Clips are (track, start, length, pattern)."""
    def text(event, value):
        data = (value + "\0").encode("utf-16-le")
        return bytes([event, len(data)]) + data
    body = b""
    for i, name in enumerate(channels):
        body += bytes([64]) + struct.pack("<H", i) + bytes([21, 0]) + text(203, name)
    for number, name in patterns:
        body += bytes([65]) + struct.pack("<H", number) + text(193, name)
    body += bytes([172, 1, 2, 3])       # the odd one: three bytes
    records = b"".join(struct.pack("<IHHIHHHH", start, 20480, 20480 + pattern, length, 500 - track, 0, 0, 0)
                       + bytes(60 - 20) for track, start, length, pattern in clips)
    size, prefix = len(records), b""
    while True:
        prefix += bytes([size & 127 | (128 if size > 127 else 0)])
        size >>= 7
        if not size:
            break
    body += bytes([99]) + struct.pack("<H", 0) + bytes([233]) + prefix + records
    for track in range(1, 501):
        body += bytes([238, 4]) + struct.pack("<I", track)
    return b"FLhd" + struct.pack("<IHHH", 6, 0, len(channels), 96) + b"FLdt" + struct.pack("<I", len(body)) + body


class FakeWindows(FLWindow):
    def __init__(self, clips=(), title="FL Studio 21"):
        self.clips = list(clips)            # (track, start, length, pattern)
        self.caption = title
        self.boxes, self.answers = [], []   # titles of FL's own boxes, and the buttons pressed
        self.source = None                  # the clip that was clicked last
        self.tool = "brush"
        self.muted = []                     # clips
        self.stuck = False                  # clips can't be dragged
        sys.modules["patterns"].on_clone = self._renumber
        self.menu, self.picked, self.asking = None, [], None
        self.sidechain = 0
        self.dialog = None                  # what an open file dialog does with the name
        self.at_row = 0                     # in the Tools menu, from the top
        self.tweaked = "Reverb - Size"      # what a new automation clip would move
        self.curves = {}                    # by channel, the file FL would save
        self.export = None                  # the switches of the export window
        self.remembered = {(16, 134)}       # which are on; FL keeps them
        self.exported = []
        self.ignore = False                 # FL doesn't react to menus
        self.mouse, self.hovers = None, 0   # the user's, resting on the playlist
        self.stuck_on = self.off = None     # the control the user's mouse rests on, if FL only tells about that
        self.saving = 0                     # hints FL uses to tell about its backup
        self.wrong = range(0)               # which hints are about something else
        self.pops_open = self.submenu = False   # it also opens a submenu of Tools
        self.in_front = ""                  # title of the plugin window in front
        self.own_menu = False               # that plugin has a menu of its own
        self._measure()

    # --- the project ---

    def _measure(self):
        sys.modules["transport"].length = max((s + n for _, s, n, _ in self.clips), default=0)

    def _renumber(self, number, by):
        self.clips = [(t, s, n, p + by if p >= number else p) for t, s, n, p in self.clips]

    def change(self, clips):
        old = self.clips

        def back():
            self.clips = old
            self._measure()
        self.clips = clips
        self._measure()
        sys.modules["general"].did(back)

    def project_title(self): return self.caption
    def command_line(self): return ""

    # --- windows ---

    def children(self, parent=None):
        all_ = [Child(FORM, "TEventEditForm", "Playlist - Arrangement", 100, 100, 1300, 700),
                Child(CORNER, "TWPControl", "", 200, 130, 100 + LEFT, 100 + TOP),
                Child(RACK, "TStepSeqForm", "Channel rack", 0, 0, 800, 300),
                Child(BUTTONS, "TVectorPanel", "", 0, 50, 800, 300),
                Child(LIMITER, "TPluginForm", self.in_front or "Fruity Limiter (Insert 2)", 0, 0, 640, 350),
                Child(PANEL, "TWPControlForm", "", 0, 50, 626, 350)]
        own = [Child(OWN_MENU, "TNewMenu", "", 300, 10, 539, 49)] if self.own_menu else []
        all_ += [*own, Child(MAIN_MENU, "TNewMenu", "", 0, 0, 293, 33)]
        rack = sys.modules["channels"]
        if rack.window is not None:
            title = rack.getChannelName(rack.window)
            all_ += [Child(EDITOR, "TPluginForm", title, 0, 0, 575, 482)]
        inside = {EDITOR: [Child(CURVE, "TMEnvEditor", "", 15, 106, 560, 342),
                           Child(STRIP, "TWPControl", "", 16, 323, 560, 342)], EXPORT: []}
        if parent in inside:
            return inside[parent]
        inside = {None: all_, FORM: [all_[1]], RACK: [all_[3], Child(RACK_TITLE, "TNewCaption", "Channel rack", 0, 0, 800, 26)], LIMITER: [*own, all_[5], Child(PLUGIN_TITLE, "TNewCaption", "", 0, 0, 640, 23)]}
        return inside[parent]

    def _at(self, x, y):
        """The playlist track (0 for the ruler) and tick under the pointer."""
        ui = sys.modules["ui"]
        tick = (ui.bar - 1) * BAR + round((x - LEFT) * self._per_pixel())
        return (0 if y < TOP else ui.track + (y - TOP) // ROW), tick

    def _per_pixel(self): return 8 * 2.0 ** -sys.modules["ui"].zoom

    def _under(self, x, y):
        track, tick = self._at(x, y)
        return next((c for c in self.clips if c[0] == track and c[1] <= tick < c[1] + c[2]), None)

    def pointer(self, hwnd): return self.mouse

    def under_mouse(self): return self.stuck_on

    @contextmanager
    def without_mouse(self, hwnd):
        self.off = hwnd
        try:
            yield
        finally:
            self.off = None

    def hover(self, hwnd, x, y):
        self.hovers += 1
        if self.stuck_on and self.off != self.stuck_on:
            sys.modules["ui"].hint = "Output min level: 0%"
            return
        if self.mouse and self.hovers % 3:      # Windows told FL about the mouse once more
            x, y = self.mouse
        if self.hovers > 20 and self.saving:
            self.saving -= 1
            sys.modules["ui"].hint = "Saving FX track %d of 127" % self.saving
            return
        if self.hovers in self.wrong:
            sys.modules["ui"].hint = "Track 13"
            return
        track, tick = self._at(x, y)
        clip = self._under(x, y) if x >= LEFT else None
        at = clip[1] if clip else tick
        hint = "%d:%02d:%02d" % (at // BAR + 1, at % BAR // 24 + 1, at % 24)
        if clip:
            hint += " for %d:%02d:%02d" % (clip[2] // BAR, clip[2] % BAR // 24, clip[2] % 24)
        sys.modules["ui"].hint = hint if x >= LEFT else sys.modules["playlist"].getTrackName(track)

    def click(self, hwnd, x, y): self.drag(hwnd, x, x, y)

    def drag(self, hwnd, x, to_x, y, shift="", to_y=None):
        if hwnd in (MAIN_MENU, RACK_TITLE, STRIP):
            self.menu, self.picked, self.at_row = {MAIN_MENU: "tools" if x > 100 else "file", RACK_TITLE: "filter",
                                                   STRIP: "curve"}[hwnd], [], 0
            return
        if hwnd == PLUGIN_TITLE:
            assert x < 20, "only the arrow opens the menu"
            self.menu, self.picked = "effect", []
            return
        if hwnd == BUTTONS:
            row = (y - 11) // 31
            if 0 <= row < len(sys.modules["channels"].names):
                sys.modules["channels"].selected = row
            return
        track, tick = self._at(to_x, y if to_y is None else to_y)
        if track == 0:
            if shift == "ctrl":
                if x == LEFT and to_x > x and sys.modules["ui"].bar > 1:
                    tick -= 8       # FL 21 does this at the left of the view
                chosen = (self._at(x, y)[1], tick)
                sys.modules["arrangement"].selected = chosen if chosen[0] < chosen[1] else (-1, -1)
            return
        under = self._under(x, y)
        if self.tool in ("mute", "slice"):
            if under:
                getattr(self, "_" + self.tool)(under, self._at(x, y)[1], y != to_y)
        elif under:
            self.source = under
            if x != to_x or to_y not in (None, y):
                self._drag_clip(under, x, tick - self._at(x, y)[1], track)
        else:
            assert self.tool == "pencil"
            pattern, length = (self.source[3], self.source[2]) if self.source else (
                sys.modules["patterns"].patternNumber(), BAR)
            self.change(self.clips + [(track, tick, length, pattern)])

    def _swap(self, old, *new): self.change([c for c in self.clips if c != old] + list(new))

    def _drag_clip(self, clip, x, by, to_track):
        """With the pencil: the edges trim, the rest moves, by the distance dragged."""
        if self.stuck:
            return
        track, start, length, pattern = clip
        view = (sys.modules["ui"].bar - 1) * BAR
        left, right = (round((t - view) / self._per_pixel()) + LEFT for t in (start, start + length))
        if x >= right - 2:
            self._swap(clip, (track, start, length + by, pattern))
        elif x <= left + 1:
            self._swap(clip, (track, start + by, length - by, pattern))
        else:
            assert x > left + 12, "this is the icon, which opens a menu"
            self._swap(clip, (to_track, start + by, length, pattern))

    def _slice(self, clip, at, down):
        assert down, "a cut is a stroke from top to bottom"
        track, start, length, pattern = clip
        self._swap(clip, (track, start, at - start, pattern), (track, at, start + length - at, pattern))

    def _mute(self, clip, at, down):
        self.muted = [c for c in self.muted if c != clip] if clip in self.muted else self.muted + [clip]
        self.change(self.clips)

    def right_click(self, hwnd, x, y):
        if hwnd == FORM:
            self.change([c for c in self.clips if c != self._under(x, y)])
        else:
            if hwnd == BUTTONS:
                self.drag(hwnd, x, x, y)        # selects the channel too
            self.menu, self.picked = {BUTTONS: "channel", PANEL: "sidechain"}[hwnd], []

    # --- menus ---

    def menu_open(self):
        ui = sys.modules["ui"]
        if ui.menu:
            ui.menu, self.picked = False, []
            self.menu = "playlist" if ui.focused == 2 else "its own" if self.own_menu else "effect"
        return self.menu is not None

    def menus_open(self):
        if self.menu == "tools" and self.pops_open:
            self.pops_open, self.submenu = False, True
        return self.menu_open() + self.submenu

    def press_menu(self, *keys):
        for key in keys:
            if self.submenu:
                assert key == self.ESCAPE, "this key goes to the wrong menu"
                self.submenu = False
            elif key == self.ESCAPE:
                self.menu = None
            elif self.menu in ("tools", "curve", "file"):
                getattr(self, "_" + self.menu)(key)
            elif self.menu == "channel" and key == ord("D"):
                self._pick([key])           # the only entry with a D
            elif key == self.ENTER:
                self._pick(self.picked)
            else:
                self.picked.append(key)

    def _pick(self, keys):
        menu, self.menu = self.menu, None
        if self.ignore:
            return
        rack, general = sys.modules["channels"], sys.modules["general"]
        names = list(rack.names)

        def restore():
            rack.names[:] = names
        if menu == "effect":
            assert keys == [self.HOME, self.DOWN]
            self.asking = self._delete_effect
        elif menu == "sidechain":
            assert keys[0] == self.HOME
            self.sidechain = len(keys) - 1
        elif menu == "playlist" and self.RIGHT not in keys:
            assert keys == [self.HOME] + [self.DOWN] * (len(keys) - 1)
            self.tool = {0: "pencil", 3: "mute", 5: "slice"}[len(keys) - 1]
        elif menu == "playlist":
            assert keys[:4] == [self.HOME, self.RIGHT, self.UP, self.RIGHT]
            start, end = sys.modules["arrangement"].selected
            if keys[4:] == [ord("I")]:
                self.change([(t, s + end - start if s >= start else s, n, p) for t, s, n, p in self.clips])
            else:       # Delete space, which has another place in each version
                assert keys[4:] == [self.UP] * {30: 8, 45: 14}[sys.modules["general"].getVersion()]
                self.change([(t, s - end + start if s >= end else s, n, p) for t, s, n, p in self.clips
                             if not start <= s < end])
        elif menu == "filter":
            assert keys == [self.HOME]
            rack.only = None
        elif keys == [ord("D")]:
            def delete():
                del rack.names[rack.selected]
                general.did(restore)
            self.asking = delete
        else:
            assert keys == [ord("C")] * 4
            rack.names.insert(rack.selected + 1, rack.names[rack.selected] + " #2")
            general.did(restore)

    # --- the Tools menu: two columns, like FL 2026 ---

    def menu_picture(self):
        width, light = 40, [bytes([200] * 160)] * (MENU_ROWS * 19 + 3)
        if 0 < self.at_row <= MENU_ROWS:        # the second column isn't at the left
            top = (self.at_row - 1) * 19 + 1
            light[top:top + 19] = [bytes([10] * 160)] * 19
        return Picture(width, len(light), b"".join(light))

    def _tools(self, key):
        if key == self.HOME:
            self.at_row = 1
        elif key == self.UP:
            self.at_row = MENU_ROWS + 5 if self.at_row < 2 else self.at_row - 1
        elif key == self.RIGHT:
            assert self.at_row == MENU_ROWS - 1, "this isn't Last tweaked"
        else:
            assert key == ord("A")
            self.menu = None
            if self.ignore:
                return
            start, end = sys.modules["arrangement"].selected
            channel = len(sys.modules["channels"].names)
            track = next(t for t in range(1, 99) if not any(
                c[0] == t and c[1] < end and start < c[1] + c[2] for c in self.clips))
            add_channel(self.tweaked, 5)
            self.curves[channel] = curve_file([Point(0, 0.5), Point((end - start) / 96, 0.5)])
            self.change(self.clips + [(track, start, end - start, 0)])

    def _curve(self, key):
        self.menu = None
        channel = sys.modules["channels"].window

        def save(path): path.write_bytes(self.curves[channel])

        def load(path):
            read_curve(path.read_bytes())       # FL ignores what it can't read
            self.curves[channel] = path.read_bytes() if not self.stuck else self.curves[channel]
        self.dialog = {ord("S"): save, ord("O"): load}[key]

    # --- exporting ---

    def _file(self, key):
        self.picked.append(key)
        if key == ord("W"):
            assert self.picked == [ord("E"), ord("W")]
            self.menu, self.dialog = None, self._open_export

    def _open_export(self, path): self.export = path

    asked = False       # FL shows a message during the export
    def form(self, kind):
        shown = self.export if kind == "TWAVRenderForm" else self.asked if kind == "TMsgForm" else None
        return EXPORT if shown else None

    def close_form(self, hwnd):
        if hwnd == QUESTION:
            self.boxes.pop(0)
        else:
            self.export = None

    def title(self, hwnd): return self.boxes[0] if self.boxes and hwnd == QUESTION else ""
    def question(self, title=""): return QUESTION if self.boxes and title in ("", self.boxes[0]) else None

    def press_button(self, hwnd, number, count):
        assert hwnd == QUESTION and count == 5
        self.answers.append(number)
        self.boxes.pop(0)
        return True

    def picture(self, hwnd):
        data = bytearray(433 * 611 * 4)
        for x, y in self.remembered:
            data[(y * 433 + x) * 4:(y * 433 + x) * 4 + 3] = bytes([230] * 3)
        return Picture(433, 611, bytes(data))

    def click_inside(self, hwnd, x, y):
        if (x, y) != (392, 587):
            if not self.stuck:
                self.remembered ^= {(x, y)}
            return
        song = bool(sys.modules["transport"].getLoopMode())
        self.export.write_bytes(b"sound")
        self.exported.append((self.export.name, song, sorted(self.remembered)))
        self.export = None

    def file_dialog(self): return self.dialog is not None
    def cancel_dialog(self): self.dialog = None

    def choose_file(self, path):
        done, self.dialog = self.dialog, None
        done(path)
        return True

    def _delete_effect(self):
        track, slot = sys.modules["mixer"].active
        chain = sys.modules["plugins"]._chains[track]
        gone = chain.pop(slot)
        sys.modules["general"].did(lambda: chain.__setitem__(slot, gone))

    def answer_ok(self):
        if self.asking is None:
            return False
        done, self.asking = self.asking, None
        done()
        return True

    def message(self): return None
