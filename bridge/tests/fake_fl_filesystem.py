"""A filesystem-based mock that simulates the FL Studio control surface.

It watches a bridge directory (typically pytest's tmp_path) for
request.<id>.json files. For each one, it calls a handler callable
with the parsed payload and writes response.<id>.json with the
handler's return value (atomic via os.replace), then deletes the
request file. Runs in a daemon thread so tests can use a `with`
block to start/stop cleanly.
"""
from __future__ import annotations

import json
import os
import threading
import time
from pathlib import Path
from typing import Callable, Optional


class FakeFLFilesystem:
    def __init__(
        self,
        bridge_dir: Path,
        handler: Callable[[dict], dict],
        poll_interval_s: float = 0.005,
    ):
        self._bridge_dir = Path(bridge_dir)
        self._handler = handler
        self._poll = poll_interval_s
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None

    def start(self) -> None:
        self._bridge_dir.mkdir(parents=True, exist_ok=True)
        self._thread = threading.Thread(target=self._serve, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=1.0)

    def __enter__(self) -> "FakeFLFilesystem":
        self.start()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.stop()

    def _serve(self) -> None:
        while not self._stop.is_set():
            try:
                entries = list(self._bridge_dir.iterdir())
            except OSError:
                time.sleep(self._poll)
                continue

            for entry in entries:
                name = entry.name
                if not name.startswith("request.") or not name.endswith(".json"):
                    continue
                self._process_one(entry)

            time.sleep(self._poll)

    def _process_one(self, req_path: Path) -> None:
        try:
            raw = req_path.read_text(encoding="utf-8")
            req = json.loads(raw)
        except OSError:
            return          # Windows has it locked for a moment; try again next time
        except ValueError:
            try:
                req_path.unlink(missing_ok=True)
            except OSError:
                pass
            return

        req_id = req.get("id")
        try:
            resp = self._handler(req)
        except Exception as exc:  # noqa: BLE001
            resp = {"status": "error", "message": f"handler error: {exc}"}
        resp = dict(resp)
        resp["id"] = req_id

        resp_name = f"response.{req_id}.json"
        tmp_path = self._bridge_dir / (resp_name + ".tmp")
        final_path = self._bridge_dir / resp_name
        try:
            tmp_path.write_text(json.dumps(resp) + "\n", encoding="utf-8")  # as the FL script does
            for attempt in range(50):
                try:
                    os.replace(tmp_path, final_path)
                    break
                except PermissionError:
                    if attempt == 49:
                        raise
                    time.sleep(0.005)
        except OSError:
            try:
                tmp_path.unlink(missing_ok=True)
            except OSError:
                pass

        try:
            req_path.unlink(missing_ok=True)
        except OSError:
            pass
