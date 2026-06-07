from __future__ import annotations

from dataclasses import dataclass
from math import cos, pi, sin


@dataclass(frozen=True)
class VelocityCommand:
    linear_mps: float
    angular_rps: float


@dataclass(frozen=True)
class BaseState:
    x_m: float
    y_m: float
    yaw_rad: float
    linear_mps: float
    angular_rps: float
    battery_percent: float
    timed_out: bool


class DifferentialBaseModel:
    def __init__(
        self,
        max_linear_mps: float = 0.6,
        max_angular_rps: float = 1.8,
        command_timeout_s: float = 0.5,
        battery_drain_per_meter: float = 0.002,
    ) -> None:
        self.max_linear_mps = abs(max_linear_mps)
        self.max_angular_rps = abs(max_angular_rps)
        self.command_timeout_s = command_timeout_s
        self.battery_drain_per_meter = battery_drain_per_meter
        self._x_m = 0.0
        self._y_m = 0.0
        self._yaw_rad = 0.0
        self._battery_percent = 1.0
        self._command = VelocityCommand(0.0, 0.0)
        self._last_command_s = 0.0
        self._last_step_s: float | None = None
        self._timed_out = True

    def set_command(self, linear_mps: float, angular_rps: float, now_s: float) -> VelocityCommand:
        self._command = VelocityCommand(
            linear_mps=self._clamp(linear_mps, self.max_linear_mps),
            angular_rps=self._clamp(angular_rps, self.max_angular_rps),
        )
        self._last_command_s = now_s
        self._timed_out = False
        return self._command

    def step(self, now_s: float) -> BaseState:
        if self._last_step_s is None:
            dt_s = max(now_s - self._last_command_s, 0.0)
        else:
            dt_s = max(now_s - self._last_step_s, 0.0)
        self._last_step_s = now_s

        if now_s - self._last_command_s > self.command_timeout_s:
            active_command = VelocityCommand(0.0, 0.0)
            self._timed_out = True
        else:
            active_command = self._command
            self._timed_out = False

        self._x_m += active_command.linear_mps * cos(self._yaw_rad) * dt_s
        self._y_m += active_command.linear_mps * sin(self._yaw_rad) * dt_s
        self._yaw_rad = self._normalize_yaw(self._yaw_rad + active_command.angular_rps * dt_s)
        self._battery_percent = max(
            0.0,
            self._battery_percent - abs(active_command.linear_mps) * dt_s * self.battery_drain_per_meter,
        )

        return BaseState(
            x_m=self._x_m,
            y_m=self._y_m,
            yaw_rad=self._yaw_rad,
            linear_mps=active_command.linear_mps,
            angular_rps=active_command.angular_rps,
            battery_percent=self._battery_percent,
            timed_out=self._timed_out,
        )

    @staticmethod
    def _clamp(value: float, limit: float) -> float:
        return max(-limit, min(limit, value))

    @staticmethod
    def _normalize_yaw(yaw_rad: float) -> float:
        while yaw_rad > pi:
            yaw_rad -= 2.0 * pi
        while yaw_rad < -pi:
            yaw_rad += 2.0 * pi
        return yaw_rad
