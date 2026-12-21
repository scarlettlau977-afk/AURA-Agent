# Phase 7 Docker Compose 操作手册

## 前置条件

- Docker Desktop 已安装并切换到 Linux containers。
- Docker daemon 正在运行。
- 端口 8080 未被占用。

Docker Desktop/Linux daemon 需处于运行状态。Phase 7 部署已实际构建并启动验证。

> 部署排错记录（2026-12-21）：首次真实启动发现 Nginx 默认 `root` 不指向静态产物目录，SPA fallback 导致 `/` 发生内部重定向循环并返回 500。当前配置已显式设置 `root /usr/share/nginx/html`，并将 `/healthz` 代理到后端。修复后已重新构建镜像并实际验证根页面、健康检查和 Swagger 均返回 200。

## 构建和启动

在仓库根目录执行：

~~~powershell
cd C:\Users\14613\Desktop\AURA-Agent
docker compose config
docker compose up --build -d
docker compose ps
~~~

第一次构建会安装 Python 和 npm 依赖，可能需要几分钟。两个服务都显示 `healthy` 后打开 [http://127.0.0.1:8080/](http://127.0.0.1:8080/)。

生产入口只有前端 Nginx：

- 控制台：[http://127.0.0.1:8080/](http://127.0.0.1:8080/)
- Swagger：[http://127.0.0.1:8080/docs](http://127.0.0.1:8080/docs)
- 健康检查：[http://127.0.0.1:8080/healthz](http://127.0.0.1:8080/healthz)

Nginx 会将 `/api/`、Swagger 和 WebSocket upgrade 转发给 backend。浏览器里的 WebSocket 地址会自动从 `ws://host/api/...` 使用同一生产入口。

## 查看日志和停止

~~~powershell
docker compose logs -f backend frontend
docker compose ps
docker compose down
~~~

`down` 不会删除镜像。若要重新构建应用：

~~~powershell
docker compose build --no-cache
docker compose up -d
~~~

可通过环境变量换端口：

~~~powershell
$env:AURA_HTTP_PORT = '8090'
docker compose up --build -d
~~~

然后访问 `http://127.0.0.1:8090/`。

## 本地模型边界

Compose 只把 `AURA_OLLAMA_MODEL` 传给 backend，不会自动启动 Ollama，也不会下载模型。若要使用本机模型，需要额外配置网络和模型服务；默认离线规则模式不需要任何模型。

## 镜像与安全要点

- backend 使用 `python:3.13-slim`，以非 root 用户 `appuser` 运行。
- frontend 使用 Node 24 构建，运行阶段只保留 Nginx 和静态产物。
- backend 不直接发布宿主端口，减少暴露面。
- Nginx 的 `/api/` 配置包含 WebSocket `Upgrade` 和长连接超时。
- Nginx 显式以 `/usr/share/nginx/html` 为静态根目录，`/healthz` 转发到后端健康端点。
- 没有数据库卷；任务、事件和 WebSocket 订阅都存在 backend 内存中。
- 重启或重新创建 backend 容器会丢失运行中的任务。
- 不要把 `.env`、模型密钥或私钥加入镜像和 Git。

## 验收命令

在不依赖 Docker daemon 的情况下，可以先运行：

~~~powershell
docker compose config
.\.venv\Scripts\python.exe -m pytest -q backend/tests
npm --prefix frontend test
npm --prefix frontend run build
~~~

Docker daemon 可用后，再执行：

~~~powershell
docker compose up --build -d
Invoke-RestMethod http://127.0.0.1:8080/healthz
Invoke-WebRequest http://127.0.0.1:8080/ | Select-Object StatusCode
docker compose ps
docker compose down
~~~

预期健康检查返回 `status: ok`，frontend 和 backend 均为 `healthy`。最后用浏览器验证生成任务、单步、动态障碍、暂停/继续和 WebSocket 日志更新。
