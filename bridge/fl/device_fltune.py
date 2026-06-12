# name=FLTune Support
# url=https://github.com/Noirmiles/FLTuneSupport
# receiveFrom=
# supportedDevices=
"""FL Studio control surface that exposes plugin state over localhost TCP.

Installs into <Documents>\\Image-Line\\FL Studio\\Settings\\Hardware\\FLTune Support\\.
See INSTALL.md.
"""
# FL Studio MIDI Scripting API modules (resolved at runtime by FL):
import mixer       # type: ignore
import plugins     # type: ignore
import ui          # type: ignore

import json
import socket
import threading

HOST = "127.0.0.1"
PORT = 7501
_server_thread = None
_server_socket = None


def OnInit():
    """Called by FL when the control surface is enabled."""
    global _server_thread, _server_socket
    if _server_thread and _server_thread.is_alive():
        return
    _server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    _server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        _server_socket.bind((HOST, PORT))
    except OSError as exc:
        print(f"[FLTune] cannot bind {HOST}:{PORT}: {exc}")
        _server_socket = None
        return
    _server_socket.listen()
    _server_thread = threading.Thread(target=_serve, daemon=True)
    _server_thread.start()
    print(f"[FLTune] listening on {HOST}:{PORT}")


def OnDeInit():
    """Called by FL when the control surface is disabled or FL shuts down."""
    global _server_socket
    if _server_socket is not None:
        try:
            _server_socket.close()
        except OSError:
            pass
        _server_socket = None
        print("[FLTune] stopped")


# Note: FL Studio's MIDI Scripting API is not documented as thread-safe.
# This server calls plugins.* / mixer.* from handler threads (the GIL
# serializes them in practice). For v0 this is an accepted risk; if we
# see stale reads or crashes, milestone B will move FL queries onto an
# OnIdle-drained queue running on FL's main thread.
def _serve():
    while True:
        try:
            conn, _ = _server_socket.accept()
        except OSError:
            return
        threading.Thread(target=_handle, args=(conn,), daemon=True).start()


def _handle(conn):
    try:
        line = conn.makefile("rb").readline()
        if not line:
            return
        try:
            req = json.loads(line.decode("utf-8"))
        except (UnicodeDecodeError, ValueError) as exc:
            resp = {"status": "error", "message": f"bad JSON: {exc}"}
        else:
            resp = _dispatch(req)
        conn.sendall((json.dumps(resp) + "\n").encode("utf-8"))
    except OSError as exc:
        print(f"[FLTune] handler error: {exc}")
    finally:
        try:
            conn.close()
        except OSError:
            pass


def _dispatch(req):
    op = req.get("op")
    if op == "get_selected_plugin":
        return _get_selected_plugin()
    return {"status": "error", "message": f"unknown op: {op!r}"}


def _get_selected_plugin():
    try:
        track = mixer.trackNumber()
    except Exception as exc:
        return {"status": "error", "message": f"mixer.trackNumber failed: {exc}"}

    slot = 0  # v0: hardcoded; B will lift this
    try:
        name = plugins.getPluginName(track, slot, 0)  # third arg: useFL
    except Exception as exc:
        print(f"[FLTune] getPluginName failed: {exc}")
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
    except Exception as exc:
        return {"status": "error", "message": f"getParamCount failed: {exc}"}

    params = []
    for i in range(count):
        try:
            pname = plugins.getParamName(i, track, slot)
            pvalue = plugins.getParamValue(i, track, slot)
        except Exception as exc:
            print(f"[FLTune] param {i} read failed: {exc}")
            continue
        params.append({"index": i, "name": pname, "value": float(pvalue)})

    return {
        "status": "ok",
        "track": track,
        "slot": slot,
        "plugin_name": name,
        "params": params,
    }
