"""Adding plugins, against the real FL script with a fake FL and picker."""
import importlib.util
import sys
from pathlib import Path

import pytest

from fltune import plugin_adder
from fltune.fl_client import FLClient, FLClientError
from fltune.plugin_adder import TEMP_FOLDER, PluginAddError, PluginAdder
from fltune.plugin_library import EFFECT, INSTRUMENT, PluginLibrary
from tests.fake_fl_filesystem import FakeFLFilesystem
from tests.fake_plugin_database import FakePicker, add_plugin
from tests.fixtures.fake_fl_modules import install_fakes, uninstall_fakes


@pytest.fixture
def fl():
    install_fakes()
    path = Path(__file__).parent.parent / "fltune" / "fl" / "device_fltune.py"
    spec = importlib.util.spec_from_file_location("device_fltune", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    yield mod
    uninstall_fakes()


@pytest.fixture
def setup(fl, tmp_path):
    database, bridge = tmp_path / "db", tmp_path / "bridge"
    bridge.mkdir()
    add_plugin(database, "Fruity Parametric EQ", folder="Fruity")
    add_plugin(database, "Fruity Parametric EQ 2", folder="Fruity", favorite=True)
    add_plugin(database, "FLEX", kind="Generators", folder="Fruity")
    window = FakePicker(database)
    with FakeFLFilesystem(bridge, lambda req: fl._dispatch(req)):
        client = FLClient(bridge_dir=bridge, timeout_s=2.0)
        yield PluginAdder(client, database, window, load_timeout_s=0.6, pace=0.05), PluginLibrary(database), window


def chain(track):
    return {s: p[0] for s, p in sys.modules["plugins"]._chains.get(track, {}).items()}


def leftovers(library):
    return list(library.database.rglob(TEMP_FOLDER))


def test_adds_the_exact_plugin_even_if_a_similar_one_is_the_favorite(setup):
    adder, library, _ = setup
    added = adder.add_effect(library.get("Fruity Parametric EQ", EFFECT), 5)
    assert (added.plugin_name, added.track, added.slot) == ("Fruity Parametric EQ", 5, 0)
    assert chain(5) == {0: "Fruity Parametric EQ"}
    assert leftovers(library) == []


def test_uses_the_next_free_slot(setup):
    adder, library, _ = setup
    assert adder.add_effect(library.get("Fruity Parametric EQ", EFFECT), 3).slot == 1


def test_adds_an_instrument(setup):
    adder, library, _ = setup
    added = adder.add_instrument(library.get("FLEX", INSTRUMENT))
    assert (added.plugin_name, added.channel) == ("FLEX", 2)
    assert leftovers(library) == []


def test_a_second_instrument_settles_on_its_numbered_name(setup, monkeypatch):
    adder, library, window = setup
    window.after_enter = lambda: window.load("Generator", "Generator", False)
    real, asked = adder._client.get_channels, []

    def settling():
        asked.append(1)
        if len(asked) == 4:
            sys.modules["channels"].names[2] = "FLEX   #2"
            sys.modules["plugins"]._channel_plugins[2] = "FLEX"
        return real()
    monkeypatch.setattr(adder._client, "get_channels", settling)
    monkeypatch.setattr(plugin_adder, "SETTLE_S", 100)      # 5 s at this pace
    adder._load_timeout = 5
    assert adder.add_instrument(library.get("FLEX", INSTRUMENT)).plugin_name == "FLEX"


def test_wrong_instrument_is_reported(setup):
    adder, library, window = setup
    window.after_enter = lambda: window.load("FL Keys", "FL Keys", False)
    with pytest.raises(PluginAddError, match="added FL Keys to the channel rack instead of FLEX. Delete channel 3"):
        adder.add_instrument(library.get("FLEX", INSTRUMENT))


def test_waits_for_the_mixer_to_get_the_focus(setup):
    adder, library, _ = setup
    sys.modules["ui"].steals_focus = 3
    assert adder.add_effect(library.get("Fruity Parametric EQ", EFFECT), 5).track == 5


def test_gives_up_when_the_mixer_never_gets_the_focus(setup):
    adder, library, _ = setup
    sys.modules["ui"].steals_focus = 999
    with pytest.raises(PluginAddError, match="Nothing was added"):
        adder.add_effect(library.get("Fruity Parametric EQ", EFFECT), 5)
    assert chain(5) == {} and leftovers(library) == []


def test_full_track_is_refused(setup):
    adder, library, _ = setup
    sys.modules["plugins"]._chains[5] = {s: ("X", 1) for s in range(10)}
    with pytest.raises(PluginAddError, match="already has 10"):
        adder.add_effect(library.get("Fruity Parametric EQ", EFFECT), 5)


def test_a_waiting_message_or_open_picker_is_reported(setup):
    adder, library, window = setup
    eq = library.get("Fruity Parametric EQ", EFFECT)
    window.waiting_message = "Warning"
    with pytest.raises(PluginAddError, match="showing a message \\(Warning\\)"):
        adder.add_effect(eq, 5)
    window.waiting_message = None
    window.active = "FL Studio"
    sys.modules["ui"].picker = 1
    with pytest.raises(PluginAddError, match="already open"):
        adder.add_effect(eq, 5)
    assert chain(5) == {}


def test_nothing_added(setup):
    adder, library, window = setup
    window.after_enter = lambda: None
    with pytest.raises(PluginAddError, match="Nothing was changed"):
        adder.add_effect(library.get("Fruity Parametric EQ", EFFECT), 5)
    with pytest.raises(PluginAddError, match="Nothing was changed"):
        adder.add_instrument(library.get("FLEX", INSTRUMENT))
    assert leftovers(library) == []


@pytest.mark.parametrize("kind, name", [(EFFECT, "Fruity Parametric EQ"), (INSTRUMENT, "FLEX")])
def test_a_plugin_fl_ignored_once_is_added_the_second_time(setup, kind, name):
    adder, library, window = setup
    tries = []

    def ignored_once():
        tries.append(1)
        if len(tries) == 2:
            window.load(name, name + "  ", kind == EFFECT)
    window.after_enter = ignored_once
    add = (lambda p: adder.add_effect(p, 5)) if kind == EFFECT else adder.add_instrument
    assert add(library.get(name, kind)).plugin_name == name
    assert len(tries) == 2 and leftovers(library) == []


def test_no_second_try_while_fl_is_busy_or_shows_a_message(setup, monkeypatch):
    adder, library, window = setup
    tries = []
    window.after_enter = lambda: tries.append(1)
    monkeypatch.setattr(adder, "_load_timeout", 0.1)
    real, plugin = adder._client.get_all_plugins, library.get("Fruity Parametric EQ", EFFECT)

    def busy():
        if tries:
            raise FLClientError("Timed out")
        return real()
    monkeypatch.setattr(adder._client, "get_all_plugins", busy)
    with pytest.raises(PluginAddError):
        adder.add_effect(plugin, 5)
    assert len(tries) == 1
    monkeypatch.setattr(adder._client, "get_all_plugins", real)

    def message():
        tries.append(1)
        window.waiting_message = "Warning"
    window.after_enter = message
    with pytest.raises(PluginAddError, match="Warning"):
        adder.add_effect(plugin, 5)
    assert len(tries) == 2


def test_wrong_plugin_is_switched_off_and_reported(setup):
    adder, library, window = setup
    window.after_enter = lambda: window.load("Fruity Limiter", "Fruity Limiter", True)
    with pytest.raises(PluginAddError, match="added Fruity Limiter on track 5 slot 1 instead.*switched off"):
        adder.add_effect(library.get("Fruity Parametric EQ", EFFECT), 5)
    assert sys.modules["mixer"].getPluginMuteState(5, 0) == 0


def test_wrong_track_is_switched_off_and_reported(setup):
    adder, library, window = setup

    def lands_on_7():
        sys.modules["mixer"]._focused = 7
        window.load("Fruity Parametric EQ", "Fruity Parametric EQ  ", True)
    window.after_enter = lands_on_7
    with pytest.raises(PluginAddError, match="on track 7 slot 1 instead"):
        adder.add_effect(library.get("Fruity Parametric EQ", EFFECT), 5)


def test_a_plugin_that_will_not_load(setup):
    adder, library, window = setup

    def fails():
        window.load("Fruity Wrapper", "Fruity Parametric EQ  ", True)
        window.waiting_message = "Warning"
    window.after_enter = fails
    with pytest.raises(PluginAddError, match="couldn't finish loading.*track 5 slot 1"):
        adder.add_effect(library.get("Fruity Parametric EQ", EFFECT), 5)


def test_a_slow_plugin_is_waited_for(setup, monkeypatch):
    adder, library, window = setup
    window.after_enter = lambda: window.load("Fruity Wrapper", "Fruity Parametric EQ  ", True)
    real, asked = adder._client.get_all_plugins, []

    def slow():
        asked.append(1)
        if len(asked) == 3:
            raise FLClientError("Timed out")        # FL is busy loading
        if len(asked) == 5:
            sys.modules["plugins"]._chains[5][0] = ("Fruity Parametric EQ", 4)
        return real()
    monkeypatch.setattr(adder._client, "get_all_plugins", slow)
    assert adder.add_effect(library.get("Fruity Parametric EQ", EFFECT), 5).slot == 0


def test_cleaning_up_leaves_other_files_alone(tmp_path):
    folder = tmp_path / TEMP_FOLDER
    folder.mkdir()
    (folder / "Old  .fst").write_text("left by a crash")
    (folder / "notes.txt").write_text("someone else's")
    plugin_adder.clean_up(folder)
    assert [p.name for p in folder.iterdir()] == ["notes.txt"]
    plugin_adder.clean_up(tmp_path / "missing")


def test_cleaning_up_waits_for_fl_to_let_go(tmp_path):
    path = tmp_path / TEMP_FOLDER / "Plugin  .fst"
    path.parent.mkdir()
    path.write_text("x")
    with path.open():               # Windows won't delete an open file
        plugin_adder.clean_up(path.parent, wait_s=0.1)      # gives up without raising
        assert path.exists()
    plugin_adder.clean_up(path.parent)
    assert not path.parent.exists()


def test_a_held_file_does_not_hide_a_successful_add(setup, monkeypatch):
    adder, library, _ = setup
    real = Path.unlink

    def unlink(self, missing_ok=False):
        # Only the plugin file: the fake FL has to delete its requests, or it
        # answers the same one forever.
        if self.suffix == ".fst":
            raise PermissionError("in use")
        real(self, missing_ok=missing_ok)

    monkeypatch.setattr(Path, "unlink", unlink)
    monkeypatch.setattr(plugin_adder.clean_up, "__defaults__", (0.05,))
    assert adder.add_effect(library.get("Fruity Parametric EQ", EFFECT), 5).slot == 0


def test_the_real_window_search_runs():
    window = plugin_adder.PickerWindow()
    assert window.is_open() in (True, False)
    window.message()


def test_what_the_user_types_meanwhile_does_not_spoil_the_search(setup):
    adder, library, window = setup
    window.stray = "wwwwww"         # walking in a game
    assert adder.add_effect(library.get("Fruity Parametric EQ", EFFECT), 5).slot == 0


@pytest.mark.skipif(sys.platform != "win32", reason="needs Windows")
def test_the_picker_loses_the_keyboard_and_stray_letters(monkeypatch):
    window, did = plugin_adder.PickerWindow(), []
    monkeypatch.setattr(window, "_find", lambda name: 7)

    class User32:
        GetWindowThreadProcessId = staticmethod(lambda hwnd, _: 70)
        AttachThreadInput = staticmethod(lambda ours, theirs, on: did.append(("join", theirs, on)) or True)
        SetFocus = staticmethod(lambda hwnd: did.append(("focus", hwnd)))
        PostMessageW = staticmethod(lambda hwnd, message, key, _: did.append((hwnd, message, key)))
    window._user32 = User32
    window.start_clean()
    assert did[:3] == [("join", 70, True), ("focus", None), ("join", 70, False)]
    assert len(did) > 20 and set(did[3:]) == {(7, 0x102, 8)}


def test_vfx_plugins_come_inside_patcher(setup):
    adder, library, window = setup
    add_plugin(library.database, "VFX Envelope")
    window.after_enter = lambda: window.load("Patcher", "Patcher", True)
    added = adder.add_effect(library.get("VFX Envelope", EFFECT), 5)
    assert (added.plugin_name, added.track, added.slot) == ("Patcher", 5, 0)


def test_the_users_window_comes_back(setup):
    adder, library, window = setup
    adder.add_effect(library.get("Fruity Parametric EQ", EFFECT), 5)
    assert window.active == "AI app"


@pytest.fixture
def windows(monkeypatch):
    """The real PickerWindow, with windows 1 (AI app), 2 (FL) and 3 (browser)."""
    window, state = plugin_adder.PickerWindow(), {"front": 1, "main": 2}
    monkeypatch.setattr(window, "_find", lambda name: state["main"])
    monkeypatch.setattr(window, "_is_fl", lambda hwnd: hwnd == 2)
    monkeypatch.setattr(window, "_activate", lambda hwnd: state.update(front=hwnd))

    class User32:
        GetForegroundWindow = staticmethod(lambda: state["front"])
    window._user32 = User32
    return window, state


def test_fl_comes_forward_and_goes_back(windows):
    window, state = windows
    with window.in_front():
        assert state["front"] == 2
    assert state["front"] == 1


def test_a_window_the_user_switched_to_is_left_alone(windows):
    window, state = windows
    with window.in_front():
        state["front"] = 3
    assert state["front"] == 3


def test_fl_stays_if_it_was_in_front_or_is_closed(windows):
    window, state = windows
    state["front"] = 2
    with window.in_front():
        pass
    assert state["front"] == 2
    state.update(front=1, main=None)
    with window.in_front():
        assert state["front"] == 1
