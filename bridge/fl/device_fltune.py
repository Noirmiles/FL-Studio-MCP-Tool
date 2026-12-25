# name=FLTune Support
# url=https://github.com/Noirmiles/FL-Studio-MCP-Tool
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

FL Studio 21 embeds a cut-down Python 3.9: no standard library (json, os,
re) and no file access at all. There, requests and replies travel as SysEx
messages instead (format: see app/sysex_link.py), and replies need the
FLTune-Midi output to have the same port number as the input. This file must therefore import nothing beyond FL's own
modules without a fallback, and avoid syntax newer than 3.9.
"""
# FL Studio MIDI Scripting API modules (resolved at runtime by FL):
import mixer       # type: ignore
import plugins     # type: ignore
import channels    # type: ignore
import patterns    # type: ignore
import ui          # type: ignore
import general     # type: ignore
import transport   # type: ignore
import device      # type: ignore

import sys

try:
    import os as _os        # FL 2024 and newer
except ImportError:
    _os = None              # FL 21: no file access; SysEx only

try:
    import json
    _loads, _dumps = json.loads, json.dumps
except ImportError:         # FL 21: replaced by the small versions below
    json = None

# Bump when an op changes, so the app can spot an outdated installed copy.
SCRIPT_VERSION = 8

# FL scripts run as exec()'d strings, so __file__ is undefined.
BRIDGE_DIR = "" if _os is None else (
    _os.environ.get("USERPROFILE", "")
    + "\\Documents\\Image-Line\\FL Studio\\Settings\\Hardware\\FLTune Support"
)

_ID_CHARS = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_-")


def _valid_id(value):
    return isinstance(value, str) and 1 <= len(value) <= 64 and _ID_CHARS.issuperset(value)


# --- JSON for FL 21 -----------------------------------------------------

_ESCAPES = {'"': '"', "\\": "\\", "/": "/", "b": "\b", "f": "\f",
            "n": "\n", "r": "\r", "t": "\t"}
_LITERALS = (("true", True), ("false", False), ("null", None))


def _mini_loads(text):
    """Parse JSON. Raises ValueError on anything malformed."""
    try:
        value, pos = _parse_value(text, _skip_space(text, 0))
    except (IndexError, RecursionError):
        raise ValueError("malformed JSON")
    if _skip_space(text, pos) != len(text):
        raise ValueError("extra data after JSON")
    return value


def _skip_space(text, pos):
    while pos < len(text) and text[pos] in " \t\r\n":
        pos += 1
    return pos


def _parse_value(text, pos):
    ch = text[pos]
    if ch == '"':
        return _parse_string(text, pos + 1)
    if ch == "{":
        out = {}
        pos = _skip_space(text, pos + 1)
        if text[pos] == "}":
            return out, pos + 1
        while True:
            if text[pos] != '"':
                raise ValueError("expected a key at %d" % pos)
            key, pos = _parse_string(text, pos + 1)
            pos = _skip_space(text, pos)
            if text[pos] != ":":
                raise ValueError("expected ':' at %d" % pos)
            out[key], pos = _parse_value(text, _skip_space(text, pos + 1))
            pos = _skip_space(text, pos)
            if text[pos] == "}":
                return out, pos + 1
            if text[pos] != ",":
                raise ValueError("expected ',' at %d" % pos)
            pos = _skip_space(text, pos + 1)
    if ch == "[":
        items = []
        pos = _skip_space(text, pos + 1)
        if text[pos] == "]":
            return items, pos + 1
        while True:
            item, pos = _parse_value(text, pos)
            items.append(item)
            pos = _skip_space(text, pos)
            if text[pos] == "]":
                return items, pos + 1
            if text[pos] != ",":
                raise ValueError("expected ',' at %d" % pos)
            pos = _skip_space(text, pos + 1)
    for word, literal in _LITERALS:
        if text.startswith(word, pos):
            return literal, pos + len(word)
    end = pos
    while end < len(text) and text[end] in "+-.0123456789eE":
        end += 1
    number = text[pos:end]
    if any(c in ".eE" for c in number):
        return float(number), end
    return int(number), end     # int("") raises ValueError, as wanted


def _parse_string(text, pos):
    parts = []
    while True:
        ch = text[pos]
        if ch == '"':
            joined = "".join(parts)
            # \\uD83D\\uDE00 arrives as two halves of one character.
            if any("\ud800" <= c <= "\udfff" for c in joined):
                joined = joined.encode("utf-16-le", "surrogatepass").decode("utf-16-le", "replace")
            return joined, pos + 1
        if ch != "\\":
            parts.append(ch)
            pos += 1
            continue
        esc = text[pos + 1]
        if esc == "u":
            digits = text[pos + 2:pos + 6]
            if len(digits) != 4:
                raise ValueError("bad \\u escape at %d" % pos)
            parts.append(chr(int(digits, 16)))
            pos += 6
        elif esc in _ESCAPES:
            parts.append(_ESCAPES[esc])
            pos += 2
        else:
            raise ValueError("bad escape at %d" % pos)


def _mini_dumps(value):
    """Write JSON as plain ASCII. Raises TypeError on unsupported types."""
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, str):
        return _quote(value)
    if isinstance(value, int):
        return str(int(value))
    if isinstance(value, float):
        if value != value:
            return "NaN"
        if value in (float("inf"), float("-inf")):
            return "Infinity" if value > 0 else "-Infinity"
        return repr(float(value))
    if isinstance(value, dict):
        return "{" + ", ".join(
            _quote(str(k)) + ": " + _mini_dumps(v) for k, v in value.items()) + "}"
    if isinstance(value, (list, tuple)):
        return "[" + ", ".join(_mini_dumps(v) for v in value) + "]"
    raise TypeError("cannot write %s as JSON" % type(value).__name__)


def _quote(text):
    out = []
    for ch in text:
        code = ord(ch)
        if ch in '"\\':
            out.append("\\" + ch)
        elif 32 <= code < 127:
            out.append(ch)
        elif code < 0x10000:
            out.append("\\u%04x" % code)
        else:
            code -= 0x10000
            out.append("\\u%04x\\u%04x" % (0xD800 + (code >> 10), 0xDC00 + (code & 0x3FF)))
    return '"' + "".join(out) + '"'


if json is None:
    _loads, _dumps = _mini_loads, _mini_dumps


def _read_text(path):
    with open(path, "rb") as f:
        return f.read().decode("utf-8")


def _write_text(path, text):
    with open(path, "wb") as f:
        f.write(text.encode("utf-8"))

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
    if _os is None:
        linked = "ready" if device.isAssigned() else (
            "NOT ready: in MIDI settings, give the FLTune-Midi output the same "
            "port number as the FLTune-Midi input")
        print("[FLTune] MIDI message bridge %s" % linked)
        return
    # Prove the folder works now; otherwise the first sign of trouble is the
    # app timing out. The file also shows which FL loaded the script.
    try:
        _os.listdir(BRIDGE_DIR)
        info = _get_info({})
        info["python"] = sys.version
        _write_text(BRIDGE_DIR + "\\script_status.json", _dumps(info) + "\n")
    except Exception as exc:  # noqa: BLE001
        print("[FLTune] cannot use %s: %r (Python %s)" % (BRIDGE_DIR, exc, sys.version))
        return
    print("[FLTune] MIDI-triggered file-IPC bridge ready in: %s" % BRIDGE_DIR)


def OnDeInit():
    """Called by FL when the control surface is disabled or FL shuts down."""
    global _active
    _active = False
    print("[FLTune] stopped")


def OnMidiMsg(event):
    """ANY incoming MIDI message wakes us. The app uses this as a
    'go check the bridge dir' signal."""
    if not _active or event.status == 0xF0:
        return      # leave SysEx for OnSysEx (FL 21.2.3 only calls that one)
    event.handled = True
    if _os is None:
        return
    try:
        _drain_pending_requests()
    except Exception as exc:  # noqa: BLE001
        print("[FLTune] drain error: %s" % exc)


def OnSysEx(event):
    """A request, or one part of it, sent as a MIDI message."""
    if not _active:
        return
    try:
        if _receive_sysex(bytes(event.sysex)):
            event.handled = True
    except Exception as exc:  # noqa: BLE001
        print("[FLTune] sysex error: %s" % exc)


# --- SysEx bridge (format: see app/sysex_link.py) -----------------------

_SYSEX_HEADER = b"\xf0\x7dFT"
_SYSEX_REQUEST, _SYSEX_REPLY = 1, 2
_SYSEX_CHUNK = 480
_MAX_PARTIAL = 8
_partial = {}       # message id -> {index: bytes}


def _receive_sysex(msg):
    """Collect one message; answer once its request is complete. Returns
    False for messages that aren't ours."""
    if len(msg) < 18 or not msg.startswith(_SYSEX_HEADER) or msg[-1] != 0xF7:
        return False
    if msg[4] != _SYSEX_REQUEST:
        return True         # our own reply, repeated back to us by loopMIDI
    tag = msg[5:13]
    index = msg[13] << 7 | msg[14]
    total = msg[15] << 7 | msg[16]
    if tag not in _partial:
        if len(_partial) >= _MAX_PARTIAL:
            _partial.clear()        # leftovers of requests that never completed
        _partial[tag] = {}
    parts = _partial[tag]
    parts[index] = msg[17:-1]
    if len(parts) < total:
        return True
    del _partial[tag]
    try:
        req = _loads(b"".join(parts[i] for i in range(total)).decode("ascii"))
    except (KeyError, ValueError) as exc:
        print("[FLTune] could not read MIDI request: %s" % exc)
        return True
    req_id = req.get("id") if isinstance(req, dict) else None
    if not _valid_id(req_id):
        print("[FLTune] rejected request with invalid id: %r" % req_id)
        return True
    # Say nothing and do nothing if the reply can't get back: the app must
    # not see a timeout for a change that was in fact made.
    if not device.isAssigned():
        print("[FLTune] no MIDI output is linked, so requests are ignored")
        return True
    data = _answer(req, req_id).encode("ascii")
    count = max(1, (len(data) + _SYSEX_CHUNK - 1) // _SYSEX_CHUNK)
    for i in range(count):
        head = bytes([_SYSEX_REPLY]) + tag + bytes([i >> 7, i & 127, count >> 7, count & 127])
        part = data[i * _SYSEX_CHUNK:(i + 1) * _SYSEX_CHUNK]
        device.midiOutSysex(_SYSEX_HEADER + head + part + b"\xf7")
    return True


def _drain_pending_requests():
    """Process every pending request file the app left in the bridge dir.

    We cannot delete files (sandboxed). Instead we track seen IDs in
    memory; the app is responsible for cleanup after reading our
    response."""
    global _seen_ids
    if len(_seen_ids) > _MAX_SEEN_IDS:
        _seen_ids = set()

    try:
        entries = _os.listdir(BRIDGE_DIR)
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
        req_path = BRIDGE_DIR + "\\" + name
        _process_one_request(req_path, name, req_id_candidate)


def _answer(req, req_id):
    """Run one request and return its response as JSON text."""
    try:
        resp = _dispatch(req)
    except Exception as exc:  # noqa: BLE001
        print("[FLTune] dispatch failed: %s" % exc)
        resp = {"status": "error", "message": "internal error: %s" % exc}
    resp["id"] = req_id

    try:
        return _dumps(resp)
    except (TypeError, ValueError) as exc:
        return _dumps({
            "id": req_id, "status": "error",
            "message": "response not serializable: %s" % exc,
        })


def _process_one_request(req_path, name, req_id_candidate):
    """Read the request, dispatch, write the response. Marks the id
    as seen no matter what so we don't loop on it."""
    global _seen_ids

    # Mark seen BEFORE doing anything — a hard exception during
    # processing must not cause us to re-attempt at next wake.
    _seen_ids.add(req_id_candidate)

    try:
        req = _loads(_read_text(req_path))
    except OSError as exc:
        # Windows can lock a new file for a moment. Nothing has run yet, so
        # it is safe to try again at the next wake.
        print("[FLTune] could not read %s yet: %s" % (name, exc))
        _seen_ids.discard(req_id_candidate)
        return
    except ValueError as exc:
        print("[FLTune] could not read %s: %s" % (name, exc))
        return

    req_id = req.get("id") if isinstance(req, dict) else None
    if not _valid_id(req_id):
        print("[FLTune] rejected request with invalid id: %r" % req_id)
        return
    # Defensive: if the embedded id differs from the filename id, use
    # the embedded one (that's what the app polls for).
    if req_id != req_id_candidate:
        _seen_ids.add(req_id)

    data = _answer(req, req_id)

    # Write the response directly. We can't os.replace, so the app
    # detects partial-write races by checking that the body parses as
    # JSON and ends with our terminator newline.
    resp_path = BRIDGE_DIR + "\\response.%s.json" % req_id
    try:
        _write_text(resp_path, data + "\n")  # newline = completion marker
    except OSError as exc:
        print("[FLTune] response write failed for %s: %s" % (req_id, exc))


def _resolve_track_slot(req):
    """Return (track, slot).
    - slot -1 means the instrument on channel `track` of the channel rack,
      which is how FL's plugin functions address it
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
    if isinstance(slot, int) and slot >= -1:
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
    if op == "get_info":
        return _get_info(req)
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
    if op == "get_all_plugins":
        return _get_all_plugins(req)
    if op == "get_channels":
        return _get_channels(req)
    if op == "focus_mixer":
        return _focus_mixer(req)
    if op == "open_picker":
        return _open_picker(req)
    if op == "set_effect_enabled":
        return _set_effect_enabled(req)
    if op == "mute_channel":
        return _mute_channel(req)
    if op == "get_channel_rack":
        return _get_channel_rack(req)
    if op == "set_channel":
        return _set_channel(req)
    if op == "get_steps":
        return _get_steps(req)
    if op == "set_steps":
        return _set_steps(req)
    if op == "get_peaks":
        return _get_peaks(req)
    if op == "set_tempo":
        return _set_tempo(req)
    if op == "get_patterns":
        return _get_patterns(req)
    if op == "select_pattern":
        return _select_pattern(req)
    if op == "set_look":
        return _set_look(req)
    if op == "open_piano_roll":
        return _open_piano_roll(req)
    if op == "open_piano_menu":
        return _open_piano_menu(req)
    if op == "get_hint":
        return _get_hint(req)
    return {"status": "error", "message": "unknown op: %r" % op}


def _get_info(req):
    try:
        api = int(general.getVersion())
    except Exception:  # noqa: BLE001
        api = None
    return {"status": "ok", "script_version": SCRIPT_VERSION, "api_version": api,
            "send_levels": hasattr(mixer, "setRouteToLevel")}


# FL's pan runs -1.0 (left) .. 1.0 (right). The bridge protocol uses
# 0.0 .. 1.0 with 0.5 as centre, like every other value it carries.

def _pan_from_fl(pan):
    return (float(pan) + 1.0) / 2.0


def _pan_to_fl(value):
    return value * 2.0 - 1.0


def _read_pan(track):
    pan = _read(mixer.getTrackPan, track)
    return None if pan is None else _pan_from_fl(pan)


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
                "volume_db": _read_db(mixer.getTrackVolume, i),
                "pan": _pan_from_fl(mixer.getTrackPan(i)),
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
            sends.append(_route_entry(track, dst))
    return {"status": "ok", "track": track, "sends": sends}


def _get_tempo(req):
    try:
        tempo = float(mixer.getCurrentTempo())
        # FL 2026 answers 130000.0 for 130 BPM, though the docs suggest plain
        # BPM. FL's tempo tops out at 522, so anything bigger is scaled.
        if tempo > 1000:
            tempo /= 1000.0
        return {"status": "ok", "tempo": tempo}
    except Exception as exc:  # noqa: BLE001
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
                routing.append(_route_entry(focused, dst))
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


def _is_midi_input(name):
    """The 144 MIDI inputs FL lists after a VST's own controls."""
    return name.startswith("MIDI CC #") or (
        name.startswith("MIDI Channel ") and name.endswith(("Aftertouch", "Pitch bend", "Pitch Bend")))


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
        track_name = channels.getChannelName(track) if slot == -1 else mixer.getTrackName(track)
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
        if not pname or not pname.strip() or _is_midi_input(pname):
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


def _read_db(volume, index):
    """A fader in dB. None if it is all the way down or FL can't say."""
    db = _read(volume, index, 1)
    return round(db, 2) if db is not None and -200 < db < 200 else None


def _send_level(src, dst):
    """Level of an existing route, or None (no route, or FL API < 36)."""
    getter = getattr(mixer, "getRouteToLevel", None)
    return None if getter is None else _read(getter, src, dst)


def _route_entry(src, dst):
    """One active send. `level_known` is False when FL can't report it."""
    level = _send_level(src, dst)
    return {
        "src": src, "dst": dst,
        "level": 1.0 if level is None else level,
        "level_known": level is not None,
    }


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
    before = _read_pan(track)
    try:
        mixer.setTrackPan(track, _pan_to_fl(value))
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "message": "setTrackPan failed: %s" % exc}
    return {"status": "ok", "before": before, "after": _read_pan(track)}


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
    # Set it outright rather than toggle: FL 21 still reports "not muted" for a
    # few ms after muting, so a toggle based on that could go the wrong way.
    try:
        mixer.muteTrack(track, on)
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
    # Removing a route drops its level, so report it for undo.
    level_before = _send_level(src, dst) if before else None
    try:
        mixer.setRouteTo(src, dst, bool(on))
        mixer.afterRoutingChanged()
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "message": "setRouteTo failed: %s" % exc}
    return {
        "status": "ok", "before": before,
        "after": _read(mixer.getRouteSendActive, src, dst),
        "level_before": level_before,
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
    if not _read(mixer.getRouteSendActive, src, dst):
        return {"status": "error",
                "message": "track %d is not routed to track %d" % (src, dst)}
    if not hasattr(mixer, "setRouteToLevel"):
        return {"status": "error",
                "message": "this FL Studio version can't change send levels from a script"}
    before = _send_level(src, dst)
    try:
        mixer.setRouteToLevel(src, dst, value)
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "message": "setRouteToLevel failed: %s" % exc}
    return {"status": "ok", "before": before, "after": _send_level(src, dst)}


def _transport_play(req):
    try:
        if not transport.isPlaying():   # start() toggles play/pause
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


# --- Adding plugins -----------------------------------------------------
#
# Scripts have no call that loads a plugin. They can open FL's plugin picker;
# the app then picks from it (see app/plugin_adder.py). An effect goes to the
# selected mixer track, but only if the mixer is FL's focused window.

_MIXER_WINDOW = 0       # midi.widMixer
_FPT_PLUGIN_PICKER = 67  # midi.FPT_F8
_EFFECT_SLOTS = 10


def _name(fn, *args):
    """fn(*args) as text, or "" where there is nothing (or FL can't say)."""
    try:
        return str(fn(*args) or "")
    except Exception:  # noqa: BLE001
        return ""


def _get_all_plugins(req):
    """Every effect in the mixer: [track, slot, plugin name, name on the slot]."""
    try:
        count = mixer.trackCount()
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "message": "trackCount failed: %s" % exc}
    found = []
    for track in range(count):
        for slot in range(_EFFECT_SLOTS):
            name = _name(plugins.getPluginName, track, slot, 0)
            if name:
                found.append([track, slot, name, _name(plugins.getPluginName, track, slot, 1)])
    return {"status": "ok", "plugins": found}


def _get_channels(req):
    """The channel rack: [channel name, plugin name]. Samplers have no plugin."""
    try:
        count = channels.channelCount()
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "message": "channelCount failed: %s" % exc}
    return {"status": "ok", "channels": [
        [_name(channels.getChannelName, i), _name(plugins.getPluginName, i)] for i in range(count)]}


def _focus_mixer(req):
    """Select a track and bring the mixer to the front inside FL."""
    selected = _select_track(req)
    if selected["status"] != "ok":
        return selected
    try:
        ui.showWindow(_MIXER_WINDOW)
        ui.setFocused(_MIXER_WINDOW)
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "message": "could not show the mixer: %s" % exc}
    return {"status": "ok"}


def _open_picker(req):
    """Open the plugin picker, for effects on `track` or else for instruments."""
    track = req.get("track")
    if track is not None:
        try:
            ready = bool(ui.getFocused(_MIXER_WINDOW)) and mixer.trackNumber() == track
        except Exception as exc:  # noqa: BLE001
            return {"status": "error", "message": "could not check the mixer: %s" % exc}
        if not ready:
            return {"status": "error", "message": "mixer not focused"}
    try:
        if hasattr(ui, "showPicker"):
            ui.showPicker(0, 0 if track is None else 1)
        else:       # FL 21: the F8 key's command
            transport.globalTransport(_FPT_PLUGIN_PICKER, 1)
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "message": "could not open the plugin picker: %s" % exc}
    return {"status": "ok"}


def _set_effect_enabled(req):
    """Switch one effect on or off, like the light on its mixer slot."""
    track, slot, on = req.get("track"), req.get("slot"), req.get("on")
    if not isinstance(track, int) or not isinstance(slot, int) or track < 0 or slot < 0:
        return {"status": "error", "message": "track and slot must be non-negative ints"}
    if on not in (0, 1):
        return {"status": "error", "message": "on must be 0 or 1"}
    name = _name(plugins.getPluginName, track, slot, 0)
    if not name:
        return {"status": "error",
                "message": "Plugin not valid: no plugin at track %d slot %d" % (track, slot)}
    expect = req.get("expect_plugin")
    if isinstance(expect, str) and expect and expect != name:
        return {"status": "error",
                "message": "plugin changed: expected %r at track %d slot %d, found %r"
                           % (expect, track, slot, name)}
    before = _effect_on(track, slot)
    try:
        if hasattr(mixer, "setPluginMuteState"):
            mixer.setPluginMuteState(track, slot, on)
        else:
            general.processRECEvent(
                mixer.getTrackPluginId(track, slot) + _REC_PLUG_MUTE, on, _REC_SET)
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "message": "could not switch the effect: %s" % exc}
    return {"status": "ok", "before": before, "after": _effect_on(track, slot)}


# FL 21 has no call for an effect's on/off light, but has an event for it.
# Its number differs between versions, so ask FL; the fallback is FL 21's.
try:
    from midi import REC_Plug_Mute as _REC_PLUG_MUTE    # type: ignore
except ImportError:
    _REC_PLUG_MUTE = 0x20001F00
_REC_GET = 2                                # midi.REC_GetValue
_REC_SET = 1 | 1 << 4 | 1 << 6 | 1 << 7     # update value and control, store, mark as changed


def _effect_on(track, slot):
    """1.0 for on, 0.0 for off. FL calls this "mute", but 1 means on."""
    if hasattr(mixer, "getPluginMuteState"):
        return _read(mixer.getPluginMuteState, track, slot)
    try:
        event = mixer.getTrackPluginId(track, slot) + _REC_PLUG_MUTE
    except Exception:  # noqa: BLE001
        return None
    return _read(general.processRECEvent, event, 0, _REC_GET)


def _mute_channel(req):
    """Mute or unmute one channel-rack channel, if it still has this name."""
    index, on = req.get("channel"), req.get("on")
    if not isinstance(index, int) or index < 0 or on not in (0, 1):
        return {"status": "error", "message": "bad channel or on"}
    name = _name(channels.getChannelName, index)
    if name.split("#")[0].rstrip() != str(req.get("expect_name")).split("#")[0].rstrip():
        return {"status": "error",
                "message": "the channel rack changed: expected %r at position %d, found %r"
                           % (req.get("expect_name"), index + 1, name)}
    before = _read(channels.isChannelMuted, index)
    try:
        channels.muteChannel(index, on)
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "message": "muteChannel failed: %s" % exc}
    return {"status": "ok", "before": before, "after": _read(channels.isChannelMuted, index)}


# --- Channel rack ---------------------------------------------------------

def _same_channel(req):
    """(index, None), or (None, error) if that channel now has another name."""
    index, expect = req.get("channel"), req.get("expect_name")
    if not isinstance(index, int) or index < 0:
        return None, {"status": "error", "message": "bad channel"}
    try:
        if index >= channels.channelCount():
            return None, {"status": "error", "message": "there is no channel %d" % (index + 1)}
    except Exception as exc:  # noqa: BLE001
        return None, {"status": "error", "message": "channelCount failed: %s" % exc}
    name = _name(channels.getChannelName, index)
    if isinstance(expect, str) and expect != name:
        return None, {"status": "error",
                      "message": "the channel rack changed: expected %r at position %d, found %r"
                                 % (expect, index + 1, name)}
    return index, None


def _get_channel_rack(req):
    """[name, plugin, volume, pan, muted, soloed, mixer track, dB] for each channel."""
    try:
        count = channels.channelCount()
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "message": "channelCount failed: %s" % exc}
    return {"status": "ok", "channels": [
        [_name(channels.getChannelName, i), _name(plugins.getPluginName, i),
         _read(channels.getChannelVolume, i), _read(channels.getChannelPan, i),
         _read(channels.isChannelMuted, i), _read(channels.isChannelSolo, i),
         _read(channels.getTargetFxTrack, i), _read_db(channels.getChannelVolume, i)] for i in range(count)]}


def _set_channel(req):
    """Change one setting: volume 0..1, pan -1..1, mute, solo or mixer_track."""
    index, problem = _same_channel(req)
    if problem:
        return problem
    what, value = req.get("what"), req.get("value")
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return {"status": "error", "message": "value must be a number"}
    getters = {"volume": channels.getChannelVolume, "pan": channels.getChannelPan,
               "mute": channels.isChannelMuted, "solo": channels.isChannelSolo,
               "mixer_track": channels.getTargetFxTrack}
    if what not in getters:
        return {"status": "error", "message": "unknown channel setting: %r" % what}
    low, high = {"pan": (-1, 1), "mixer_track": (0, mixer.trackCount() - 1)}.get(what, (0, 1))
    if not low <= value <= high:
        return {"status": "error", "message": "%s must be %s..%s" % (what, low, high)}
    before = _read(getters[what], index)
    try:
        if what == "volume":
            channels.setChannelVolume(index, float(value))
        elif what == "pan":
            channels.setChannelPan(index, float(value))
        elif what == "mixer_track":
            channels.setTargetFxTrack(index, int(value))
        elif bool(before) != bool(value):       # these two toggle
            (channels.muteChannel if what == "mute" else channels.soloChannel)(index)
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "message": "could not set the channel's %s: %s" % (what, exc)}
    return {"status": "ok", "before": before, "after": _read(getters[what], index)}


_MAX_STEPS = 512


def _read_steps(index, count):
    return "".join("x" if channels.getGridBit(index, i) else "." for i in range(count))


def _pattern(req):
    """(number, None), or (None, error) if another pattern is selected now."""
    number, expect = patterns.patternNumber(), req.get("expect_pattern")
    if expect is not None and expect != number:
        return None, {"status": "error", "message": "pattern %s is selected now, not pattern %s"
                                                    % (number, expect)}
    return number, None


def _get_steps(req):
    """A channel's steps in the selected pattern, as text: x is on, . is off."""
    index, problem = _same_channel(req)
    if problem:
        return problem
    count = req.get("count")
    if not isinstance(count, int) or not 1 <= count <= _MAX_STEPS:
        return {"status": "error", "message": "count must be 1..%d" % _MAX_STEPS}
    try:
        number = patterns.patternNumber()
        return {"status": "ok", "pattern": number, "pattern_name": _name(patterns.getPatternName, number),
                "steps": _read_steps(index, count)}
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "message": "could not read the steps: %s" % exc}


def _set_steps(req):
    """Set a channel's first steps in the selected pattern; the rest stay."""
    index, problem = _same_channel(req)
    if problem:
        return problem
    steps = req.get("steps")
    if not isinstance(steps, str) or not 1 <= len(steps) <= _MAX_STEPS or steps.strip("x."):
        return {"status": "error", "message": "steps must be 1..%d of x and ." % _MAX_STEPS}
    try:
        number, problem = _pattern(req)
        if problem:
            return problem
        before = _read_steps(index, len(steps))
        for i, step in enumerate(steps):
            if step != before[i]:
                channels.setGridBit(index, i, 1 if step == "x" else 0)
        return {"status": "ok", "pattern": number, "pattern_name": _name(patterns.getPatternName, number),
                "before": before, "after": _read_steps(index, len(steps))}
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "message": "could not set the steps: %s" % exc}


# --- Tempo, patterns, names and colours -----------------------------------

try:
    from midi import REC_Tempo as _REC_TEMPO    # type: ignore
except ImportError:
    _REC_TEMPO = 0x40000005


def _set_tempo(req):
    bpm = req.get("bpm")
    if isinstance(bpm, bool) or not isinstance(bpm, (int, float)) or not 10 <= bpm <= 522:
        return {"status": "error", "message": "the tempo must be 10..522"}
    before = _get_tempo(req)
    if before["status"] != "ok":
        return before
    try:
        general.processRECEvent(_REC_TEMPO, int(round(bpm * 1000)), _REC_SET)
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "message": "could not set the tempo: %s" % exc}
    after = _get_tempo(req)
    if after["status"] != "ok":
        return after
    return {"status": "ok", "before": before["tempo"], "after": after["tempo"]}


_MAX_PATTERN = 999


def _get_patterns(req):
    """[number, name, length in steps] of each used pattern, and the selected one."""
    try:
        selected = patterns.patternNumber()
        used = [i for i in range(1, patterns.patternMax() + 1)
                if i <= _MAX_PATTERN and (i == selected or not patterns.isPatternDefault(i))]
        return {"status": "ok", "selected": selected,
                "patterns": [[i, _name(patterns.getPatternName, i), _read(patterns.getPatternLength, i)]
                             for i in used]}
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "message": "could not read the patterns: %s" % exc}


def _select_pattern(req):
    # FL crashes on a number below 1, so check it here.
    number = req.get("pattern")
    if not isinstance(number, int) or not 1 <= number <= _MAX_PATTERN:
        return {"status": "error", "message": "the pattern must be 1..%d" % _MAX_PATTERN}
    try:
        before = patterns.patternNumber()
        if number != before:
            patterns.jumpToPattern(number)
        return {"status": "ok", "before": before, "after": patterns.patternNumber()}
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "message": "could not select the pattern: %s" % exc}


def _set_look(req):
    """Name and colour a mixer track, channel or pattern. Colours are 0xRRGGBB."""
    kinds = {
        "track": (mixer, "Track", 0, mixer.trackCount() - 1),
        "channel": (channels, "Channel", 0, channels.channelCount() - 1),
        "pattern": (patterns, "Pattern", 1, _MAX_PATTERN),
    }
    if req.get("kind") not in kinds:
        return {"status": "error", "message": "kind must be track, channel or pattern"}
    module, word, low, high = kinds[req["kind"]]
    index, name, color = req.get("index"), req.get("name"), req.get("color")
    if not isinstance(index, int) or not low <= index <= high:
        return {"status": "error", "message": "there is no such %s" % req["kind"]}
    get_name, get_color = getattr(module, "get%sName" % word), getattr(module, "get%sColor" % word)

    def look():
        return [_name(get_name, index), int(get_color(index)) & 0xFFFFFF]
    try:
        before = look()
        expect = req.get("expect_name")
        if isinstance(expect, str) and expect != before[0]:
            return {"status": "error", "message": "expected %r there, found %r" % (expect, before[0])}
        if isinstance(name, str) and name != before[0]:
            getattr(module, "set%sName" % word)(index, name)
        if isinstance(color, int) and color != before[1]:
            getattr(module, "set%sColor" % word)(index, color)
        return {"status": "ok", "before": before, "after": look()}
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "message": "could not change its name or colour: %s" % exc}


# --- Piano roll (the app runs its own piano-roll script; see app/piano_roll.py) ---

_PIANO_ROLL = 3         # midi.widPianoRoll, and midi.EE_PR is 1
_FPT_MENU = 90          # midi.FPT_Menu


def _open_piano_roll(req):
    """Show a channel's notes in the selected pattern."""
    index, problem = _same_channel(req)
    if problem:
        return problem
    try:
        channels.selectOneChannel(index)
        for _ in range(2):      # this closes the piano roll if it already shows the channel
            ui.openEventEditor(channels.getRecEventId(index), 1)
            if ui.getVisible(_PIANO_ROLL):
                break
        ui.setFocused(_PIANO_ROLL)
        return {"status": "ok", "pattern": patterns.patternNumber()}
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "message": "could not open the piano roll: %s" % exc}


def _open_piano_menu(req):
    try:
        if not ui.getFocused(_PIANO_ROLL):
            return {"status": "error", "message": "the piano roll couldn't be brought to the front"}
        transport.globalTransport(_FPT_MENU, 1)
        return {"status": "ok"}
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "message": "could not open the piano roll's menu: %s" % exc}


def _get_hint(req):
    """The text in FL's hint bar."""
    return {"status": "ok", "hint": _name(ui.getHintMsg)}


# --- Levels ---------------------------------------------------------------

def _get_peaks(req):
    """Every mixer track's level right now (1.0 is 0 dB), and where the song is."""
    try:
        peaks = [round(max(mixer.getTrackPeaks(t, 0), mixer.getTrackPeaks(t, 1)), 4)
                 for t in range(mixer.trackCount())]
        while peaks and not peaks[-1]:
            peaks.pop()
        return {"status": "ok", "peaks": peaks, "playing": 1 if transport.isPlaying() else 0,
                "position": round(float(transport.getSongPos()), 5)}
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "message": "could not read the levels: %s" % exc}
