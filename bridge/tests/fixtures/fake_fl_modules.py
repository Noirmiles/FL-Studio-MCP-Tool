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
        }

    def getPluginName(self, track, slot, useFL=0):
        return self._chains.get(track, {}).get(slot, ("", 0))[0]

    def getParamCount(self, track, slot):
        return self._chains.get(track, {}).get(slot, ("", 0))[1]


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
