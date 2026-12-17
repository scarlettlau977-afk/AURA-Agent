from unittest import TestCase

from backend.app.simulation.grid import Grid
from backend.app.simulation.robot import Robot


class RobotTests(TestCase):
    def setUp(self):
        self.grid = Grid(5, 3)
        self.robot = Robot(self.grid, (0, 1), (4, 1))

    def test_four_ticks_to_arrive(self):
        for x in range(1, 5):
            self.robot.step()
            self.assertEqual(self.robot.position, (x, 1))
        self.assertEqual(self.robot.state, "completed")
        before = self.robot.events
        self.robot.step()
        self.robot.cancel()
        self.assertEqual(self.robot.events, before)

    def test_zero_steps(self):
        robot = Robot(self.grid, (0, 0), (0, 0))
        self.assertEqual([e.kind for e in robot.events], ["planned", "completed"])

    def test_detour_and_replay(self):
        def execute():
            robot = Robot(self.grid, (0, 1), (4, 1))
            robot.step()
            robot.add_obstacle((2, 1))
            robot.step()
            self.assertEqual(robot.position, (1, 1))
            self.assertEqual(robot.events[-1].kind, "replanned")
            path = robot.events[-1].path
            self.assertEqual(path[0], robot.position)
            self.assertEqual(len(path), 6)
            for expected in path[1:]:
                previous = robot.position
                robot.step()
                self.assertIn(robot.position, robot.grid.neighbors(previous))
                self.assertEqual(robot.position, expected)
            self.assertEqual(robot.state, "completed")
            self.assertEqual(sum(e.kind == "moved" for e in robot.events), 6)
            self.assertEqual([e.sequence for e in robot.events], list(range(1, 12)))
            self.assertEqual([e.map_version for e in robot.events], [0, 0] + [1] * 9)
            return robot.events

        self.assertEqual(execute(), execute())
        self.assertFalse(self.grid.obstacles)

    def test_wall_stops_at_last_valid_cell(self):
        robot = self.robot
        robot.step()
        for y in range(3):
            robot.add_obstacle((2, y))
        robot.step()
        robot.resume()
        robot.step()
        self.assertEqual(robot.state, "failed")
        self.assertEqual(robot.events[-1].error, "NO_PATH")
        self.assertEqual(robot.position, (1, 1))

    def test_initial_no_path(self):
        robot = Robot(Grid(3, 1, frozenset({(1, 0)})), (0, 0), (2, 0))
        self.assertEqual(robot.events[-1].error, "NO_PATH")

    def test_blocked_goal(self):
        self.robot.add_obstacle((4, 1))
        self.robot.step()
        self.assertEqual(self.robot.events[-1].error, "NO_PATH")

    def test_pause_and_resume_after_change(self):
        robot = self.robot
        robot.pause()
        robot.add_obstacle((3, 1))
        robot.step()
        self.assertEqual(robot.position, (0, 1))
        self.assertEqual(robot.state, "paused")
        robot.resume()
        robot.step()
        self.assertEqual(robot.events[-1].kind, "replanned")
        self.assertNotIn((3, 1), robot.events[-1].path)
        robot.step()
        self.assertNotEqual(robot.position, (0, 1))

    def test_cancel_is_terminal(self):
        robot = self.robot
        robot.pause()
        robot.cancel()
        robot.resume()
        robot.step()
        self.assertEqual(robot.state, "cancelled")
        self.assertEqual(robot.position, (0, 1))
        with self.assertRaises(RuntimeError):
            robot.add_obstacle((2, 1))

    def test_invalid_duplicate_and_off_route_obstacles(self):
        for cell in [(0, 1), (5, 2), (-1, 0)]:
            with self.assertRaises(ValueError):
                self.robot.add_obstacle(cell)
        self.robot.add_obstacle((2, 0))
        self.robot.add_obstacle((2, 0))
        self.robot.step()
        self.assertEqual([e.kind for e in self.robot.events],
                         ["planned", "obstacle_added", "moved"])
        self.assertEqual(self.robot.events[-1].map_version, 1)

    def test_replan_limit(self):
        robot = Robot(self.grid, (0, 1), (4, 1), max_replans=1)
        robot.add_obstacle((1, 1))
        robot.step()
        robot.add_obstacle(robot.events[-1].path[1])
        robot.step()
        self.assertEqual(robot.events[-1].error, "REPLAN_LIMIT")
        self.assertEqual(robot.position, (0, 1))
