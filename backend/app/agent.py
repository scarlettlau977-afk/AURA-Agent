"""Bounded planning graph. Only validated destinations cross into simulation."""
import os
import re
from typing import Literal, TypedDict

import httpx
from langgraph.graph import START, END, StateGraph
from pydantic import BaseModel, ConfigDict, Field, StrictInt

from .simulation.grid import Cell, Grid
from .simulation.robot import Robot

Mode = Literal["rules", "ollama"]
STATIONS = {"补给站": (14, 2), "充电站": (1, 7)}


class Move(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tool: Literal["navigate"]
    target: tuple[StrictInt, StrictInt]


class Plan(BaseModel):
    model_config = ConfigDict(extra="forbid")
    steps: list[Move] = Field(min_length=1, max_length=8)


class Context(TypedDict, total=False):
    text: str
    mode: Mode
    grid: Grid
    start: Cell
    proposal: object
    destinations: tuple[Cell, ...]
    robot: Robot


def rules(text: str) -> dict:
    steps = []
    for part in re.split(r"[，,、]?(?:然后|再|接着)|[，、](?!\d)", text.replace(" ", "").rstrip("。")):
        match = re.fullmatch(
            r"(?:请)?先?(?:前往|去|返回|到|移动到|回到)?"
            r"(补给站|充电站|[（(](\d+)[,，](\d+)[）)])", part)
        if not match:
            raise ValueError("UNKNOWN_TARGET")
        name, x, y = match.groups()
        target = STATIONS[name] if name in STATIONS else (int(x), int(y))
        steps.append({"tool": "navigate", "target": target})
    return {"steps": steps}


async def local_plan(text: str) -> object:
    model = os.getenv("AURA_OLLAMA_MODEL")
    if not model or "cloud" in model.lower():
        raise RuntimeError("Local model unavailable")
    prompt = (f"按顺序拆成 navigate 步骤，target 为 [x,y]。站点 {STATIONS}。"
              "仅支持明确站点或坐标。歧义、未知或非导航请求返回空 steps。")
    schema = Plan.model_json_schema()
    schema["properties"]["steps"]["minItems"] = 0  # allow refusal before validation
    async with httpx.AsyncClient(timeout=45, trust_env=False) as client:
        result = await client.post("http://127.0.0.1:11434/api/chat", json={
            "model": model, "stream": False, "format": schema,
            "messages": [{"role": "system", "content": prompt},
                         {"role": "user", "content": text}],
        })
        result.raise_for_status()
        content = result.json()["message"]["content"]
        if not isinstance(content, str):
            raise ValueError("Invalid response")
        return Plan.model_validate_json(content).model_dump()


async def interpret(ctx: Context):
    text = ctx["text"]
    return {"proposal": rules(text) if ctx["mode"] == "rules" else await local_plan(text)}


def validate(ctx: Context):
    plan = Plan.model_validate(ctx["proposal"])
    targets = tuple(step.target for step in plan.steps)
    for target in targets:
        ctx["grid"].require_walkable(target)
    return {"destinations": targets}


def dispatch(ctx: Context):
    targets = ctx["destinations"]
    return {"robot": Robot(ctx["grid"], ctx["start"], targets[0], itinerary=targets)}


graph = StateGraph(Context)
graph.add_sequence([interpret, validate, dispatch])
graph.add_edge(START, "interpret")
graph.add_edge("dispatch", END)
workflow = graph.compile()
