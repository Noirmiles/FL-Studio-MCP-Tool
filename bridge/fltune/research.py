"""The set format for research notes: the template, checking a note against it, and reading
the lines the tool can use directly.

The template is data/research_template.md. Notes in any other shape are still searched
(mix_notes.py), but only this one says which plugin to reach for (go_to.py).
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from fltune import my_notes
from fltune.mix_notes import DATA_DIR

TOPICS = ("engineer", "artist", "genre", "technique", "plugin", "song")
MAX_NOTE = 200_000
_COMMENT = re.compile(r"<!--.*?-->", re.S)
_FIELD = re.compile(r"^(Topic|Also known as|Genres|Checked):[ \t]*(.*)$", re.M | re.I)
_LINE = re.compile(r"^\s*[-*+]\s+(?:\*\*)?([^:*\n]{2,40}?)(?:\*\*)?:(?:\*\*)?\s*(.+?)\s*$", re.M)
_WHY = re.compile(r"\s*\(([^()]*(?:\([^()]*\)[^()]*)*)\)\s*$")
_LEFT_OVER = re.compile(r"<[A-Za-z][^<>\n]{2,80}>")
_GO_TO, _AVOID = re.compile(r"go-?\s?to plugins?\b", re.I), re.compile(r"avoid\b", re.I)


@dataclass(frozen=True)
class Pick:
    """One line of "Go-to plugins" or "Avoid"."""
    job: str                    # as written
    plugins: tuple[str, ...]    # best first, as written
    why: str
    source: str
    avoid: bool = False


def template(jobs: list[str]) -> str:
    text = (DATA_DIR / "research_template.md").read_text(encoding="utf-8")
    return text.replace("{jobs}", ", ".join(jobs))


def _picks_in(source: str, body: str, avoid: bool) -> list[Pick]:
    found = []
    for job, rest in _LINE.findall(body):
        why = _WHY.search(rest)
        names = [n.strip(" *`.") for n in (rest[:why.start()] if why else rest).split(",")]
        found.append(Pick(job.strip(), tuple(n for n in names if n), why[1].strip() if why else "", source, avoid))
    return found


@lru_cache(maxsize=4000)
def _picks_of(source: str, heading: str, body: str) -> tuple[Pick, ...]:
    # Long sections come in pieces: "CLA: Go-to plugins (1 of 2)"
    part = heading.rpartition(": ")[2]
    for wanted, avoid in ((_GO_TO, False), (_AVOID, True)):
        if wanted.match(part):
            return tuple(_picks_in(source, body, avoid))
    return ()


def picks() -> list[Pick]:
    """What the user's own notes say to reach for, and what to leave."""
    return [p for section in my_notes.sections() for p in _picks_of(*section)]


def fields(text: str) -> dict[str, str]:
    """The lines under the title: topic, also known as, genres, checked."""
    head = re.split(r"^#{2,6} ", _COMMENT.sub("", text), maxsplit=1, flags=re.M)[0]
    return {name.lower(): value.strip() for name, value in _FIELD.findall(head) if value.strip()}


def check(text: str, job_of, installed) -> dict:
    """What the tool understands of a note, and what to fix.

    `job_of` gives the tool's name for a job, `installed` the user's plugin for a name; both
    None if there is none."""
    clean = _COMMENT.sub("", text.replace("\r\n", "\n"))
    head, problems = fields(clean), []
    title = re.search(r"^# (.+)$", clean, re.M)
    if not title:
        problems.append("Start with a title: # Subject")
    if head.get("topic", "").lower() not in TOPICS:
        problems.append(f"Topic must be one of: {', '.join(TOPICS)}")
    if not re.fullmatch(r"\d{4}-\d\d(-\d\d)?", head.get("checked", "")):
        problems.append("Checked must be a date such as 2026-01-31")
    left = _LEFT_OVER.findall(clean)
    if left:
        problems.append(f"Fill in or remove what is left of the template: {', '.join(left[:5])}")
    parts = {h.strip(): b for h, _, b in (p.partition("\n") for p in re.split(r"^## ", clean, flags=re.M)[1:])}
    if not re.search(r"\S", next((b for h, b in parts.items() if h.lower().startswith("sources")), "")):
        problems.append("Say where it comes from under ## Sources")
    go_to = []
    for heading, body in parts.items():
        avoid = bool(_AVOID.match(heading))
        if not avoid and not _GO_TO.match(heading):
            continue
        found = _picks_in("", body, avoid)
        written = [ln for ln in body.splitlines() if ln.strip()]
        if len(found) < len(written):
            problems.append(f"Under {heading}, write each line as: - Job: Plugin, Plugin (why)")
        for p in found:
            job = job_of(p.job)
            if job is None and not avoid:
                problems.append(f"{p.job!r} isn't one of the jobs in the template")
            if not avoid:
                go_to.append({"job": job or p.job, "plugins": {name: installed(name) or "not installed" for name in p.plugins}})
    return {"title": title[1].strip() if title else None, "follows_the_template": not problems,
            "problems": problems, "go_to_plugins": go_to}


def save(name: str, text: str, replace: bool = False) -> Path:
    """Put a note in the user's own notes folder."""
    stem = re.sub(r"[^\w \-&.]", "", name.removesuffix(".md")).strip(" .")[:80]
    if not stem or re.fullmatch(r"(?i)con|prn|aux|nul|com\d|lpt\d", stem):
        raise my_notes.NotesError("Give the note a name, such as Mixed By Ali")
    if len(text) > MAX_NOTE:
        raise my_notes.NotesError("That is too long for one note. Make one file for each subject")
    path = my_notes.my_folder() / f"{stem}.md"
    if path.exists() and not replace:
        raise my_notes.NotesError(f"There is already a note called {path.name}. Use another name, or replace it if the user agrees")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(_COMMENT.sub("", text).strip() + "\n", encoding="utf-8")
    return path
