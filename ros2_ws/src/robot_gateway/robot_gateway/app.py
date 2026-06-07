from __future__ import annotations

import asyncio
import os
import threading
from math import atan2
from pathlib import Path
from typing import Any

import rclpy
import uvicorn
from diagnostic_msgs.msg import DiagnosticArray
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.executors import MultiThreadedExecutor
from rclpy.node import Node
from sensor_msgs.msg import BatteryState

from robot_gateway.jsonl_logger import JsonlLogger
from robot_gateway.state import RobotStateStore

MAX_LINEAR_MPS = 0.6
MAX_ANGULAR_RPS = 1.8
STATE_PUSH_INTERVAL_S = 0.2


class GatewayRosNode(Node):
    def __init__(self, store: RobotStateStore, logger: JsonlLogger) -> None:
        super().__init__("robot_gateway")
        self._store = store
        self._event_logger = logger
        self._publish_lock = threading.Lock()
        self._cmd_pub = self.create_publisher(Twist, "/cmd_vel", 10)
        self.create_subscription(Odometry, "/odom", self._handle_odom, 10)
        self.create_subscription(BatteryState, "/battery_state", self._handle_battery, 10)
        self.create_subscription(DiagnosticArray, "/diagnostics", self._handle_diagnostics, 10)
        self.get_logger().info("robot_gateway ROS bridge started")

    def publish_velocity(self, linear: float, angular: float, source: str) -> dict[str, float | str]:
        safe_linear = _clamp(linear, MAX_LINEAR_MPS)
        safe_angular = _clamp(angular, MAX_ANGULAR_RPS)
        msg = Twist()
        msg.linear.x = safe_linear
        msg.angular.z = safe_angular
        with self._publish_lock:
            self._cmd_pub.publish(msg)
        payload: dict[str, float | str] = {
            "linear": safe_linear,
            "angular": safe_angular,
            "source": source,
        }
        self._store.update_command(safe_linear, safe_angular, source)
        return payload

    def publish_stop(self, source: str) -> dict[str, float | str]:
        return self.publish_velocity(0.0, 0.0, source)

    def _handle_odom(self, msg: Odometry) -> None:
        self._store.update_odom(
            x=msg.pose.pose.position.x,
            y=msg.pose.pose.position.y,
            yaw=_yaw_from_quaternion(msg.pose.pose.orientation),
            linear=msg.twist.twist.linear.x,
            angular=msg.twist.twist.angular.z,
        )

    def _handle_battery(self, msg: BatteryState) -> None:
        self._store.update_battery(percentage=msg.percentage, voltage=msg.voltage)

    def _handle_diagnostics(self, msg: DiagnosticArray) -> None:
        if not msg.status:
            self._store.update_diagnostics(level=0, message="no diagnostics", values={})
            return
        status = msg.status[0]
        values = {item.key: item.value for item in status.values}
        self._store.update_diagnostics(
            level=_diagnostic_level_as_int(status.level),
            message=status.message,
            values=values,
        )


def create_app() -> FastAPI:
    log_dir = Path(os.environ.get("ROBOT_LOG_DIR", "/workspace/logs"))
    web_console_dir = Path(os.environ.get("WEB_CONSOLE_DIR", "/workspace/web_console"))
    store = RobotStateStore()
    logger = JsonlLogger(log_dir)

    if not rclpy.ok():
        rclpy.init()
    ros_node = GatewayRosNode(store, logger)
    executor = MultiThreadedExecutor()
    executor.add_node(ros_node)
    spin_thread = threading.Thread(target=executor.spin, daemon=True)
    spin_thread.start()

    app = FastAPI(title="Codex Robotics Lab Gateway")
    app.state.ros_node = ros_node
    app.state.executor = executor
    app.state.spin_thread = spin_thread
    app.state.store = store
    app.state.logger = logger

    @app.get("/health")
    async def health() -> dict[str, Any]:
        return {"ok": True, "node": ros_node.get_name(), "state": store.snapshot()}

    @app.websocket("/ws")
    async def websocket_endpoint(websocket: WebSocket) -> None:
        await websocket.accept()
        store.update_connection(True)
        logger.write("client_connected", {})
        sender = asyncio.create_task(_send_state_loop(websocket, store))
        try:
            while True:
                message = await websocket.receive_json()
                await _handle_client_message(message, ros_node, logger)
        except WebSocketDisconnect:
            pass
        finally:
            sender.cancel()
            ros_node.publish_stop("disconnect")
            store.update_connection(False)
            logger.write("client_disconnected", {})

    if web_console_dir.exists():
        app.mount("/static", StaticFiles(directory=web_console_dir), name="static")

        @app.get("/")
        async def root() -> RedirectResponse:
            return RedirectResponse(url="/static/index.html")

    return app


async def _send_state_loop(websocket: WebSocket, store: RobotStateStore) -> None:
    while True:
        await websocket.send_json({"type": "state", "state": store.snapshot()})
        await asyncio.sleep(STATE_PUSH_INTERVAL_S)


async def _handle_client_message(
    message: dict[str, Any],
    ros_node: GatewayRosNode,
    logger: JsonlLogger,
) -> None:
    message_type = message.get("type")
    if message_type == "cmd_vel":
        payload = ros_node.publish_velocity(
            linear=float(message.get("linear", 0.0)),
            angular=float(message.get("angular", 0.0)),
            source=str(message.get("source", "web")),
        )
        logger.write("cmd_vel", payload)
        return
    if message_type == "estop":
        payload = ros_node.publish_stop("estop")
        logger.write("estop", payload)
        return
    logger.write("ignored_message", {"message": message})


def _clamp(value: float, limit: float) -> float:
    return max(-limit, min(limit, value))


def _yaw_from_quaternion(quaternion) -> float:
    siny_cosp = 2.0 * (quaternion.w * quaternion.z + quaternion.x * quaternion.y)
    cosy_cosp = 1.0 - 2.0 * (quaternion.y * quaternion.y + quaternion.z * quaternion.z)
    return atan2(siny_cosp, cosy_cosp)


def _diagnostic_level_as_int(level) -> int:
    if isinstance(level, (bytes, bytearray)):
        return int(level[0]) if level else 0
    return int(level)


def main() -> None:
    app = create_app()
    try:
        uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")
    finally:
        ros_node = app.state.ros_node
        executor = app.state.executor
        executor.shutdown()
        ros_node.destroy_node()
        rclpy.shutdown()
