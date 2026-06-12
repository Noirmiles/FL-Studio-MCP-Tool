# name=FLTune Support
# url=https://github.com/Noirmiles/FLTuneSupport
# receiveFrom=
# supportedDevices=
"""FL Studio control surface — file-IPC bridge.

FL Studio's embedded Python sandboxes socket() at the C level, so we can't
host a TCP server. Instead, the app and this script communicate via JSON
files in the bridge directory (the same folder this script lives in).

Protocol:
  - App writes request.<uuid>.json   (atomic via os.replace)
  - We see it in our OnIdle callback, process it, write
    response.<uuid>.json (also atomic), then delete the request
  - Stale files older than 5 minutes are swept on each tick

See docs/superpowers/specs/2026-06-12-bridge-v0-file-ipc-pivot.md.
"""
# FL Studio MIDI Scripting API modules (resolved at runtime by FL):
import mixer       # type: ignore
import plugins     # type: ignore
import ui          # type: ignore

import json
import os
import time

# This script's folder doubles as the bridge directory: app and FL both
# know how to find it (the app uses %USERPROFILE%\Documents\Image-Line\...
# the FL script uses __file__).
BRIDGE_DIR = os.path.dirname(os.path.abspath(__file__))

# Files older than this in BRIDGE_DIR are swept on each OnIdle tick.
STALE_AGE_SECONDS = 300

# Set by OnInit; cleared by OnDeInit. Used to short-circuit OnIdle work
# if the user disables the controller without restarting FL.
_active = False


def OnInit():
    """Called by FL when the control surface is enabled."""
    global _active
    _active = True
    _sweep_stale_files()
    print("[FLTune] file-IPC bridge ready in: %s" % BRIDGE_DIR)


def OnDeInit():
    """Called by FL when the control surface is disabled or FL shuts down."""
    global _active
    _active = False
    print("[FLTune] stopped")


def OnIdle():
    """FL calls this on its main thread roughly every 16ms.

    We process at most one request per tick to keep the main thread
    responsive. Bursts of requests just take a couple extra ticks to drain,
    which the user can't perceive at 60Hz.
    """
    if not _active:
        return
    try:
        _poll_once()
    except Exception as exc:  # noqa: BLE001 — log + continue, never raise out of OnIdle
        print("[FLTune] poll error: %s" % exc)


def _poll_once():
    """Find one pending request and respond to it. Returns silently if none."""
    try:
        entries = os.listdir(BRIDGE_DIR)
    except OSError as exc:
        print("[FLTune] listdir failed: %s" % exc)
        return

    for name in entries:
        if not name.startswith("request.") or not name.endswith(".json"):
            continue
        req_path = os.path.join(BRIDGE_DIR, name)
        try:
            with open(req_path, "r") as f:
                payload = f.read()
            req = json.loads(payload)
        except (OSError, ValueError) as exc:
            print("[FLTune] could not read %s: %s" % (name, exc))
            _safe_unlink(req_path)
            continue

        req_id = req.get("id")
        resp = _dispatch(req)
        resp["id"] = req_id  # round-trip the id so the app can match

        resp_name = "response.%s.json" % req_id
        tmp_path = os.path.join(BRIDGE_DIR, resp_name + ".tmp")
        final_path = os.path.join(BRIDGE_DIR, resp_name)
        try:
            with open(tmp_path, "w") as f:
                f.write(json.dumps(resp))
            os.replace(tmp_path, final_path)  # atomic publication
        except OSError as exc:
            print("[FLTune] could not write response for %s: %s" % (req_id, exc))
            _safe_unlink(tmp_path)
            _safe_unlink(req_path)
            return

        _safe_unlink(req_path)
        return  # one per tick


def _dispatch(req):
    op = req.get("op")
    if op == "get_selected_plugin":
        return _get_selected_plugin()
    return {"status": "error", "message": "unknown op: %r" % op}


# Note: FL Studio's MIDI Scripting API is not documented as thread-safe.
# Because we use OnIdle (which fires on FL's main thread, just like
# OnMidiMsg) all plugins.* / mixer.* calls happen on the safe thread.
# This is a deliberate upgrade from the original _thread-based design.
def _get_selected_plugin():
    try:
        track = mixer.trackNumber()
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "message": "mixer.trackNumber failed: %s" % exc}

    slot = 0  # v0: hardcoded; B will lift this
    try:
        name = plugins.getPluginName(track, slot, 0)  # third arg: useFL
    except Exception as exc:  # noqa: BLE001
        print("[FLTune] getPluginName failed: %s" % exc)
        name = ""

    if not name:
        return {
            "status": "ok",
            "track": track,
            "slot": slot,
            "plugin_name": None,
            "params": [],
        }

    try:
        count = plugins.getParamCount(track, slot)
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "message": "getParamCount failed: %s" % exc}

    params = []
    for i in range(count):
        try:
            pname = plugins.getParamName(i, track, slot)
            pvalue = plugins.getParamValue(i, track, slot)
        except Exception as exc:  # noqa: BLE001
            print("[FLTune] param %d read failed: %s" % (i, exc))
            continue
        params.append({"index": i, "name": pname, "value": float(pvalue)})

    return {
        "status": "ok",
        "track": track,
        "slot": slot,
        "plugin_name": name,
        "params": params,
    }


def _sweep_stale_files():
    """Remove leftover request/response files from prior runs."""
    now = time.time()
    try:
        entries = os.listdir(BRIDGE_DIR)
    except OSError:
        return
    for name in entries:
        if not (name.startswith("request.") or name.startswith("response.")):
            continue
        path = os.path.join(BRIDGE_DIR, name)
        try:
            age = now - os.path.getmtime(path)
            if age > STALE_AGE_SECONDS:
                _safe_unlink(path)
        except OSError:
            pass


def _safe_unlink(path):
    try:
        os.remove(path)
    except OSError:
        pass
