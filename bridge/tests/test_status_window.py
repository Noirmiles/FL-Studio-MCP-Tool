"""The status window, with made-up check results and no real FL Studio."""
import time
import tkinter as tk

import pytest

from app import status, status_window
from app.status import BAD, OK, WAIT, Check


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
    checker = FakeChecker(checks(OK, BAD, OK, WAIT, WAIT, WAIT))
    window = status_window.StatusWindow(root, checker, dark=True)
    window.start()
    pump(root, lambda: window.summary["text"] == "1 thing to fix")
    assert [bool(r.button.grid_info()) for r in window.rows] == [False, True] + [False] * 4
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
    checker.checks = checks(*[OK] * 6)
    window.watcher.check_now()
    pump(root, lambda: window.summary["text"] == "Ready to mix")
    window.close()


def test_install_error_is_explained(root, monkeypatch):
    shown = []
    monkeypatch.setattr(status_window.messagebox, "showerror", lambda *a, **k: shown.append(a[1]))

    def fail(folder):
        raise OSError("Open FL Studio once")
    monkeypatch.setattr(status, "install_script", fail)
    checker = FakeChecker(checks(*[OK] * 6))
    checker.client = type("Client", (), {"bridge_dir": None})()
    status_window.StatusWindow(root, checker, dark=False).act("install_script")
    assert shown == ["Open FL Studio once"]


def test_every_action_is_handled():
    import inspect
    import re
    used = set(re.findall(r'"((?:help|get|open|install)_\w+)"\)', inspect.getsource(status)))
    assert used and used <= set(status_window.LINKS) | {"open_loopmidi", "install_script"}
