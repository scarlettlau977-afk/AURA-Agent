"""Run the Phase 0 detour scenario with python -m backend.demo."""

from .app.simulation.grid import Grid
from .app.simulation.robot import Robot


def main() -> None:
    robot = Robot(Grid(5, 3), (0, 1), (4, 1))
    robot.step()
    robot.add_obstacle((2, 1))
    while robot.state == "running":
        robot.step()

    for event in robot.events:
        detail = event.path or event.obstacle or event.error or ""
        print(f"{event.sequence:02}  map {event.map_version}  {event.kind:15}"
              f"  {event.position}  {detail}")


if __name__ == "__main__":
    main()
