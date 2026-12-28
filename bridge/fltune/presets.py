"""Preset files: the ones that came with FL Studio, and those the user saved.

A preset file holds the plugin too, so loading one adds the plugin already set up.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable, Optional

EFFECT, INSTRUMENT = "effect", "instrument"
_KINDS = {("Plugin presets", "Effects"): EFFECT, ("Plugin presets", "Generators"): INSTRUMENT,
          ("Plugin presets", "VST"): None, ("Channel presets",): INSTRUMENT}
_WORDS = re.compile(r"[a-z0-9]+")
MAX_FILES = 100_000


@dataclass(frozen=True)
class PresetFile:
    name: str
    plugin: str         # the folder it is in; "" for channel presets
    kind: str
    folder: str         # the maker's own grouping, such as Bass
    path: Path
    text: str


def patch_folders(packs: Iterable[Path], user_data: Path) -> list[Path]:
    """Where presets are: next to FL's sample packs, and in the user's own folder."""
    return [user_data / "Presets", *(p.parent for p in packs if p.name == "Packs")]


class PresetLibrary:
    def __init__(self, folders: Callable[[], Iterable[Path]], kind_of: Callable[[str], Optional[str]] = lambda name: None) -> None:
        self._folders, self._kind_of = folders, kind_of
        self._found: Optional[dict[str, PresetFile]] = None

    def _all(self) -> dict[str, PresetFile]:
        if self._found is None:
            found: dict[str, PresetFile] = {}
            for root in self._folders():
                for inside, kind in _KINDS.items():
                    top = root.joinpath(*inside)
                    for folder, _, files in os.walk(top):
                        parts = Path(folder).relative_to(top).parts
                        plugin = parts[0] if parts and inside[0] == "Plugin presets" else ""
                        group = " / ".join(parts[1:] if plugin else parts)
                        which = kind or self._kind_of(plugin) or INSTRUMENT
                        for file in files:
                            if file.lower().endswith(".fst") and len(found) < MAX_FILES:
                                name, path = file[:-4], Path(folder, file)
                                found[str(path).lower()] = PresetFile(
                                    name, plugin, which, group, path, f"{plugin} {group} {name}".lower())
            self._found = found
        return self._found

    def search(self, query: str, plugin: str = "", kind: Optional[str] = None, limit: int = 20,
               refresh: bool = False) -> tuple[list[PresetFile], int]:
        """Best first: every word somewhere, then most words. Names count more than folders."""
        if refresh:
            self._found = None
        words = _WORDS.findall(query.lower())
        scored = []
        for p in self._all().values():
            if plugin and plugin.lower() not in p.plugin.lower() or kind and p.kind != kind:
                continue
            hits = sum(w in p.text for w in words)
            if words and not hits:
                continue
            scored.append((-hits, -sum(w in p.name.lower() for w in words), len(p.name), p.name.lower(), str(p.path), p))
        best = min((s[0] for s in scored), default=0)
        scored = sorted(s for s in scored if s[0] == best)
        return [s[-1] for s in scored[:limit]], len(scored)

    def get(self, path: str) -> PresetFile:
        """Only files the search can find, so no other file is ever loaded as a preset."""
        found = self._all().get(str(Path(path)).lower())
        if found is None or not found.path.is_file():
            raise ValueError("That isn't one of FL Studio's preset files. Use a path from find_presets.")
        return found
