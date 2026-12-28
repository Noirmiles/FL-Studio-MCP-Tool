"""Keyword search over the bundled mixing notes and the user's own (Markdown, split at headings).

my_notes.py finds the user's own."""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

from fltune import my_notes

DATA_DIR = Path(__file__).parent / "data"
MAX_CHARS = 1500

_NOT_ADVICE = re.compile(r"#+ (Sources|Confidence notes)\b", re.I)
_WORD = re.compile(r"[a-z0-9]+")
_STOP = frozenset("a an and are for how i in is it my of on or the to too what with".split())


@lru_cache(maxsize=60_000)
def _words(text: str) -> tuple[str, ...]:
    return tuple(w for w in _WORD.findall(text.lower()) if w not in _STOP)


@lru_cache(maxsize=1)
def _bundled() -> tuple[tuple[str, str, str], ...]:
    """(source, heading, body) for every section of every bundled note."""
    out = []
    for path in [DATA_DIR / "mix_knowledge.md", *sorted((DATA_DIR / "research").rglob("*.md"))]:
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        title = re.search(r"^# (.+)$", text, re.M)
        name = title.group(1).strip() if title else path.stem
        for part in re.split(r"^(?=#{2,3} )", text, flags=re.M)[1:]:
            heading, _, body = part.partition("\n")
            if body.strip() and not _NOT_ADVICE.match(heading):
                out.append((path.relative_to(DATA_DIR).as_posix(),
                            f"{name}: {heading.lstrip('# ').strip()}", body.strip()))
    return tuple(out)


def search(query: str, limit: int = 3) -> list[dict]:
    """Best sections first. Matching more of the query's words beats
    repeating one; a match in the heading counts extra."""
    wanted = set(_words(query))
    scored = []
    for source, heading, body in (*_bundled(), *my_notes.sections()):
        in_head, in_body = _words(heading), _words(body)
        hits = {w for w in wanted if w in in_head or w in in_body}
        if hits:
            density = sum(in_body.count(w) for w in hits) / (len(in_body) + 50)
            score = len(hits) + sum(w in in_head for w in hits) + density
            scored.append((score, source, heading, body))
    scored.sort(key=lambda s: (-s[0], s[1], s[2]))
    return [
        {"source": source, "heading": heading,
         "text": body if len(body) <= MAX_CHARS else body[:MAX_CHARS].rstrip() + " ..."}
        for _, source, heading, body in scored[:limit]
    ]
