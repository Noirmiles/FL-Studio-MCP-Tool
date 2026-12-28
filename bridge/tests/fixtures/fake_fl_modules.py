"""Fake FL Studio MIDI Scripting modules for testing dispatch logic.

Names, ranges and toggle behaviour follow Image-Line's published API stubs
(https://il-group.github.io/FL-Studio-API-Stubs/). Check there before adding
a function: a fake FL doesn't have hides a script that can't work.

We can't import the real `mixer` / `plugins` / `general` / `transport`
modules outside FL Studio, so tests inject these fakes into sys.modules
before importing device_fltune.
"""
import math


def _fader(volume, mode):
    """Roughly FL's fader: 0.8 is 0 dB, and the bottom is -infinity."""
    if not mode:
        return volume
    return 50 * math.log10(volume / 0.8) if volume > 0 else -math.inf


class FakeMixer:
    def __init__(self):
        self._track_count = 126
        self._focused = 3
        self._track_names = {0: "Master", 1: "Kick", 2: "Bass", 3: "Vocals"}
        self._track_volume = {i: 0.78 for i in range(126)}
        self._track_pan = {i: 0.0 for i in range(126)}  # -1.0 left .. 1.0 right
        self._muted: set[int] = set()
        self._effects_off: set[tuple[int, int]] = set()
        self._soloed: set[int] = set()
        self._routes: dict[tuple[int, int], float] = {(3, 0): 1.0, (1, 0): 1.0, (2, 0): 1.0}
        # Per-route send levels (only meaningful when the route is active).
        self._route_send_levels: dict[tuple[int, int], float] = {}

        self.peaks: dict[int, float] = {}

    def getTrackPeaks(self, track, mode): return self.peaks.get(track, 0.0) * (1 if mode else 0.5)
    def trackCount(self): return self._track_count
    active = None
    def focusEditor(self, track, slot): self.active = (track, slot)
    def getActiveEffectIndex(self): return self.active
    def trackNumber(self): return self._focused
    def setTrackNumber(self, track): self._focused = track

    def getTrackPluginId(self, track, slot): return (track * 64 + slot) << 16

    def getEventIDValueString(self, event, value):
        """Only the equalizer's frequency has a display here: 10 Hz to 16 kHz."""
        return "%dHz" % round(10 + 15990 * (value / 65536) ** 3.481) if 0x1FD8 <= event & 0xFFFF < 0x1FDB else ""

    # stereo image and the switch for all effects: (setting, track) -> value
    def _image(self, what, track): return self.__dict__.setdefault("image", {}).get((what, track), what == "slots")

    def _set_image(self, what, track, value):
        self._image(what, track)
        self.image[what, track] = value

    def getTrackStereoSep(self, track): return float(self._image("stereo", track))

    def setTrackStereoSep(self, track, value):
        assert -1 <= value <= 1, value
        self._set_image("stereo", track, value)

    def isTrackSwapChannels(self, track): return int(self._image("swap", track))
    def swapTrackChannels(self, track, value): self._set_image("swap", track, value)
    def isTrackRevPolarity(self, track): return int(self._image("invert", track))
    def revTrackPolarity(self, track, value): self._set_image("invert", track, value)
    def isTrackSlotsEnabled(self, track): return int(self._image("slots", track))
    def enableTrackSlots(self, track, value): self._set_image("slots", track, value)

    # recording: armed track -> the file it records to. FL names it when it is armed.
    def _armed(self): return self.__dict__.setdefault("armed", {})
    def isTrackArmed(self, track): return int(track in self._armed())
    def armTrack(self, track):
        """Toggles, matching real FL API."""
        if self._armed().pop(track, None) is None:
            self.armed[track] = "%s/Take_Insert %d.wav" % (self.__dict__.get("recorded", "C:/Recorded"), track)
    def getTrackRecordingFileName(self, track): return self._armed().get(track, "")

    # Effect slots: despite the name, state 1 means the effect is ON.
    def getPluginMuteState(self, track, slot): return 0 if (track, slot) in self._effects_off else 1

    def setPluginMuteState(self, track, slot, state):
        (self._effects_off.discard if state else self._effects_off.add)((track, slot))

    tempo = 140000.0
    def getTrackName(self, idx): return self._track_names.get(idx, f"Track {idx}")
    def setTrackName(self, idx, name): self._track_names[idx] = name
    def getTrackColor(self, idx): return self.__dict__.setdefault("colors", {}).get(idx, 0x565148 - (1 << 24))
    def setTrackColor(self, idx, color): self.__dict__.setdefault("colors", {})[idx] = color
    def getTrackVolume(self, idx, mode=0): return _fader(self._track_volume.get(idx, 0.78), mode)
    def getTrackPan(self, idx): return self._track_pan.get(idx, 0.0)
    mute_lag = 0        # reads that still say "not muted" after muting (FL 21 does this)

    def isTrackMuted(self, idx):
        if idx in self._muted and self._mute_reads_left > 0:
            self._mute_reads_left -= 1
            return False
        return idx in self._muted
    def isTrackSolo(self, idx): return idx in self._soloed
    def getRouteSendActive(self, src, dst): return 1 if (src, dst) in self._routes else 0

    # --- Mixer write APIs (Phase 3, Task 5) -----------------------------
    def setTrackVolume(self, track, value):
        self._track_volume[track] = float(value)

    def setTrackPan(self, track, value):
        assert -1.0 <= value <= 1.0, value
        self._track_pan[track] = float(value)

    def getCurrentTempo(self, asInt=False):
        return self.tempo   # FL 2026 (API 45) answers in thousandths of a BPM

    _mute_reads_left = 0

    def muteTrack(self, track, value=-1):
        """1 mutes, 0 unmutes, -1 toggles, matching real FL API."""
        if value == -1:
            value = track not in self._muted
        if value:
            self._muted.add(track)
            self._mute_reads_left = self.mute_lag
        else:
            self._muted.discard(track)

    def soloTrack(self, track):
        """Toggles solo, matching real FL API."""
        if track in self._soloed:
            self._soloed.discard(track)
        else:
            self._soloed.add(track)

    def setRouteTo(self, src, dst, value, updateUI=False):
        """value=True creates the route at FL's default level."""
        if value:
            self._routes.setdefault((src, dst), 1.0)
            self._route_send_levels.setdefault((src, dst), 0.8)
        else:
            self._routes.pop((src, dst), None)
            self._route_send_levels.pop((src, dst), None)

    def afterRoutingChanged(self):
        pass

    def setRouteToLevel(self, src, dst, level):
        if (src, dst) not in self._routes:
            raise RuntimeError("no such route")
        self._route_send_levels[(src, dst)] = float(level)

    def getRouteToLevel(self, src, dst):
        if (src, dst) not in self._routes:
            raise RuntimeError("no such route")
        return self._route_send_levels.get((src, dst), 0.8)


class FakePlugins:
    def __init__(self):
        self._chains: dict[int, dict[int, tuple[str, int]]] = {
            3: {0: ("Pro-Q 3", 24), 2: ("bx_glue", 12)},
            0: {0: ("Pro-L 2", 18)},
            # Track 0, slot 9 hosts a "Spreader-like" enum plugin used by
            # the step_param tests: 2 discrete states split at 0.5.
            #   value <  0.5 → "HARD"
            #   value >= 0.5 → "SOFT"
            9: ("FakeSpreader", 1),
        }
        # Add the Spreader to track 0 so (0, 9, 0) is valid.
        self._chains.setdefault(0, {})[9] = ("FakeSpreader", 1)
        # Names shown on the slots, where they differ; plugins on channels.
        self._shown: dict[tuple[int, int], str] = {}
        self._channel_plugins: list[str] = []
        # Names for params tests care about; the rest read "Param N".
        self._param_names: dict[tuple[int, int, int], str] = {}
        # Optional display override: (track, slot, param_index) -> fn(value) -> str
        self._displays: dict = {}
        # Param state: (track, slot, param_index) → value
        self._param_state: dict[tuple[int, int, int], float] = {
            (0, 9, 0): 0.0,
        }

    def getPluginName(self, track, slot=-1, userName=0):
        if slot == -1:
            return self._channel_plugins[track]
        if userName and (track, slot) in self._shown:
            return self._shown[track, slot]
        return self._chains.get(track, {}).get(slot, ("", 0))[0]

    channel_params = 6      # how many controls each instrument has

    def getParamCount(self, track, slot):
        if slot == -1:
            return self.channel_params if self._channel_plugins[track] else 0
        return self._chains.get(track, {}).get(slot, ("", 0))[1]

    def getParamName(self, paramIndex, track, slot):
        return self._param_names.get((track, slot, paramIndex), "Param %d" % paramIndex)

    # Presets: (track, slot) -> names; the first is loaded
    def _presets(self, track, slot): return self.__dict__.setdefault("presets", {}).get((track, slot), [])
    def getPresetCount(self, track, slot): return len(self._presets(track, slot))

    def _turn(self, track, slot, by):
        import sys
        names = self._presets(track, slot)
        old = list(names)
        names[:] = names[by:] + names[:by]
        sys.modules["general"].did(lambda: names.__setitem__(slice(None), old))

    def nextPreset(self, track, slot): self._turn(track, slot, 1)
    def prevPreset(self, track, slot): self._turn(track, slot, -1)

    def getName(self, track, slot, kind, index=0):
        assert kind == 6, "only the preset's name is simulated"
        return (self._presets(track, slot) or [""])[index]

    # ---- param read / write ----
    def setParamValue(self, value, paramIndex, track, slot):
        """Locked FL 2025 signature: (value, paramIndex, track, slot)."""
        self._param_state[(track, slot, paramIndex)] = float(value)

    def getParamValue(self, paramIndex, track, slot):
        return self._param_state.get((track, slot, paramIndex), 0.0)

    def getParamValueString(self, paramIndex, track, slot):
        v = self._param_state.get((track, slot, paramIndex), 0.0)
        fn = self._displays.get((track, slot, paramIndex))
        if fn is not None:
            return fn(v)
        # Seeded discrete plugin at (0, 9, 0) — split at 0.5.
        if (track, slot, paramIndex) == (0, 9, 0):
            return "HARD" if v < 0.5 else "SOFT"
        return ""


class FakeGeneral:
    def __init__(self):
        self.changed, self.level, self.steps = 0, 1, 0      # undo position and list length
        self.undo = []      # how to take back each change

    def getVersion(self): return 40
    def getProjectTitle(self): return "My Song"
    def getChangedFlag(self): return self.changed
    def getUndoLevelHint(self): return "%d/%d" % (self.level, self.steps)
    def getUndoHistoryPos(self): return self.steps
    def undoUp(self):
        if self.level > self.steps:
            return
        self.undo[self.steps - self.level]()
        self.level += 1
    def undoDown(self): self.level = max(1, self.level - 1)      # what was undone isn't put back here

    def did(self, restore):
        """Something was changed that FL can undo."""
        self.steps += 2 - self.level
        self.level, self.changed = 1, 1
        self.undo[self.steps - 1:] = [restore]
    def getRecPPQ(self): return 96
    signature = (4, 4)
    def getRecPPB(self): return 96 * 4 * self.signature[0] // self.signature[1]
    def setNumerator(self, value): self.signature = (value, self.signature[1])
    def setDenominator(self, value): self.signature = (self.signature[0], value)

    def processRECEvent(self, event, value, flags):
        """The tempo, swing, an effect's on/off light (REC_Plug_Mute) and mix, and the tracks' EQ."""
        import sys
        fl_mixer = sys.modules["mixer"]
        if event == 0x40000005:
            fl_mixer.tempo = float(value)
            return value
        low = event & 0xFFFF
        if event == 0x40000001 or low == 0x1F01 or 0x1FD0 <= low < 0x1FE3:
            knobs = self.__dict__.setdefault("knobs", {})
            if flags & 1:
                knobs[event] = value
            start = 12800 if low == 0x1F01 else 33145 if 0x1FD8 <= low < 0x1FDB else 17500 if low >= 0x1FE0 else 0
            return knobs.get(event, start)
        if event & 0xFFFF != 0x1F00 or event < 0x20000000:
            return 0
        track, slot = divmod((event - 0x20001F00) >> 16, 64)
        if flags & 1:
            (fl_mixer._effects_off.discard if value else fl_mixer._effects_off.add)((track, slot))
        return 0 if (track, slot) in fl_mixer._effects_off else 1


class FakeTransport:
    def __init__(self):
        self._playing = False
        self._recording = False
        self.position = 0.0

    def getSongPos(self, mode=-1): return self.position
    def setSongPos(self, position, mode): self.position = position
    loop_mode = 0       # 1 is song mode
    def getLoopMode(self): return self.loop_mode
    def setLoopMode(self): self.loop_mode ^= 1      # it toggles
    length = 0
    def getSongLength(self, mode): return self.length
    def isPlaying(self): return 1 if self._playing else 0
    def isRecording(self): return 1 if self._recording else 0

    def globalTransport(self, command, value):
        import sys
        ui = sys.modules["ui"]
        if command == 110:
            ui.metronome = not ui.metronome
        elif command == 115:
            ui.count_in = not ui.count_in
        else:
            assert command == 90, "only the piano roll's menu is simulated"
            ui.menu = True

    speed = 1.0
    def setPlaybackSpeed(self, speed): self.speed = speed
    on_record = on_play = staticmethod(lambda: None)        # FL's windows

    # --- Transport write APIs (Phase 3, Task 5) -------------------------
    def start(self):
        """Toggles play/pause, matching real FL API."""
        self._playing = not self._playing
        self.on_play()
    def stop(self): self._playing = False
    def record(self):
        """Toggles record-arm, matching real FL API."""
        self._recording = not self._recording
        if self._recording:
            self.on_record()


class FakeChannels:
    def __init__(self):
        self.names = []
        self.muted = set()

        self.volume, self.pan, self.target = {}, {}, {}
        self.solo = set()
        self.grid = set()       # (pattern, channel, step)

    def getChannelVolume(self, index, mode=0): return _fader(self.volume.get(index, 0.78125), mode)
    def setChannelVolume(self, index, volume, pickupMode=0): self.volume[index] = volume
    def getChannelPan(self, index): return self.pan.get(index, 0.0)
    def setChannelPan(self, index, pan, pickupMode=0): self.pan[index] = pan
    def isChannelSolo(self, index): return index in self.solo
    def soloChannel(self, index): self.solo ^= {index}
    def getTargetFxTrack(self, index): return self.target.get(index, 0)
    def setTargetFxTrack(self, index, track): self.target[index] = track

    def _step(self, index, position):
        import sys
        return sys.modules["patterns"].number, index, position

    def getGridBit(self, index, position): return self._step(index, position) in self.grid

    def setGridBit(self, index, position, value):
        (self.grid.add if value else self.grid.discard)(self._step(index, position))

    # Details of steps: (pattern, channel, step, which) -> value. Steps that are off read -1.
    def getCurrentStepParam(self, index, step, which):
        if not self.getGridBit(index, step):
            return -1
        normal = {0: 60, 1: 100, 3: 120, 4: 64}.get(which, 0)
        return self.__dict__.setdefault("details", {}).get((*self._step(index, step), which), normal)

    def setStepParameterByIndex(self, index, pattern, step, which, value):
        self.__dict__.setdefault("details", {})[pattern, index, step, which] = value

    def getChannelPitch(self, index, mode):
        return 2 if mode == 2 else self.__dict__.setdefault("pitch", {}).get(index, 0)

    def setChannelPitch(self, index, value, mode):
        assert mode == 1, "cents"
        self.__dict__.setdefault("pitch", {})[index] = value

    def midiNoteOn(self, index, note, velocity):
        self.__dict__.setdefault("played", []).append((index, note, velocity))

    selected = 0
    def selectOneChannel(self, index): self.selected = index
    def isChannelSelected(self, index): return index == self.selected
    def showEditor(self, index, on): pass

    # Audio (4) and automation (5) clips. FL shows only one kind after adding one.
    def getChannelType(self, index): return self._kinds().get(self._shown()[index], 0)
    def _kinds(self): return self.__dict__.setdefault("kinds", {})
    only = None
    def _shown(self): return [i for i in range(len(self.names)) if self.only in (None, self._kinds().get(i, 0))]
    window = None       # the channel whose window is open
    def showCSForm(self, index, on): self.window = index if on else None
    def getRecEventId(self, index): return index

    def channelCount(self, globalCount=False): return len(self.names if globalCount else self._shown())
    def getChannelName(self, index): return self.names[self._shown()[index]]
    def setChannelName(self, index, name): self.names[index] = name
    def getChannelColor(self, index): return 0x5C656A
    def isChannelMuted(self, index): return index in self.muted

    def muteChannel(self, index, value=-1):
        on = index not in self.muted if value == -1 else value
        (self.muted.add if on else self.muted.discard)(index)


class FakePatterns:
    def __init__(self): self.number, self.names, self.colors = 1, {}, {}
    def patternNumber(self): return self.number
    def patternMax(self): return max(self.names, default=1)
    def isPatternDefault(self, index): return index not in self.names
    def getPatternLength(self, index): return self.__dict__.setdefault("lengths", {}).get(index, 16)
    def setPatternLength(self, index, steps): self.__dict__.setdefault("lengths", {})[index] = steps     # not undoable
    def getChannelLoopStyle(self, index, channel): return self.__dict__.setdefault("loops", {}).get((index, channel), 0)
    def setChannelLoop(self, channel, steps): self.__dict__.setdefault("loops", {})[self.number, channel] = steps

    def clearPattern(self, index):
        import sys
        grid = sys.modules["channels"].grid
        old = {s for s in grid if s[0] == index}
        grid -= old
        sys.modules["general"].did(lambda: grid.update(old))
    def getPatternName(self, index): return self.names.get(index, "Pattern %d" % index)
    def setPatternName(self, index, name): self.names[index] = name
    def getPatternColor(self, index): return self.colors.get(index, 0x485156)
    def setPatternColor(self, index, color): self.colors[index] = color

    def on_clone(self, number, by): pass        # the playlist's clips follow

    def clonePattern(self, index):
        """The copy goes right after it, and later patterns move up."""
        import sys
        old = dict(self.names)
        self.names = {n + (n > index): name for n, name in old.items()}
        self.names[index + 1] = old[index] + " #2"
        self.on_clone(index + 1, 1)

        def back():
            self.names = old
            self.on_clone(index + 2, -1)
        sys.modules["general"].did(back)

    def jumpToPattern(self, index):
        assert index >= 1, "this crashes FL"
        self.number = index


class FakeUI:
    """Window 0 is the mixer."""
    def __init__(self):
        self.focused = None
        self.picker = None      # None, or 0 for instruments and 1 for effects
        self.steals_focus = 0   # how many times another window takes the focus back

    bar, track, zoom = 1, 1, 0      # the playlist's view
    def showWindow(self, window): self.shown = window
    def setHintMsg(self, text): self.hint = text
    def getVersion(self): return "Producer Edition v21.2.3 [build 4004]"
    def horZoom(self, by): self.zoom += by

    def scrollWindow(self, window, value, across):
        if across:
            self.bar = value
        else:
            self.track = max(1, value - 3)

    def setFocused(self, window):
        self.focused = window
        if self.steals_focus:
            self.steals_focus -= 1
            self.focused = None

    def getFocused(self, window): return self.focused == window
    # the piano roll: opening the channel it already shows closes it
    channel, menu, hint, first_tool = None, False, "", "Semi-algorithmic riff creator"
    def openEventEditor(self, event, mode): self.channel = None if self.channel == event else event
    def getVisible(self, window): return self.channel is not None
    def getHintMsg(self): return self.hint
    metronome = count_in = False
    def isMetronomeEnabled(self): return int(self.metronome)
    def isPrecountEnabled(self): return int(self.count_in)
    def showPicker(self, x, category): self.picker = category


class FakePlaylist:
    def __init__(self): self.names, self.colors, self.muted, self.solo = {}, {}, set(), set()
    def getTrackName(self, index): return self.names.get(index, "Track %d" % index)
    def setTrackName(self, index, name): self.names[index] = name
    def getTrackColor(self, index): return self.colors.get(index, 0x2D2D2D)
    def setTrackColor(self, index, color): self.colors[index] = color
    def isTrackMuted(self, index): return index in self.muted
    def isTrackSolo(self, index): return index in self.solo
    def muteTrack(self, index): self.muted ^= {index}
    def soloTrack(self, index): self.solo ^= {index}


class FakeArrangement:
    def __init__(self): self.selected, self.markers = (-1, -1), {}

    def getMarkerName(self, index):
        names = [self.markers[at] for at in sorted(self.markers)]
        return names[index] if index < len(names) else ""

    def jumpToMarker(self, delta, select):
        import sys
        places = sorted(self.markers)
        song = sys.modules["transport"]
        here = max((i for i, at in enumerate(places) if at <= song.getSongPos(2)), default=-1)
        song.setSongPos(places[(here + delta) % len(places)], 2)

    def addAutoTimeMarker(self, at, name):
        import sys
        if at in self.markers:
            return
        self.markers[at] = name
        sys.modules["general"].did(lambda: self.markers.pop(at))

    def selectionSet(self, start, end): self.selected = (start, end)
    def selectionStart(self): return self.selected[0]
    def selectionEnd(self): return self.selected[1]


class FakeDevice:
    """The MIDI output linked to the script's input."""
    def __init__(self):
        self.assigned = True
        self.sent = []
        self.on_send = self.sent.append

    def isAssigned(self): return 1 if self.assigned else 0
    def midiOutSysex(self, message): self.on_send(bytes(message))


def install_fakes():
    """Install fake modules in sys.modules so device_fltune can import them."""
    import sys
    sys.modules["mixer"] = FakeMixer()
    sys.modules["plugins"] = FakePlugins()
    sys.modules["general"] = FakeGeneral()
    sys.modules["transport"] = FakeTransport()
    sys.modules["device"] = FakeDevice()
    sys.modules["ui"] = FakeUI()
    sys.modules["channels"] = FakeChannels()
    sys.modules["patterns"] = FakePatterns()
    sys.modules["playlist"] = FakePlaylist()
    sys.modules["arrangement"] = FakeArrangement()
    for name in ("Kick", "Clap"):
        sys.modules["channels"].names.append(name)
        sys.modules["plugins"]._channel_plugins.append("")


def uninstall_fakes():
    import sys
    for name in ("mixer", "plugins", "general", "transport", "ui", "device", "channels", "patterns",
                 "playlist", "arrangement"):
        sys.modules.pop(name, None)
