import pytest

from fltune import project_file
from tests.fake_fl_windows import project_file as build


def test_clips_names_and_channels():
    p = project_file.parse(build([(2, 384, 768, 5)], ["Kick", "Bass"], [(5, "Hook")]))
    clip, = p.arrangement.clips
    assert (clip.track, clip.start, clip.length, clip.pattern, clip.channel) == (2, 384, 768, 5, None)
    assert p.channels == {0: "Kick", 1: "Bass"} and p.patterns == {5: "Hook"} and p.ppq == 96


@pytest.mark.parametrize("data", [b"", b"not a project", build([(1, 0, 384, 1)])[:-5]])
def test_other_files_are_refused(data):
    with pytest.raises(project_file.ProjectFileError):
        project_file.parse(data)


@pytest.mark.parametrize("title, name", [
    ("My Song.flp - FL Studio 21", "My Song.flp"), ("FL Studio 2026", None), ("", None)])
def test_file_name(title, name):
    assert project_file.file_name(title) == name


def test_the_project_fl_was_started_with():
    found = project_file.opened_with(r'"C:\FL\FL64.exe" "D:\My Songs\a.flp"')
    assert [p.name for p in found] == ["a.flp"]
    assert project_file.opened_with(r'"C:\FL\FL64.exe"') == []


def test_locate_takes_the_newest(tmp_path):
    import os
    for i, folder in enumerate(("new", "old")):
        (tmp_path / folder).mkdir()
        (tmp_path / folder / "a.flp").write_bytes(b"")
        os.utime(tmp_path / folder / "a.flp", (1000 - i, 1000 - i))
    assert [p.parent.name for p in project_file.locate("A.flp", tmp_path, [])] == ["new", "old"]
