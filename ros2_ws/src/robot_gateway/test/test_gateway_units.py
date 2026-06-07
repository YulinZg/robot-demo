import json
import tempfile
import unittest
from pathlib import Path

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


if __name__ == "__main__":
    unittest.main()
