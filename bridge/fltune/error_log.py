"""A log of what went wrong, made to be pasted into a bug report.

It stays on this PC. It holds tool names, short settings, errors and versions;
the user's name and folders are taken out, and long values are shortened.
"""
from __future__ import annotations

import logging
import os
import platform
import re
import sys
from importlib import metadata
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Any, Iterable

FILE_NAME = "fltune-support.log"
REPORT_LINES = 80
_MAX_BYTES = 300_000
_SHORT = 60
_log = logging.getLogger("fltune")


def path(bridge_dir: Path) -> Path:
    return bridge_dir / FILE_NAME


def version() -> str:
    try:
        return metadata.version("fl-studio-mcp-tool")
    except metadata.PackageNotFoundError:
        return "unknown"


def clean(text: str) -> str:
    """Without the user's name and home folder."""
    text = re.sub(r"(?i)([a-z]:[\\/]+users[\\/]+)[^\\/\s\"']+", r"\1<user>", text)
    text = re.sub(r"(/(?:Users|home)/)[^/\s\"']+", r"\1<user>", text)
    for name in (os.environ.get("USERNAME", ""), os.environ.get("USER", ""), os.environ.get("COMPUTERNAME", "")):
        if len(name) > 2:
            text = re.sub(rf"(?i)\b{re.escape(name)}\b", "<user>", text)
    return text


class _Clean(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        return clean(super().format(record))


def start(bridge_dir: Path) -> None:
    """Log to a file next to the FL Studio script. Never stops the program from running."""
    where = path(bridge_dir)
    if any(isinstance(h, RotatingFileHandler) and Path(h.baseFilename) == where for h in _log.handlers):
        return
    if not where.parent.is_dir():
        return      # the FL Studio script isn't installed yet
    try:
        handler = RotatingFileHandler(where, maxBytes=_MAX_BYTES, backupCount=1, encoding="utf-8", delay=True)
    except OSError:
        return
    handler.setFormatter(_Clean("%(asctime)s %(levelname)s %(message)s", "%Y-%m-%d %H:%M:%S"))
    _log.addHandler(handler)
    _log.setLevel(logging.INFO)
    _log.info("started: version %s, Python %s, %s", version(), platform.python_version(), platform.platform())


def short(value: Any) -> str:
    """An argument for the log: long texts are cut and lists only counted."""
    if isinstance(value, (list, tuple, dict)):
        return f"[{len(value)} items]"
    text = str(value)
    return text if len(text) <= _SHORT else text[:_SHORT] + "..."


def failed(tool: str, args: dict, exc: Exception, expected: bool) -> None:
    """One line for a refusal the user was told about; the full trace for anything else."""
    given = ", ".join(f"{k}={short(v)}" for k, v in args.items() if v is not None)
    _log.log(logging.WARNING if expected else logging.ERROR, "%s(%s): %s: %s", tool, given,
             type(exc).__name__, exc, exc_info=None if expected else exc)


def report(bridge_dir: Path, facts: Iterable[tuple[str, Any]] = ()) -> str:
    """Text for a bug report: versions, `facts`, and the end of the log."""
    try:
        lines = path(bridge_dir).read_text(encoding="utf-8", errors="replace").splitlines()[-REPORT_LINES:]
    except OSError:
        lines = ["(the log is empty)"]
    head = [("FL Tune Support", version()), ("Windows", platform.platform()),
            ("Python", f"{platform.python_version()}{' (exe)' if getattr(sys, 'frozen', False) else ''}"), *facts]
    return clean("\n".join([f"{k}: {v}" for k, v in head] + ["", "Log:"] + lines))
