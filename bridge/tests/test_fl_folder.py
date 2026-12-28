"""Finding FL Studio's folder, and installing the script there."""
from pathlib import Path

import pytest

from fltune import fl_folder, status


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("USERPROFILE", str(tmp_path / "home"))
    return tmp_path


def has_settings(path: Path) -> Path:
    (path / "Settings").mkdir(parents=True)
    return path


def test_the_folder_chosen_in_fl_comes_first(home):
    moved = has_settings(home / "D" / "FL Studio")
    has_settings(home / "home" / "Documents" / "Image-Line" / "FL Studio")
    assert fl_folder.user_data(lambda: home / "D", lambda: None) == moved


def test_documents_moved_to_onedrive(home):
    cloud = has_settings(home / "OneDrive" / "Documents" / "Image-Line" / "FL Studio")
    assert fl_folder.user_data(lambda: None, lambda: home / "OneDrive" / "Documents") == cloud


def test_a_chosen_folder_without_settings_is_passed_over(home):
    usual = has_settings(home / "home" / "Documents" / "Image-Line" / "FL Studio")
    assert fl_folder.user_data(lambda: home / "old", lambda: None) == usual


def test_nothing_there_yet_gives_the_likely_place(home):
    assert fl_folder.user_data(lambda: None, lambda: home / "Docs") == home / "Docs" / "Image-Line" / "FL Studio"


def test_the_installed_script_knows_its_folder(tmp_path):
    folder = tmp_path / "Schöne 'Musik'" / "Hardware" / "FLTune Support"
    folder.parent.mkdir(parents=True)
    status.install_script(folder)
    text = (folder / status.SCRIPT_NAME).read_text(encoding="utf-8")
    line = next(line for line in text.splitlines() if line.startswith("INSTALLED_IN"))
    found: dict = {}
    exec(line, found)
    assert found["INSTALLED_IN"] == str(folder) and line.isascii()
    compile(text, "script", "exec")
