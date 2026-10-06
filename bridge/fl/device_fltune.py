# name=FLTune Support
# url=https://github.com/Noirmiles/FLTuneSupport
# receiveFrom=
# supportedDevices=
"""FL Studio control surface — MIDI-triggered file-IPC bridge.

FL Studio's embedded Python sandboxes BOTH socket() AND os.remove /
os.replace at the C level. So:

  - Data flows through JSON files in the bridge directory
  - FL is read+write only; the APP handles all file deletion
  - A MIDI wake message from the app fires OnMidiMsg, which scans
    the bridge dir for any unseen request files
  - FL tracks processed request IDs in memory (the _seen_ids set)
    so it doesn't re-process the same file twice
  - Response files are newline-terminated so the app can detect
    partial writes and retry

Protocol:
  1. App writes request.<uuid>.json
  2. App sends a MIDI message to FLTune-Midi
  3. Our OnMidiMsg scans for unseen request files, dispatches each,
     writes response.<uuid>.json (newline-terminated)
  4. App polls for the response file; on JSON parse failure, retries
     (covers the partial-write race since we can't os.replace)
  5. App deletes both request and response files after reading
"""
# FL Studio MIDI Scripting API modules (resolved at runtime by FL):
import mixer       # type: ignore
import plugins     # type: ignore
import ui          # type: ignore
import general     # type: ignore
import transport   # type: ignore

import json
import os
import re

# Reconstruct the bridge directory from %USERPROFILE%. FL scripts run
# as exec()'d strings, so __file__ is undefined.
BRIDGE_DIR = os.path.join(
    os.environ.get("USERPROFILE") or os.path.expanduser("~"),
    "Documents", "Image-Line", "FL Studio", "Settings", "Hardware", "FLTune Support",
)

_VALID_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
_active = False

# In-memory record of request IDs we've already processed. Bounded
# below — when it gets too big we just clear it. False-positive cost
# (re-processing a request) is small.
_seen_ids = set()
_MAX_SEEN_IDS = 1000


def OnInit():
    """Called by FL when the control surface is enabled."""
    global _active, _seen_ids
    _active = True
    _seen_ids = set()
    print("[FLTune] MIDI-triggered file-IPC bridge ready in: %s" % BRIDGE_DIR)


def OnDeInit():
    """Called by FL when the control surface is disabled or FL shuts down."""
    global _active
    _active = False
    print("[FLTune] stopped")


def OnMidiMsg(event):
    """ANY incoming MIDI message wakes us. The app uses this as a
    'go check the bridge dir' signal."""
    if not _active:
        return
    event.handled = True
    try:
        _drain_pending_requests()
    except Exception as exc:  # noqa: BLE001
        print("[FLTune] drain error: %s" % exc)


def OnSysEx(event):
    """SysEx also wakes us — for apps that prefer SysEx pings."""
    if not _active:
        return
    try:
        _drain_pending_requests()
    except Exception as exc:  # noqa: BLE001
        print("[FLTune] drain error (sysex): %s" % exc)


def _drain_pending_requests():
    """Process every pending request file the app left in the bridge dir.

    We cannot delete files (sandboxed). Instead we track seen IDs in
    memory; the app is responsible for cleanup after reading our
    response."""
    global _seen_ids
    if len(_seen_ids) > _MAX_SEEN_IDS:
        _seen_ids = set()

    try:
        entries = os.listdir(BRIDGE_DIR)
    except OSError as exc:
        print("[FLTune] listdir failed: %s" % exc)
        return

    for name in sorted(entries):
        if not name.startswith("request.") or not name.endswith(".json"):
            continue
        # request.<id>.json  →  id is the middle chunk
        req_id_candidate = name[len("request."):-len(".json")]
        if req_id_candidate in _seen_ids:
            continue
        req_path = os.path.join(BRIDGE_DIR, name)
        _process_one_request(req_path, name, req_id_candidate)


def _process_one_request(req_path, name, req_id_candidate):
    """Read the request, dispatch, write the response. Marks the id
    as seen no matter what so we don't loop on it."""
    global _seen_ids

    # Mark seen BEFORE doing anything — a hard exception during
    # processing must not cause us to re-attempt at next wake.
    _seen_ids.add(req_id_candidate)

    try:
        with open(req_path, "r") as f:
            payload = f.read()
        req = json.loads(payload)
    except (OSError, ValueError) as exc:
        print("[FLTune] could not read %s: %s" % (name, exc))
        return

    req_id = req.get("id")
    if not isinstance(req_id, str) or not _VALID_ID.match(req_id):
        print("[FLTune] rejected request with invalid id: %r" % req_id)
        return
    # Defensive: if the embedded id differs from the filename id, use
    # the embedded one (that's what the app polls for).
    if req_id != req_id_candidate:
        _seen_ids.add(req_id)

    try:
        resp = _dispatch(req)
    except Exception as exc:  # noqa: BLE001
        print("[FLTune] dispatch failed: %s" % exc)
        resp = {"status": "error", "message": "internal error: %s" % exc}
    resp["id"] = req_id

    try:
        data = json.dumps(resp)
    except (TypeError, ValueError) as exc:
        data = json.dumps({
            "id": req_id, "status": "error",
            "message": "response not serializable: %s" % exc,
        })

    # Write the response directly. We can't os.replace, so the app
    # detects partial-write races by checking that the body parses as
    # JSON and ends with our terminator newline.
    resp_path = os.path.join(BRIDGE_DIR, "response.%s.json" % req_id)
    try:
        with open(resp_path, "w") as f:
            f.write(data)
            f.write("\n")  # completion marker
    except OSError as exc:
        print("[FLTune] response write failed for %s: %s" % (req_id, exc))


def _resolve_track_slot(req):
    """Return (track, slot).
    - track: explicit if given, else current focused mixer track
    - slot: explicit if given, else SCAN slots 0..9 on track and use the
            first non-empty one (so a user with bx_glue only in Slot 2
            still sees it).
    """
    track = req.get("track")
    if not isinstance(track, int) or track < 0:
        try:
            track = mixer.trackNumber()
        except Exception:
            track = 0

    slot = req.get("slot")
    if isinstance(slot, int) and slot >= 0:
        return track, slot

    # No explicit slot — scan for first non-empty slot on this track.
    for candidate in range(20):
        try:
            name = plugins.getPluginName(track, candidate, 0)
        except Exception:
            name = ""
        if name:
            return track, candidate
    # Track is empty across slots 0..9; fall back to 0 so the standard
    # "no plugin" response path runs.
    return track, 0


def _dispatch(req):
    op = req.get("op")
    if op == "get_selected_plugin":
        return _get_selected_plugin(req)
    if op == "set_param":
        return _set_param(req)
    if op == "set_params":
        return _set_params(req)
    if op == "get_params":
        return _get_params(req)
    if op == "step_param":
        return _step_param(req)
    if op == "get_all_tracks":
        return _get_all_tracks(req)
    if op == "get_track_chain":
        return _get_track_chain(req)
    if op == "get_routing":
        return _get_routing(req)
    if op == "get_tempo":
        return _get_tempo(req)
    if op == "get_mixer_state":
        return _get_mixer_state(req)
    if op == "set_track_volume":
        return _set_track_volume(req)
    if op == "set_track_pan":
        return _set_track_pan(req)
    if op == "mute_track":
        return _mute_track(req)
    if op == "solo_track":
        return _solo_track(req)
    if op == "route_track":
        return _route_track(req)
    if op == "set_route_send_level":
        return _set_route_send_level(req)
    if op == "transport_play":
        return _transport_play(req)
    if op == "transport_stop":
        return _transport_stop(req)
    if op == "transport_record":
        return _transport_record(req)
    if op == "select_track":
        return _select_track(req)
    return {"status": "error", "message": "unknown op: %r" % op}


def _select_track(req):
    """Focus a mixer track via the API.

    UI automation that clicks the FX-slot column MUST call this first: that
    column always shows whichever track is currently selected, so clicking
    it without selecting the target track edits the WRONG track's slots.
    """
    track = req.get("track")
    if not isinstance(track, int) or track < 0:
        return {"status": "error", "message": "track must be a non-negative int"}
    try:
        mixer.setTrackNumber(track)
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "message": "setTrackNumber failed: %s" % exc}
    try:
        now = mixer.trackNumber()
    except Exception:
        now = track
    return {"status": "ok", "track": now}


def _set_param(req):
    track, slot = _resolve_track_slot(req)

    try:
        param_index = int(req.get("param_index"))
        value = float(req.get("value"))
    except (TypeError, ValueError) as exc:
        return {"status": "error", "message": "bad param_index or value: %s" % exc}
    if not (0.0 <= value <= 1.0):
        return {"status": "error", "message": "value must be 0.0..1.0"}

    # FL 2025 expects (value, paramIndex, track, slot) — NOT the
    # (value, paramIndex, slot, track) order shown in some legacy docs.
    # Verified empirically on 2026-06-12 via the multi-candidate probe.
    try:
        plugins.setParamValue(value, param_index, track, slot)
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "message": "setParamValue failed: %s" % exc}

    return {"status": "ok"}


# Upper bound on writes in one set_params batch. Everything runs inside a
# single OnMidiMsg callback, so an unbounded batch would stall FL's UI.
_MAX_BATCH_WRITES = 256


def _set_params(req):
    """Apply N param writes to ONE plugin and read each back, in one round trip.

    A bad write doesn't abort the batch: `results` matches `writes`
    position for position and each entry carries its own status. Each
    param's `before` is read just ahead of its own write (the app's undo
    snapshot). The read-back runs after ALL writes so linked params report
    the value they settled on, not the value we asked for.
    """
    writes = req.get("writes")
    if not isinstance(writes, list) or not writes:
        return {"status": "error", "message": "writes must be a non-empty list"}
    if len(writes) > _MAX_BATCH_WRITES:
        return {
            "status": "error",
            "message": "too many writes: %d (max %d)" % (len(writes), _MAX_BATCH_WRITES),
        }

    track, slot = _resolve_track_slot(req)
    try:
        name = plugins.getPluginName(track, slot, 0)
    except Exception:  # noqa: BLE001
        name = ""
    if not name:
        # Same wording FL uses for a single set_param on an empty slot, so
        # the app's dead-target handling catches both.
        return {
            "status": "error",
            "message": "Plugin not valid: no plugin at track %d slot %d" % (track, slot),
        }
    # Undo passes the plugin it recorded values for; refuse to write those
    # values into a different plugin that has since taken the slot.
    expect = req.get("expect_plugin")
    if isinstance(expect, str) and expect and expect != name:
        return {
            "status": "error",
            "message": "plugin changed: expected %r at track %d slot %d, found %r"
                       % (expect, track, slot, name),
        }

    results = []
    for w in writes:
        try:
            param_index = int(w.get("param_index"))
            value = float(w.get("value"))
        except (AttributeError, TypeError, ValueError) as exc:
            results.append({
                "param_index": -1, "status": "error",
                "message": "bad param_index or value: %s" % exc,
            })
            continue
        if not (0.0 <= value <= 1.0):
            results.append({
                "param_index": param_index, "status": "error",
                "message": "value must be 0.0..1.0",
            })
            continue
        # Snapshot for undo. None = unreadable, so the app won't offer to
        # restore it.
        try:
            before = float(plugins.getParamValue(param_index, track, slot))
        except Exception:  # noqa: BLE001
            before = None
        try:
            plugins.setParamValue(value, param_index, track, slot)
        except Exception as exc:  # noqa: BLE001
            results.append({
                "param_index": param_index, "status": "error",
                "message": "setParamValue failed: %s" % exc,
            })
            continue
        results.append({"param_index": param_index, "status": "ok", "before": before})

    for r in results:
        if r["status"] != "ok":
            continue
        try:
            r["value"] = float(plugins.getParamValue(r["param_index"], track, slot))
        except Exception as exc:  # noqa: BLE001
            r["status"] = "error"
            r["message"] = "read-back failed: %s" % exc
            continue
        try:
            display = plugins.getParamValueString(r["param_index"], track, slot)
        except Exception:  # noqa: BLE001
            display = ""
        r["display"] = "" if display is None else str(display)

    return {
        "status": "ok", "track": track, "slot": slot,
        "plugin_name": name, "results": results,
    }


def _get_params(req):
    """Read name, value and display for chosen params of ONE plugin.

    The cheap alternative to get_selected_plugin when the caller already
    knows which indices it cares about. Also how the app reads a display
    string that has settled: FL updates displays a beat AFTER
    setParamValue, so the read-back inside set_params can still show the
    previous text. Unreadable indices are left out of `params`.
    """
    indices = req.get("indices")
    if not isinstance(indices, list) or not indices:
        return {"status": "error", "message": "indices must be a non-empty list"}
    if len(indices) > _MAX_BATCH_WRITES:
        return {
            "status": "error",
            "message": "too many indices: %d (max %d)" % (len(indices), _MAX_BATCH_WRITES),
        }

    track, slot = _resolve_track_slot(req)
    try:
        name = plugins.getPluginName(track, slot, 0)
    except Exception:  # noqa: BLE001
        name = ""
    if not name:
        return {
            "status": "error",
            "message": "Plugin not valid: no plugin at track %d slot %d" % (track, slot),
        }

    params = []
    for raw in indices:
        try:
            i = int(raw)
            pname = plugins.getParamName(i, track, slot)
            pvalue = float(plugins.getParamValue(i, track, slot))
        except Exception:  # noqa: BLE001
            continue
        try:
            pdisplay = plugins.getParamValueString(i, track, slot)
        except Exception:  # noqa: BLE001
            pdisplay = ""
        params.append({
            "index": i,
            "name": "" if pname is None else str(pname),
            "value": pvalue,
            "display": "" if pdisplay is None else str(pdisplay),
        })
    return {
        "status": "ok", "track": track, "slot": slot,
        "plugin_name": name, "params": params,
    }


def _step_param(req):
    """Walk a param value up or down until its display string changes.

    Used for discrete (enum) params like "HARD"/"SOFT" or toggles, where
    the underlying float→display mapping isn't 1:1 with our 0..1 slider.
    Probes in 0.02 increments (50 iterations covers the full 0..1 range).
    Returns the new value + display so the app updates without a re-read.
    """
    track, slot = _resolve_track_slot(req)
    try:
        param_index = int(req.get("param_index"))
        direction = int(req.get("direction"))  # +1 or -1
    except (TypeError, ValueError) as exc:
        return {"status": "error", "message": "bad param_index or direction: %s" % exc}
    if direction not in (-1, 1):
        return {"status": "error", "message": "direction must be -1 or +1"}

    try:
        cur_value = float(plugins.getParamValue(param_index, track, slot))
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "message": "getParamValue failed: %s" % exc}
    try:
        cur_display = plugins.getParamValueString(param_index, track, slot)
    except Exception:  # noqa: BLE001
        cur_display = ""

    step = 0.02 * direction
    candidate = cur_value
    for _ in range(50):
        candidate = max(0.0, min(1.0, candidate + step))
        if candidate == cur_value:
            # Hit the 0.0 / 1.0 boundary without finding a different display.
            return {
                "status": "ok",
                "value": cur_value,
                "display": cur_display,
                "changed": False,
            }
        try:
            plugins.setParamValue(candidate, param_index, track, slot)
        except Exception:  # noqa: BLE001
            return {
                "status": "ok",
                "value": cur_value,
                "display": cur_display,
                "changed": False,
            }
        try:
            new_display = plugins.getParamValueString(param_index, track, slot)
        except Exception:  # noqa: BLE001
            new_display = ""
        if new_display != cur_display:
            return {
                "status": "ok",
                "value": candidate,
                "display": new_display,
                "changed": True,
            }
    # Iteration cap hit — restore and report no change.
    try:
        plugins.setParamValue(cur_value, param_index, track, slot)
    except Exception:  # noqa: BLE001
        pass
    return {
        "status": "ok",
        "value": cur_value,
        "display": cur_display,
        "changed": False,
    }


def _get_all_tracks(req):
    try:
        count = mixer.trackCount()
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "message": "trackCount failed: %s" % exc}

    tracks = []
    for i in range(count):
        try:
            tracks.append({
                "idx": i,
                "name": mixer.getTrackName(i),
                "volume": float(mixer.getTrackVolume(i)),
                "pan": float(mixer.getTrackPan(i)),
                "muted": bool(mixer.isTrackMuted(i)),
                "soloed": bool(mixer.isTrackSolo(i)),
            })
        except Exception as exc:  # noqa: BLE001
            print("[FLTune] track %d read failed: %s" % (i, exc))
            continue
    return {"status": "ok", "tracks": tracks}


def _get_track_chain(req):
    track = req.get("track")
    if not isinstance(track, int) or track < 0:
        return {"status": "error", "message": "track index required and must be >= 0"}

    slots = []
    # FL Studio 2024+ has 10 mixer effect slots (visible Slot 1..10, internal
    # 0..9).  We scan 20 to be safe in case any FL build expanded this.
    for slot in range(20):
        try:
            name = plugins.getPluginName(track, slot, 0)
        except Exception:  # noqa: BLE001
            name = ""
        if not name:
            continue
        try:
            count = plugins.getParamCount(track, slot)
        except Exception:  # noqa: BLE001
            count = 0
        slots.append({
            "slot": slot,
            "plugin_name": name,
            "param_count": int(count),
        })
    return {"status": "ok", "track": track, "slots": slots}


def _get_routing(req):
    track = req.get("track")
    if not isinstance(track, int) or track < 0:
        return {"status": "error", "message": "track index required and must be >= 0"}

    try:
        count = mixer.trackCount()
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "message": "trackCount failed: %s" % exc}

    sends = []
    for dst in range(count):
        if dst == track:
            continue
        try:
            active = mixer.getRouteSendActive(track, dst)
        except Exception:  # noqa: BLE001
            active = 0
        if active:
            sends.append({"src": track, "dst": dst, "level": 1.0})
    return {"status": "ok", "track": track, "sends": sends}


def _get_tempo(req):
    try:
        return {"status": "ok", "tempo": float(general.getTempo())}
    except Exception as exc:  # noqa: BLE001
        # Fallback: some FL builds expose tempo via mixer.
        try:
            return {"status": "ok", "tempo": float(mixer.getCurrentTempo())}
        except Exception:  # noqa: BLE001
            return {"status": "error", "message": "tempo unavailable: %s" % exc}


def _get_mixer_state(req):
    tracks_resp = _get_all_tracks(req)
    if tracks_resp["status"] != "ok":
        return tracks_resp

    master_chain = _get_track_chain({"track": 0}).get("slots", [])

    try:
        count = mixer.trackCount()
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "message": "trackCount failed: %s" % exc}

    try:
        focused = mixer.trackNumber()
    except Exception:  # noqa: BLE001
        focused = 0

    # Routing: only scan sends FROM the focused track. The full N x N matrix
    # (~16k FL API calls on a 126-track project) was timing out the 5s
    # client deadline. Per-track routing can be fetched lazily via the
    # `get_routing` op when the user selects a different track in the UI.
    routing = []
    for dst in range(count):
        if dst == focused:
            continue
        try:
            if mixer.getRouteSendActive(focused, dst):
                routing.append({"src": focused, "dst": dst, "level": 1.0})
        except Exception:  # noqa: BLE001
            continue

    try:
        is_playing = bool(transport.isPlaying())
    except Exception:  # noqa: BLE001
        is_playing = False

    tempo_resp = _get_tempo({})
    tempo = tempo_resp.get("tempo", 0.0) if tempo_resp["status"] == "ok" else 0.0

    return {
        "status": "ok",
        "focused_track": focused,
        "is_playing": is_playing,
        "tempo": float(tempo),
        "tracks": tracks_resp["tracks"],
        "master_chain": master_chain,
        "routing": routing,
    }


def _get_selected_plugin(req):
    track, slot = _resolve_track_slot(req)
    try:
        name = plugins.getPluginName(track, slot, 0)  # third arg: useFL
    except Exception:  # noqa: BLE001
        # Common when the focused track has no plugin in the resolved slot.
        # Downstream treats empty name as "no plugin" and returns plugin_name=None,
        # so this fires every auto-refresh tick on empty tracks. Silent on purpose.
        name = ""

    try:
        track_name = mixer.getTrackName(track)
    except Exception:  # noqa: BLE001
        track_name = ""

    if not name:
        return {
            "status": "ok",
            "track": track,
            "slot": slot,
            "track_name": track_name,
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
        # Filter automation-slot noise — most Waves plugins expose thousands
        # of unnamed parameters for the FL automation system. We only care
        # about the named ones (the actual knobs the user sees).
        if not pname or not pname.strip():
            continue
        # Display string (e.g. "63 Hz" or "-12.4 dB"). Optional — some plugins
        # don't implement it cleanly. Fall back to empty string.
        try:
            pdisplay = plugins.getParamValueString(i, track, slot)
        except Exception:
            pdisplay = ""
        if pdisplay is None:
            pdisplay = ""
        params.append({
            "index": i,
            "name": pname,
            "value": float(pvalue),
            "display": str(pdisplay),
        })

    return {
        "status": "ok",
        "track": track,
        "slot": slot,
        "track_name": track_name,
        "plugin_name": name,
        "params": params,
    }


# --- Mixer + transport write ops (Phase 3, Task 5) ----------------------
#
# FL's mute/solo/record APIs are TOGGLES — they have no "set state" form.
# So the on/off ops below read the current state and only invoke the
# toggling API when the system would otherwise be in the wrong state.
#
# Mixer writes answer with `before` / `after` so the app can snapshot and
# undo in the same round trip. Either is None when FL can't report it.

def _read(fn, *args):
    """fn(*args) as a float, or None if this FL build can't answer."""
    try:
        return float(fn(*args))
    except Exception:  # noqa: BLE001
        return None


def _send_level(src, dst):
    # The getter's name differs across FL API versions.
    getter = getattr(mixer, "getRouteSendLevel", None) or getattr(mixer, "getRouteToLevel", None)
    if getter is None:
        return None
    return _read(getter, src, dst)


def _set_track_volume(req):
    try:
        track = int(req.get("track"))
        value = float(req.get("value"))
    except (TypeError, ValueError) as exc:
        return {"status": "error", "message": "bad track or value: %s" % exc}
    if track < 0:
        return {"status": "error", "message": "track must be >= 0"}
    if not (0.0 <= value <= 1.0):
        return {"status": "error", "message": "value must be 0.0..1.0"}
    before = _read(mixer.getTrackVolume, track)
    try:
        mixer.setTrackVolume(track, value)
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "message": "setTrackVolume failed: %s" % exc}
    return {"status": "ok", "before": before, "after": _read(mixer.getTrackVolume, track)}


def _set_track_pan(req):
    try:
        track = int(req.get("track"))
        value = float(req.get("value"))
    except (TypeError, ValueError) as exc:
        return {"status": "error", "message": "bad track or value: %s" % exc}
    if track < 0:
        return {"status": "error", "message": "track must be >= 0"}
    if not (0.0 <= value <= 1.0):
        return {"status": "error", "message": "value must be 0.0..1.0"}
    before = _read(mixer.getTrackPan, track)
    try:
        mixer.setTrackPan(track, value)
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "message": "setTrackPan failed: %s" % exc}
    return {"status": "ok", "before": before, "after": _read(mixer.getTrackPan, track)}


def _mute_track(req):
    try:
        track = int(req.get("track"))
        on = int(req.get("on"))
    except (TypeError, ValueError) as exc:
        return {"status": "error", "message": "bad track or on: %s" % exc}
    if track < 0:
        return {"status": "error", "message": "track must be >= 0"}
    if on not in (0, 1):
        return {"status": "error", "message": "on must be 0 or 1"}
    try:
        current = mixer.isTrackMuted(track)
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "message": "isTrackMuted failed: %s" % exc}
    if bool(current) != bool(on):
        try:
            mixer.muteTrack(track)  # toggles
        except Exception as exc:  # noqa: BLE001
            return {"status": "error", "message": "muteTrack failed: %s" % exc}
    return {
        "status": "ok", "before": 1.0 if current else 0.0,
        "after": _read(mixer.isTrackMuted, track),
    }


def _solo_track(req):
    try:
        track = int(req.get("track"))
        on = int(req.get("on"))
    except (TypeError, ValueError) as exc:
        return {"status": "error", "message": "bad track or on: %s" % exc}
    if track < 0:
        return {"status": "error", "message": "track must be >= 0"}
    if on not in (0, 1):
        return {"status": "error", "message": "on must be 0 or 1"}
    try:
        current = mixer.isTrackSolo(track)
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "message": "isTrackSolo failed: %s" % exc}
    if bool(current) != bool(on):
        try:
            mixer.soloTrack(track)  # toggles
        except Exception as exc:  # noqa: BLE001
            return {"status": "error", "message": "soloTrack failed: %s" % exc}
    return {
        "status": "ok", "before": 1.0 if current else 0.0,
        "after": _read(mixer.isTrackSolo, track),
    }


def _route_track(req):
    try:
        src = int(req.get("src"))
        dst = int(req.get("dst"))
        on = int(req.get("on"))
    except (TypeError, ValueError) as exc:
        return {"status": "error", "message": "bad src, dst, or on: %s" % exc}
    if src < 0 or dst < 0:
        return {"status": "error", "message": "src and dst must be >= 0"}
    if on not in (0, 1):
        return {"status": "error", "message": "on must be 0 or 1"}
    before = _read(mixer.getRouteSendActive, src, dst)
    try:
        mixer.setRouteToTrack(src, dst, on)
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "message": "setRouteToTrack failed: %s" % exc}
    return {
        "status": "ok", "before": before,
        "after": _read(mixer.getRouteSendActive, src, dst),
    }


def _set_route_send_level(req):
    try:
        src = int(req.get("src"))
        dst = int(req.get("dst"))
        value = float(req.get("value"))
    except (TypeError, ValueError) as exc:
        return {"status": "error", "message": "bad src, dst, or value: %s" % exc}
    if src < 0 or dst < 0:
        return {"status": "error", "message": "src and dst must be >= 0"}
    if not (0.0 <= value <= 1.0):
        return {"status": "error", "message": "value must be 0.0..1.0"}
    before = _send_level(src, dst)
    try:
        mixer.setRouteSendLevel(src, dst, value)
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "message": "setRouteSendLevel failed: %s" % exc}
    return {"status": "ok", "before": before, "after": _send_level(src, dst)}


def _transport_play(req):
    try:
        transport.start()
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "message": "transport.start failed: %s" % exc}
    return {"status": "ok"}


def _transport_stop(req):
    try:
        transport.stop()
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "message": "transport.stop failed: %s" % exc}
    return {"status": "ok"}


def _transport_record(req):
    on = req.get("on")
    if on not in (0, 1):
        return {"status": "error", "message": "on must be 0 or 1"}
    # FL's transport.record() TOGGLES record arm. Some FL builds expose
    # transport.isRecording() to read current state; on builds where it's
    # missing we default to 0 and call record() unconditionally when on=1.
    try:
        is_rec = getattr(transport, "isRecording", lambda: 0)()
    except Exception:  # noqa: BLE001
        is_rec = 0
    if bool(is_rec) != bool(on):
        try:
            transport.record()
        except Exception as exc:  # noqa: BLE001
            return {"status": "error", "message": "transport.record failed: %s" % exc}
    return {"status": "ok"}
