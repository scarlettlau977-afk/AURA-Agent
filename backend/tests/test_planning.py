from collections import deque
from random import Random
from unittest import TestCase

from backend.app.planning.astar import astar
from backend.app.simulation.grid import Grid


def bfs_distance(grid, start, goal):
    """Independent reference: no planner, heuristic or Grid neighbor calls."""
    free = {(x, y) for x in range(grid.width) for y in range(grid.height)}
    free.difference_update(grid.obstacles)
    free.remove(start)
    queue = deque([(start, 0)])
    while queue:
        (x, y), d = queue.popleft()
        if (x, y) == goal:
            return d
        for cell in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if cell in free:
                free.remove(cell)
                queue.append((cell, d + 1))
    return None


class GridTests(TestCase):
    def test_dimensions(self):
        for size in [(0, 2), (1, -1), (2.5, 1), (True, 1)]:
            with self.assertRaises(ValueError):
                Grid(*size)

    def test_bounds_and_coordinates(self):
        for cell in [(-1, 0), (3, 0), (0, 2), (False, 0), (0.5, 1), (1,)]:
            with self.assertRaises(ValueError):
                Grid(3, 2, frozenset([cell]))

    def test_neighbors(self):
        grid = Grid(3, 3, frozenset({(1, 0)}))
        self.assertEqual(list(grid.neighbors((0, 0))), [(0, 1)])
        self.assertEqual(set(grid.neighbors((1, 1))), {(0, 1), (2, 1), (1, 2)})


class SearchTests(TestCase):
    def test_invalid_endpoints(self):
        grid = Grid(2, 2, frozenset({(1, 1)}))
        for bad in [(1, 1), (0, -1), (2, 0), (1, True)]:
            with self.assertRaises(ValueError):
                astar(grid, bad, (0, 0))
            with self.assertRaises(ValueError):
                astar(grid, (0, 0), bad)

    def test_same_cell(self):
        result = astar(Grid(1, 1), (0, 0), (0, 0))
        self.assertEqual(result.path, ((0, 0),))
        self.assertEqual(result.cost, 0)

    def test_straight_trace(self):
        result = astar(Grid(5, 3), (0, 1), (4, 1))
        self.assertEqual(result.cost, 4)
        self.assertEqual([(v.g, v.h, v.f) for v in result.visits],
                         [(i, 4 - i, 4) for i in range(5)])

    def test_detour_from_current_cell(self):
        grid = Grid(5, 3, frozenset({(2, 1)}))
        result = astar(grid, (1, 1), (4, 1))
        self.assertEqual(result.cost, 5)
        self.assertEqual(result, astar(grid, (1, 1), (4, 1)))
        self.assertNotIn((2, 1), result.path)

    def test_wall(self):
        grid = Grid(5, 3, frozenset((2, y) for y in range(3)))
        result = astar(grid, (1, 1), (4, 1))
        self.assertEqual(result.status, "NO_PATH")
        self.assertEqual(result.path, ())
        self.assertIsNone(result.cost)

    def test_100_maps_against_bfs(self):
        rng = Random(42)
        for case in range(100):
            with self.subTest(case=case):
                w, h = rng.randint(2, 12), rng.randint(2, 12)
                cells = [(x, y) for x in range(w) for y in range(h)]
                start, goal = rng.sample(cells, 2)
                walls = frozenset(c for c in cells if c not in (start, goal)
                                  and rng.random() < 0.32)
                grid = Grid(w, h, walls)
                result = astar(grid, start, goal)
                expected = bfs_distance(grid, start, goal)
                self.assertEqual(result.cost, expected)
                if expected is None:
                    self.assertEqual(result.status, "NO_PATH")
                    continue
                self.assertEqual(result.status, "FOUND")
                self.assertEqual((result.path[0], result.path[-1]), (start, goal))
                self.assertTrue(set(result.path) <= set(cells) - walls)
                for (x, y), (a, b) in zip(result.path, result.path[1:]):
                    self.assertEqual(abs(x - a) + abs(y - b), 1)
