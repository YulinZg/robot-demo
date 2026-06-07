from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description() -> LaunchDescription:
    return LaunchDescription(
        [
            Node(
                package="simulated_base",
                executable="simulated-base",
                name="simulated_base",
                output="screen",
            ),
            Node(
                package="robot_gateway",
                executable="robot-gateway",
                name="robot_gateway",
                output="screen",
            ),
        ]
    )
