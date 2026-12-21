# AURA-Agent

An autonomous AI agent platform for task planning, algorithmic navigation, and interactive robotic simulation.

AURA-Agent is an open-source portfolio project for exploring AI agent workflows, classical planning, and robot simulation in a browser-based 2D grid world.

The MVP is planned around a React + TypeScript frontend, a FastAPI backend, LangGraph for bounded task orchestration, and an explicitly implemented A* pathfinder. The language model may interpret and decompose a task; deterministic application code validates plans, computes paths, and executes a small allowlisted set of simulation tools. Model access will be optional and configured by the operator. The project will not execute model-generated Python or shell commands.

## Project status

Phase 7 adds a Docker Compose deployment. Follow the [Phase 7 guide](docs/PHASE_7_GUIDE.md) to run the React console, FastAPI API and WebSocket proxy locally in containers. Earlier walkthroughs: [Phase 5](docs/PHASE_5_GUIDE.md), [Phase 6](docs/PHASE_6_GUIDE.md).

## Run with Docker Compose

Install Docker Desktop with Linux containers enabled, then run from the repository root:

~~~powershell
docker compose up --build -d
docker compose ps
~~~

Open [the production console](http://127.0.0.1:8080/). Use `docker compose logs -f` to inspect services and `docker compose down` to stop them. This MVP stores tasks in backend memory; restarting containers loses active tasks.

## Run the console

Start the local API below on port 8000. In a second terminal at the repository root, use Node 24 and npm.

```powershell
npm --prefix frontend ci
npm --prefix frontend run dev
```

Open [the console](http://127.0.0.1:5173/). Click a cell on the dashed route, then press 单步 to replan or 开始 to play. Reset creates a fresh task on the fixed 16×10 map. The Vite development server proxies /api to port 8000. Production hosting needs equivalent routing.

Run `npm --prefix frontend test` and `npm --prefix frontend run build` for unit tests and type-checked production output. With the API running and Edge installed, `npm --prefix frontend run test:browser` starts an isolated Vite server on port 5179 and tests controls against the API.

## Start the local API

From the repository root in PowerShell, run the first two commands once for setup.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements-dev.txt
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Open [Swagger UI](http://127.0.0.1:8000/docs) or run this example in another PowerShell window.

```powershell
$tasksUrl = 'http://127.0.0.1:8000/api/v1/tasks'
$jsonPost = @{ Method = 'Post'; ContentType = 'application/json' }
$task = Invoke-RestMethod @jsonPost -Uri $tasksUrl -Body '{"width":5,"height":3,"start":[0,1],"goal":[4,1]}'
$taskUrl = "$tasksUrl/$($task.task_id)"
Invoke-RestMethod @jsonPost -Uri "$taskUrl/controls" -Body '{"action":"step"}'
Invoke-RestMethod @jsonPost -Uri "$taskUrl/obstacles" -Body '{"cell":[2,1]}'
1..6 | ForEach-Object {
    Invoke-RestMethod @jsonPost -Uri "$taskUrl/controls" -Body '{"action":"step"}'
}
(Invoke-RestMethod -Uri $taskUrl).events | Format-Table sequence,kind,position
```

Expect one replan and five more moves to (4, 1). Each step advances at most one cell.
Use one worker on localhost. Tasks and logs live in memory until restart, with no
authentication or automatic eviction. Stop with Ctrl+C.

Run all tests with `.\.venv\Scripts\python.exe -m pytest -q backend/tests`.

## Run the detour demo

From the repository root, run `python -m backend.demo` with Python 3.13 or 3.14.
The robot moves from (0, 1) to (1, 1), encounters a new obstacle at (2, 1)
and computes a five-move detour to (4, 1). The log shows six moves across
two map versions. See [Robot](backend/app/simulation/robot.py) and
[the demo](backend/demo.py) for the control flow.

## Try the planner

Run the planner and simulator tests without API dependencies from the repository root with Python 3.13 or 3.14.

```powershell
py -3.13 -m unittest backend.tests.test_planning backend.tests.test_robot -v
py -3.13 -c "from backend.app.simulation.grid import Grid; from backend.app.planning.astar import astar; print(astar(Grid(5, 3), (0, 1), (4, 1)).path)"
```

See the [learning notes](docs/LEARNING_NOTES.md) for a worked detour.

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
