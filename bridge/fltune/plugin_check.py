"""Checks how much of a plugin the AI can really control.

For each plugin it loads a copy, moves every control the plugin shares with FL
Studio, reads it back, and puts it back. It then tries a value in real units, undo
and an automation clip, and removes the plugin. Run it in a project you don't
need: nothing is saved, but it does change what's open.
"""
import asyncio
import json
import re
import time
from pathlib import Path
from typing import Any, Callable

from fltune.curves import canonical_unit, parse_display
from fltune.fl_client import FLClient, FLClientError
from fltune.safety import out_of_range

SPOTS = (0.0, 0.13, 0.25, 0.38, 0.5, 0.62, 0.75, 0.87, 1.0)
AT_ONCE = 32            # controls moved together
MOST = 1500             # controls looked at in one plugin
CLOSE = 0.02            # a value this near to the one asked for counts as reached
SETTLE_S = 0.15
UNITS = ("Hz", "kHz", "dB", "ms", "s", "%")
MOVES = ("knob", "switch", "menu", "no text", "text never changes")     # what undo and automation are tried on
# These load other sounds, open windows or listen for a controller.
LEAVE = re.compile(r"\b(preset|program|randomi[sz]e|reset|midi learn|undo|redo|load|save)\b", re.I)


def kind_of(seen: list[tuple[float, str]]) -> str:
    """What sort of control this is, from the value and text at each spot."""
    if len({round(v, 4) for v, _ in seen}) < 2:
        return "stuck"
    texts = [t.strip() for _, t in seen]
    different = list(dict.fromkeys(texts))
    if any(out_of_range(t) for t in texts):
        return "in a part that is off"
    if not any(texts):
        return "no text"
    if len(different) == 1:
        return "text never changes"
    numbers = sum(bool(re.match(r"\s*(x\s?)?[-+]?[\d.,]+", t)) for t in different)
    if len(different) == 2 and (not numbers or len({round(v, 3) for v, _ in seen}) == 2):
        return "switch"
    return "knob" if numbers * 2 >= len(different) else "menu"


def unit_of(text: str) -> str:
    """The unit a control shows, if set_plugin_params takes it."""
    text = re.sub(r"k\s+Hz\s*$", "kHz", text)
    for unit in UNITS:
        if re.search(r"[\d.]\s*" + re.escape(unit) + r"\s*$", text.strip(),
                     0 if unit == "s" else re.I):       # "74S" is the side channel
            return unit
    return ""


class PluginCheck:
    def __init__(self, client: FLClient, server, say: Callable[[str], None] = print) -> None:
        self.client, self.server, self.say = client, server, say

    def tool(self, tool_name: str, /, **args) -> dict[str, Any]:
        return asyncio.run(self.server.call_tool(tool_name, args)).structured_content

    def _read(self, indices, at) -> dict[int, tuple[float, str]]:
        found = {}
        for i in range(0, len(indices), 200):
            for p in self.client.get_params(indices[i:i + 200], **at).params:
                found[p.index] = (p.value, p.display)
        return found

    def _write(self, writes, at) -> None:
        for i in range(0, len(writes), 200):
            self.client.set_params(writes[i:i + 200], **at)

    def controls(self, at: dict, params: list) -> list[dict]:
        """Move every control to each spot, and say what it did."""
        start = {p.index: p.value for p in params}
        time.sleep(0.3)
        now = self._read(list(start), at)
        alive = {i for i, v in start.items() if i in now and abs(now[i][0] - v) > 1e-4}
        out = []
        for i in range(0, len(params), AT_ONCE):
            some = [p for p in params[i:i + AT_ONCE] if p.index not in alive and not LEAVE.search(p.name)]
            seen: dict[int, list] = {p.index: [] for p in some}
            missed: dict[int, int] = {p.index: 0 for p in some}
            for spot in SPOTS if some else ():
                self._write([(p.index, spot) for p in some], at)
                time.sleep(SETTLE_S)
                got = self._read([p.index for p in some], at)
                for p in some:
                    value, text = got.get(p.index, (-1.0, ""))
                    seen[p.index].append((value, text))
                    missed[p.index] += abs(value - spot) > CLOSE
            self._write([(p.index, start[p.index]) for p in some], at)
            for p in params[i:i + AT_ONCE]:
                row = {"index": p.index, "name": p.name, "shows": p.display}
                if p.index in alive:
                    row["kind"] = "moves by itself"
                elif p.index not in seen:
                    row["kind"] = "left alone"
                else:
                    row["kind"] = kind_of(seen[p.index])
                    row["texts"] = list(dict.fromkeys(t.strip() for _, t in seen[p.index]))
                    row["stepped"] = len({round(v, 3) for v, _ in seen[p.index]}) < len(SPOTS)
                    row["missed"] = missed[p.index]
                out.append(row)
        # Controls that were tied to another one may need a second try alone.
        time.sleep(SETTLE_S)
        for row in out:
            if row["kind"] != "stuck":
                continue
            alone = []
            for spot in (0.0, 0.5, 1.0):
                self._write([(row["index"], spot)], at)
                time.sleep(SETTLE_S)
                alone.append(self._read([row["index"]], at).get(row["index"], (-1.0, "")))
            self._write([(row["index"], start[row["index"]])], at)
            if kind_of(alone) != "stuck":
                row.update(kind=kind_of(alone), texts=list(dict.fromkeys(t.strip() for _, t in alone)), alone=True)
        return out

    def put_back(self, at: dict, params: list) -> list[str]:
        """Names of the controls that didn't return to where they were."""
        start = {p.index: p.value for p in params if not LEAVE.search(p.name)}
        off: list[int] = []
        for _ in range(3):
            time.sleep(0.4)
            now = self._read(list(start), at)
            off = [i for i, v in start.items() if i in now and abs(now[i][0] - v) > 0.002]
            if not off:
                break
            self._write([(i, start[i]) for i in off], at)
        names = {p.index: p.name for p in params}
        return [names[i] for i in off]

    def real_units(self, place: dict, plugin: str, at: dict, rows: list[dict]) -> list[dict]:
        """Ask for one value in each unit the plugin shows."""
        tried: dict[str, int] = {}
        out = []
        for row in rows:
            if row["kind"] != "knob":
                continue
            shown = [(t, unit_of(t)) for t in row["texts"]]
            with_unit = [(t, u) for t, u in shown if u]
            if not with_unit:
                continue
            text, unit = with_unit[len(with_unit) // 2]
            if tried.get(unit, 0) >= 2:
                continue
            start = self._read([row["index"]], at)[row["index"]][0]
            # Another control may have given it another range when all were moved together.
            for _ in range(2):
                self._write([(row["index"], 0.4)], at)
                time.sleep(SETTLE_S)
            alone = self._read([row["index"]], at)[row["index"]][1].strip()
            self._write([(row["index"], start)], at)
            if not unit_of(alone):      # another control turns it off, or to notes
                continue
            text, unit = alone, unit_of(alone)
            number = parse_display(text, canonical_unit(unit)[0])
            if number is None:
                continue
            tried[unit] = tried.get(unit, 0) + 1
            want = number[0] / canonical_unit(unit)[1]
            r = self.tool("set_plugin_params", plugin=plugin, **place,
                          changes=[{"index": row["index"], "value": want, "unit": unit}])["results"][0]
            out.append({"name": row["name"], "asked": f"{want:g} {unit}", "ok": r["ok"],
                        "got": r.get("display") or r.get("error")})
            # Not with undo: if it was there already, that takes back something else.
            self._write([(row["index"], start)], at)
        return out

    def menus(self, place: dict, plugin: str, at: dict, rows: list[dict]) -> list[dict]:
        """Pick an entry by name in the first menus and switches."""
        out = []
        some = [r for r in rows if r["kind"] == "menu"][:3] + [r for r in rows if r["kind"] == "switch"][:1]
        for row in some:
            start = self._read([row["index"]], at)[row["index"]][0]
            def ask(choice: str) -> dict:
                return self.tool("set_plugin_params", plugin=plugin, **place,
                                 changes=[{"index": row["index"], "choice": choice}])["results"][0]
            want = next(t for t in reversed(row["texts"]) if t and t != row["shows"].strip())
            r = ask(want)
            if not r["ok"]:         # another control, moved together with it, may change what it offers
                alone = self.tool("list_choices", plugin=plugin, parameter=row["index"], **place)["choices"]
                other = next((t for t in reversed(alone) if t not in (want, row["shows"].strip())), None)
                if other and want not in alone:
                    want, r = other, ask(other)
            out.append({"name": row["name"], "asked": want, "ok": r["ok"], "got": r.get("display") or r.get("error")})
            self._write([(row["index"], start)], at)
        return out

    def undo(self, place: dict, plugin: str, at: dict, rows: list[dict]) -> bool:
        some = [r["index"] for r in rows if r["kind"] in MOVES and not r.get("missed")][:3] \
            or [r["index"] for r in rows if r["kind"] in MOVES][:3]
        before = self._read(some, at)
        self.tool("set_plugin_params", plugin=plugin, **place,
                  changes=[{"index": i, "value": 0.0 if before[i][0] > 0.5 else 1.0} for i in some])
        self.tool("undo_last")
        time.sleep(0.4)
        after = self._read(some, at)
        return all(abs(after[i][0] - before[i][0]) < 0.002 for i in some)

    def automation(self, place: dict, rows: list[dict]) -> str:
        good = [r for r in rows if r["kind"] == "knob" and not r["stepped"]] or \
               [r for r in rows if r["kind"] in MOVES]
        try:
            self.tool("automate", points=[{"bar": 1, "value": 0.2}, {"bar": 3, "value": 0.8}],
                      parameter=good[0]["index"], **place)
        finally:
            self.tool("undo_last")
        return "ok"

    def check(self, plugin: str, kind: str = "effect", track: int = 10) -> dict:
        t = time.monotonic()
        out: dict[str, Any] = {"plugin": plugin, "kind": kind}
        try:
            if kind == "effect":
                r = self.tool("add_effect", track=track, plugin=plugin)
                place = {"track": track, "slot": r["slot"]}
                at = {"track": track, "slot": r["slot"] - 1}
            else:
                r = self.tool("add_instrument", plugin=plugin)
                place = {"channel": r["channel"]}
                at = {"track": r["channel"] - 1, "slot": -1}
        except Exception as exc:  # noqa: BLE001 - the reason is the result
            return {**out, "loads": False, "error": str(exc)}
        name = r["added"]
        out.update(loads=True, name=name, load_s=round(time.monotonic() - t, 1))

        def step(key: str, fn: Callable[[], Any]) -> Any:
            try:
                out[key] = fn()
            except FLClientError:
                raise
            except Exception as exc:  # noqa: BLE001
                out[key] = f"failed: {exc}"
            return out[key]
        try:
            time.sleep(1.5)     # some set themselves up after loading
            params = self.client.get_selected_plugin(**at).params
            out["shared"] = len(params)
            params = params[:MOST]
            rows = step("controls", lambda: self.controls(at, params)) if params else []
            out["not_put_back"] = self.put_back(at, params) if params else []
            if isinstance(rows, list) and any(r["kind"] in MOVES for r in rows):
                step("real_units", lambda: self.real_units(place, name, at, rows))
                step("menus", lambda: self.menus(place, name, at, rows))
                step("undo", lambda: self.undo(place, name, at, rows))
                if step("automation", lambda: self.automation(place, rows)) != "ok":
                    out["automation_first_try"] = out["automation"]     # a moved mouse can spoil one
                    step("automation", lambda: self.automation(place, rows))
        except FLClientError as exc:
            out["error"] = f"FL Studio stopped answering: {exc}"
        try:
            if kind == "effect":
                self.tool("remove_effect", plugin=name, **place)
            else:
                self.tool("remove_channel", channel=place["channel"],
                          name=self.client.get_channels()[place["channel"] - 1].name)
            out["removed"] = True
        except Exception as exc:  # noqa: BLE001
            out["removed"] = str(exc)
        out["seconds"] = round(time.monotonic() - t, 1)
        return out


def summary(result: dict) -> str:
    if not result.get("loads"):
        return f"{result['plugin']}: did not load. {result.get('error', '')}"
    rows = result.get("controls")
    if not isinstance(rows, list):
        return f"{result['plugin']}: {rows or 'shares no controls'}"
    kinds: dict[str, int] = {}
    for r in rows:
        kinds[r["kind"]] = kinds.get(r["kind"], 0) + 1
    units = result.get("real_units")
    units = f"{sum(u['ok'] for u in units)}/{len(units)}" if isinstance(units, list) else units
    menus = result.get("menus")
    menus = f"{sum(m['ok'] for m in menus)}/{len(menus)}" if isinstance(menus, list) else menus
    return (f"{result['plugin']}: {result['shared']} controls {kinds}; units {units}; menus {menus}; undo {result.get('undo')}; "
            f"automation {result.get('automation')}; not put back {len(result['not_put_back'])}; "
            f"removed {result.get('removed')}; {result['seconds']}s {result.get('error', '')}")


def run(checker: PluginCheck, wanted: list[tuple[str, str]], file: Path) -> list[dict]:
    """Check each (plugin, kind), saving after every one so a crash loses nothing."""
    done = json.loads(file.read_text("utf-8")) if file.exists() else []
    have = {(d["plugin"], d["kind"]) for d in done}
    for plugin, kind in wanted:
        if (plugin, kind) in have:
            continue
        result = checker.check(plugin, kind)
        done.append(result)
        file.write_text(json.dumps(done, indent=1, ensure_ascii=False), "utf-8")
        checker.say(summary(result))
        if "stopped answering" in result.get("error", ""):
            break
    return done
