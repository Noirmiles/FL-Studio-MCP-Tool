"""The setup checks behind the status window."""
import os
import sys

import pytest

from fltune import setup_command, status
from fltune.fl_client import FLClientError
from fltune.status import BAD, OK, WAIT, Checker
from tests.fake_plugin_database import add_plugin

LATEST = status.script_version(status.bundled_script())
ALL = {"loopmidi.exe": 1, "fl64.exe": 2, "fltune-mcp.exe": 3}


class FakeClient:
    def __init__(self, bridge_dir, port="FLTune-Midi", reply=None, over_midi=False):
        self.bridge_dir, self.port, self.over_midi = bridge_dir, port, over_midi
        self.reply = {"script_version": LATEST} if reply is None else reply
        self.asked = self.closed = 0

    def wake_port(self):
        return self.port

    def get_info(self):
        self.asked += 1
        if isinstance(self.reply, Exception):
            raise self.reply
        return self.reply

    def close(self):
        self.closed += 1


class FakeSystem:
    def __init__(self, running=ALL, major=26, loopmidi=True):
        self.running, self.major, self.has_loopmidi = running, major, loopmidi

    def processes(self):
        return self.running

    def fl_major(self, pid):
        return self.major

    def loopmidi_exe(self):
        return "loopMIDI.exe" if self.has_loopmidi else None


@pytest.fixture
def folder(tmp_path):
    path = tmp_path / "Settings" / "Hardware" / "FLTune Support"
    path.parent.mkdir(parents=True)
    add_plugin(tmp_path / "Presets" / "Plugin database", "RX 12 De-click")
    status.install_script(path)
    return path


def run(folder, client=None, **system):
    client = client or FakeClient(folder)
    return Checker(client, FakeSystem(**system)).run()


def without(*names):
    return {k: v for k, v in ALL.items() if k not in names}


def test_everything_ready(folder):
    checks = run(folder)
    assert [c.state for c in checks] == [OK, OK, OK, OK, WAIT, OK, WAIT, OK]
    assert checks[3].detail == "FL Studio 2026 is answering"
    assert checks[4].detail == "Not needed for FL Studio 2026"
    assert status.summary(checks) == "Ready to mix"


def test_no_ai_app_is_not_a_fault(folder):
    checks = run(folder, running=without("fltune-mcp.exe"))
    assert (checks[7].state, checks[7].action) == (WAIT, "help_ai")
    assert status.summary(checks) == "Ready. Now open your AI app."


@pytest.mark.parametrize("installed, action", [(True, "open_loopmidi"), (False, "get_loopmidi")])
def test_loopmidi_not_running_is_one_problem(folder, installed, action):
    client = FakeClient(folder, port=None)
    checks = run(folder, client, running=without("loopmidi.exe"), loopmidi=installed)
    assert checks[0].action == action
    assert [c.state for c in checks[1:4]] == [WAIT, OK, WAIT]
    assert status.summary(checks) == "1 thing to fix"
    assert client.asked == 0 and client.closed == 1


def test_missing_port(folder):
    checks = run(folder, FakeClient(folder, port=None))
    assert (checks[1].state, checks[1].action) == (BAD, "help_port")
    assert checks[3].detail == "FL Studio 2026 is open, waiting for the port"


def test_script_missing_old_then_installed(tmp_path):
    folder = tmp_path / "Hardware" / "FLTune Support"
    client = FakeClient(folder)
    assert run(folder, client)[2].button == "Install"
    folder.mkdir(parents=True)
    (folder / status.SCRIPT_NAME).write_text("SCRIPT_VERSION = 1\n")
    assert run(folder, client)[2].button == "Update"
    assert client.asked == 0
    status.install_script(folder)
    assert run(folder, client)[2].state == OK


def test_install_needs_fl_studio_to_have_run(tmp_path):
    with pytest.raises(OSError, match="Open FL Studio once"):
        status.install_script(tmp_path / "nowhere" / "FLTune Support")


def test_fl_studio_closed(folder):
    client = FakeClient(folder)
    checks = run(folder, client, running=without("fl64.exe"))
    assert checks[3].detail.startswith("Not open")
    assert client.asked == 0 and client.closed == 1


@pytest.mark.parametrize("reply", [{"script_version": LATEST - 1}, FLClientError("unknown op: get_info")])
def test_fl_studio_still_running_the_old_script(folder, reply):
    check = run(folder, FakeClient(folder, reply=reply))[3]
    assert check.state == BAD and check.detail.startswith("Restart FL Studio 2026")


def test_not_answering(folder):
    client = FakeClient(folder, reply=FLClientError("Timed out"))
    new = run(folder, client)
    assert (new[3].state, new[3].action, new[4].state) == (BAD, "help_fl", WAIT)
    old = run(folder, client, major=21)
    assert old[3].detail == "FL Studio 21 is open, but not answering"
    assert (old[4].state, old[4].action) == (BAD, "help_fl21")


def test_fl_21_answering(folder):
    checks = run(folder, FakeClient(folder, over_midi=True), major=21)
    assert [c.state for c in checks] == [OK] * 6 + [WAIT, OK]


def test_names():
    assert [status.fl_name(v) for v in (20, 21, 24, 25, 26, None)] == [
        "FL Studio 20", "FL Studio 21", "FL Studio 2024", "FL Studio 2025",
        "FL Studio 2026", "FL Studio"]


@pytest.mark.skipif(sys.platform != "win32", reason="Windows only")
def test_windows_lookups():
    assert os.getpid() in status._processes().values() or len(status._processes()) > 5
    assert status.process_path(os.getpid()).lower().endswith(".exe")
    assert status.file_major(os.path.expandvars(r"%SystemRoot%\System32\notepad.exe")) >= 6
    assert status.file_major(__file__) is None


def test_plugins_are_counted_and_a_missing_list_is_not_a_fault(folder):
    row = run(folder)[5]
    assert (row.state, row.detail, row.action) == (OK, "1 effect, 0 instruments", "show_plugins")
    list_dir = folder.parents[2] / "Presets" / "Plugin database"
    list_dir.rename(folder / "moved")
    row = run(folder)[5]
    assert (row.state, row.action) == (WAIT, "")


# --- installing by itself ---

def test_the_script_is_installed_when_missing_or_older(folder):
    script = folder / status.SCRIPT_NAME
    assert not status.update_script(folder)
    script.unlink()
    assert status.update_script(folder) and status.script_version(script) == LATEST
    script.write_text(f"SCRIPT_VERSION = {LATEST - 1}\n")
    assert status.update_script(folder) and status.script_version(script) == LATEST


def test_a_newer_script_is_left_alone(folder):
    script = folder / status.SCRIPT_NAME
    script.write_text(f"SCRIPT_VERSION = {LATEST + 1}\n")
    assert not status.update_script(folder)
    assert status.script_version(script) == LATEST + 1


def test_nothing_is_created_before_fl_studio_ran_once(tmp_path):
    with pytest.raises(OSError, match="Open FL Studio once"):
        status.update_script(tmp_path / "Hardware" / "FLTune Support")
    assert not list(tmp_path.iterdir())


def test_the_server_counts_under_either_name(folder):
    for exe in status.SERVER_EXES:
        assert run(folder, running={**without("fltune-mcp.exe"), exe: 3})[-1].state == OK


# --- the setup command ---

def test_setup_installs_the_script_and_a_working_shortcut(folder, tmp_path, monkeypatch, capsys):
    (folder / status.SCRIPT_NAME).unlink()
    menu, env = tmp_path / "Start $menu's", tmp_path / "env"
    menu.mkdir()
    (env / "Scripts").mkdir(parents=True)
    exe = env / "Scripts" / "fltune-status.exe"
    exe.touch()
    monkeypatch.setattr(setup_command.sys, "prefix", str(env))
    assert setup_command.run(folder, menu) == 0
    assert (folder / status.SCRIPT_NAME).is_file() and (menu / setup_command.SHORTCUT).is_file()
    assert "Added 'FL Tune Support'" in capsys.readouterr().out


def test_setup_says_what_to_do_without_fl_studio(tmp_path, capsys):
    assert setup_command.run(tmp_path / "Hardware" / "FLTune Support", tmp_path) == 1
    assert "Open FL Studio once" in capsys.readouterr().err


def test_no_shortcut_into_the_uv_cache(tmp_path):
    for parts, found in ((("uv", "cache", "archive-v0", "abc"), False), (("uv", "tools", "fl"), True)):
        exe = tmp_path.joinpath(*parts, "Scripts", "fltune-status.exe")
        exe.parent.mkdir(parents=True)
        exe.touch()
        assert (setup_command.status_exe(tmp_path.joinpath(*parts)) == exe) == found
