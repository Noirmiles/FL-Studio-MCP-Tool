"""fl_cmd — a tiny shell CLI over FLClient so a human (or Claude Code) can
drive FL Studio's control-surface bridge without launching the GUI app.

Proven working 2026-08-07: get_mixer_state, get_selected_plugin (returns
param name + normalized value + DISPLAY string), and set_param (write +
readback confirmed). This is the driver used to dial parameters when
building presets programmatically.

Prereqs:
  - FL Studio running with the "FLTune Support" control surface enabled and
    bound to the loopMIDI input (FLTune-Midi).
  - loopMIDI running with an "FLTune-Midi" virtual port.
  - Python deps: mido, python-rtmidi.

Usage:
  python bridge/tools/fl_cmd.py <op> [key=value ...]

Examples:
  python bridge/tools/fl_cmd.py get_mixer_state
  python bridge/tools/fl_cmd.py get_track_chain track=1
  python bridge/tools/fl_cmd.py get_selected_plugin track=1 slot=0
  python bridge/tools/fl_cmd.py set_param track=1 slot=0 param_index=1 value=0.8
  python bridge/tools/fl_cmd.py route_track src=1 dst=2 on=1
  python bridge/tools/fl_cmd.py set_route_send_level src=1 dst=2 value=0.4

Values that parse as int/float are coerced automatically. Exit code is 0 on
an "ok" response, 1 on any FL error or timeout (so it's scriptable).
"""
from __future__ import annotations

import json
import os
import sys

# Make `app.fl_client` importable no matter where this is run from.
_BRIDGE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _BRIDGE_ROOT not in sys.path:
    sys.path.insert(0, _BRIDGE_ROOT)

from app.fl_client import FLClient, FLClientError  # noqa: E402


def _coerce(v: str):
    for cast in (int, float):
        try:
            return cast(v)
        except ValueError:
            pass
    return v


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print("usage: fl_cmd.py <op> [key=value ...]")
        return 2

    payload: dict = {"op": argv[1]}
    for arg in argv[2:]:
        if "=" in arg:
            k, v = arg.split("=", 1)
            payload[k] = _coerce(v)

    client = FLClient(timeout_s=8.0)
    print(f"bridge_dir: {client.bridge_dir}")
    print(f"request: {json.dumps(payload)}")
    try:
        resp = client._request(payload)  # low-level: send any op verbatim
        print("RESPONSE:")
        print(json.dumps(resp, indent=1, ensure_ascii=False))
        return 0
    except FLClientError as exc:
        print(f"FLClientError: {exc}")
        return 1
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR: {type(exc).__name__}: {exc}")
        return 1
    finally:
        client.close()


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
