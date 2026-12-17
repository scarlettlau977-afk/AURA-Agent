"""Optimal paths on a four-connected grid with unit edge costs."""

from dataclasses import dataclass
from heapq import heappop, heappush
from itertools import count

from ..simulation.grid import Cell, Grid


@dataclass(frozen=True, slots=True)
class Visit:
    cell: Cell
    g: int
    h: int

    @property
    def f(self) -> int:
        return self.g + self.h


@dataclass(frozen=True, slots=True)
class SearchResult:
    path: tuple[Cell, ...]
    visits: tuple[Visit, ...]

    @property
    def cost(self) -> int | None:
        return len(self.path) - 1 if self.path else None

    @property
    def status(self) -> str:
        return "FOUND" if self.path else "NO_PATH"


def manhattan(a: Cell, b: Cell) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def astar(grid: Grid, start: Cell, goal: Cell) -> SearchResult:
    """Include both endpoints. Invalid endpoints raise ValueError."""
    grid.require_walkable(start)
    grid.require_walkable(goal)
    best = {start: 0}
    parent: dict[Cell, Cell] = {}
    visits: list[Visit] = []
    order = count()
    first = Visit(start, 0, manhattan(start, goal))
    # Prefer smaller h for equal f, then preserve insertion order.
    frontier = [(first.f, first.h, next(order), first)]

    while frontier:
        _, _, _, current = heappop(frontier)
        if current.g != best[current.cell]:
            continue  # A cheaper entry superseded this one.
        visits.append(current)
        if current.cell == goal:
            route = [goal]
            while route[-1] != start:
                route.append(parent[route[-1]])
            return SearchResult(tuple(reversed(route)), tuple(visits))

        for neighbor in grid.neighbors(current.cell):
            g = current.g + 1
            if neighbor in best and g >= best[neighbor]:
                continue
            best[neighbor] = g
            parent[neighbor] = current.cell
            visit = Visit(neighbor, g, manhattan(neighbor, goal))
            heappush(frontier, (visit.f, visit.h, next(order), visit))

    return SearchResult((), tuple(visits))
