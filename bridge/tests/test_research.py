"""The set format for research, and the go-to plugins that come from it."""
import json
from pathlib import Path

import pytest

from fltune import go_to, my_notes, plugin_library, research
from fltune.mix_notes import DATA_DIR, search
from fltune.plugin_library import EFFECT, INSTRUMENT, PluginLibrary
from tests.fake_plugin_database import add_plugin
from tests.test_mcp_server import call, fl, studio  # noqa: F401

NOTE = """# Testname

Topic: artist
Also known as: The Tester
Genres: hyperpop, trap
Checked: 2026-12-27

## Summary
Loud and bright.

## Go-to plugins
- Compressor: 1176, CLA-2A (peaks first (always), then level)
- **EQ**: FabFilter Pro-Q 3
- Vocal reverb: Valhalla Room, Unknown Verb

## Avoid
- Limiter: L2 (too dull here)

## Settings
| Sound | Job | Setting | Start at |
|---|---|---|---|
| Lead vocal | Reverb | Decay | 1.8 s |

## Sources
- A talk, https://example.com/talk
"""


@pytest.fixture
def notes(tmp_path, monkeypatch):
    folder = tmp_path / "my notes"
    folder.mkdir()
    monkeypatch.setenv("FLTUNE_NOTES_DIR", str(folder))
    return folder


@pytest.fixture
def library(tmp_path):
    base = tmp_path / "plugins"
    for name in ("Fruity Parametric EQ 2", "Fruity Limiter", "Fruity Compressor", "Fruity Reeverb 2", "Maximus"):
        add_plugin(base, name, folder="Fruity")
    add_plugin(base, "FLEX", kind="Generators", folder="Fruity")
    return PluginLibrary(base)


def add(library, *names, **kwargs):
    for name in names:
        add_plugin(library.database, name, **kwargs)
    library.rescan()


def chosen(library, job, kind=EFFECT):
    return [c["plugin"] for c in go_to.short_list(library, kind)[job]]


# --- which plugin to reach for ---

def test_it_starts_with_what_comes_with_fl(library, notes):
    assert chosen(library, "EQ") == ["Fruity Parametric EQ 2"]
    assert chosen(library, "compressor") == ["Fruity Limiter", "Fruity Compressor"]
    assert chosen(library, "synthesizer", INSTRUMENT) == ["FLEX"]
    assert "click removal" not in go_to.short_list(library)     # nothing to offer


def test_installed_plugins_come_first_and_one_from_fl_stays(library, notes):
    add(library, "Pro-Q 4", "SSLEQ Stereo", "SSLEQ Mono", "REQ 6 Stereo", "RCompressor Stereo", "CLA-76 Stereo", "CLA-2A Stereo")
    assert chosen(library, "EQ") == ["Pro-Q 4", "SSLEQ Stereo", "Fruity Parametric EQ 2"]
    assert chosen(library, "compressor") == ["CLA-76 Stereo", "CLA-2A Stereo", "Fruity Limiter"]


def test_the_users_research_comes_before_everything(library, notes):
    add(library, "Pro-Q 4", "CLA-76 Stereo", "RCompressor Stereo", "CLA-2A Stereo", "ValhallaRoom", "L2 Stereo", "Pro-L 2")
    assert chosen(library, "limiter") == ["Pro-L 2", "L2 Stereo", "Fruity Limiter"]
    (notes / "one.md").write_text(NOTE.replace("1176, CLA-2A", "RComp, 1176"), encoding="utf-8")
    best = go_to.short_list(library)
    assert [c["plugin"] for c in best["compressor"]] == ["RCompressor Stereo", "CLA-76 Stereo", "Fruity Limiter"]
    assert best["compressor"][0]["why"] == "your research (one.md): peaks first (always), then level"
    assert best["EQ"][0]["plugin"] == "Pro-Q 4"                 # another version of what it names
    assert best["reverb"][0]["plugin"] == "ValhallaRoom"
    assert [c["plugin"] for c in best["limiter"]] == ["Pro-L 2", "Fruity Limiter", "Maximus"]       # L2 is to be avoided
    (notes / "one.md").unlink()
    assert chosen(library, "compressor")[0] == "CLA-76 Stereo"  # changes count at once


def test_what_most_notes_choose_wins(library, notes):
    add(library, "CLA-76 Stereo", "CLA-2A Stereo")
    for i, line in enumerate(("CLA-76", "CLA-2A", "CLA-2A, CLA-76")):
        (notes / f"{i}.md").write_text(f"# N{i}\n\n## Go-to plugins\n- Compressor: {line}\n", encoding="utf-8")
    assert chosen(library, "compressor")[:2] == ["CLA-2A Stereo", "CLA-76 Stereo"]


def test_older_notes_in_any_shape_count_a_little(library, notes):
    add(library, "CLA-76 Stereo", "RCompressor Stereo")
    (notes / "old.txt").write_text("They put a Renaissance Compressor on everything.", encoding="utf-8")
    best = go_to.short_list(library)["compressor"]
    assert best[0] == {"plugin": "RCompressor Stereo", "why": "your research mentions Waves Renaissance Compressor"}


@pytest.mark.parametrize("written, found", [
    ("FabFilter Pro-Q 3", "Pro-Q 4"), ("1176", "CLA-76 Stereo"), ("Waves L2 Ultramaximizer", "L2 Stereo"), ("soothe", "soothe2"),
    ("Reeverb 2", "Fruity Reeverb 2"), ("R-Vox", "RVox Stereo"), ("Valhalla Room", "ValhallaRoom"),
    ("Clarity Vx - DeReverb", "Clarity Vx - DeReverb Stereo"), ("Limiter", None), ("something else", None), ("", None),
])
def test_names_as_people_write_them(library, written, found):
    add(library, "Pro-Q 4", "Q3 Stereo", "CLA-76 Stereo", "L2 Stereo", "soothe2", "RVox Stereo", "ValhallaRoom", "TR5 CSR Room",
        "Clarity Vx - DeReverb Stereo", "Clarity Vx Stereo", "L1 limiter Stereo")
    assert getattr(go_to.find(written, library.families(EFFECT)), "name", None) == found


@pytest.mark.parametrize("written, job", [
    ("Compression", "compressor"), ("De-Esser", "de-esser"), ("Saturation", "saturation and distortion"), ("Vocal reverb", "reverb"),
    ("Autotune", "pitch correction"), ("bus compression", "bus glue"), ("Bus compressor", "bus glue"), ("bananas", None), ("", None),
])
def test_jobs_as_people_write_them(written, job):
    assert go_to.job_named(written) == job


def test_the_list_only_uses_known_jobs_and_real_plugins():
    known = json.loads((DATA_DIR / "plugin_jobs.json").read_text(encoding="utf-8"))
    for kind, jobs in json.loads((DATA_DIR / "go_to.json").read_text(encoding="utf-8")).items():
        assert set(jobs) <= set(known[kind])
        assert all(set(v) == {"standard", "stock"} for v in jobs.values())


# --- the format ---

def checked(text):
    return research.check(text, go_to.job_named, lambda n: None)


def test_a_good_note_is_understood():
    told = checked(NOTE)
    assert told["follows_the_template"] and told["title"] == "Testname"
    assert told["go_to_plugins"][0] == {"job": "compressor", "plugins": {"1176": "not installed", "CLA-2A": "not installed"}}


def test_the_empty_template_is_not_a_note():
    text = research.template(go_to.jobs())
    assert "de-esser" in text and "{jobs}" not in text
    told = checked(text)
    assert not told["follows_the_template"] and any("left of the template" in p for p in told["problems"])


def test_the_docs_show_the_same_template():
    page = (Path(__file__).parents[2] / "docs" / "research-template.md").read_text(encoding="utf-8")
    assert research.template(go_to.jobs()).strip() in page


@pytest.mark.parametrize("old, new, problem", [
    ("# Testname", "Testname", "title"), ("Topic: artist", "Topic: music", "Topic must be"), ("Checked: 2026-12-27", "", "Checked"),
    ("- A talk, https://example.com/talk", "", "Sources"), ("- **EQ**: FabFilter Pro-Q 3", "I like Pro-Q", "write each line"),
    ("- **EQ**:", "- Bananas:", "isn't one of the jobs"),
])
def test_what_is_wrong_is_named(old, new, problem):
    assert any(problem in p for p in checked(NOTE.replace(old, new, 1))["problems"])


def test_other_names_and_genres_help_the_search(notes):
    (notes / "t.md").write_text(NOTE, encoding="utf-8")
    assert search("The Tester lead vocal reverb decay", 1)[0]["heading"] == "Testname (The Tester, hyperpop, trap): Settings"
    assert search("hyperpop compressor", 1)[0]["source"] == "my notes/t.md"


def test_saving_through_the_tool(studio, notes):  # noqa: F811
    assert "## Go-to plugins" in studio("import_research", action="template")["template"]
    told = studio("import_research", action="check", text=NOTE)
    assert told["go_to_plugins"][0]["plugins"] == {"1176": "CLA-76 Stereo", "CLA-2A": "not installed"} and not list(notes.iterdir())
    assert "Not saved" in studio.error("import_research", action="save", name="x", text="just words")
    studio("import_research", action="save", name="Testname", text="<!-- how to -->\n" + NOTE)
    assert (notes / "Testname.md").read_text(encoding="utf-8") == NOTE
    assert "already a note" in studio.error("import_research", action="save", name="Testname", text=NOTE)
    studio("import_research", action="save", name="Testname", text=NOTE.replace("bright", "dark"), replace=True)
    assert "dark" in (notes / "Testname.md").read_text(encoding="utf-8")
    assert "your research (Testname.md)" in studio("find_plugins", query="compressor")["go_to"]["compressor"][0]["why"]


@pytest.mark.parametrize("name", ["..\\..\\evil", "../evil", "C:\\evil", "CON", "..."])
def test_notes_stay_in_their_folder(notes, name):
    try:
        assert research.save(name, NOTE).parent == notes
    except my_notes.NotesError:
        pass
    assert all(p.parent == notes for p in notes.parent.rglob("*evil*"))
