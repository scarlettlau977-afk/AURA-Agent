"""Single-robot execution. The caller controls the clock by calling step()."""

from collections import deque
from dataclasses import dataclass, replace
from typing import Literal

from ..planning.astar import astar
from .grid import Cell, Grid

type State = Literal["running", "paused", "completed", "failed", "cancelled"]


@dataclass(frozen=True, slots=True)
class Event:
    sequence: int
    kind: str
    state: State
    position: Cell
    map_version: int
    path: tuple[Cell, ...] = ()
    obstacle: Cell | None = None
    error: str | None = None


class Robot:
    def __init__(self, grid: Grid, start: Cell, goal: Cell, *, max_replans: int = 10,
                 itinerary: tuple[Cell, ...] = ()):
        if type(max_replans) is not int or max_replans < 0:
            raise ValueError("Expected a nonnegative replan limit")
        grid.require_walkable(start)
        grid.require_walkable(goal)
        if len(itinerary) > 8 or (itinerary and itinerary[0] != goal):
            raise ValueError("Invalid itinerary")
        for cell in itinerary:
            grid.require_walkable(cell)
        self.itinerary = itinerary
        self.index = 0
        self._grid = grid
        self._position = start
        self._goal = goal
        self._state: State = "running"
        self._version = 0
        self._events: list[Event] = []
        self._remaining: deque[Cell] = deque()
        self._blocked = False
        self._replans_left = max_replans
        self._navigate()

    def _navigate(self) -> None:
        if self.itinerary:
            self._emit("navigate", path=(self.goal,))
        self._plan("planned")

    @property
    def state(self) -> State:
        return self._state

    @property
    def goal(self) -> Cell:
        return self._goal

    @property
    def position(self) -> Cell:
        return self._position

    @property
    def grid(self) -> Grid:
        return self._grid

    @property
    def events(self) -> tuple[Event, ...]:
        return tuple(self._events)

    def _emit(self, kind: str, *, path: tuple[Cell, ...] = (),
              obstacle: Cell | None = None, error: str | None = None) -> None:
        self._events.append(Event(len(self._events) + 1, kind, self.state,
                                  self.position, self._version, path, obstacle, error))

    def _fail(self, code: str) -> None:
        self._state = "failed"
        self._emit("failed", error=code)

    def _plan(self, kind: str) -> None:
        # A newly blocked goal is an execution failure, not invalid initial input.
        if self._goal in self.grid.obstacles:
            self._fail("NO_PATH")
            return
        result = astar(self.grid, self.position, self._goal)
        if not result.path:
            self._fail("NO_PATH")
            return
        self._remaining = deque(result.path[1:])
        self._blocked = False
        self._emit(kind, path=result.path)
        self._check_arrival()

    def _check_arrival(self) -> None:
        if self.position == self._goal:
            if self.index + 1 < len(self.itinerary):
                self._emit("waypoint")
                self.index += 1
                self._goal = self.itinerary[self.index]
                self._navigate()
                return
            self._state = "completed"
            self._emit("completed")

    def add_obstacle(self, cell: Cell) -> None:
        if self.state not in ("running", "paused"):
            raise RuntimeError("Task has ended")
        self.grid.require_in_bounds(cell)
        if cell == self.position:
            raise ValueError("Robot occupies this cell")
        if cell in self.grid.obstacles:
            return
        self._grid = replace(self.grid, obstacles=self.grid.obstacles.union([cell]))
        self._version += 1
        self._blocked = self._blocked or cell in self._remaining
        self._emit("obstacle_added", obstacle=cell)

    def step(self) -> None:
        """Replan or move one cell. Paused and terminal tasks stay still."""
        if self.state != "running":
            return
        if self._blocked:
            if not self._replans_left:
                self._fail("REPLAN_LIMIT")
                return
            self._replans_left -= 1
            self._emit("replanning")
            self._plan("replanned")
            return
        target = self._remaining[0]
        if target not in self.grid.neighbors(self.position):
            self._fail("INVALID_MOVE")
            return
        self._position = self._remaining.popleft()
        self._emit("moved")
        self._check_arrival()

    def pause(self) -> None:
        if self.state == "running":
            self._state = "paused"
            self._emit("paused")

    def resume(self) -> None:
        if self.state == "paused":
            self._state = "running"
            self._emit("resumed")

    def cancel(self) -> None:
        if self.state in ("running", "paused"):
            self._state = "cancelled"
            self._emit("cancelled")
