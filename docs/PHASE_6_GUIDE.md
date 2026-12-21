# Phase 6 WebSocket 操作手册

## 启动

在仓库根目录打开两个 PowerShell 窗口。

~~~powershell
cd C:\Users\14613\Desktop\AURA-Agent
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
~~

第二个窗口启动前端：

~~~powershell
npm --prefix frontend run dev
~~

打开 [http://127.0.0.1:5173/](http://127.0.0.1:5173/)。控制台创建任务后会自动建立 WebSocket 连接。浏览器刷新或任务重置会关闭旧连接并建立新连接。

## 如何验证实时更新

1. 生成一个离线规则任务。
2. 打开两个浏览器窗口，分别访问控制台并创建任务；或使用同一个任务的 API 订阅进行观察。
3. 在一个窗口点击单步或开始，其他订阅者会收到相同的当前位置、事件序号、地图版本和状态。
4. 添加障碍后，所有订阅者会同时看到障碍和重规划提示。

WebSocket 地址格式：

~~~text
ws://127.0.0.1:8000/api/v1/tasks/{task_id}/stream
~~~

连接后服务端立即发送完整 Snapshot。客户端可发送以下 JSON：

~~~json
{"action":"step"}
{"action":"pause"}
{"action":"resume"}
{"action":"cancel"}
{"action":"obstacle","cell":[4,2]}
{"action":"ping"}
~~~

`ping` 返回 `{"type":"pong"}`。其他成功动作会广播完整 Snapshot。未知动作、非法障碍或错误坐标只返回错误对象，不会改变机器人状态。不存在的任务会以 WebSocket close code 4404 关闭。

## 直接测试

运行完整测试：

~~~powershell
.\.venv\Scripts\python.exe -m pytest -q backend/tests
npm --prefix frontend test
npm --prefix frontend run build
npm --prefix frontend run test:browser
~~~

后端 WebSocket 测试覆盖初始快照、通过 socket 发送单步、ping/pong 和未知任务。浏览器测试继续覆盖动态避障、暂停、继续、取消、移动端布局和失败任务。

## 项目要点

- REST 和 WebSocket 共享同一 Robot 实例，不会出现两套状态机。
- 广播发送完整快照而非增量事件，客户端恢复简单，也能处理丢失中间消息的情况。
- 订阅者按 task_id 隔离，断开连接会清理注册表。
- 当前任务和订阅者都在进程内存中，后端重启后任务消失；单进程 MVP 不需要 Redis。
- 多 worker 或多副本部署时，需要 sticky session 或 Redis、NATS 等广播层，Phase 7 Docker 部署会继续明确这个边界。
