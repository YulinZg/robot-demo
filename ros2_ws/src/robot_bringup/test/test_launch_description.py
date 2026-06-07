import importlib.util
import pathlib
import unittest


def load_demo_launch_module():
    launch_path = pathlib.Path(__file__).parents[1] / "launch" / "demo.launch.py"
    spec = importlib.util.spec_from_file_location("demo_launch", launch_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class DemoLaunchDescriptionTest(unittest.TestCase):
    def test_launches_simulated_base_and_gateway(self):
        module = load_demo_launch_module()

        launch_description = module.generate_launch_description()
        nodes = {
            (entity.node_package, entity.node_executable)
            for entity in launch_description.entities
        }

        self.assertEqual(
            nodes,
            {
                ("simulated_base", "simulated-base"),
                ("robot_gateway", "robot-gateway"),
            },
        )


if __name__ == "__main__":
    unittest.main()
