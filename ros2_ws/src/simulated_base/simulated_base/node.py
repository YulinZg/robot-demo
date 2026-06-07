from __future__ import annotations

from math import cos, sin

import rclpy
from diagnostic_msgs.msg import DiagnosticArray, DiagnosticStatus, KeyValue
from geometry_msgs.msg import Quaternion, Twist
from nav_msgs.msg import Odometry
from rclpy.node import Node
from sensor_msgs.msg import BatteryState

from simulated_base.simulation import BaseState, DifferentialBaseModel


class SimulatedBaseNode(Node):
    def __init__(self) -> None:
        super().__init__("simulated_base")
        self.declare_parameter("max_linear_mps", 0.6)
        self.declare_parameter("max_angular_rps", 1.8)
        self.declare_parameter("command_timeout_s", 0.5)
        self.declare_parameter("publish_hz", 20.0)

        self._model = DifferentialBaseModel(
            max_linear_mps=self.get_parameter("max_linear_mps").value,
            max_angular_rps=self.get_parameter("max_angular_rps").value,
            command_timeout_s=self.get_parameter("command_timeout_s").value,
        )
        self._odom_pub = self.create_publisher(Odometry, "/odom", 10)
        self._battery_pub = self.create_publisher(BatteryState, "/battery_state", 10)
        self._diagnostics_pub = self.create_publisher(DiagnosticArray, "/diagnostics", 10)
        self.create_subscription(Twist, "/cmd_vel", self._handle_cmd_vel, 10)

        publish_hz = float(self.get_parameter("publish_hz").value)
        self.create_timer(1.0 / publish_hz, self._publish_state)
        self.get_logger().info("simulated_base node started")

    def _handle_cmd_vel(self, msg: Twist) -> None:
        self._model.set_command(
            linear_mps=float(msg.linear.x),
            angular_rps=float(msg.angular.z),
            now_s=self._now_s(),
        )

    def _publish_state(self) -> None:
        now = self.get_clock().now()
        state = self._model.step(now_s=now.nanoseconds / 1_000_000_000.0)
        stamp = now.to_msg()
        self._odom_pub.publish(self._to_odom(state, stamp))
        self._battery_pub.publish(self._to_battery(state, stamp))
        self._diagnostics_pub.publish(self._to_diagnostics(state, stamp))

    def _to_odom(self, state: BaseState, stamp) -> Odometry:
        odom = Odometry()
        odom.header.stamp = stamp
        odom.header.frame_id = "odom"
        odom.child_frame_id = "base_link"
        odom.pose.pose.position.x = state.x_m
        odom.pose.pose.position.y = state.y_m
        odom.pose.pose.orientation = _quaternion_from_yaw(state.yaw_rad)
        odom.twist.twist.linear.x = state.linear_mps
        odom.twist.twist.angular.z = state.angular_rps
        return odom

    def _to_battery(self, state: BaseState, stamp) -> BatteryState:
        battery = BatteryState()
        battery.header.stamp = stamp
        battery.percentage = state.battery_percent
        battery.voltage = 9.0 + 3.6 * state.battery_percent
        battery.power_supply_status = BatteryState.POWER_SUPPLY_STATUS_DISCHARGING
        return battery

    def _to_diagnostics(self, state: BaseState, stamp) -> DiagnosticArray:
        status = DiagnosticStatus()
        status.name = "simulated_base/safety"
        status.hardware_id = "simulation"
        status.level = DiagnosticStatus.WARN if state.timed_out else DiagnosticStatus.OK
        status.message = "command timeout stop" if state.timed_out else "active"
        status.values = [
            KeyValue(key="linear_mps", value=f"{state.linear_mps:.3f}"),
            KeyValue(key="angular_rps", value=f"{state.angular_rps:.3f}"),
            KeyValue(key="battery_percent", value=f"{state.battery_percent:.3f}"),
        ]

        diagnostics = DiagnosticArray()
        diagnostics.header.stamp = stamp
        diagnostics.status = [status]
        return diagnostics

    def _now_s(self) -> float:
        return self.get_clock().now().nanoseconds / 1_000_000_000.0


def _quaternion_from_yaw(yaw_rad: float) -> Quaternion:
    return Quaternion(x=0.0, y=0.0, z=sin(yaw_rad / 2.0), w=cos(yaw_rad / 2.0))


def main() -> None:
    rclpy.init()
    node = SimulatedBaseNode()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()
