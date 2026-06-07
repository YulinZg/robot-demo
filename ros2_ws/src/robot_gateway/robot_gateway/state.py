from __future__ import annotations

from copy import deepcopy
from threading import Lock
from time import time
from typing import Any


class RobotStateStore:
    def __init__(self) -> None:
        self._lock = Lock()
        self._state: dict[str, Any] = {
            "connected": False,
            "updated_at": time(),
            "command": {"linear": 0.0, "angular": 0.0, "source": "startup"},
            "odom": {"x": 0.0, "y": 0.0, "yaw": 0.0, "linear": 0.0, "angular": 0.0},
            "battery": {"percentage": 1.0, "voltage": 12.6},
            "diagnostics": {"level": 0, "message": "starting", "values": {}},
        }

    def update_connection(self, connected: bool) -> None:
        self._merge({"connected": connected})

    def update_command(self, linear: float, angular: float, source: str) -> None:
        self._merge({"command": {"linear": linear, "angular": angular, "source": source}})

    def update_odom(self, x: float, y: float, yaw: float, linear: float, angular: float) -> None:
        self._merge({"odom": {"x": x, "y": y, "yaw": yaw, "linear": linear, "angular": angular}})

    def update_battery(self, percentage: float, voltage: float) -> None:
        self._merge({"battery": {"percentage": percentage, "voltage": voltage}})

    def update_diagnostics(self, level: int, message: str, values: dict[str, str]) -> None:
        self._merge({"diagnostics": {"level": level, "message": message, "values": values}})

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            return deepcopy(self._state)

    def _merge(self, patch: dict[str, Any]) -> None:
        with self._lock:
            self._state.update(patch)
            self._state["updated_at"] = time()
