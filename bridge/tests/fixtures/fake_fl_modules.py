"""Fake FL Studio MIDI Scripting modules for testing dispatch logic.

Names, ranges and toggle behaviour follow Image-Line's published API stubs
(https://il-group.github.io/FL-Studio-API-Stubs/). Check there before adding
a function: a fake FL doesn't have hides a script that can't work.

We can't import the real `mixer` / `plugins` / `general` / `transport`
modules outside FL Studio, so tests inject these fakes into sys.modules
before importing device_fltune.
"""


class FakeMixer:
    def __init__(self):
        self._track_count = 126
        self._focused = 3
        self._track_names = {0: "Master", 1: "Kick", 2: "Bass", 3: "Vocals"}
        self._track_volume = {i: 0.78 for i in range(126)}
        self._track_pan = {i: 0.0 for i in range(126)}  # -1.0 left .. 1.0 right
        self._muted: set[int] = set()
        self._soloed: set[int] = set()
        self._routes: dict[tuple[int, int], float] = {(3, 0): 1.0, (1, 0): 1.0, (2, 0): 1.0}
        # Per-route send levels (only meaningful when the route is active).
        self._route_send_levels: dict[tuple[int, int], float] = {}

    def trackCount(self): return self._track_count
    def trackNumber(self): return self._focused
    def getTrackName(self, idx): return self._track_names.get(idx, f"Track {idx}")
    def getTrackVolume(self, idx): return self._track_volume.get(idx, 0.78)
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
        return 140000.0   # FL 2026 (API 45) answers in thousandths of a BPM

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
        # Names for params tests care about; the rest read "Param N".
        self._param_names: dict[tuple[int, int, int], str] = {}
        # Optional display override: (track, slot, param_index) -> fn(value) -> str
        self._displays: dict = {}
        # Param state: (track, slot, param_index) → value
        self._param_state: dict[tuple[int, int, int], float] = {
            (0, 9, 0): 0.0,
        }

    def getPluginName(self, track, slot, useFL=0):
        return self._chains.get(track, {}).get(slot, ("", 0))[0]

    def getParamCount(self, track, slot):
        return self._chains.get(track, {}).get(slot, ("", 0))[1]

    def getParamName(self, paramIndex, track, slot):
        return self._param_names.get((track, slot, paramIndex), "Param %d" % paramIndex)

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
    def getVersion(self): return 40


class FakeTransport:
    def __init__(self):
        self._playing = False
        self._recording = False
    def isPlaying(self): return 1 if self._playing else 0
    def isRecording(self): return 1 if self._recording else 0

    # --- Transport write APIs (Phase 3, Task 5) -------------------------
    def start(self):
        """Toggles play/pause, matching real FL API."""
        self._playing = not self._playing
    def stop(self): self._playing = False
    def record(self):
        """Toggles record-arm, matching real FL API."""
        self._recording = not self._recording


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
    # device_fltune.py also imports 'ui' at the top
    class _UI: pass
    sys.modules["ui"] = _UI()


def uninstall_fakes():
    import sys
    for name in ("mixer", "plugins", "general", "transport", "ui", "device"):
        sys.modules.pop(name, None)
