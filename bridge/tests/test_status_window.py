"""The status window, with made-up check results and no real FL Studio."""
import time
import tkinter as tk

import pytest

from fltune import status, status_window
from fltune.status import BAD, OK, WAIT, Check


class FakeChecker:
    def __init__(self, checks):
        self.checks, self.closed, self.runs = checks, False, 0

    def run(self):
        self.runs += 1
        if isinstance(self.checks, Exception):
            raise self.checks
        return self.checks

    def close(self):
        self.closed = True


@pytest.fixture
def root():
    try:
        window = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"no display: {exc}")
    window.withdraw()
    yield window
    try:
        window.destroy()
    except tk.TclError:
        pass        # the test closed it


def checks(*states):
    return [Check(f"Check {i}", s, "Detail", "Fix" if s == BAD else "", "help_port" if s == BAD else "")
            for i, s in enumerate(states)]


def pump(root, until):
    end = time.monotonic() + 5
    while not until() and time.monotonic() < end:
        root.update()
        time.sleep(0.01)
    assert until()


def test_shows_results_and_buttons(root, monkeypatch):
    opened = []
    monkeypatch.setattr(status_window.webbrowser, "open", opened.append)
    checker = FakeChecker(checks(OK, BAD, OK, WAIT, WAIT, WAIT, WAIT))
    window = status_window.StatusWindow(root, checker, dark=True)
    window.start()
    pump(root, lambda: window.summary["text"] == "1 thing to fix")
    assert [bool(r.button.grid_info()) for r in window.rows] == [False, True] + [False] * 5
    runs = checker.runs
    window.rows[1].button.invoke()
    assert opened == [status_window.LINKS["help_port"]]
    pump(root, lambda: checker.runs > runs)     # checks again right away
    window.close()
    assert checker.closed


def test_a_crashing_check_is_shown_and_not_fatal(root):
    checker = FakeChecker(RuntimeError("no MIDI"))
    window = status_window.StatusWindow(root, checker, dark=False)
    window.start()
    pump(root, lambda: window.summary["text"] == "Couldn't run the checks")
    checker.checks = checks(*[OK] * 7)
    window.watcher.check_now()
    pump(root, lambda: window.summary["text"] == "Ready to mix")
    window.close()


def test_install_error_is_explained(root, monkeypatch):
    shown = []
    monkeypatch.setattr(status_window.messagebox, "showerror", lambda *a, **k: shown.append(a[1]))

    def fail(folder):
        raise OSError("Open FL Studio once")
    monkeypatch.setattr(status, "install_script", fail)
    checker = FakeChecker(checks(*[OK] * 7))
    checker.client = type("Client", (), {"bridge_dir": None})()
    status_window.StatusWindow(root, checker, dark=False).act("install_script")
    assert shown == ["Open FL Studio once"]


def test_error_report_goes_to_the_clipboard(root, tmp_path):
    checker = FakeChecker(checks(*[OK] * 7))
    checker.client = type("Client", (), {"bridge_dir": tmp_path})()
    window = status_window.StatusWindow(root, checker, dark=False)
    window.show(checks(*[OK] * 7), "Ready")
    window.report_button.invoke()
    text = root.clipboard_get()
    assert text.startswith("FL Tune Support: ") and text.count(": ok") == 7
    assert window.report_button["text"] == "Copied"


def test_every_action_is_handled():
    import inspect
    import re
    used = set(re.findall(r'"((?:help|get|open|install|show)_\w+)"\)', inspect.getsource(status)))
    assert used and used <= set(status_window.LINKS) | {"open_loopmidi", "install_script", "show_plugins"}


def test_plugin_list_sorts_by_job_and_rescans(root, tmp_path):
    from fltune.plugin_library import PluginLibrary
    from tests.fake_plugin_database import add_plugin
    add_plugin(tmp_path, "RX 12 De-click", vendor="iZotope")
    add_plugin(tmp_path, "Sytrus", kind="Generators", folder="Fruity")
    checker = FakeChecker(checks(*[OK] * 7))
    checker.library = PluginLibrary(tmp_path)
    window = status_window.StatusWindow(root, checker, dark=True)
    shown = status_window.PluginList(window, checker.library)

    def rows(parent=""):
        return {shown.tree.item(i, "text"): rows(i) for i in shown.tree.get_children(parent)}
    assert rows() == {"Effects (1)": {"Click removal (1)": {"RX 12 De-click": {}}},
                      "Instruments (1)": {"Synthesizer (1)": {"Sytrus": {}}}}
    add_plugin(tmp_path, "Zzz Unknown")
    shown.rescan()
    assert rows()["Effects (2)"]["Not sorted (1)"] == {"Zzz Unknown": {}}
