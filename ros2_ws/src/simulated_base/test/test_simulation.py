import unittest

from simulated_base.simulation import DifferentialBaseModel


class DifferentialBaseModelTest(unittest.TestCase):
    def test_clamps_velocity_commands(self):
        model = DifferentialBaseModel(max_linear_mps=0.5, max_angular_rps=1.2)

        command = model.set_command(4.0, -9.0, now_s=1.0)

        self.assertEqual(command.linear_mps, 0.5)
        self.assertEqual(command.angular_rps, -1.2)

    def test_stops_when_command_times_out(self):
        model = DifferentialBaseModel(command_timeout_s=0.25)
        model.set_command(0.4, 0.1, now_s=10.0)

        state = model.step(now_s=10.5)

        self.assertEqual(state.linear_mps, 0.0)
        self.assertEqual(state.angular_rps, 0.0)
        self.assertTrue(state.timed_out)

    def test_integrates_forward_motion(self):
        model = DifferentialBaseModel(command_timeout_s=5.0)
        model.set_command(0.5, 0.0, now_s=0.0)

        state = model.step(now_s=1.0)

        self.assertEqual(round(state.x_m, 3), 0.5)
        self.assertEqual(round(state.y_m, 3), 0.0)
        self.assertEqual(round(state.yaw_rad, 3), 0.0)


if __name__ == "__main__":
    unittest.main()
