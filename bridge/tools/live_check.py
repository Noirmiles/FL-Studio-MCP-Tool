"""Check the MCP server against a running FL Studio.

Use a SCRATCH project. Changes one mixer track through the real tools, reads
each change back, undoes it, and confirms the original values returned.

    python tools/live_check.py --track 1 --send-to 2

Put Fruity Parametric EQ 2 on the track to include the plugin checks, and
start playback first to include the audio check.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import anyio  # noqa: E402
from mcp import Client  # noqa: E402

from fltune.mcp_server import build_server  # noqa: E402

EQ = "fruity parametric eq 2"


def _close(a: dict, b: dict) -> bool:
    return all(abs(a[k] - b[k]) < 0.01 if isinstance(b[k], float) else a[k] == b[k] for k in b)


async def run(server, track: int, send_to: int) -> list[tuple[str, str, str]]:
    """[(check, "pass" | "FAIL" | "skipped", detail)]"""
    report: list[tuple[str, str, str]] = []

    async with Client(server) as c:
        async def call(name: str, **args) -> dict:
            r = await c.call_tool(name, args)
            if r.is_error:
                raise RuntimeError(r.content[0].text)
            return json.loads(r.content[0].text)

        async def check(name: str, body) -> None:
            try:
                report.append((name, "pass", str(await body() or "")))
            except Exception as exc:  # noqa: BLE001
                report.append((name, "FAIL", str(exc)))

        def expect(ok: bool, detail: object) -> None:
            if not ok:
                raise RuntimeError(f"unexpected result: {detail}")

        async def undo() -> None:
            result = await call("undo_last")
            expect(result.get("ok") is True, result)

        status = await call("fl_status")
        report.append(("connection", "pass" if status["connected"] else "FAIL", str(status)))
        if not status["connected"]:
            return report

        tempo = status["tempo"]
        report.append(("tempo", "pass" if 10 <= tempo <= 522 else "FAIL", f"{tempo:g} BPM"))

        before = await call("get_track", track=track)
        playing = (await call("get_mixer"))["playing"]

        for field, value in (("volume", 0.6), ("pan", -0.5),
                             ("muted", not before["muted"]), ("soloed", not before["soloed"])):
            async def change(field=field, value=value):
                after = (await call("set_track", track=track, **{field: value}))["after"]
                try:
                    expect(_close(after, {field: value}), after)
                finally:
                    await undo()
                now = await call("get_track", track=track)
                expect(_close(now, {field: before[field]}), now)
            await check(f"{field}: change, read back, undo", change)

        async def send():
            routed = any(s["to_track"] == send_to for s in before["sends"])
            expect(not routed, f"track {track} already sends to {send_to}; pick another --send-to")
            levels = status["can_set_send_levels"]
            args = {"level": 0.3} if levels else {}
            sends = (await call("set_send", from_track=track, to_track=send_to, **args))["sends"]
            try:
                expect(any(s["to_track"] == send_to and (not levels or (
                    s["level"] is not None and abs(s["level"] - 0.3) < 0.01)) for s in sends), sends)
            finally:
                await undo()
            expect((await call("get_track", track=track))["sends"] == before["sends"], "send remains")
            return "" if levels else "on/off only; this FL can't set send levels"
        await check("send: create, undo", send)

        eq = next((p for p in before["plugins"] if p["plugin"].lower() == EQ), None)
        if eq is None:
            report.append(("plugin settings", "skipped", f"no Fruity Parametric EQ 2 on track {track}"))
        else:
            async def eq_write():
                where = {"track": track, "slot": eq["slot"]}
                found = (await call("get_plugin_params", **where, name_contains="freq"))["params"]
                expect(len(found) >= 2, found)
                first, second = found[:2]
                out = await call("set_plugin_params", **where, plugin=eq["plugin"], changes=[
                    {"index": first["index"], "value": 250, "unit": "Hz"},
                    {"index": second["index"], "value": 0.7}])
                try:
                    expect(out["all_ok"], out)
                finally:
                    await undo()
                now = {p["index"]: p["value"] for p in
                       (await call("get_plugin_params", **where, name_contains="freq"))["params"]}
                expect(all(abs(now[p["index"]] - p["value"]) < 0.005 for p in (first, second)), now)
                return f"250 Hz shows as {out['results'][0]['display']!r}"
            await check("plugin batch with Hz, undo", eq_write)

        if playing:
            async def audio():
                return (await call("analyze_audio", seconds=4))["loudness"]
            await check("audio analysis", audio)
        else:
            report.append(("audio analysis", "skipped", "FL Studio is not playing"))
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--track", type=int, required=True, help="scratch mixer track to change")
    ap.add_argument("--send-to", type=int, required=True, help="track it doesn't send to yet")
    args = ap.parse_args()
    report = anyio.run(run, build_server(), args.track, args.send_to)
    for name, result, detail in report:
        print(f"{result:8} {name}" + (f"  ({detail})" if detail else ""))
    return 1 if any(r == "FAIL" for _, r, _ in report) else 0


if __name__ == "__main__":
    raise SystemExit(main())
