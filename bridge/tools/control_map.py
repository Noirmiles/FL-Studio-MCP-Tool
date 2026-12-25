"""Works out the percentages in docs/control-map.md.

Edit the tables there, then run this from `bridge`. It rewrites the totals and the
number for the badge in the README.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

DOCS = Path(__file__).resolve().parents[2] / "docs"
MAP, BADGE = DOCS / "control-map.md", DOCS / "assets" / "control-map.json"
WORTH = {"yes": 1.0, "partly": 0.5, "no": 0.0}
_ROW = re.compile(r"^\| ([^|]+) \| (\w+) \| ([^|]+) \|$", re.M)
_TOTALS = re.compile(r"(<!-- totals:.*?-->\n).*?(<!-- /totals -->)", re.S)


def areas(text: str) -> dict[str, list[tuple[str, str, str]]]:
    """Each heading's rows: control, status, tool or lead."""
    found = {}
    for part in re.split(r"^## ", text, flags=re.M)[1:]:
        rows = [r for r in _ROW.findall(part) if r[0] not in ("Control", "Area")]
        if rows:
            found[part.splitlines()[0]] = rows
    for title, rows in found.items():
        for name, status, _ in rows:
            if status not in WORTH:
                raise SystemExit(f"{title}, {name}: use yes, partly or no instead of {status}")
    return found


def percent(rows: list[tuple[str, str, str]]) -> int:
    """Rounded down, so 100 means everything."""
    return int(100 * sum(WORTH[status] for _, status, _ in rows) / len(rows))


def update(text: str) -> tuple[str, str]:
    """The map with new totals, and the badge."""
    found = areas(text)
    rows = [r for part in found.values() for r in part]
    count = {status: sum(r[1] == status for r in rows) for status in WORTH}
    total = percent(rows)
    lines = [f"**{total}%** of {len(rows)} controls: {count['yes']} work, {count['partly']} work partly, "
             f"{count['no']} are missing.", "", "| Area | Mapped |", "|---|---|"]
    lines += [f"| [{title}](#{title.lower().replace(' ', '-')}) | {percent(part)}% |" for title, part in found.items()]
    text = _TOTALS.sub(lambda m: m[1] + "\n".join(lines) + "\n" + m[2], text)
    badge = {"schemaVersion": 1, "label": "FL Studio control", "message": f"{total}%", "color": "ff9d3c"}
    return text, json.dumps(badge, indent=2) + "\n"


def main() -> None:
    text, badge = update(MAP.read_text(encoding="utf-8"))
    MAP.write_text(text, encoding="utf-8", newline="\n")
    BADGE.write_text(badge, encoding="utf-8", newline="\n")
    print(json.loads(badge)["message"])


if __name__ == "__main__":
    main()
