# LabGPU

实验室共享 GPU 预约与管理系统。普通用户查询资源、申请和取消自己的预约。管理员维护 GPU、审批预约并查看审计日志。

## 课程提交材料

- 小组成员为雷振强（2601020021）、倪文昊（2601020065）、郑文豪（2601027156）。
- [小组项目报告（Word）](docs/LabGPU-课程项目说明.docx)记录雷振强、郑文豪、倪文昊三人的 BMAD 智能体协作与交接，说明项目文件结构与验收结果。
- 软件验收版本为 [`687c44f`](https://github.com/dogelz/LabGPU/tree/687c44f523bb24b4304fa725cf0154d026a52637)。Docker Compose 全量测试 47 项通过。20 个账号并发申请同一时段，1 次成功、19 次冲突。500 条预约背景数据下，50 个已登录用户完成 5,694 次 GPU 列表请求，零失败，P95 为 11 ms。[验收记录与原始结果](evidence/nfr/final/acceptance.md)
- [实验 A 实测报告](experiments/experiment-A/report.md)记录脱敏研讨室预约样例的两组对照。两组各一轮完成，均通过 3 项验收测试。报告附有实际输入、模型会话、补丁和可复现代码。
- [收尾复盘](retrospective.md)汇总两个 Sprint 的计划与交付、12 张 Story 的验收和协作改进项。[人机决策日志](decision-log.md)列出 15 项可追溯的取舍。

## BMAD 智能体协作过程

| 成员 | 智能体协作与交付 | 过程证据 |
| --- | --- | --- |
| 雷振强（成员 A） | 整理 Product Brief、PRD 和调研材料。Codex 预审核对角色、范围与验收条件，提出补充预约案例及明确占用规则。雷振强随后交付认证、权限和 GPU 管理。 | [M1 预审与交接](evidence/research/m1-review-draft.md)、[A 模块 PR](https://github.com/dogelz/LabGPU/pull/3) |
| 郑文豪（成员 B） | 根据 PRD，借助 Codex 并参照 BMAD 架构指南整理五条 ADR 和接口契约。交付数据库迁移、预约与并发验证，复测锁争用、事务回滚和合成种子。 | [架构评审材料](evidence/ai-conversations/member-b/2026-12-01-architecture-review.md)、[B2 实测](evidence/verification/member-b-b2.md) |
| 倪文昊（成员 C） | 将需求与架构拆为 3 个 Epic、12 张 Story 和两个 Sprint。用 BMAD 规划脚本校验跟踪表，交付 Docker、管理端和审计，再接入 A、B 的正式模块，跑全栈验收。 | [C1 复验](evidence/ai-conversations/member-c/2026-12-01-c1-handoff.md)、[C2 集成](evidence/ai-conversations/member-c/2026-12-07-c2-progress.md) |

小组以需求和接口契约衔接分工，依次合入 B1、C1、A、B2 和 C2。成员 C 转达的交接约定是已交付且验证通过的模块继续推进，未到位的代码由对应成员交付。[接口契约](docs/implementation-contract.md) · [人机决策日志](decision-log.md)

### AI 使用声明

项目记录中的 AI 工具为 OpenAI Codex。BMAD v6.12.1 的 `sprint_plan.py` 用于生成和校验 Sprint 状态。实验 A 的两组均使用 Codex CLI 0.174.0 和 `gpt-6.2-sol`，推理强度为 low。早期预审及日常开发会话的模型版本以各自原始会话为准，现有归档未列出具体版本。[实验 A 会话及模型记录](experiments/experiment-A/raw/README.md)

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

- [Epic 与 Story](_bmad-output/planning-artifacts/epics.md)、[Sprint 状态](_bmad-output/implementation-artifacts/sprint-status.yaml)、[架构及验收矩阵](_bmad-output/planning-artifacts/architecture.md)、[接口契约](docs/implementation-contract.md)。
- [A 的需求交接](evidence/research/m1-review-draft.md)、[B 的 AI 协作与架构记录](evidence/ai-conversations/member-b/)、[C 的 AI 协作与复验记录](evidence/ai-conversations/member-c/)。
