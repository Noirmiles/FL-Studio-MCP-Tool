"""TCP client for the FL Studio control surface."""
from __future__ import annotations

import json
import socket
from dataclasses import dataclass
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


class FLClient:
    def __init__(self, host: str = "127.0.0.1", port: int = 7501, timeout_s: float = 5.0):
        self._host = host
        self._port = port
        self._timeout = timeout_s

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
        try:
            with socket.create_connection((self._host, self._port), timeout=self._timeout) as sock:
                sock.settimeout(self._timeout)
                sock.sendall((json.dumps(payload) + "\n").encode("utf-8"))
                line = sock.makefile("rb").readline()
        except (socket.timeout, TimeoutError) as exc:
            raise FLClientError(f"Timed out talking to FL at {self._host}:{self._port}") from exc
        except OSError as exc:
            raise FLClientError(f"Cannot reach FL at {self._host}:{self._port}: {exc}") from exc

        if not line:
            raise FLClientError("FL closed the connection without responding")

        try:
            resp = json.loads(line.decode("utf-8"))
        except json.JSONDecodeError as exc:
            raise FLClientError(f"FL returned malformed JSON: {exc}") from exc

        if resp.get("status") != "ok":
            raise FLClientError(resp.get("message", "FL returned non-ok status"))

        return resp
