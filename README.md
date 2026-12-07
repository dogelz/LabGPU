# LabGPU

实验室共享 GPU 预约与管理系统。普通用户查询资源、申请和取消自己的预约。管理员维护 GPU、审批预约并查看审计日志。

## 启动与测试

使用 Docker Desktop 或 Docker Engine，先确认 `docker version` 能看到 Client 和 Server，再运行 `docker compose version`。本项目的容器使用 Python 3.11 和 PostgreSQL 16。依赖固定在 [requirements.txt](requirements.txt)。

在仓库根目录复制 `.env.example` 为 `.env`。填写随机 `SESSION_SECRET`、本地管理员和演示用户密码，开发 HTTP 环境设置 `SESSION_SECURE=false`。可用 `python -c "import secrets; print(secrets.token_urlsafe(32))"` 生成会话密钥。Compose 在容器内提供开发库与测试库的连接地址。

下面的全栈命令需要 A 的认证与 GPU、B2 的预约和种子程序以及 C2 的应用入口一并可用。数据库迁移在 Web 服务对外启动前完成。

```powershell
docker compose up -d --wait db test-db
docker compose build web
docker compose run --rm --no-deps web python -m alembic upgrade head
docker compose run --rm --no-deps web python -m app.db.seed --demo
docker compose run --rm --no-deps web python -m pytest -q
docker compose up -d web
```

浏览器打开 `http://localhost:8000`，用 `.env` 配置的 `demo` 或 `admin` 账号登录。`http://localhost:8000/healthz` 用于检查数据库连通性。测试使用独立的 `test-db/labgpu_test`。停止本次服务时运行 `docker compose down`。

## 性能验收

在独立 Compose 项目中使用 B2 的种子数据测量 NFR-02。先停掉占用本机 8000 端口的开发版。下面的查询应恰好返回 `500`，核对后再运行压测。

```powershell
New-Item -ItemType Directory -Force evidence/nfr | Out-Null
docker compose -p labgpu-perf up -d --wait db
docker compose -p labgpu-perf build web
docker compose -p labgpu-perf run --rm --no-deps web python -m alembic upgrade head
docker compose -p labgpu-perf run --rm --no-deps web python -m app.db.seed --demo
docker compose -p labgpu-perf run --rm --no-deps web python -m app.db.seed --performance
docker compose -p labgpu-perf exec -T db psql -U labgpu -d labgpu -Atc "SELECT count(*) FROM bookings"
docker compose -p labgpu-perf up -d web
docker compose -p labgpu-perf run --rm --no-deps web locust -f tests/performance/locustfile.py --headless -u 50 -r 10 -t 2m --host http://web:8000 --csv /app/evidence/nfr/nfr02 --csv-full-history
```

用 50 个已登录会话起测。`nfr02_stats.csv` 中 `GET /gpus` 行记录成功样本和 P95，单位为毫秒，目标为不超过 2000。另查 `/gpus (failed)`、登录失败和完整时序 CSV。记录样本数、失败数、稳态时长、环境和被测 SHA。没有稳态样本时记录为未验证。结束后运行 `docker compose -p labgpu-perf down`。

## 分工与过程材料

- A 负责需求、认证和 GPU 管理。B 负责架构、数据库、预约和并发验证。C 负责 Story 与 Sprint、管理端、集成和课程证据。
- [Epic 与 Story](_bmad-output/planning-artifacts/epics.md)、[Sprint 状态](_bmad-output/implementation-artifacts/sprint-status.yaml)、[架构及验收矩阵](_bmad-output/planning-artifacts/architecture.md)、[接口契约](docs/implementation-contract.md)。
- [决策日志](decision-log.md)、[C 的 AI 协作与复验记录](evidence/ai-conversations/member-c/)、[实验 A](experiments/experiment-A/design.md)、[实验 B](experiments/experiment-B/change-request.md)、[复盘](retrospective.md)、[演示证据](evidence/demo/)。真实压测数据、全栈验收 SHA、完整的 AI 工具和模型版本记录及演示录屏在对应工作完成后登记。
