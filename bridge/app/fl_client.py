"""File-IPC client for the FL Studio control surface.

FL Studio's embedded Python sandboxes socket() so we cannot speak TCP.
Instead, app writes JSON request files into the bridge directory; the
FL control surface script polls the directory via OnIdle, processes
each request, and writes JSON response files (atomic via os.replace).

See docs/superpowers/specs/2026-06-12-bridge-v0-file-ipc-pivot.md.
"""
from __future__ import annotations

import json
import os
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


class FLClientError(Exception):
    """Raised for any failure talking to the FL bridge."""


@dataclass(frozen=True)
class ParamInfo:
    index: int
    name: str
    value: float


@dataclass(frozen=True)
class PluginInfo:
    track: Optional[int]
    slot: Optional[int]
    plugin_name: Optional[str]
    params: list[ParamInfo]


DEFAULT_BRIDGE_SUBPATH = Path("Documents") / "Image-Line" / "FL Studio" / "Settings" / "Hardware" / "FLTune Support"


def _default_bridge_dir() -> Path:
    override = os.environ.get("FLTUNE_BRIDGE_DIR")
    if override:
        return Path(override)
    user = Path(os.environ.get("USERPROFILE", str(Path.home())))
    return user / DEFAULT_BRIDGE_SUBPATH


class FLClient:
    def __init__(
        self,
        bridge_dir: Optional[Path] = None,
        timeout_s: float = 5.0,
        poll_interval_s: float = 0.025,
    ):
        self._bridge_dir = Path(bridge_dir) if bridge_dir else _default_bridge_dir()
        self._timeout = timeout_s
        self._poll = poll_interval_s

    @property
    def bridge_dir(self) -> Path:
        return self._bridge_dir

    def get_selected_plugin(self) -> PluginInfo:
        resp = self._request({"op": "get_selected_plugin"})
        try:
            return PluginInfo(
                track=resp.get("track"),
                slot=resp.get("slot"),
                plugin_name=resp.get("plugin_name"),
                params=[ParamInfo(**p) for p in resp.get("params", [])],
            )
        except (TypeError, KeyError, ValueError) as exc:
            raise FLClientError(f"FL returned unexpected response shape: {exc}") from exc

    def _request(self, payload: dict) -> dict:
        if not self._bridge_dir.exists():
            raise FLClientError(
                f"FL Studio bridge directory does not exist: {self._bridge_dir}. "
                "Is the FLTune Support control surface installed and enabled in FL Studio?"
            )

        # UUID4 hex: 32 hex chars, matches the FL-side _VALID_ID regex
        req_id = uuid.uuid4().hex
        payload = dict(payload)
        payload["id"] = req_id

        req_path = self._bridge_dir / f"request.{req_id}.json"
        req_tmp = self._bridge_dir / f"request.{req_id}.json.tmp"
        resp_path = self._bridge_dir / f"response.{req_id}.json"

        try:
            # Atomic publication of the request
            req_tmp.write_text(json.dumps(payload), encoding="utf-8")
            os.replace(req_tmp, req_path)
        except OSError as exc:
            self._safe_unlink(req_tmp)
            raise FLClientError(f"Could not write request file: {exc}") from exc

        deadline = time.monotonic() + self._timeout
        try:
            while time.monotonic() < deadline:
                if resp_path.exists():
                    return self._read_response(resp_path, req_id)
                time.sleep(self._poll)
            raise FLClientError(
                f"Timed out after {self._timeout}s waiting for FL response. "
                "Is FL Studio running with the FLTune Support control surface enabled?"
            )
        finally:
            # Best-effort cleanup. On success, response was already read+unlinked.
            # On timeout, leave any pending request in place — FL may yet process
            # it; the stale-file sweep on the FL side will clean up eventually.
            # Always remove the request file we wrote, so a slow FL doesn't
            # publish a response that lands after we've given up.
            self._safe_unlink(req_path)

    def _read_response(self, resp_path: Path, req_id: str) -> dict:
        try:
            raw = resp_path.read_text(encoding="utf-8")
        except OSError as exc:
            raise FLClientError(f"Could not read response file: {exc}") from exc
        finally:
            self._safe_unlink(resp_path)

        try:
            resp = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise FLClientError(f"FL returned malformed JSON: {exc}") from exc

        # Round-trip id check — defends against stale response files left over
        # from prior runs that somehow weren't swept.
        if resp.get("id") != req_id:
            raise FLClientError(
                f"Response id mismatch: expected {req_id}, got {resp.get('id')}"
            )

        if resp.get("status") != "ok":
            raise FLClientError(resp.get("message", "FL returned non-ok status"))

        return resp

    @staticmethod
    def _safe_unlink(path: Path) -> None:
        try:
            path.unlink(missing_ok=True)
        except OSError:
            pass
