# name=FLTune Support
# url=https://github.com/Noirmiles/FLTuneSupport
# receiveFrom=
# supportedDevices=
"""FL Studio control surface — MIDI-triggered file-IPC bridge.

FL Studio's embedded Python sandboxes socket() at the C level (TCP
impossible) AND FL only fires our hooks in response to incoming MIDI
traffic (OnIdle is never called for us). So:

  - Data flows through JSON files in the bridge directory
  - A tiny MIDI wake message from the app fires OnMidiMsg, which is
    our trigger to scan the bridge dir for pending request files

Protocol:
  1. App writes request.<uuid>.json   (atomic via os.replace)
  2. App sends a MIDI message to FLTune-Midi
  3. Our OnMidiMsg drains all pending request files, dispatches each,
     writes response.<uuid>.json (atomic), deletes the request
  4. App polls for the response file

Stale files older than 5 minutes are swept on each wake.
"""
# FL Studio MIDI Scripting API modules (resolved at runtime by FL):
import mixer       # type: ignore
import plugins     # type: ignore
import ui          # type: ignore

import json
import os
import re
import time

# Reconstruct the bridge directory from %USERPROFILE%. FL scripts run
# as exec()'d strings, so __file__ is undefined.
BRIDGE_DIR = os.path.join(
    os.environ.get("USERPROFILE") or os.path.expanduser("~"),
    "Documents", "Image-Line", "FL Studio", "Settings", "Hardware", "FLTune Support",
)

STALE_AGE_SECONDS = 300
_VALID_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
_active = False


def OnInit():
    """Called by FL when the control surface is enabled."""
    global _active
    _active = True
    _sweep_stale_files()
    print("[FLTune] MIDI-triggered file-IPC bridge ready in: %s" % BRIDGE_DIR)


def OnDeInit():
    """Called by FL when the control surface is disabled or FL shuts down."""
    global _active
    _active = False
    print("[FLTune] stopped")


def OnMidiMsg(event):
    """ANY incoming MIDI message on the controller's port wakes us up.

    The app uses this as a "go check the bridge dir" signal. We don't
    care what the message is — we drain whatever pending requests are
    there and write responses.

    Marking the event as handled prevents FL from doing its default
    interpretation (which would route the wake CC into the FL Studio
    automation system, possibly bumping a knob).
    """
    if not _active:
        return
    event.handled = True
    try:
        _drain_pending_requests()
    except Exception as exc:  # noqa: BLE001 — log + continue, never raise out of OnMidiMsg
        print("[FLTune] drain error: %s" % exc)


def OnSysEx(event):
    """SysEx also wakes us — for app implementations that prefer SysEx pings."""
    if not _active:
        return
    try:
        _drain_pending_requests()
    except Exception as exc:  # noqa: BLE001
        print("[FLTune] drain error (sysex): %s" % exc)


def _drain_pending_requests():
    """Process every pending request file the app left in the bridge dir."""
    _sweep_stale_files()
    try:
        entries = os.listdir(BRIDGE_DIR)
    except OSError as exc:
        print("[FLTune] listdir failed: %s" % exc)
        return

    for name in sorted(entries):
        if not name.startswith("request.") or not name.endswith(".json"):
            continue
        req_path = os.path.join(BRIDGE_DIR, name)
        _process_one_request(req_path, name)


def _process_one_request(req_path, name):
    """Handle a single request file. Always unlinks the request when done,
    even on errors, to prevent infinite retry loops."""
    try:
        try:
            with open(req_path, "r") as f:
                payload = f.read()
            req = json.loads(payload)
        except (OSError, ValueError) as exc:
            print("[FLTune] could not read %s: %s" % (name, exc))
            return  # unlink in finally

        req_id = req.get("id")
        if not isinstance(req_id, str) or not _VALID_ID.match(req_id):
            print("[FLTune] rejected request with invalid id: %r" % req_id)
            return

        try:
            resp = _dispatch(req)
        except Exception as exc:  # noqa: BLE001
            print("[FLTune] dispatch failed: %s" % exc)
            resp = {"status": "error", "message": "internal error: %s" % exc}
        resp["id"] = req_id

        resp_name = "response.%s.json" % req_id
        tmp_path = os.path.join(BRIDGE_DIR, resp_name + ".tmp")
        final_path = os.path.join(BRIDGE_DIR, resp_name)
        try:
            data = json.dumps(resp)
        except (TypeError, ValueError) as exc:
            data = json.dumps({"id": req_id, "status": "error",
                               "message": "response not serializable: %s" % exc})

        try:
            with open(tmp_path, "w") as f:
                f.write(data)
            os.replace(tmp_path, final_path)
        except OSError as exc:
            print("[FLTune] response write failed for %s: %s" % (req_id, exc))
            _safe_unlink(tmp_path)

    finally:
        _safe_unlink(req_path)


def _dispatch(req):
    op = req.get("op")
    if op == "get_selected_plugin":
        return _get_selected_plugin()
    return {"status": "error", "message": "unknown op: %r" % op}


def _get_selected_plugin():
    try:
        track = mixer.trackNumber()
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "message": "mixer.trackNumber failed: %s" % exc}

    slot = 0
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
