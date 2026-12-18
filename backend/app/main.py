"""Local, single-worker API. Each request observes one complete simulation tick."""

from typing import Annotated, Literal
from uuid import UUID, uuid4

import httpx
from fastapi import FastAPI, HTTPException
from .agent import Mode, workflow
from pydantic import BaseModel, ConfigDict, Field, StrictInt

from .simulation.grid import Cell, Grid
from .simulation.robot import Event, Robot, State

Point = tuple[StrictInt, StrictInt]
Dimension = Annotated[StrictInt, Field(ge=1, le=64)]


class RequestModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class World(RequestModel):
    width: Dimension
    height: Dimension
    start: Point
    obstacles: list[Point] = Field(default_factory=list, max_length=4096)


class CreateTask(World):
    goal: Point


class AgentTask(World):
    text: str = Field(min_length=1, max_length=300)
    mode: Mode = "rules"


class Control(RequestModel):
    action: Literal["step", "pause", "resume", "cancel"]


class Obstacle(RequestModel):
    cell: Point


class Snapshot(BaseModel):
    task_id: UUID
    state: State
    width: int
    height: int
    position: Cell
    goal: Cell
    obstacles: list[Cell]
    map_version: int
    events: tuple[Event, ...]
    plan: tuple[Cell, ...]
    index: int
    mode: Mode | None


def create_app() -> FastAPI:
    app = FastAPI(title="AURA-Agent", version="0.5.0")
    modes: dict[UUID, Mode] = {}
    tasks: dict[UUID, Robot] = {}
    root = "/api/v1/tasks"

    def lookup(task_id: UUID) -> Robot:
        if task_id not in tasks:
            raise HTTPException(404, "TASK_NOT_FOUND")
        return tasks[task_id]

    def snapshot(task_id: UUID) -> Snapshot:
        robot = lookup(task_id)
        events = robot.events
        return Snapshot(
            task_id=task_id, state=robot.state, position=robot.position,
            goal=robot.goal, width=robot.grid.width, height=robot.grid.height,
            obstacles=sorted(robot.grid.obstacles), map_version=events[-1].map_version,
            events=events, plan=robot.itinerary, index=robot.index, mode=modes.get(task_id),
        )

    # No await between reading a robot, changing it and taking its snapshot.
    @app.post(root, status_code=201)
    async def create_task(body: CreateTask) -> Snapshot:
        try:
            grid = Grid(body.width, body.height, frozenset(body.obstacles))
            robot = Robot(grid, body.start, body.goal)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        task_id = uuid4()
        tasks[task_id] = robot
        return snapshot(task_id)

    @app.post(root + "/agent", status_code=201)
    async def create_agent(body: AgentTask) -> Snapshot:
        try:
            grid = Grid(body.width, body.height, frozenset(body.obstacles))
            grid.require_walkable(body.start)
            result = await workflow.ainvoke(dict(text=body.text, mode=body.mode,
                                                 grid=grid, start=body.start))
        except (httpx.HTTPError, RuntimeError) as exc:
            raise HTTPException(503, "MODEL_UNAVAILABLE") from exc
        except (ValueError, TypeError, KeyError) as exc:
            raise HTTPException(422, "INVALID_PLAN") from exc
        task_id = uuid4()
        tasks[task_id] = result["robot"]
        modes[task_id] = body.mode
        return snapshot(task_id)

    @app.get(root + "/{task_id}")
    async def get_task(task_id: UUID) -> Snapshot:
        return snapshot(task_id)

    @app.post(root + "/{task_id}/controls")
    async def control(task_id: UUID, body: Control) -> Snapshot:
        robot = lookup(task_id)
        actions = {"step": robot.step, "pause": robot.pause,
                   "resume": robot.resume, "cancel": robot.cancel}
        actions[body.action]()
        return snapshot(task_id)

    @app.post(root + "/{task_id}/obstacles")
    async def add_obstacle(task_id: UUID, body: Obstacle) -> Snapshot:
        robot = lookup(task_id)
        try:
            robot.add_obstacle(body.cell)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        except RuntimeError as exc:
            raise HTTPException(409, "TASK_ENDED") from exc
        return snapshot(task_id)

    return app


app = create_app()
