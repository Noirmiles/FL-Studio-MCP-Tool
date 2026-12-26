"""Reading FL's plugin list, sorting it, and matching the engineers' notes."""
import json
import os

import pytest

from fltune import plugin_library
from fltune.mix_notes import DATA_DIR
from fltune.plugin_library import EFFECT, INSTRUMENT, PluginLibrary, engineer_gear, engineers_using, jobs_for
from tests.fake_plugin_database import add_plugin


@pytest.fixture
def library(tmp_path):
    for name, vendor in (("RX 12 De-click", "iZotope"), ("RX 12 De-reverb", "iZotope"),
                         ("CLA-76 Mono", "Waves"), ("CLA-76 Stereo", "Waves"), ("X-Click Stereo", "Waves"),
                         ("TR5 White 2A", "IK Multimedia"), ("ValhallaRoom", "Valhalla DSP, LLC")):
        add_plugin(tmp_path, name, vendor=vendor)
    add_plugin(tmp_path, "Fruity Wrapper", folder="Fruity")
    add_plugin(tmp_path, "S360 Imager 5.1", vendor="Waves")
    add_plugin(tmp_path, "Mystery Box", category="Fx|Delay", favorite=True)
    add_plugin(tmp_path, "Sytrus", kind="Generators", folder="Fruity")
    return PluginLibrary(tmp_path)


def names(plugins):
    return [p.name for p in plugins]


def test_lists_real_plugins_with_vendor_and_kind(library):
    by_name = {p.name: p for p in library.plugins()}
    assert "Fruity Wrapper" not in by_name and "S360 Imager 5.1" not in by_name
    assert by_name["RX 12 De-click"].vendor == "iZotope"
    assert by_name["Sytrus"].kind == INSTRUMENT and by_name["Sytrus"].jobs == ("synthesizer",)
    assert by_name["Mystery Box"].favorite and not by_name["ValhallaRoom"].favorite


def test_mono_and_stereo_versions_count_once(library):
    assert [n for n in names(library.families(EFFECT)) if "76" in n] == ["CLA-76 Stereo"]


def test_job_comes_from_the_list_then_from_the_plugin():
    assert jobs_for("RX 12 De-click", EFFECT, "Fx|Reverb") == ("click removal",)
    assert jobs_for("RX 12 De-reverb", EFFECT) == ("reverb removal",)       # and not "reverb"
    assert jobs_for("Mystery Box", EFFECT, "Fx|Delay") == ("delay",)
    assert jobs_for("Mystery Box", EFFECT) == ()
    # A category from the wrong kind of plugin is ignored.
    assert jobs_for("Mystery Box", INSTRUMENT, "Fx|Delay") == ()


def test_get_wants_the_exact_name_or_its_family(library):
    assert library.get("cla-76", EFFECT).name == "CLA-76 Stereo"
    assert library.get("CLA-76 Mono", EFFECT).name == "CLA-76 Mono"
    assert library.get("CLA", EFFECT) is None
    assert library.get("Sytrus", EFFECT) is None


@pytest.mark.parametrize("query, first", [
    ("get rid of the clicks from my keyboard", {"RX 12 De-click", "X-Click Stereo"}),
    ("reverb", {"ValhallaRoom", "RX 12 De-reverb"}),
    ("compressor", {"CLA-76 Stereo"}),
    ("white 2a", {"TR5 White 2A"}),
    ("izotope", {"RX 12 De-click", "RX 12 De-reverb"}),
])
def test_search_by_job_name_and_vendor(library, query, first):
    assert library.search(query, EFFECT)[0].name in first


def test_search_without_a_match(library):
    assert library.search("vocoder", EFFECT) == []
    assert library.search("the and of", EFFECT) == []


def test_new_plugins_show_up_without_a_rescan(library, tmp_path):
    assert library.get("Pro-Q 4", EFFECT) is None
    folder = add_plugin(tmp_path, "Pro-Q 4").parent
    os.utime(folder, ns=(1, 1))     # some disks store times too coarsely for a quick test
    assert library.get("Pro-Q 4", EFFECT)
    (folder / "Pro-Q 4.fst").unlink()
    assert "Pro-Q 4" not in names(library.rescan())


def test_no_list_at_all(tmp_path):
    empty = PluginLibrary(tmp_path / "nothing")
    assert empty.plugins() == [] and empty.job_counts(EFFECT) == {}


def test_counts_include_what_could_not_be_sorted(library, tmp_path):
    add_plugin(tmp_path, "Zzz Unknown")
    library.rescan()
    counts = library.job_counts(EFFECT)
    assert counts["click removal"] == 2 and counts["not sorted"] == 1


# --- the engineers' notes ---

def test_engineer_gear_matches_owned_plugins_or_offers_the_closest(library):
    name, gear = engineer_gear(library, "cla")
    assert name == "Chris Lord-Alge (CLA)"
    gear = {g["gear"]: g for g in gear}
    assert gear["UREI 1176"]["you_have"] == ["CLA-76 Stereo"] and "closest" not in gear["UREI 1176"]
    assert gear["Teletronix LA-2A"]["you_have"] == ["TR5 White 2A"]
    assert gear["Teletronix LA-3A"]["you_have"] == []
    assert "CLA-76 Stereo" in gear["Teletronix LA-3A"]["closest"]
    assert all(g["note"] for g in gear.values())


def test_unknown_engineer_lists_the_known_ones(library):
    for bad in ("Nobody", "", "?"):
        with pytest.raises(ValueError, match="Bruce Swedien"):
            engineer_gear(library, bad)


def test_plugins_name_the_engineers(library):
    assert "Andrew Scheps" in engineers_using(library.get("CLA-76", EFFECT))
    assert engineers_using(library.get("Sytrus", INSTRUMENT)) == []


# --- the data files ---

def test_every_piece_of_gear_is_really_in_the_notes():
    gear = json.loads((DATA_DIR / "gear.json").read_text(encoding="utf-8"))
    jobs = json.loads((DATA_DIR / "plugin_jobs.json").read_text(encoding="utf-8"))
    assert {g["job"] for g in gear} <= set(jobs["effect"])
    assert [g for g, users in plugin_library.gear_users().items() if not users] == []


def test_patterns_are_lower_case():
    jobs = json.loads((DATA_DIR / "plugin_jobs.json").read_text(encoding="utf-8"))
    gear = json.loads((DATA_DIR / "gear.json").read_text(encoding="utf-8"))
    patterns = [p for kind in ("effect", "instrument") for j in jobs[kind].values() for p in j["plugins"]]
    patterns += [p for g in gear for p in g["plugins"]]
    assert [p for p in patterns if p != p.casefold()] == []
