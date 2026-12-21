# Architecture Decision Records

## Phase 5 — Bound the model to itinerary proposals

Use an explicit mode, never silently substitute rules on model failure. Validate all destinations before dispatch. Check reachability per leg because obstacles can change. Share the ten-replan budget and event sequence across legs. Keep ticks outside the graph so pause, cancel and single-step stay deterministic. A valid schema cannot establish intent, so the console previews the itinerary before movement.

## Phase 6 — Keep REST and WebSocket paths compatible

Retain REST as the canonical request-response API and add a WebSocket stream for observers and low-latency controls. Every mutation calls the same robot method and then publishes one full snapshot, avoiding divergent state reducers. Connections are scoped by task ID and removed on disconnect. This supports the single-worker MVP without adding Redis or a queue; scaling beyond one process requires an explicit fan-out layer.

## Phase 7 — Publish one Nginx entry point

Use a multi-stage frontend image and a separate API container. Expose only Nginx, which proxies REST, Swagger and WebSocket traffic to the API. Health-gate frontend startup and run the API as a non-root user. Keep one API worker because task and subscriber registries are in memory. Do not add a database or model service to this phase; tasks are intentionally ephemeral and model access remains optional.

Decisions below are Phase 0 proposals, not a claim that implementation has already adopted them. Revisit them when the MVP requirements or verified compatibility changes.

## ADR-001: use a browser-based 2D grid for the MVP

- **Status:** proposed
- **Decision:** render a discrete grid with React/TypeScript and keep simulation rules in the backend.
- **Reason:** directly matches the product goal, is easy to test, and avoids the installation and hardware requirements of 3D robotics simulation.
- **Consequences:** no physics fidelity or sim-to-real claims in MVP.

## ADR-002: separate language planning from pathfinding and execution

- **Status:** proposed
- **Decision:** LangGraph handles bounded workflow orchestration and language interpretation; our deterministic A* computes paths; the simulator validates and executes moves.
- **Reason:** keeps routes explainable and repeatable, and prevents model output from directly controlling arbitrary code.
- **Consequences:** define typed intent/tool schemas and deterministic error handling.

## ADR-003: write the MVP A* implementation ourselves

- **Status:** implemented in Phase 1 with a test-only BFS reference.
- **Decision:** maintain a readable in-house A* implementation and use PathFinding.js only as an optional development-time comparison oracle.
- **Reason:** A* is an explicit learning and portfolio objective.
- **Compatibility note:** PathFinding.js package metadata says MIT and npm version 0.4.18, but its GitHub root has no LICENSE file at the usual path; README and package metadata contain the MIT text/declaration. Its latest release is 2016 and latest repository commit observed in this research is July 2023. Keep it out of distributed runtime dependencies unless its packaged terms and transitive `heap` license are verified and recorded.

## ADR-004: use REST for commands and WebSocket for live execution events

- **Status:** proposed
- **Decision:** use REST for task creation, state reads, and controls; add a typed WebSocket stream for progress if interactive playback needs push updates.
- **Reason:** separates request/response operations from a stream of execution events.
- **Consequences:** define reconnection behavior and task state ownership before implementing the socket.

## ADR-005: defer 3D/IsaacLab

- **Status:** proposed
- **Decision:** do not include react-three-fiber or IsaacLab in MVP runtime dependencies.
- **Reason:** a 2D grid needs neither a Three.js renderer nor a GPU-oriented robotics simulation stack. Isaac Lab's current Python target and Isaac Sim compatibility impose a much larger environment footprint.
- **Revisit when:** the project adds a clearly scoped 3D or physics-simulation milestone.

## ADR-006: Python version and dependency tooling

- **Status:** proposed
- **Decision:** use Python 3.13 for the first MVP environment, constrain dependencies, and adopt `uv` only if the developer confirms the workflow or it is installed as a project-local tool. Use Node 24 and pnpm for the frontend.
- **Reason:** the verified LangGraph and FastAPI metadata require Python >=3.11; Python 3.13 is installed locally and is listed by both projects. Python 3.14 is installed too, but choosing 3.13 is a conservative compatibility baseline. Node 24 satisfies the verified current Vite/Vitest engine requirements.
- **Verify again:** compatibility at lockfile creation and CI setup.

## ADR-007: AURA-Agent license

- **Status:** accepted on 2026-12-17 by the owner.
- **Decision:** [MIT](../LICENSE) covers original project code. Third-party components retain their respective licenses.

## Open decision: model provider

- **Status:** deferred
- **Decision:** no paid API or provider is selected. Keep a model adapter boundary and provide a deterministic mock/demo path so the MVP can run without a paid service or secret key.

## ADR-008: frontend installation

Phase 4 uses npm with package-lock.json, superseding the pnpm proposal in ADR-006. Repeated registry requests timed out through pnpm. npm resolved the same direct versions after refreshing its index. Use npm ci for subsequent installs.
