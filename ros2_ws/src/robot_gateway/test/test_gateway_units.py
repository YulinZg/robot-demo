import json
import tempfile
import unittest
from pathlib import Path

import rclpy
from diagnostic_msgs.msg import DiagnosticArray, DiagnosticStatus
from robot_gateway.app import GatewayRosNode
from robot_gateway.jsonl_logger import JsonlLogger
from robot_gateway.state import RobotStateStore


class RobotStateStoreTest(unittest.TestCase):
    def test_updates_and_returns_snapshot_copy(self):
        store = RobotStateStore()

        store.update_connection(True)
        store.update_command(0.2, -0.4, "drive")
        store.update_odom(x=1.0, y=2.0, yaw=0.5, linear=0.2, angular=-0.4)
        snapshot = store.snapshot()
        snapshot["connected"] = False

        self.assertTrue(store.snapshot()["connected"])
        self.assertEqual(snapshot["command"]["source"], "drive")
        self.assertEqual(snapshot["odom"]["x"], 1.0)


class JsonlLoggerTest(unittest.TestCase):
    def test_writes_compact_json_lines(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            logger = JsonlLogger(Path(tmpdir))

            logger.write("estop", {"reason": "button"})

            lines = (Path(tmpdir) / "robot-events.jsonl").read_text(encoding="utf-8").splitlines()
            event = json.loads(lines[0])
            self.assertEqual(event["type"], "estop")
            self.assertEqual(event["payload"], {"reason": "button"})


class GatewayRosNodeTest(unittest.TestCase):
    def test_keeps_ros_logger_available_after_event_logger_is_attached(self):
        node = None
        if not rclpy.ok():
            rclpy.init()
        try:
            with tempfile.TemporaryDirectory() as tmpdir:
                node = GatewayRosNode(RobotStateStore(), JsonlLogger(Path(tmpdir)))

                node.get_logger().info("startup test")
        finally:
            if node is not None:
                node.destroy_node()
            if rclpy.ok():
                rclpy.shutdown()

    def test_diagnostics_snapshot_is_json_serializable(self):
        node = None
        if not rclpy.ok():
            rclpy.init()
        try:
            with tempfile.TemporaryDirectory() as tmpdir:
                store = RobotStateStore()
                node = GatewayRosNode(store, JsonlLogger(Path(tmpdir)))
                diagnostics = DiagnosticArray()
                status = DiagnosticStatus()
                status.level = DiagnosticStatus.WARN
                status.message = "command timeout stop"
                diagnostics.status = [status]

                node._handle_diagnostics(diagnostics)

                json.dumps(store.snapshot())
        finally:
            if node is not None:
                node.destroy_node()
            if rclpy.ok():
                rclpy.shutdown()


if __name__ == "__main__":
    unittest.main()
