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
  - Stale files older than 5 minutes are swept periodically (every ~10 seconds)

See docs/superpowers/specs/2026-06-12-bridge-v0-file-ipc-pivot.md.
"""
# FL Studio MIDI Scripting API modules (resolved at runtime by FL):
import mixer       # type: ignore
import plugins     # type: ignore
import ui          # type: ignore

import json
import os
import re
import time

# This script's folder doubles as the bridge directory: app and FL both
# know how to find it. FL Studio executes scripts as strings, so __file__
# is not defined — we reconstruct the path from %USERPROFILE%. If FL ever
# starts setting __file__ in newer versions, we can switch.
BRIDGE_DIR = os.path.join(
    os.environ.get("USERPROFILE") or os.path.expanduser("~"),
    "Documents", "Image-Line", "FL Studio", "Settings", "Hardware", "FLTune Support",
)

# Files older than this in BRIDGE_DIR are swept periodically.
STALE_AGE_SECONDS = 300

_VALID_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")

# Tick counter for periodic stale-file sweep (~10 seconds at 60Hz)
_tick_count = 0
_SWEEP_EVERY_N_TICKS = 600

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
    global _tick_count
    _tick_count += 1
    if _tick_count >= _SWEEP_EVERY_N_TICKS:
        _tick_count = 0
        _sweep_stale_files()

    try:
        entries = os.listdir(BRIDGE_DIR)
    except OSError as exc:
        print("[FLTune] listdir failed: %s" % exc)
        return

    for name in entries:
        if not name.startswith("request.") or not name.endswith(".json"):
            continue
        req_path = os.path.join(BRIDGE_DIR, name)
        _process_one_request(req_path, name)
        return  # one per tick


def _process_one_request(req_path, name):
    """Handle a single request file. Always unlinks the request when done,
    even on errors, to prevent infinite retry loops."""
    try:
        # Read + parse
        try:
            with open(req_path, "r") as f:
                payload = f.read()
            req = json.loads(payload)
        except (OSError, ValueError) as exc:
            print("[FLTune] could not read %s: %s" % (name, exc))
            return  # unlink in finally

        req_id = req.get("id")
        # Validate the id
        if not isinstance(req_id, str) or not _VALID_ID.match(req_id):
            print("[FLTune] rejected request with invalid id: %r" % req_id)
            return  # unlink in finally — no response, app will time out

        # Dispatch + build response
        try:
            resp = _dispatch(req)
        except Exception as exc:  # noqa: BLE001
            print("[FLTune] dispatch failed: %s" % exc)
            resp = {"status": "error", "message": "internal error: %s" % exc}
        resp["id"] = req_id

        # Serialize + write atomically
        resp_name = "response.%s.json" % req_id
        tmp_path = os.path.join(BRIDGE_DIR, resp_name + ".tmp")
        final_path = os.path.join(BRIDGE_DIR, resp_name)
        try:
            data = json.dumps(resp)
        except (TypeError, ValueError) as exc:
            # Response not serializable — write a safe error response instead
            data = json.dumps({"id": req_id, "status": "error",
                               "message": "response not serializable: %s" % exc})

        try:
            with open(tmp_path, "w") as f:
                f.write(data)
            os.replace(tmp_path, final_path)
        except OSError as exc:
            print("[FLTune] response write failed for %s: %s" % (req_id, exc))
            _safe_unlink(tmp_path)
            # We still unlink the request in finally — leaving it would cause
            # the same write failure to repeat at 60Hz. The app will time out
            # and surface a clear error; it can retry with a new request id.

    finally:
        _safe_unlink(req_path)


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
