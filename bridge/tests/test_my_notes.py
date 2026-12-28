"""The user's own notes are searched together with the bundled ones."""
import os
import zipfile
from pathlib import Path

import pytest

from fltune import mix_notes, my_notes
from tests.test_mcp_server import call, fl  # noqa: F401


@pytest.fixture
def folder(tmp_path, monkeypatch):
    monkeypatch.setenv("FLTUNE_NOTES_DIR", str(tmp_path))
    return tmp_path


def test_my_notes_are_found_and_marked(folder):
    (folder / "artists").mkdir()
    (folder / "artists" / "a.md").write_text("# Zorblax\n\n## Vocal chain\nTape first.\n\n## Sources\nzorblax link", encoding="utf-8")
    found = mix_notes.search("zorblax vocal chain")
    assert found[0] == {"source": "my notes/artists/a.md", "heading": "Zorblax: Vocal chain", "text": "Tape first."}
    assert not any("Sources" in f["heading"] for f in found)
    assert not mix_notes.search("mix bus")[0]["source"].startswith("my notes/")


def test_a_quick_note_without_headings_counts_and_edits_are_noticed(folder):
    note = folder / "idea.txt"
    note.write_text("quibblefuzz on the snare", encoding="utf-8")
    assert mix_notes.search("quibblefuzz")[0]["heading"] == "idea"
    note.write_text("wobblegrit on the snare", encoding="utf-8")
    os.utime(note, ns=(1, 1))
    assert mix_notes.search("quibblefuzz") == [] and mix_notes.search("wobblegrit")


def test_other_files_and_a_missing_folder_do_no_harm(folder, monkeypatch):
    (folder / "x.wav").write_bytes(b"flumptious")
    (folder / "bad.md").write_bytes(b"\xfa\xfb flumptious")
    assert [f["source"] for f in mix_notes.search("flumptious")] == ["my notes/bad.md"]
    monkeypatch.setenv("FLTUNE_NOTES_DIR", str(folder / "missing"))
    assert mix_notes.search("flumptious") == [] and mix_notes.search("mix bus")


def test_default_place_is_documents(monkeypatch, tmp_path):
    monkeypatch.delenv("FLTUNE_NOTES_DIR")
    monkeypatch.setattr(my_notes.fl_folder, "documents", lambda: tmp_path)
    assert my_notes.my_folder() == tmp_path / "FL Tune Support notes"


def test_importing_a_vault(folder, tmp_path_factory):
    vault = tmp_path_factory.mktemp("vault")
    (vault / ".obsidian").mkdir()
    (vault / ".obsidian" / "x.md").write_text("hiddenword")
    (vault / "deep").mkdir()
    (vault / "deep" / "n.html").write_text("<style>zz</style><h2>Glorp &amp; space</h2><p>Long <b>halls</b></p>")
    with zipfile.ZipFile(vault / "w.docx", "w") as z:
        z.writestr("word/document.xml", '<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t>Snorkle bass</w:t></w:r></w:p>'
                                        '<w:p><w:r><w:t xml:space="preserve">Drive </w:t></w:r><w:r><w:t>it</w:t></w:r></w:p>')
    (vault / "broken.docx").write_bytes(b"no")
    (vault / "p.pdf").write_bytes(b"x")
    my_notes.add(f'"{vault}"')
    my_notes.add(str(vault))
    assert my_notes.imported() == [vault.resolve()]
    assert mix_notes.search("glorp")[0] == {"source": f"my notes/{vault.name}/deep/n.html", "heading": "n: Glorp & space", "text": "Long  halls"}
    assert mix_notes.search("snorkle")[0]["text"] == "Drive it" and mix_notes.search("hiddenword") == []
    assert my_notes.count() == (3, 1, 0) and my_notes.overview()[1]["cannot_read"] == {".pdf": 1}
    my_notes.remove(str(vault.resolve()))
    assert mix_notes.search("glorp") == [] and (vault / "w.docx").exists()


def test_long_notes_are_found_in_the_middle(folder):
    (folder / "long.txt").write_text("\n\n".join(["plain words here " * 20] * 20 + ["the snazzlewump trick"] + ["more " * 60] * 20))
    found = mix_notes.search("snazzlewump")
    assert len(found) == 1 and "snazzlewump" in found[0]["text"] and " of " in found[0]["heading"]


def test_too_much_is_refused(folder, tmp_path_factory):
    empty = tmp_path_factory.mktemp("empty")
    for place, why in ((Path.home(), "much more"), (Path(Path.home().anchor), "much more"), ("notes", "whole path"),
                       ("//server/share", "network"), (empty, "no notes"), (empty / "x", "nothing at")):
        with pytest.raises(my_notes.NotesError, match=why):
            my_notes.add(str(place))
    assert my_notes.imported() == []


def test_the_tool(call, folder, tmp_path_factory):  # noqa: F811
    vault = tmp_path_factory.mktemp("research")
    (vault / "a.md").write_text("# Dub\n## Chords\nfrizzlestab")
    assert call("import_research", folder=str(vault), action="add")["places"][1]["sections"] == 1
    assert call("search_mix_notes", query="frizzlestab")["results"][0]["heading"] == "Dub: Chords"
    call("allow_changes", allowed=False)
    assert len(call("import_research", folder=str(vault.resolve()), action="remove")["places"]) == 1
    assert "Pass the folder" in call.error("import_research", action="add")
