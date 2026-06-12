"""Fake FL Studio MIDI Scripting modules for testing dispatch logic.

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
        self._track_pan = {i: 0.5 for i in range(126)}
        self._muted: set[int] = set()
        self._soloed: set[int] = set()
        self._routes: dict[tuple[int, int], float] = {(3, 0): 1.0, (1, 0): 1.0, (2, 0): 1.0}

    def trackCount(self): return self._track_count
    def trackNumber(self): return self._focused
    def getTrackName(self, idx): return self._track_names.get(idx, f"Track {idx}")
    def getTrackVolume(self, idx): return self._track_volume.get(idx, 0.78)
    def getTrackPan(self, idx): return self._track_pan.get(idx, 0.5)
    def isTrackMuted(self, idx): return idx in self._muted
    def isTrackSolo(self, idx): return idx in self._soloed
    def getRouteSendActive(self, src, dst): return 1 if (src, dst) in self._routes else 0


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
        # Param state: (track, slot, param_index) → value
        self._param_state: dict[tuple[int, int, int], float] = {
            (0, 9, 0): 0.0,
        }

    def getPluginName(self, track, slot, useFL=0):
        return self._chains.get(track, {}).get(slot, ("", 0))[0]

    def getParamCount(self, track, slot):
        return self._chains.get(track, {}).get(slot, ("", 0))[1]

    # ---- param read / write ----
    def setParamValue(self, value, paramIndex, track, slot):
        """Locked FL 2025 signature: (value, paramIndex, track, slot)."""
        self._param_state[(track, slot, paramIndex)] = float(value)

    def getParamValue(self, paramIndex, track, slot):
        return self._param_state.get((track, slot, paramIndex), 0.0)

    def getParamValueString(self, paramIndex, track, slot):
        v = self._param_state.get((track, slot, paramIndex), 0.0)
        # Seeded discrete plugin at (0, 9, 0) — split at 0.5.
        if (track, slot, paramIndex) == (0, 9, 0):
            return "HARD" if v < 0.5 else "SOFT"
        return ""


class FakeGeneral:
    def getTempo(self): return 140.0


class FakeTransport:
    def __init__(self): self._playing = False
    def isPlaying(self): return 1 if self._playing else 0


def install_fakes():
    """Install fake modules in sys.modules so device_fltune can import them."""
    import sys
    sys.modules["mixer"] = FakeMixer()
    sys.modules["plugins"] = FakePlugins()
    sys.modules["general"] = FakeGeneral()
    sys.modules["transport"] = FakeTransport()
    # device_fltune.py also imports 'ui' at the top
    class _UI: pass
    sys.modules["ui"] = _UI()


def uninstall_fakes():
    import sys
    for name in ("mixer", "plugins", "general", "transport", "ui"):
        sys.modules.pop(name, None)
