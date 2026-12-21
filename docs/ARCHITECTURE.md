# AURA-Agent Architecture (Phase 0 proposal)

## Phase 5 implementation

POST /api/v1/tasks/agent → LangGraph interpret (rules or loopback Ollama) → validate (Pydantic + Grid) → dispatch (one Robot). The graph ends after task creation. REST step drives the active leg. A waypoint triggers the next A* search on the current grid. Snapshots carry mode, plan, zero-based index and events. For navigate events path contains the destination alone. Only planned/replanned events describe routes. In-memory tasks require a single worker and are lost on restart.

## Phase 6 real-time stream

`WS /api/v1/tasks/{task_id}/stream` accepts a task subscription. It sends one JSON snapshot after the handshake, then broadcasts every REST mutation to all active sockets for that task. A socket can also send `{action: "step"|"pause"|"resume"|"cancel"}`, `{action: "obstacle", cell: [x,y]}` or `{action: "ping"}`. The endpoint validates the small action allowlist and never evaluates client text as code. The React console opens one socket per task and closes it when the task changes. The in-memory subscriber registry is process-local, so production needs sticky routing or a broker for multiple workers.

## Phase 7 container deployment

Compose builds a Python 3.13 API image and a multi-stage Node 24 + Nginx frontend image. Only Nginx is published on the host. It proxies `/api/` including WebSocket upgrades and forwards `/docs` and `/openapi.json`; SPA routes fall back to `index.html`. Backend and frontend healthchecks gate startup. There is no database volume: in-memory task state is ephemeral and a single backend worker is required.

## Product scope

The MVP demonstrates a user entering a natural-language goal, an agent turning it into a bounded sequence of actions, a deterministic planner finding a safe grid route, and a virtual robot executing while reporting progress. It is a 2D educational simulation; it does not target physical robot control, model training, or photorealistic 3D.

## Component view

```text
Browser (React + TypeScript)
  ├─ Task input and plan/trace panels
  ├─ Grid renderer, robot state, controls
  └─ REST commands / WebSocket execution events
             │
             ▼
FastAPI application
  ├─ HTTP and WebSocket API, request validation
  ├─ LangGraph workflow: interpret → validate → plan → execute → report
  ├─ A* path planner (owned, readable implementation)
  └─ Grid-world simulator and allowlisted tools
             │
             └─ Optional model provider behind a configuration boundary
```

## Responsibility boundaries

- **LLM / LangGraph:** translate language into a typed goal and propose a small task plan. Every field is validated; model output is not executable code.
- **A* planner:** compute a route from grid state, start, goal, movement rules, and obstacles. It returns a path or a structured no-path result.
- **Simulator:** own authoritative robot position, map, step transitions, collision checks, and execution events.
- **FastAPI:** expose versioned REST endpoints for task creation and map/configuration, and a WebSocket stream for progress where useful. WebSocket disconnects must not silently corrupt simulator state.
- **Frontend:** present the world, task, plan, current action, and logs; it does not decide whether a move is legal.

## Proposed workflow

1. `POST /api/v1/tasks` accepts the user goal and a map or map identifier.
2. The workflow normalizes the request into a typed goal and validates supported actions.
3. A deterministic planner creates a path for each navigation action.
4. The simulator executes one step at a time, checking bounds and obstacles before committing state.
5. Execution events are returned by REST polling initially, or streamed over WebSocket for interactive playback.
6. If the map changes or a step becomes blocked, the simulator pauses and requests deterministic replanning from the current position.
7. The task result and event log are available to the UI.

## Phase 3 REST contract

- `POST /api/v1/tasks` accepts width and height (1–64), start and goal as integer pairs, and an optional list of up to 4096 obstacles. The server plans immediately and returns 201 with a snapshot.
- `GET /api/v1/tasks/{task_id}` reads the snapshot without advancing time.
- `POST /api/v1/tasks/{task_id}/controls` accepts an action of step, pause, resume or cancel. Inapplicable controls leave state unchanged. A step may replan without moving.
- `POST /api/v1/tasks/{task_id}/obstacles` accepts a cell pair. Duplicate obstacles have no effect. Editing an ended task returns 409.

Each success returns the task UUID, state, dimensions, goal, position, obstacles, map version and ordered events. Plan events contain the route. A valid unreachable task has state failed and a NO_PATH event. Unknown UUIDs return 404 and invalid inputs return 422. See [the API source](../backend/app/main.py).

The local API uses a single event loop and synchronous, bounded grid searches inside each handler. Task count and log retention are unbounded. Public deployment needs access control, retention limits and shared state for multiple workers. WebSocket delivery and language input are deferred.

## Pathfinding model

Use a finite rectangular grid with explicit walkable/blocked cells and four-directional movement in the initial version. Each step has unit cost and Manhattan distance is the heuristic. This heuristic is admissible and consistent for four-directional unit-cost movement. The implementation should expose `g`, `h`, and `f`, use a priority queue with deterministic tie-breaking, track predecessors, and report visited-node statistics for visualization. The A* code remains ours so the learning objective is visible; PathFinding.js can be used in development-only comparison examples after its package/license packaging caveat is documented.

## Dynamic obstacles and replanning

Phase 2 implements this flow in [Robot](../backend/app/simulation/robot.py).
One caller serializes commands and advances the clock. A blocked route consumes
a separate step for replanning, with a default budget of ten attempts per run.
The simulator stores its event log in memory. Sequence numbers are local to one
robot. The future API will associate the log with a task ID.

The initial simulator can inject a new obstacle at a known step. The executing path is checked against the current map before each move. On conflict, pause at the last valid cell, update the map version, re-run A* from the current cell, append a replan event, and resume only if a route exists. Replanning is deterministic and does not ask the LLM to calculate coordinates.

## Error and safety handling

- Reject malformed goals, out-of-bounds cells, invalid map dimensions, and unsupported action names.
- Never execute arbitrary Python, shell, JavaScript, or generated tool definitions.
- Bound map dimensions, plan length, and execution duration.
- Make task state transitions explicit: `queued`, `planning`, `running`, `paused`, `completed`, `failed`, `cancelled`.
- Return structured error codes and preserve enough events to explain failure.

## Deployment shape

Docker Compose will run the web client and API locally. The initial simulation state can live in backend memory for a single-process MVP; persistence and multi-worker coordination are deferred. If live updates are required, run a single API worker until task state has a shared backing store.

## Deferred

Authentication, multi-user persistence, real hardware, 3D rendering, reinforcement learning, custom model training, distributed execution, and provider-specific integrations are outside MVP scope.
