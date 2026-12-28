"""Keep tests away from a real FL Studio: with loopMIDI running, a test could
otherwise change the open project.

On a Mac, the tests of Windows' own functions are left out. The tools that click in FL's
menus are tested there too, with simulated windows, although the server refuses them."""
import sys

import pytest

from fltune import mac

ON_WINDOWS = sys.platform == "win32"
collect_ignore = [] if ON_WINDOWS else ["test_audio_capture.py", "test_status_window.py"]
_WINDOWS_TESTS = {
    "test_missing_port_fails_fast_and_recovers", "test_cleaning_up_waits_for_fl_to_let_go",
    "test_the_real_window_search_runs", "test_fl_comes_forward_and_goes_back",
    "test_a_window_the_user_switched_to_is_left_alone", "test_fl_stays_if_it_was_in_front_or_is_closed",
    "test_the_project_fl_was_started_with", "test_setup_installs_the_script_and_a_working_shortcut",
}


def pytest_collection_modifyitems(items):
    for item in items:
        if not ON_WINDOWS and item.originalname in _WINDOWS_TESTS:
            item.add_marker(pytest.mark.skip(reason="tests Windows' own functions"))
        if sys.platform not in ("win32", "darwin") and item.originalname == "test_server_over_stdio_without_the_desktop_app":
            item.add_marker(pytest.mark.skip(reason="the server runs where FL Studio does"))


@pytest.fixture(autouse=True)
def no_real_midi(monkeypatch, request):
    if request.node.originalname == "test_real_coremidi":
        return
    from fltune import fl_client
    midi = fl_client._get_midi()        # the Mac has its own
    monkeypatch.setattr(midi, "get_output_names", lambda: [])
    monkeypatch.setattr(midi, "get_input_names", lambda: [])


@pytest.fixture(autouse=True)
def no_private_notes(monkeypatch, tmp_path_factory):
    monkeypatch.setenv("FLTUNE_NOTES_DIR", str(tmp_path_factory.getbasetemp() / "no notes"))


@pytest.fixture(autouse=not ON_WINDOWS)
def simulated_windows(monkeypatch, request):
    if request.module.__name__.endswith("test_mac"):
        return
    monkeypatch.setattr(mac, "WINDOWS", True)       # what the tools ask; the windows themselves are fakes
    monkeypatch.setattr(mac, "WINDOWS_ONLY", frozenset())
    from fltune import fl_menus, piano_roll, plugin_adder
    for module, name in ((fl_menus, "FLWindow"), (piano_roll, "RollWindow"), (plugin_adder, "PickerWindow")):
        real = getattr(module, name)        # kept for its key codes
        monkeypatch.setattr(module, name, type(name, (mac.NoWindow, real), {"__init__": lambda self: None}))
