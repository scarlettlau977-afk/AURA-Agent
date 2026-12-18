# Phase 5 操作与演示手册

## Windows 启动

使用 Python 3.13、Node 24。两个 PowerShell 窗口均先进入仓库。

~~~powershell
Set-Location C:\Users\14613\Desktop\AURA-Agent
~~~

窗口一首次运行时安装本阶段依赖。已有虚拟环境会复用。LangGraph 会带入一组传递依赖。

~~~powershell
if (!(Test-Path .\.venv\Scripts\python.exe)) { py -3.13 -m venv .venv }
.\.venv\Scripts\python.exe -m pip install -r backend/requirements-dev.txt
.\.venv\Scripts\python.exe -m pip check
~~~

每次启动后端都运行以下命令。默认只监听本机，保持单进程。

~~~powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
~~~

窗口二启动前端。首次克隆且没有依赖时才需安装。

~~~powershell
if (!(Test-Path frontend/node_modules)) { npm --prefix frontend ci }
npm --prefix frontend run dev
~~~

打开 [控制台](http://127.0.0.1:5173/)，若端口被占用，以 Vite 打印的 Local 地址为准。看见 API 已连接后再操作。两个窗口分别按 Ctrl+C 停止。重启时重新执行启动命令并刷新页面。内存任务和日志会随后端退出丢失。

## 演示脚本

1. 点击重置地图，选择离线规则，输入“去 (2, 7)，再返回充电站”。点击生成计划。检查第一个目标为 (2, 7)，第二个为 (1, 7)。
2. 点击单步。机器人向右移动一格，当前计划切到第二站。再次单步应回到起点，显示已完成。日志中应有两条 navigate。
3. 重置后输入“先去补给站，然后返回充电站”。生成计划，在青色虚线路径中段点一个空格，避开目标。点击单步，看重规划次数增加，再点开始。可暂停、切换 4×、继续。抵达 (14, 2) 后自动返航，新增障碍仍在。
4. 尝试“移动到 (4, 2)，再前往 (14, 2)”。坐标从左上角 (0, 0) 起，向右为 x，向下为 y。范围分别为 0–15 和 0–9。支持 1–8 站，输入最多 300 字符。
5. 输入“去仓库”或“去 (16, 1)”验证拒绝。规则只识别指定站名与坐标。生成成功会从当前位置创建新任务并保留障碍，旧日志不带入。若某站被围住，轮到该段才可能报 NO_PATH。重置会恢复默认地图。

## 可选本机模型

默认不需要模型或密钥。真实推理尚未实机验证。仅在已安装 Ollama 且有许可合适、支持结构化输出的本地模型时尝试。在后端窗口启动前检查本地服务并设置实际模型名。

~~~powershell
Invoke-RestMethod http://127.0.0.1:11434/api/tags
$env:AURA_OLLAMA_MODEL = '替换为本机已安装的模型名'
~~~

重新启动后端，切换到本机 Ollama 并重新生成计划。核对站点顺序和坐标再点开始。模型可能误解意图。请勿选用云模型。连接或配置失败返回 503，输出格式或目标无效返回 422。界面可手动切回离线规则。模型仅能建议 navigate 目标，没有命令执行工具。

## 调试与复测

若显示 API 异常，先检查 [Swagger](http://127.0.0.1:8000/docs)。后端重启后旧任务会返回 404，点击重置地图。可在 POST /api/v1/tasks/agent 中直接试用以下请求。

~~~json
{"width":16,"height":10,"start":[1,7],"text":"先去补给站，然后返回充电站","mode":"rules"}
~~~

预期 201，plan 为 [[14,2],[1,7]]，index 从 0 开始。复制 task_id 到 controls 接口，每次提交 {"action":"step"} 推进一次。未传 obstacles 时为空地图。

第三个 PowerShell 窗口在仓库根目录执行。最后一项需要 Edge、运行中的后端和空闲端口 5179。

~~~powershell
.\.venv\Scripts\python.exe -m pytest -q backend/tests
npm --prefix frontend test
npm --prefix frontend run build
npm --prefix frontend run test:browser
~~~

## 项目介绍与面试

简历示例：基于 LangGraph 和 FastAPI 实现多站导航工作流，自主实现 A* 与网格机器人模拟器，通过 React 展示路径、动态绕行和事件日志，使用 pytest、Vitest 与 Edge 自动化验证。

演示时先说明当前使用的解析模式，再展示阻塞路径。重点解释为什么地图变化后仍能返航。每站都从当前位置读取最新地图，调用同一套 A*。全程共享十次动态重规划额度。前端使用 REST 按步推进，关闭页面后不再自动推进。详见[学习八问](LEARNING_NOTES.md)。
