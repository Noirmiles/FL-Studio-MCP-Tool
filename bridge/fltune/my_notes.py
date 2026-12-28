"""The user's own research: a folder in their Documents, and any other folder they import.

Imported folders are only remembered and read where they are, so later edits count. Nothing
here is packaged, uploaded or written to the log.
"""
from __future__ import annotations

import html
import os
import re
import zipfile
from collections import Counter
from functools import lru_cache
from pathlib import Path
from typing import Iterator

from fltune import fl_folder

MY_FOLDER = "FL Tune Support notes"
LIST = "imported folders.txt"           # in MY_FOLDER, one path a line
SOURCE = "my notes/"
KINDS = (".md", ".markdown", ".txt", ".csv", ".html", ".htm", ".docx")
MAX_FILES, MAX_BYTES, PIECE = 2000, 2_000_000, 1200
MAX_LOOKED_AT = 50_000
_DOCUMENTS = (".pdf", ".doc", ".rtf", ".odt", ".pages", ".epub", ".db", ".sqlite", ".json", ".xlsx")
_COMMENT = re.compile(r"<!--.*?-->", re.S)
_ALSO = re.compile(r"^(?:Also known as|Genres):[ \t]*(.+)$", re.M | re.I)
_NOT_ADVICE = re.compile(r"#+ (Sources|Confidence notes)\b", re.I)


class NotesError(Exception):
    """Says why a folder can't be used."""


def my_folder() -> Path:
    """Where the user keeps notes of their own. It needn't exist."""
    chosen = os.environ.get("FLTUNE_NOTES_DIR")
    return Path(chosen) if chosen else (fl_folder.documents() or Path.home() / "Documents") / MY_FOLDER


# --- the list of imported folders ---------------------------------------

def imported() -> list[Path]:
    try:
        lines = (my_folder() / LIST).read_text(encoding="utf-8-sig").splitlines()
    except (OSError, UnicodeDecodeError):
        return []
    return [Path(line.strip()) for line in lines if line.strip() and not line.startswith("#")]


def _save(places: list[Path]) -> None:
    folder = my_folder()
    folder.mkdir(parents=True, exist_ok=True)
    text = "# Research folders FL Tune Support searches, one a line. Delete a line to stop.\n"
    (folder / LIST).write_text(text + "".join(f"{p}\n" for p in places), encoding="utf-8")


def _usable(text: str) -> Path:
    if text.strip().startswith(("\\\\", "//")):
        raise NotesError("Folders on a network can't be imported. Copy the folder to this computer first")
    path = Path(text.strip().strip('"')).expanduser()
    if not path.is_absolute():
        raise NotesError("Pass the whole path, such as C:\\Users\\me\\Documents\\Research")
    path = path.resolve()
    if str(path).startswith("\\\\"):
        raise NotesError("Folders on a network can't be imported. Copy the folder to this computer first")
    if not path.exists():
        raise NotesError(f"There is nothing at {path}")
    home = Path.home().resolve()
    if path == home or path in home.parents or path.parent == path or path in (home / "Documents", home / "Desktop", home / "Downloads"):
        raise NotesError("That holds much more than research. Pass the folder with the notes in it")
    if path.is_file() and path.suffix.lower() not in KINDS:
        raise NotesError(f"{path.suffix or 'That kind of'} files can't be read. These can: {', '.join(KINDS)}")
    return path


def add(text: str) -> Path:
    path = _usable(text)
    if not path.is_dir() and not path.is_file() or not any(True for _ in _files(path)):
        raise NotesError(f"There are no notes to read in {path}. These can be read: {', '.join(KINDS)}")
    places = imported()
    if path not in places:
        _save([*places, path])
    return path


def remove(text: str) -> Path:
    wanted = Path(text.strip().strip('"'))
    places = imported()
    if wanted not in places:
        raise NotesError(f"{wanted} isn't imported")
    _save([p for p in places if p != wanted])
    return wanted


# --- reading ------------------------------------------------------------

def _walk(place: Path) -> Iterator[Path]:
    """Every file there, without hidden folders, in a fixed order."""
    if place.is_file():
        yield place
        return
    seen = 0
    for folder, inside, names in os.walk(place):
        seen += len(names)
        if seen > MAX_LOOKED_AT:
            return
        inside[:] = sorted(d for d in inside if not d.startswith((".", "$")) and d != "node_modules")
        yield from (Path(folder) / n for n in sorted(names) if not n.startswith((".", "~$")))


def _files(place: Path) -> Iterator[tuple[Path, int]]:
    """The notes there, each with its time of change."""
    count = 0
    for path in _walk(place):
        if path.suffix.lower() not in KINDS or path.name == LIST:
            continue
        try:
            about = path.stat()
        except OSError:
            continue
        if about.st_size <= MAX_BYTES:
            yield path, about.st_mtime_ns
            count += 1
            if count == MAX_FILES:
                return


def _markup(text: str) -> str:
    text = re.sub(r"(?is)<(script|style|head)\b.*?</\1>", " ", text)
    text = re.sub(r"(?i)<h[1-6]\b[^>]*>", "\n\n## ", text)
    text = re.sub(r"(?i)</(h[1-6]|p|div|li|tr|table|ul|ol)>|<br\b[^>]*>", "\n\n", text)
    return html.unescape(re.sub(r"<[^>]+>", " ", text))


def _word(path: Path) -> str:
    with zipfile.ZipFile(path) as archive:
        if archive.getinfo("word/document.xml").file_size > 10 * MAX_BYTES:
            return ""
        xml = archive.read("word/document.xml").decode("utf-8", "replace")
    out = []
    for paragraph in xml.split("</w:p>"):
        text = html.unescape("".join(re.findall(r"<w:t(?: [^>]*)?>([^<]*)</w:t>", paragraph)))
        heading = re.search(r'<w:pStyle w:val="(?:Heading|Title)', paragraph)
        out.append(f"## {text}" if heading and text.strip() else text)
    return "\n\n".join(out)


def _text(path: Path) -> str:
    try:
        if path.suffix.lower() == ".docx":
            return _word(path)
        raw = path.read_bytes()
        text = raw.decode("utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig", "replace")
        return _markup(text) if path.suffix.lower() in (".html", ".htm") else text
    except (OSError, KeyError, zipfile.BadZipFile, RuntimeError):
        return ""


def _pieces(body: str) -> list[str]:
    """Long text cut between paragraphs or lines, so a search can return the part that fits."""
    pieces = [""]
    for block in re.split(r"\n\s*\n", body):
        lines = [block] if len(block) <= PIECE else [line[i:i + PIECE] for line in block.splitlines()
                                                      for i in range(0, len(line), PIECE)]
        for text in lines:
            if pieces[-1] and len(pieces[-1]) + len(text) > PIECE:
                pieces.append("")
            pieces[-1] += ("\n\n" if pieces[-1] and text is block else "\n" if pieces[-1] else "") + text
    return [p.strip() for p in pieces if p.strip()]


@lru_cache(maxsize=4 * MAX_FILES)
def _sections_of(path: Path, changed: int) -> tuple[tuple[str, str], ...]:
    """(heading, body) for each part of a note. Quick notes needn't have headings."""
    text = _COMMENT.sub("", _text(path).replace("\r\n", "\n"))
    title = re.match(r"\s*# (.+)$", text, re.M)
    name = title[1].strip() if title else path.stem
    first, *parts = re.split(r"^(?=#{1,6} )", text[title.end():] if title else text, flags=re.M)
    # In the template's format, so every part can be found by them
    also = ", ".join(v.strip() for v in _ALSO.findall(first) if v.strip())
    name += f" ({also[:150]})" if also else ""
    found = [(name, first)]
    for part in parts:
        heading, _, body = part.partition("\n")
        if not _NOT_ADVICE.match(heading):
            found.append((f"{name}: {heading.lstrip('# ').strip()}", body))
    out = []
    for heading, body in found:
        pieces = _pieces(body)
        out += [(heading if len(pieces) == 1 else f"{heading} ({i} of {len(pieces)})", p) for i, p in enumerate(pieces, 1)]
    return tuple(out)


def _places() -> list[tuple[str, Path]]:
    """What each place is called in results, without the rest of its path."""
    return [(SOURCE, my_folder())] + [(f"{SOURCE}{p.name}/" if p.is_dir() else SOURCE, p) for p in imported()]


def sections() -> list[tuple[str, str, str]]:
    """(source, heading, body) for all of the user's notes."""
    out, seen = [], set()
    for label, place in _places():
        for path, changed in _files(place):
            if path not in seen:
                seen.add(path)
                shown = path.name if place == path else path.relative_to(place).as_posix()
                out += [(label + shown, heading, body) for heading, body in _sections_of(path, changed)]
    return out


def count() -> tuple[int, int, int]:
    """(notes, places with notes, imported places that are gone). Doesn't open them."""
    notes = [sum(1 for _ in _files(place)) for _, place in _places()]
    return sum(notes), sum(n > 0 for n in notes), sum(not p.exists() for p in imported())


def overview() -> list[dict]:
    """Each place, with how much of it can be searched."""
    out = []
    for _, place in _places():
        notes = list(_files(place))
        skipped = Counter(p.suffix.lower() for p in _walk(place) if p.suffix.lower() in _DOCUMENTS)
        out.append({"folder": str(place), "found": place.exists(), "notes": len(notes),
                    "sections": sum(len(_sections_of(*n)) for n in notes),
                    **({"cannot_read": dict(skipped)} if skipped else {})})
    return out
