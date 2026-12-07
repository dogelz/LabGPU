# LabGPU

实验室共享 GPU 预约与管理系统。普通用户查询资源、申请和取消自己的预约。管理员维护 GPU、审批预约并查看审计日志。

## 课程提交材料

- [课程项目说明（Word）](docs/LabGPU-课程项目说明.docx)记录成员 C 与 BMAD 智能体协作的实际过程，并说明项目文件结构、模块分工和验收证据。
- 软件验收版本为 [`687c44f`](https://github.com/dogelz/LabGPU/tree/687c44f523bb24b4304fa725cf0154d026a52637)。Docker Compose 全量测试 47 项通过。20 个账号并发申请同一时段，1 次成功、19 次冲突。500 条预约背景数据下，50 个已登录用户完成 5,694 次 GPU 列表请求，零失败，P95 为 11 ms。[验收记录与原始结果](evidence/nfr/final/acceptance.md)
- [实验 A 实测报告](experiments/experiment-A/report.md)记录脱敏研讨室预约样例的两组对照。两组各一轮完成，均通过 3 项验收测试。报告附有实际输入、模型会话、补丁和可复现代码。

## BMAD 智能体协作过程

成员 C 在 Codex 对话中提供课程分工以及 A 的 PRD、B 的架构和接口契约，先让助手做开工检查，再拆分 3 个 Epic、12 张 Story 并规划两个 Sprint。Sprint 跟踪文件使用 BMAD v6.12.1 的 `sprint_plan.py` 生成和校验。开发时按接口契约先做 C1 审计基础和 C2 管理端，缺失的模块先以测试替身验证边界，等 A、B2 正式代码到位后再跑真实集成。

成员 C 确认以现有 M2 契约开工，并转达小组对交接的约定。已交付并验证的模块继续推进合入，真实缺失的代码仍由对应成员交付。相关输入、人工取舍与复验结果可在记录中核对。[开工检查](evidence/ai-conversations/member-c/2026-12-01-preflight.md) · [决策日志](decision-log.md) · [C2 联调记录](evidence/ai-conversations/member-c/2026-12-07-c2-progress.md)

## 项目文件结构

```text
LabGPU/
├── app/                       FastAPI 入口、路由、服务、模型和页面
│   ├── main.py                应用装配与健康检查
│   ├── routers/               认证、GPU、预约、管理员操作和审计
│   ├── services/              业务规则和事务内审计
│   ├── core/, db/, models/     通用配置、数据库连接、种子与 ORM 模型
│   └── schemas/, templates/   接口数据结构与 Jinja2 页面
├── alembic/                   数据库迁移脚本
├── tests/                     单元、集成、端到端、并发和压测脚本
├── _bmad-output/              需求、架构、Epic、Story 和 Sprint 状态
├── docs/                      ADR、接口契约和 Word 提交说明
├── evidence/                  AI 协作、联调、验收与压测原始记录
├── experiments/               实验设计、数据表和变更记录
├── decision-log.md            人机决策与证据索引
├── retrospective.md           复盘记录
└── README.md                  项目说明、运行与复验入口
```

根目录的 `Dockerfile`、`docker-compose.yml`、`.env.example` 和 `requirements.txt` 提供镜像构建、容器编排、本机配置模板及版本固定的 Python 依赖。

## 启动与测试

使用 Docker Desktop 或 Docker Engine，先确认 `docker version` 能看到 Client 和 Server，再运行 `docker compose version`。本项目的容器使用 Python 3.11 和 PostgreSQL 16。依赖固定在 [requirements.txt](requirements.txt)。

在仓库根目录复制 `.env.example` 为 `.env`。填写随机 `SESSION_SECRET`、本地管理员和演示用户密码，开发 HTTP 环境设置 `SESSION_SECURE=false`。可用 `python -c "import secrets; print(secrets.token_urlsafe(32))"` 生成会话密钥。Compose 在容器内提供开发库与测试库的连接地址。

在包含已合入模块的 `main` 上运行以下命令。先完成数据库迁移，再启动 Web 服务。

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
- [决策日志](decision-log.md)、[C 的 AI 协作与复验记录](evidence/ai-conversations/member-c/)、[实验 A 实测报告](experiments/experiment-A/report.md)、[实验 B](experiments/experiment-B/change-request.md)、[复盘](retrospective.md)、[演示证据](evidence/demo/)。全栈验收 SHA 和压测数据见上方课程提交材料。
