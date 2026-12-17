# AURA-Agent

An autonomous AI agent platform for task planning, algorithmic navigation, and interactive robotic simulation.

AURA-Agent is an open-source portfolio project for exploring AI agent workflows, classical planning, and robot simulation in a browser-based 2D grid world.

The MVP is planned around a React + TypeScript frontend, a FastAPI backend, LangGraph for bounded task orchestration, and an explicitly implemented A* pathfinder. The language model may interpret and decompose a task; deterministic application code validates plans, computes paths, and executes a small allowlisted set of simulation tools. Model access will be optional and configured by the operator. The project will not execute model-generated Python or shell commands.

## Project status

Phase 2 includes the Python grid, A* planner and a step-by-step robot simulator. The API, agent and UI are planned.

## Run the detour demo

From the repository root, run `python -m backend.demo` with Python 3.13 or 3.14.
The robot moves from (0, 1) to (1, 1), encounters a new obstacle at (2, 1)
and computes a five-move detour to (4, 1). The log shows six moves across
two map versions. See [Robot](backend/app/simulation/robot.py) and
[the demo](backend/demo.py) for the control flow.

## Try the planner

Run from the repository root with Python 3.13 or 3.14. The planner and unittest suite use only the standard library.

```powershell
py -3.13 -m unittest discover -s backend/tests -v
py -3.13 -c "from backend.app.simulation.grid import Grid; from backend.app.planning.astar import astar; print(astar(Grid(5, 3), (0, 1), (4, 1)).path)"
```

With pytest installed, run `python -m pytest -q backend/tests`. See the [learning notes](docs/LEARNING_NOTES.md) for a worked detour.

Coordinates start at the top left. A successful path includes both endpoints, so the cost counts moves. Disconnected endpoints return `NO_PATH` with an empty path and no cost. Invalid or blocked endpoints raise `ValueError`. Each entry in `visits` records a search decision and may lie outside the final route.

Start with the [Phase 0 report in Chinese](docs/PHASE_0.md) for scope, research evidence, the first week, and acceptance scenarios.

See [Architecture](docs/ARCHITECTURE.md), [Learning Notes](docs/LEARNING_NOTES.md), [Decisions](docs/DECISIONS.md), and [Open Source Attribution](docs/OPEN_SOURCE_ATTRIBUTION.md).

## Planned development stack

- Frontend: React, TypeScript, Vite
- Backend: Python, FastAPI
- Agent orchestration: LangGraph
- Path planning: a readable in-house A* implementation, with PathFinding.js available as an optional comparison oracle
- Simulation: a deterministic 2D grid model rendered in the browser
- Updates: REST for commands and setup; WebSocket for execution events if live streaming is needed
- Tests: Vitest and pytest
- Local deployment: Docker Compose

## Safety boundary

Agent output is treated as untrusted data. The backend validates structured plans and dispatches only named, typed simulation actions. It never evaluates generated code or forwards arbitrary operating-system commands.

## License

Released under the [MIT License](LICENSE).
