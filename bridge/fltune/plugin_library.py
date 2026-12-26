"""Which plugins are installed, what each is for, and which of them match the
gear in the bundled engineer notes.

FL Studio keeps its own list: one .fst (plus an .nfo with the vendor) for each
plugin its Plugin Manager has found. This only reads that list. What a plugin
is for comes from data/plugin_jobs.json, or else from the category the plugin
reports about itself.
"""
from __future__ import annotations

import json
import re
from collections import Counter
from dataclasses import dataclass
from fnmatch import fnmatchcase
from functools import lru_cache
from pathlib import Path
from typing import Optional

from fltune.mix_notes import DATA_DIR

EFFECT, INSTRUMENT = "effect", "instrument"
FOLDERS = {EFFECT: "Effects", INSTRUMENT: "Generators"}
MAX_NOTE_CHARS = 220

_WIDTH = re.compile(r" (Mono-Stereo|Stereo|Mono)$")
_SURROUND = re.compile(r"\b(5\.[01]|7\.[01]|9\.[01]|6\.[01]|Quad|LCR|Ambisonics)\b|360\b|^UM22[56]|^Immersive Wrapper")
_HIDDEN = {"Fruity Wrapper"}        # FL's shell around VST plugins, not a plugin
_WORD = re.compile(r"[a-z0-9]+")
_STOP = frozenset("""a add an and any are best effect effects for from fx get give good have i in it
make me more my need of off on or out plugin plugins please remove rid some sound sounds that the
them to track up use want with you your""".split())


@dataclass(frozen=True)
class Plugin:
    name: str           # exactly as FL lists it
    kind: str           # EFFECT or INSTRUMENT
    vendor: str
    jobs: tuple[str, ...]
    path: Path          # its .fst in FL's list
    favorite: bool      # also in the user's own FL plugin folders

    @property
    def family(self) -> str:
        """The name without a mono/stereo ending."""
        return _WIDTH.sub("", self.name)


def database_dir(bridge_dir: Path) -> Path:
    """FL's plugin list, in the same user folder as the control-surface script."""
    return bridge_dir.parents[2] / "Presets" / "Plugin database"


@lru_cache(maxsize=1)
def _rules() -> dict:
    return json.loads((DATA_DIR / "plugin_jobs.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def _gear() -> list[dict]:
    return json.loads((DATA_DIR / "gear.json").read_text(encoding="utf-8"))


def _matches(family: str, patterns: list[str]) -> bool:
    """True for a wildcard match. A pattern starting with ! rules a plugin out."""
    name = family.casefold()
    return (any(fnmatchcase(name, p) for p in patterns)
            and not any(fnmatchcase(name, p[1:]) for p in patterns if p[0] == "!"))


def jobs_for(name: str, kind: str, vst3_category: str = "") -> tuple[str, ...]:
    family = _WIDTH.sub("", name)
    found = [job for job, rule in _rules()[kind].items() if _matches(family, rule["plugins"])]
    if not found:
        known = _rules()[kind]
        for part in vst3_category.split("|"):
            found += [j for j in _rules()["vst3"].get(part, []) if j in known and j not in found]
    return tuple(found)


def _details(fst: Path) -> dict[str, str]:
    try:
        text = fst.with_suffix(".nfo").read_bytes().decode("utf-8", "replace")
    except OSError:
        return {}
    pairs = (line.partition("=") for line in text.splitlines())
    return {key: value.strip() for key, sep, value in pairs if sep}


class PluginLibrary:
    """FL's plugin list, read again whenever FL has changed it."""

    def __init__(self, database: Path) -> None:
        self.database = database
        self._stamp: object = None
        self._plugins: list[Plugin] = []

    def plugins(self) -> list[Plugin]:
        stamp = self._folder_times()
        if stamp != self._stamp:
            self._plugins, self._stamp = self._scan(), stamp
        return self._plugins

    def rescan(self) -> list[Plugin]:
        self._stamp = None
        return self.plugins()

    def _folder_times(self) -> tuple:
        """Changes whenever a plugin is added to or removed from FL's list."""
        installed = self.database / "Installed"
        folders = [p for f in FOLDERS.values() for p in (installed / f).glob("*")]
        return tuple(sorted((str(p), p.stat().st_mtime_ns) for p in folders if p.is_dir()))

    def _scan(self) -> list[Plugin]:
        found: dict[tuple[str, str], Plugin] = {}
        for kind, folder in FOLDERS.items():
            starred = {p.stem.casefold() for p in (self.database / folder).rglob("*.fst")}
            for fst in sorted((self.database / "Installed" / folder).rglob("*.fst")):
                name = fst.stem
                if name in _HIDDEN or _SURROUND.search(name):
                    continue
                details = _details(fst)
                # The same plugin can be listed as VST2 and VST3; the later (VST3) wins.
                found[kind, name.casefold()] = Plugin(
                    name=name, kind=kind, vendor=details.get("ps_file_vendorname_0", ""),
                    jobs=jobs_for(name, kind, details.get("ps_file_category_0", "")),
                    path=fst, favorite=name.casefold() in starred,
                )
        return sorted(found.values(), key=lambda p: (p.kind, p.name.casefold()))

    def get(self, name: str, kind: str) -> Optional[Plugin]:
        """The plugin with exactly this name. A family name gives its stereo version."""
        by_name = {p.name.casefold(): p for p in self.plugins() if p.kind == kind}
        wanted = name.strip().casefold()
        return next((by_name[n] for n in (wanted, wanted + " stereo", wanted + " mono-stereo",
                                          wanted + " mono") if n in by_name), None)

    def families(self, kind: Optional[str] = None) -> list[Plugin]:
        """One entry for each plugin: the stereo version where there are several."""
        order = {"Stereo": 0, "": 1, "Mono-Stereo": 2, "Mono": 3}
        best: dict[tuple[str, str], Plugin] = {}
        for p in self.plugins():
            if kind and p.kind != kind:
                continue
            key = (p.kind, p.family.casefold())
            width = p.name[len(p.family):].strip()
            if key not in best or order[width] < order[best[key].name[len(best[key].family):].strip()]:
                best[key] = p
        return list(best.values())

    def search(self, query: str, kind: Optional[str] = None) -> list[Plugin]:
        """Best matches first: by name, by what the plugin is for, or by vendor."""
        wanted = {_stem(w) for w in _WORD.findall(query.lower()) if w not in _STOP}
        used = gear_users()
        scored = []
        for p in self.families(kind):
            in_name = {_stem(w) for w in _WORD.findall(p.name.lower())}
            in_vendor = {_stem(w) for w in _WORD.findall(p.vendor.lower())}
            by_name = len(wanted & in_name)
            by_job = max((len(wanted & _job_words(p.kind, j)) for j in p.jobs), default=0)
            score = 2 * by_name + 2 * by_job + len(wanted & in_vendor)
            if score:
                scored.append((-score, -len(engineers_using(p, used)), not p.favorite,
                               p.name.casefold(), p))
        return [s[-1] for s in sorted(scored, key=lambda s: s[:-1])]

    def jobs_matching(self, query: str, kind: str) -> list[str]:
        """Jobs the query could mean, for searching again more narrowly."""
        wanted = {_stem(w) for w in _WORD.findall(query.lower()) if w not in _STOP}
        return [j for j in self.job_counts(kind) if j in _rules()[kind] and wanted & _job_words(kind, j)]

    def job_counts(self, kind: str) -> dict[str, int]:
        """How many plugins there are for each job, in the order of the job list."""
        plugins = self.families(kind)
        count = Counter(j for p in plugins for j in p.jobs)
        out = {job: count[job] for job in _rules()[kind] if count[job]}
        other = sum(not p.jobs for p in plugins)
        return {**out, "not sorted": other} if other else out


def _stem(word: str) -> str:
    return word[:-1] if len(word) > 3 and word.endswith("s") and not word.endswith("ss") else word


@lru_cache(maxsize=None)
def _job_words(kind: str, job: str) -> frozenset:
    words = _WORD.findall(f"{job} {_rules()[kind][job]['words']}".lower())
    return frozenset(_stem(w) for w in words if w not in _STOP)


# --- the engineers' notes --------------------------------------------------

@lru_cache(maxsize=1)
def _engineers() -> dict[str, list[str]]:
    """Engineer (as titled, nickname included) -> their lines on techniques and tools."""
    out = {}
    for path in sorted((DATA_DIR / "research" / "engineers").glob("*.md")):
        text = path.read_text(encoding="utf-8")
        name = re.sub(r" \([^)]*Perspective\)$", "", text.splitlines()[0].lstrip("# ").strip())
        lines = []
        # Tools first: those lines say most directly what the gear is used for.
        for heading in (r"Tool ?/ ?plugin preferences", r"Signature techniques"):
            part = re.search(rf"^## {heading}\n(.*?)(?=^## |\Z)", text, re.M | re.S)
            lines += [ln.strip("-* ").strip() for ln in part[1].splitlines() if ln.strip()] if part else []
        out[name] = lines
    return out


def _note(lines: list[str], names: list[str]) -> str:
    """The first line that names the gear, shortened around the mention."""
    pattern = re.compile("|".join(rf"(?<![\w-]){re.escape(n)}" for n in names), re.I)
    for line in lines:
        hit = pattern.search(line)
        if hit:
            line = line.replace("**", "")
            hit = pattern.search(line) or hit
            start = max(0, min(hit.start() - 80, len(line) - MAX_NOTE_CHARS))
            cut = line[start:start + MAX_NOTE_CHARS]
            return ("..." if start else "") + cut + ("..." if start + MAX_NOTE_CHARS < len(line) else "")
    return ""


@lru_cache(maxsize=1)
def gear_users() -> dict[str, tuple[str, ...]]:
    """Gear -> the engineers whose notes mention it."""
    return {g["gear"]: tuple(n for n, lines in _engineers().items() if _note(lines, g["in_notes"]))
            for g in _gear()}


def engineers_using(plugin: Plugin, users: Optional[dict] = None) -> list[str]:
    """Engineers whose notes mention this plugin or the hardware it models."""
    users = gear_users() if users is None else users
    if plugin.kind != EFFECT:
        return []
    return sorted({n for g in _gear() if _matches(plugin.family, g["plugins"]) for n in users[g["gear"]]})


def engineer_names() -> list[str]:
    return list(_engineers())


def engineer_gear(library: PluginLibrary, engineer: str) -> tuple[str, list[dict]]:
    """(full name, gear in their notes with the matching plugins you have).

    Without a match, `closest` lists plugins that do the same job instead."""
    wanted = _WORD.findall(engineer.lower())
    name = next((n for n in _engineers() if wanted and all(w in n.lower() for w in wanted)), None)
    if name is None:
        raise ValueError(f"No notes about {engineer!r}. There are notes about: "
                         f"{', '.join(engineer_names())}")
    effects = library.families(EFFECT)
    out = []
    for g in _gear():
        note = _note(_engineers()[name], g["in_notes"])
        if not note:
            continue
        entry = {"gear": g["gear"], "for": g["job"], "note": note,
                 "you_have": [p.name for p in effects if _matches(p.family, g["plugins"])]}
        if not entry["you_have"]:
            same = sorted((p for p in effects if g["job"] in p.jobs),
                          key=lambda p: (not p.favorite, p.name.casefold()))
            entry["closest"] = [p.name for p in same[:4]]
        out.append(entry)
    return name, out
