# AURA-Agent ｜ Phase 0 评审稿

2026-12-17。以下为方案与预期结果。12 月 14 日采集的版本、提交和环境信息保留为快照，12 月 17 日复核核心 API 和许可范围。尚未解析依赖、运行应用或验收功能。

## A. 产品需求

面向学习者与面试演示者。用户输入“先去补给站，再回充电点”，界面展示识别出的两个目标、访问顺序、当前路径和逐步执行日志。途中可以放置障碍并观察机器人如何调整路线。未知地名或歧义目标要提示澄清，机器人保持原位。

建议首版只支持一个机器人、预设地标和整数坐标。提供无需密钥的固定计划演示，并在界面标明模式。真实语言模式由经确认的模型生成结构化计划。排除实体设备、训练、3D、多人协作和跨重启恢复。

## B. 系统架构

React 通过 REST 创建与控制任务，FastAPI 返回任务 ID。LangGraph 编排理解、校验、调用工具和反馈。模型只能提议有序的 navigate 目标。后端按白名单和参数类型校验，解析地标，检查地图边界与任务长度。禁止动态导入、执行生成代码或转发系统命令。

Python A* 使用四邻接、单位代价和曼哈顿距离。模拟器独占位置和地图写入权，每步先验证再移动。建议增加 POST /api/v1/tasks/{id}/obstacles，拒绝覆盖机器人。路径受阻时从当前位置重新搜索，限制重试次数，无解时停止并返回 NO_PATH。

WebSocket 推送任务 ID、递增序号、地图版本、事件类型和位置。客户端丢弃重复事件，发现缺口或重连时用 GET 拉取快照。首版使用单进程内存状态。详见[架构与接口草案](ARCHITECTURE.md)。

## C. GitHub 项目复用比较

版本与维护证据见[调研记录](OPEN_SOURCE_ATTRIBUTION.md)。下表链接指向 API 源码或上游示例。

| 项目 | 维护与兼容性快照 | 核心 API | MVP 取舍 |
|---|---|---|---|
| [LangGraph](https://github.com/langchain-ai/langgraph/blob/main/libs/langgraph/langgraph/graph/state.py) | 1.3.3，12 月有发布，Python ≥3.11，依赖 langchain-core、Pydantic 等 | StateGraph、add_node、compile | 复用工作流，自写状态与校验 |
| [PathFinding.js](https://github.com/qiao/PathFinding.js#readme) | 0.4.18，2016 年发布，最近观察到的提交在 2023 年，依赖 heap 0.2.5 | PF.Grid、AStarFinder.findPath | 仅候选交叉验证，每次复用地图前需克隆 |
| [FastAPI](https://github.com/fastapi/fastapi/blob/master/fastapi/applications.py) | 0.168.0，12 月有发布，Python ≥3.11，依赖 Starlette、Pydantic 等 | FastAPI、get、websocket | 复用路由和协议层，自写任务接口 |
| [React Three Fiber](https://github.com/pmndrs/react-three-fiber/blob/master/readme.md) | npm 9.8.2，12 月有提交，React 与 React DOM ≥19 且 <19.4，Three ≥0.156 | Canvas、useFrame | 暂缓，二维展示用 CSS Grid |
| [Isaac Lab](https://github.com/isaac-sim/IsaacLab/blob/main/source/isaaclab/isaaclab/envs/direct_rl_env.py) | v3.0.0，12 月有提交，调研时主分支开发环境为 Python 3.12，使用 Isaac Sim 的工作流对应 6.2 | DirectRLEnv.reset、step | 暂缓，网格无需物理后端 |

## D. 许可与发布条件

[LangGraph](https://github.com/langchain-ai/langgraph/blob/main/LICENSE)、[FastAPI](https://github.com/fastapi/fastapi/blob/master/LICENSE)、[R3F](https://github.com/pmndrs/react-three-fiber/blob/master/LICENSE) 和 [PathFinding.js README](https://github.com/qiao/PathFinding.js#license) 均载明 MIT，允许商业使用，分发副本或实质部分时保留版权与许可声明。PathFinding.js 的发布包与 heap 尚待审查，先用独立 BFS 验证最短距离。

Isaac Lab 主框架采用 BSD-3-Clause，Mimic 扩展和配套脚本采用 Apache-2.0。cuRobo、Isaac Sim 和资产涉及单独条款，暂不引入或分发。详见[许可范围与义务](OPEN_SOURCE_ATTRIBUTION.md)。发布前按锁文件核查传递依赖及镜像，汇总第三方声明。项目自身许可建议 MIT，等所有者选择。

## E. 推荐目录

以下为规划，按模块逐步创建。

```text
AURA-Agent/
├── README.md
├── .gitignore
├── docs/
├── backend/
│   ├── pyproject.toml
│   ├── app/
│   │   ├── main.py
│   │   ├── api/
│   │   ├── agent/
│   │   ├── planning/astar.py
│   │   └── simulation/
│   └── tests/
├── frontend/
│   ├── package.json
│   ├── src/
│   │   ├── api/
│   │   ├── grid/
│   │   └── tasks/
│   └── tests/
├── fixtures/maps/
└── compose.yaml
```

## F. 第一周计划

| 天 | 交付 | 当天验证 |
|---|---|---|
| 1 | 坐标约定、地图和邻居生成 | 四角、边界、障碍和非法输入 |
| 2 | 自写 A* 与路径回溯 | 与独立 BFS 比可达性和步数 |
| 3 | 模拟器和事件日志 | 非法移动不改变位置，取消后停止 |
| 4 | 障碍注入和重规划 | 执行下方三种地图场景 |
| 5 | FastAPI 任务创建、查询与控制 | 通过接口验证状态流转 |
| 6 | React 网格、坐标输入和日志 | 轮询快照，验证位置与后端一致 |
| 7 | 串联演示并复盘 | 复现绕行与失败，更新学习笔记 |

每个模块完成后按[八问模板](LEARNING_NOTES.md)讲解并等待确认。后续安排 LangGraph、真实语言模式、实时推送和 Compose 验收。

## G. 依赖清单

本机已有 Python 3.13 和默认 3.14，建议用 py -3.13 创建虚拟环境。已检测到 Node 24、pnpm 11 和 Docker Compose 命令。未验证 Docker 引擎。无需新增全局包。

| 引入时机 | 包与用途 |
|---|---|
| 算法 | 标准库 heapq、collections，测试用 pytest |
| API | fastapi、pydantic、uvicorn，接口测试候选 httpx，接入推送时加 websockets |
| 前端 | react、react-dom，开发用 typescript、vite、@vitejs/plugin-react、@types/react、@types/react-dom、vitest，组件测试可加 jsdom、@testing-library/react |
| Agent | langgraph，模型适配器待选，无付费服务 |

调研快照中的 React 与 React DOM 均为 19.3.1，Vite 8.4.3、Vitest 5.1.2 的 Node 要求与本机版本相符。具体组合待安装前复核并锁定。

## H. 学习顺序

先读 [Python 优先队列](https://docs.python.org/3.13/library/heapq.html) 和 [pytest](https://docs.pytest.org/en/stable/)，手算一遍候选格的实际代价与估计剩余代价。再看 [FastAPI 测试](https://fastapi.tiangolo.com/tutorial/testing/)、[React](https://react.dev/learn)、[TypeScript](https://www.typescriptlang.org/docs/)、[Vite](https://vite.dev/guide/) 和 [Vitest](https://vitest.dev/guide/)。最后学习 [LangGraph](https://docs.langchain.com/oss/python/langgraph/overview)、[WebSocket](https://fastapi.tiangolo.com/advanced/websockets/) 和 [Compose](https://docs.docker.com/compose/)。

## I. MVP 验收标准

每次重置到 5×3 空图，左上为 (0,0)，向右、向下分别增加 x、y。起点 (0,1)，终点 (4,1)，步数不计起点。

| 场景 | 可观察的预期结果 |
|---|---|
| 直达 | 4 步到达，起终点相同时 0 步 |
| 动态绕行 | 到 (1,1) 后封住 (2,1)，下一步前重规划，剩余 5 步，全程 6 步，日志包含新路线 |
| 无路 | 到 (1,1) 后封住 x=2 整列，停在 (1,1)，记录 NO_PATH 并结束 |
| 算法回归 | 固定种子生成 100 张小图，与 BFS 可达性和最短距离一致，每步相邻且可走，允许不同等长路线 |
| 语言与工具 | 经批准的真实模型按顺序访问两个地标，展示计划、工具参数和结果。固定计划单独标识，不能代替此项 |
| 安全与控制 | 未知工具、越界目标、代码执行请求均不产生动作。暂停时位置不变，恢复后继续，取消后不再移动 |
| 反馈与部署 | 断线重连后位置和任务状态与后端一致。Compose 可启动无密钥演示，pytest、Vitest、前端构建均通过并留存结果 |
