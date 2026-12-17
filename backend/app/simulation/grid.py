"""Immutable grid snapshots. The origin is top left, with y increasing down."""

from collections.abc import Iterator
from dataclasses import dataclass

type Cell = tuple[int, int]


@dataclass(frozen=True, slots=True)
class Grid:
    width: int
    height: int
    obstacles: frozenset[Cell] = frozenset()

    def __post_init__(self) -> None:
        if any(type(n) is not int or n <= 0 for n in (self.width, self.height)):
            raise ValueError("Grid dimensions must be positive integers")
        cells = tuple(self.obstacles)
        for cell in cells:
            self.require_in_bounds(cell)
        object.__setattr__(self, "obstacles", frozenset(cells))

    def require_in_bounds(self, cell: Cell) -> None:
        if not isinstance(cell, tuple) or len(cell) != 2 or any(type(v) is not int for v in cell):
            raise ValueError("Expected an integer (x, y) tuple")
        x, y = cell
        if not (0 <= x < self.width and 0 <= y < self.height):
            raise ValueError(f"Out of bounds: {cell}")

    def require_walkable(self, cell: Cell) -> None:
        self.require_in_bounds(cell)
        if cell in self.obstacles:
            raise ValueError(f"Blocked cell: {cell}")

    def neighbors(self, cell: Cell) -> Iterator[Cell]:
        self.require_walkable(cell)
        x, y = cell
        for nx, ny in ((x + 1, y), (x, y + 1), (x - 1, y), (x, y - 1)):
            if 0 <= nx < self.width and 0 <= ny < self.height and (nx, ny) not in self.obstacles:
                yield nx, ny
