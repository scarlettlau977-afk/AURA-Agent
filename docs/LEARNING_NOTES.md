# Learning Notes

## Phase 5 学习八问

|问题|任务理解与调度|多站模拟与控制台|
|---|---|---|
|为什么需要|把一句话变成可检查的目标序列|让用户看到每一段如何完成|
|工具|LangGraph、Pydantic、HTTPX|FastAPI、React、Playwright|
|选型|图节点隔离模型和执行，结构校验可独立测试|沿用现有快照和单步接口|
|原理|解析、校验、派发，最多八站|到站更新下标，按最新地图再次搜索|
|开源复用|调用图编译、异步执行和校验 API|组件状态、接口序列化、浏览器自动化|
|自主实现|中文语法、站点表、导航白名单与模型适配|A*、事件序列、跨站状态和轨迹显示|
|如何测试|模拟合法与非法输出，拒绝越界和多余动作|途中封路再返回，检查地图版本与两次导航|
|面试表达|模型只提议坐标，程序决定是否接受|每段按当前地图找最短路，用户指定顺序，不保证全局最优巡回路线|

## Phase 6 学习八问

|问题|实时通信与状态同步|
|---|---|
|为什么需要|让多个浏览器观察同一任务，不必轮询并能及时看到执行反馈|
|工具|FastAPI WebSocket、浏览器原生 WebSocket|
|选型|复用现有 FastAPI 应用和 Snapshot，避免为 MVP 引入消息队列|
|原理|连接按 task_id 分组；每次状态改变广播一份完整快照；客户端按快照替换状态|
|开源复用|FastAPI 的 WebSocket 生命周期和 React 浏览器 API|
|自主实现|连接注册表、动作白名单、断开清理、REST 到 WebSocket 的广播桥接|
|如何测试|初始快照、step 广播、ping/pong、未知任务关闭、完整浏览器回归|
|面试表达|REST 负责兼容的命令接口，WebSocket 负责低延迟事件流；单进程内存广播适合 MVP，横向扩展时再换 Redis 或专用 broker|

## Phase 7 学习八问

|问题|容器化与部署|
|---|---|
|为什么需要|让前后端用一致的生产方式启动，减少本机环境差异|
|工具|Docker、Docker Compose、Nginx|
|选型|多阶段前端镜像减小运行环境；Nginx 提供静态文件和单入口反向代理|
|原理|Compose 构建两个服务，健康检查通过后启动前端；Nginx 转发 REST 与 WebSocket upgrade|
|开源复用|官方 Python/Node/Nginx 基础镜像与 Nginx 代理能力|
|自主实现|镜像文件、Compose 拓扑、健康检查、SPA fallback 和代理路由|
|如何测试|Compose config、后端/前端测试、生产构建；有 Docker daemon 后还需 build/up/curl/浏览器验证|
|面试表达|镜像把依赖和运行方式固定下来，但内存任务仍是易失状态；多副本前要引入共享存储和 WebSocket fan-out|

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

## Module 2 ｜ 机器人模拟器与执行日志（Phase 2）

1. **为什么需要**　路径只对应规划时的地图。机器人走出第一步后，前方可能出现新的障碍。
2. **使用工具**　Python 标准库 dataclasses、deque、unittest，另用 pytest 收集同一组用例。
3. **选择原因**　不可变事件便于核对历史，双端队列能以 O(1) 取走下一步。检查新障碍是否位于剩余路线需要 O(剩余步数)。
4. **核心原理**　模拟器按调用顺序处理命令。每次 step 最多走一格，移动前检查邻接和可走性。加障碍时生成地图快照并递增版本。若剩余路线被挡，下一次运行中的 step 专门从当前位置重新规划。暂停时允许编辑地图，恢复后再处理。完成、失败、取消都是终态。
5. **复用部分**　沿用 Phase 1 的 Grid、astar 及标准库，没有复制外部模拟器代码。
6. **自写部分**　[Robot 与 Event](../backend/app/simulation/robot.py) 负责状态转换、障碍注入、重规划预算、日志和失败处理。每台机器人从序号 1 开始记录。默认最多重算 10 次，可按任务配置。无路返回 NO_PATH，预算耗尽返回 REPLAN_LIMIT。
7. **测试方法**　在根目录执行 `python -m backend.demo` 观察 11 条事件。运行 `python -m pytest -q backend/tests` 检查[行为测试](../backend/tests/test_robot.py)和原有算法测试。相同输入执行两次应产生相同日志。整列封路时机器人停在 (1,1)。
8. **面试表达**　“我把机器人执行建模为离散状态机。每次移动前核对当前地图，受阻时保留当前位置，用新的地图快照调用 A*。事件序号和地图版本可以解释每次路线变化，重规划预算可以限制重复计算。”

## Module 3 ｜ FastAPI 任务接口（Phase 3）

1. **为什么需要**　浏览器通过 HTTP 发送动作并读取结果，机器人状态由后端统一维护。
2. **开源工具**　FastAPI、Pydantic、Uvicorn、HTTPX 和 pytest。
3. **选择原因**　FastAPI 用类型生成 OpenAPI 描述，Pydantic 验证整数坐标和允许的动作。HTTPX 可在进程内直接调用 ASGI 应用。
4. **原理**　创建任务时分配 UUID。客户端用它寻址，每次 POST 只处理一条命令，GET 只读。连续两次 step 可能走两格，网络超时后应先查询状态再决定是否重试。
5. **复用部分**　框架提供路由、输入校验、序列化和交互文档。业务层复用前两阶段的 Grid、A* 和 Robot。
6. **自写部分**　[接口](../backend/app/main.py)定义请求模型、内存任务表、动作白名单、快照和错误映射。
7. **验证**　按 [README](../README.md) 运行完整测试与 HTTP 演示。[接口测试](../backend/tests/test_api.py)覆盖任务隔离、绕行、非法参数、取消和不可达。测试依赖需安装到虚拟环境。
8. **面试表达**　“我将协议错误和业务结果分开。越界坐标返回 422，合法目标被障碍隔开时任务仍然创建成功，日志记录 NO_PATH。这样前端能明确区分修改输入和展示寻路失败两种处理方式。”

## Planned module: agent workflow and bounded tools

- **Why:** connect a language request to typed intents and inspectable workflow stages.
- **Tool:** LangGraph for stateful orchestration; Pydantic/FastAPI schemas at API boundaries.
- **Principle:** workflow nodes exchange validated state; tool dispatch is an explicit allowlist, not dynamic code evaluation.
- **Our implementation:** intent schema, supported action catalog, graph nodes/edges, validation failures, and task trace.
- **Verification:** test graph paths and malformed model output with a fake model adapter; test that unknown tool names are rejected.
- **Interview explanation:** distinguish orchestration from planning and describe the trust boundary around model output.

## Module 4 ｜ React 控制台

1. **需求**　用户可以点选障碍并观察机器人何时停下、改道和抵达。
2. **工具**　React、TypeScript、Vite、Lucide、Vitest 和 Playwright Core。
3. **选型**　CSS Grid 让每格都能接受键盘和鼠标操作，SVG 折线可随地图缩放。
4. **原理**　浏览器串行请求 step，从返回的事件中还原已走轨迹、剩余路径和重规划次数。新障碍遮挡旧路线时立即隐藏旧路线。
5. **复用**　React 处理渲染，Lucide 提供图标，路径和碰撞规则沿用 FastAPI 后端。
6. **自写**　[控制台](../frontend/src/main.tsx)负责播放和交互，[事件模型](../frontend/src/model.ts)负责快照转换和请求。
7. **测试**　按 [README](../README.md) 执行 Vitest、生产构建及 Edge 联调。浏览器验证单步、暂停、重规划、抵达、取消、重置、封路和窄屏布局。
8. **面试表达**　“播放速度控制下一次请求的间隔。后端确认后再更新位置，失败时停止播放并提供状态同步，避免自动重发导致重复移动。”

## Per-module explanation checklist

At each implementation milestone, update this file with the eight requested answers: need, open-source tool, choice, principle, reused code, original code, verification, and interview explanation. Record exact dependency versions and attribution in `OPEN_SOURCE_ATTRIBUTION.md` when dependencies are selected.
