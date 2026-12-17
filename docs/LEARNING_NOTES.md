# Learning Notes

These notes capture the learning goals and the explanations to expand as each module is implemented. Phase 0 contains no application implementation to attribute yet.

## Module 0: repository and architecture

1. **Why:** establish safe boundaries and a small sequence of independently understandable modules before adding dependencies.
2. **Open-source tools:** Git; planned stack references React, Vite, FastAPI, and LangGraph.
3. **Why these:** the browser is a natural home for an interactive grid; FastAPI provides typed HTTP/WebSocket interfaces; LangGraph makes orchestration state and transitions explicit.
4. **Core principle:** keep probabilistic language interpretation separate from deterministic route computation and state transitions.
5. **Reused code:** none in the repository at Phase 0.
6. **Our code:** only this architecture and planning documentation so far.
7. **How to verify:** inspect repository status and architecture consistency. No software tests apply yet.
8. **Interview explanation:** “The model proposes a typed task; validation, A*, and the simulator own safety-critical decisions. This keeps the demo explainable and reproducible.”

## Module 1 ｜ 网格与 A*（Phase 1）

1. **为什么需要**　机器人需要知道哪些格子相连，以及到目标最少要走几步。地图快照固定一次搜索所见的障碍，便于复现结果。
2. **用了什么工具**　Python 标准库的 dataclasses、heapq、itertools、collections.deque 和 unittest。pytest 也能收集同一套测试。
3. **为何这样选**　最小堆能高效取出优先级最高的候选，队列适合逐层搜索。两种搜索策略可以互相核对。
4. **核心原理**　每步代价为 1。g 是目前已知从起点到该格的最小代价，h 是到目标的曼哈顿距离，f = g + h。一次移动最多减少 1 单位曼哈顿距离，所以 h 不会高估剩余步数，且满足一致性。先取 f 最小者，再按 h 和插入顺序打破平局。找到更短路线就更新前驱并入堆，弹出时跳过过期记录。目标出堆时沿前驱回溯。四邻接图有 V 个格子，最坏时间 O(V log V)，空间 O(V)，包括搜索记录。
5. **复用了什么**　复用标准库的数据结构与测试框架。没有复制 PathFinding.js 代码，也没有引入其依赖。
6. **自己写了什么**　[网格](../backend/app/simulation/grid.py)检查坐标、障碍和邻居。[规划器](../backend/app/planning/astar.py)实现启发函数、优先级、回溯和搜索轨迹。[测试](../backend/tests/test_planning.py)独立生成 BFS 邻居。
7. **如何验证**　在仓库根目录按 [README](../README.md) 运行。9 项测试中一项用种子 42 生成 100 张地图，检查可达性、代价、端点及每一步合法性。允许多条等长最短路。
8. **面试表达**　“我把网格看成无权图，用曼哈顿距离指导 A* 搜索。为了避免两种算法共享同一个邻居生成错误，测试里的 BFS 独立枚举可走格。换成斜向移动后，我会先重新检查启发函数是否仍然是下界。”

### 手算一次绕行

在 5×3 地图中从 (1,1) 出发，目标为 (4,1)，(2,1) 被挡住。星号标记这次规划返回的路线。

```text
. . . . .
. S # . G
. * * * *
```

起点 g=0、h=3、f=3。向下走到 (1,2) 后 g=1、h=4、f=5。向上绕行同样最优，当前邻居顺序让下方先入堆。最终代价为 5。若机器人已从 (0,1) 走到 S，整段行程为 6 步。这次只在固定地图上计算后半段，自动检测阻塞和触发新搜索由后续模拟器负责。

## Module 2: simulator and execution log

- **Why:** make a computed plan observable and enforce collision rules at execution time.
- **Tool:** a small deterministic Python state machine; no physics engine is needed for a discrete grid.
- **Principle:** validate a proposed transition against the current world before changing robot state; emit an event after each accepted transition.
- **Our implementation:** robot/map state, step transition, pause/cancel semantics, obstacle injection, and event records.
- **Verification:** state-transition tests, obstacle collision tests, pause/resume/cancel tests, and deterministic replay of an event sequence.
- **Interview explanation:** explain why planning success does not imply execution success and why each move is checked against current state.

## Module 3: agent workflow and bounded tools

- **Why:** connect a language request to typed intents and inspectable workflow stages.
- **Tool:** LangGraph for stateful orchestration; Pydantic/FastAPI schemas at API boundaries.
- **Principle:** workflow nodes exchange validated state; tool dispatch is an explicit allowlist, not dynamic code evaluation.
- **Our implementation:** intent schema, supported action catalog, graph nodes/edges, validation failures, and task trace.
- **Verification:** test graph paths and malformed model output with a fake model adapter; test that unknown tool names are rejected.
- **Interview explanation:** distinguish orchestration from planning and describe the trust boundary around model output.

## Module 4: web UI and API

- **Why:** let users see the full chain from request to robot movement and inspect failures.
- **Tools:** React, TypeScript, Vite, FastAPI, and optionally WebSocket events.
- **Principle:** keep authoritative simulation state on the server; render typed events on the client.
- **Our implementation:** UI, API contracts, event presentation, and connection/reconnection behavior.
- **Verification:** Vitest for UI logic/components, pytest/httpx for API contracts, and a manual end-to-end task.
- **Interview explanation:** show how typed contracts isolate rendering from orchestration and how execution feedback remains observable.

## Per-module explanation checklist

At each implementation milestone, update this file with the eight requested answers: need, open-source tool, choice, principle, reused code, original code, verification, and interview explanation. Record exact dependency versions and attribution in `OPEN_SOURCE_ATTRIBUTION.md` when dependencies are selected.
