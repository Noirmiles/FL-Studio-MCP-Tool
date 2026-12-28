"""The plugins to reach for first, for each job.

It starts with what comes with FL Studio (data/go_to.json). What is installed and widely
used comes before that, and what the user's own research names comes before everything.
"""
from __future__ import annotations

import json
import re
from collections import defaultdict
from functools import lru_cache
from typing import Optional

from fltune import my_notes, plugin_library, research
from fltune.mix_notes import DATA_DIR
from fltune.plugin_library import EFFECT, INSTRUMENT, Plugin, PluginLibrary

MOST = 3                # plugins a job
_ALSO_CALLED = {"bus compressor": "bus glue", "buss compressor": "bus glue", "glue compressor": "bus glue"}
_WORD = re.compile(r"[a-z0-9]+")
_VERSION = re.compile(r"\s+v?\d+$", re.I)       # "Pro-Q 3", but not "CLA-76"


@lru_cache(maxsize=1)
def _list() -> dict:
    return json.loads((DATA_DIR / "go_to.json").read_text(encoding="utf-8"))


def jobs(kind: Optional[str] = None) -> list[str]:
    return [job for k in ((kind,) if kind else (EFFECT, INSTRUMENT)) for job in _list()[k]]


def job_named(text: str) -> Optional[str]:
    """The tool's name for a job written another way: "Compression", "De-Esser", "saturation"."""
    wanted = " ".join(_WORD.findall(text.lower()))
    for job in jobs():
        if wanted == " ".join(_WORD.findall(job.lower())):
            return job
    if wanted in _ALSO_CALLED:
        return _ALSO_CALLED[wanted]
    words = {plugin_library._stem(w) for w in wanted.split()}
    if not words:
        return None
    best = [(len(words & plugin_library._job_words(kind, job)), words >= (own := set(_WORD.findall(job.lower()))), len(words & own), -i, job)
            for kind in (EFFECT, INSTRUMENT) for i, job in enumerate(_list()[kind])]
    hits, *_, job = max(best)
    return job if hits else None


def _joined(words: list[str]) -> str:
    return "".join(words)


_MAKERS = frozenset("""waves fabfilter soundtoys oeksound izotope valhalla universal audio uad plugin alliance brainworx
eventide antares slate digital ssl xfer celemony native instruments fl image line stock the""".split())


def _same(wanted: list[str], own: list[str]) -> Optional[int]:
    """How far apart two names are, 0 for the same one; None if they are different plugins."""
    a, b = _joined(wanted), _joined(own)
    if a == b:
        return 0
    if len(a) > 3 and a == b.rstrip("0123456789"):              # "soothe" for soothe2
        return 1
    if len(b) > 3 and any(b == _joined(wanted[i:]) for i in range(1, len(wanted))):      # with its maker
        return 2
    if len(a) > 3 and any(a == _joined(own[i:]) for i in range(1, len(own))):            # "Reeverb 2"
        return 3
    if (len(b) > 4 or b[-1:].isdigit()) and any(b == _joined(wanted[:i]) for i in range(1, len(wanted))):
        return 4                                                # "L2 Ultramaximizer"
    return None


def find(name: str, plugins: list[Plugin]) -> Optional[Plugin]:
    """The installed plugin somebody means: with or without its maker, another version of it,
    or a model of the hardware. None for a word that only names a job, such as "limiter"."""
    plain = " ".join(_WORD.findall(name.lower()))
    if not plain or plain in {" ".join(_WORD.findall(j.lower())) for j in jobs()}:
        return None
    close = []
    for loss, text in enumerate((name, re.split(r"\s[-\u2013\u2014]\s", name)[0], _VERSION.sub("", name))):
        words = _WORD.findall(text.lower())
        short = words
        while len(short) > 1 and short[0] in _MAKERS and short[1] not in ("channel", "bus", "g", "e"):
            short = short[1:]
        for p in plugins:
            for older, family in enumerate((p.family, _VERSION.sub("", p.family))):
                own = _WORD.findall(family.lower())
                apart = [a + cut for cut, w in ((0, words), (1, short)) if (a := _same(w, own)) is not None]
                if apart:
                    close.append((min(apart) + 5 * loss + older, len(p.family), p.family, p))
                    break
    if close:
        return min(close, key=lambda c: c[:-1])[-1]
    for gear in plugin_library._gear():
        if any(re.search(rf"(?<![\w-]){re.escape(n)}(?!\w)", name, re.I) for n in (*gear["in_notes"], gear["gear"])):
            return _first(plugins, gear["plugins"])
    return None


def _named_in_notes() -> dict[str, list[str]]:
    """Gear the user's notes talk about in any other place -> the notes, most often named first."""
    found: dict[str, set[str]] = defaultdict(set)
    for source, _, body in my_notes.sections():
        for gear in _gear_in(body):
            found[gear].add(source)
    return {gear: sorted(found[gear]) for gear in sorted(found, key=lambda g: (-len(found[g]), g))}


@lru_cache(maxsize=8000)
def _gear_in(text: str) -> tuple[str, ...]:
    return tuple(g["gear"] for g, pattern in _gear_patterns() if pattern.search(text))


@lru_cache(maxsize=1)
def _gear_patterns() -> list[tuple[dict, re.Pattern]]:
    return [(g, re.compile("|".join(rf"(?<![\w-]){re.escape(n)}(?!\w)" for n in g["in_notes"]))) for g in plugin_library._gear()]


def short_list(library: PluginLibrary, kind: str = EFFECT, only: Optional[list[str]] = None) -> dict[str, list[dict]]:
    """Job -> up to three installed plugins, best first, each with where the choice comes from."""
    plugins = library.families(kind)
    picks = research.picks()
    mine: dict[str, list[research.Pick]] = defaultdict(list)
    avoid: dict[str, set[str]] = defaultdict(set)
    for pick in picks:
        job = job_named(pick.job)
        if pick.avoid:
            for p in (find(n, plugins) for n in pick.plugins):
                if p and job:
                    avoid[job].add(p.name)
        elif job in _list()[kind]:
            mine[job].append(pick)
    talked_about = _named_in_notes()
    used = plugin_library.gear_users()
    out = {}
    for job, known in _list()[kind].items():
        if only is not None and job not in only:
            continue
        chosen: dict[str, dict] = {}

        def add(plugin: Optional[Plugin], why: str) -> None:
            if plugin and plugin.name not in avoid[job] and plugin.name not in chosen:
                chosen[plugin.name] = {"plugin": plugin.name, "why": why}

        # The first choice of most notes first, then second choices.
        votes: dict[str, list] = {}
        for pick in mine[job]:
            for place, name in enumerate(pick.plugins):
                p = find(name, plugins)
                if p:
                    vote = votes.setdefault(p.name, [p, 0.0, pick])
                    vote[1] += 1 / (place + 1)
        for p, _, pick in sorted(votes.values(), key=lambda v: (-v[1], v[0].name)):
            add(p, f"your research ({pick.source.removeprefix(my_notes.SOURCE)})" + (f": {pick.why}" if pick.why else ""))
        for gear in talked_about:
            entry = next(g for g in plugin_library._gear() if g["gear"] == gear)
            if entry["job"] == job:
                add(_first(plugins, entry["plugins"]), f"your research mentions {gear}")
        for pattern in known["standard"]:
            p = _first(plugins, [pattern])
            if p:
                who = plugin_library.engineers_using(p, used)
                add(p, f"used by {', '.join(who[:2])}" if who else "widely used")
        for p in plugins if not chosen else ():
            if p.favorite and p.jobs[:1] == (job,) and p.path.parent.name != "Fruity":
                add(p, "one of your favorites in FL Studio")
        stock = [p for p in (_first(plugins, [s]) for s in known["stock"]) if p and p.name not in avoid[job]]
        best = list(chosen.values())
        keep = MOST - 1 if stock and stock[0].name not in chosen else MOST
        best = best[:keep]
        for p in stock:
            if len(best) < MOST and p.name not in [b["plugin"] for b in best]:
                best.append({"plugin": p.name, "why": "comes with FL Studio"})
        if best:
            out[job] = best
    return out


def _first(plugins: list[Plugin], patterns: list[str]) -> Optional[Plugin]:
    """The first pattern that fits something. The plain version comes before "Live" and the like."""
    for pattern in patterns:
        found = [p for p in plugins if plugin_library._matches(p.family, [pattern])]
        if found:
            return min(found, key=lambda p: (len(p.family), p.family))
    return None
