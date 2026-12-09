# LabGPU 人机决策日志

倪文昊于 2026-12-09 根据项目对话、设计记录及已合入的代码汇总 15 项取舍。D-001 至 D-010 源自成员 C 在项目对话中的指令与修订。其中 D-001、D-002、D-003、D-004、D-005、D-006、D-008 和 D-010 改变了生成内容、实施方式或交付范围。D-011 至 D-015 记录郑文豪负责的架构提案中可由实现复核的选择。

## 已登记记录

[M1 记录](evidence/research/m1-review-draft.md)保留了雷振强提交的需求基线和通过结论。需求评审现场的发言及具体意见，以该记录实际留档为准。

## D-001 采用 B 的 M2 提案推进 C

- **日期、人员和触发** 2026-12-01，成员 C。在 Codex 对话中要求将现有待评审产物按通过处理，继续实施。
- **AI 建议** 先取得 B 已评审的架构、ADR 与实施契约，再完成依赖追溯和开发。
- **成员 C 判断和依据** 使用已提交的 B 提案作为当前开发基线。以 `2ae443c` 的架构、契约和 ADR 定位实际依据，之后按实际提交和验证结果复核。 [B 实施契约](https://github.com/dogelz/LabGPU/blob/2ae443c/docs/implementation-contract.md)
- **影响** C 继续整理 Sprint 和 Story，并按约定边界预先实现 C1 可独立完成的文件。接口集成仍使用 B1 的实际模型和迁移。
- **事后验证** 依据已与 FR-06、FR-08、FR-09、ADR-003 和 C 的 Story 对齐。B1 合入后复验审计事务与迁移，课堂记录按实际进度登记。

## D-002 按小组约定合入已验证模块

- **日期、人员和触发** 2026-12-07，成员 C。在 C1 已经通过 Docker 验证、A 的代码已推送、B2 代码尚待交付时，C 澄清了小组的实际交接规则。
- **AI 建议** C1 等队友评审后合入，再推进 A、B2 和 C2。另一备选是由 C 在独立分支补 B2，制作单独演示版。
- **成员 C 判断和依据** C 转达组内约定。已验证模块的待审批事项直接通过，缺少的代码仍由分工成员交付。C1 的事务验证支持 FR-09，A 的真实登录和权限复验支持 FR-01 与 FR-02。B2 的预约规则和并发验证仍由 B 交付，关联 FR-06、ADR-003。
- **影响及事后验证** C1 [PR #2](https://github.com/dogelz/LabGPU/pull/2) 合入 `89a1ce7`，A [PR #3](https://github.com/dogelz/LabGPU/pull/3) 随后合入 `fc16ae8`。C2 同步这一基线，等待 B2 的正式预约服务与种子数据。

## 项目对话中的取舍

| 编号 | 对话触发与人工判断 | 影响及证据 |
| --- | --- | --- |
| D-003 | 在 Codex 将 Docker 不可用列为验收阻塞后，倪文昊要求直接安装并推进本机验证，提供了 `winget` 的成功安装输出以及旧 PowerShell 会话无法解析 `docker` 的输出。 | 消除本机工具阻塞后，使用 Docker Compose 完成数据库迁移、独立测试库和在线 HTTP 联调，覆盖 NFR-01 至 NFR-03。[全栈记录](evidence/nfr/final/acceptance.md) |
| D-004 | Codex 先交付本地提交。倪文昊追问为什么没有提交到 GitHub，要求把成员 C 的工作放到组员共享的仓库。 | 本地提交进入远程分支和 PR，交接使用可核对的合并 SHA。[C1 PR](https://github.com/dogelz/LabGPU/pull/2)、[C2 PR](https://github.com/dogelz/LabGPU/pull/5) |
| D-005 | 倪文昊先转达老师要求的 README、Word 和邮件提交方式。当 Codex 将讨论转入提交材料时，倪文昊明确当时应继续完成代码与验收。 | 先完成 B2、C2 合并和最终集成，再由提交材料引用实际验收版本。[软件验收提交](https://github.com/dogelz/LabGPU/commit/687c44f523bb24b4304fa725cf0154d026a52637)、[报告整合 PR](https://github.com/dogelz/LabGPU/pull/9) |
| D-006 | Codex 原先把 A、B 两个实验均列为后续项。倪文昊明确实验 B 可以省略。 | 收尾使用已实现的基线与实验 A 实测结果，提交首页以该范围编排。[README](README.md)、[复盘](retrospective.md) |
| D-007 | 倪文昊要求继续完成实验 A，从规划对照设计推进到实际运行。 | 归档脱敏样例的两次真实运行、测试、补丁和局限。[实验 A 实测 PR](https://github.com/dogelz/LabGPU/pull/7)、[实测报告](experiments/experiment-A/report.md) |
| D-008 | Codex 早期 Word 将 C 作为报告主体。倪文昊要求把它改成小组整体报告。 | 改为按 A、B、C 各自的需求、架构、实现和协作证据撰写，合并为一份报告。[报告整合 PR](https://github.com/dogelz/LabGPU/pull/9)、[小组报告](docs/LabGPU-课程项目说明.docx) |
| D-009 | 倪文昊提供三名成员的姓名及对应分工。 | Word、README 和本日志使用相同姓名与角色。[README](README.md)、[小组报告](docs/LabGPU-课程项目说明.docx) |
| D-010 | Codex 曾提出录制系统演示。倪文昊明确本次提交无需视频。 | 提交首页集中提供 Word、运行步骤和已归档的 HTTP、并发及性能结果。[README](README.md)、[验收归档](evidence/nfr/final/acceptance.md) |

## 架构提案与实现复核

下列架构选择按郑文豪的 ADR 提案及主分支实现登记。人机协作背景见[架构评审准备](evidence/ai-conversations/member-b/2026-12-01-architecture-review.md)。

| 编号 | 采纳的方案与依据 | 结果证据 |
| --- | --- | --- |
| D-011 | [ADR-001](docs/adr/ADR-001-modular-monolith.md)采用 FastAPI 模块化单体。FR-08 与 FR-09 的审批和审计可在应用内使用同一事务，省去独立服务间协调。 | [应用装配](app/main.py)、[预约服务](app/services/booking_service.py) |
| D-012 | [ADR-002](docs/adr/ADR-002-postgresql.md)采用 PostgreSQL 16 和 Alembic，使用独立测试库复现 NFR-01 的行锁行为及迁移。 | [Docker Compose](docker-compose.yml)、[B1 迁移 PR](https://github.com/dogelz/LabGPU/pull/1) |
| D-013 | [ADR-003](docs/adr/ADR-003-gpu-row-lock.md)采用逐 GPU 行锁和锁后重查，同时覆盖预约和维护，满足 FR-06 与 NFR-01。 | [并发测试](tests/integration/test_booking_concurrency.py)、[实测](evidence/nfr/final/acceptance.md) |
| D-014 | [ADR-004](docs/adr/ADR-004-jinja2.md)采用 Jinja2 服务端渲染，HTML 表单和 JSON 接口共用业务服务及权限校验，便于交付 FR-01–04 与 FR-08 的浏览器操作。 | [GPU 路由](app/routers/gpus.py)、[页面模板](app/templates/)、[表单与 JSON 测试](tests/integration/test_booking_concurrency.py) |
| D-015 | [ADR-005](docs/adr/ADR-005-manual-gpu.md)采用管理员维护台账及资源状态，保留已有预约及审计引用，满足 FR-04 与 FR-09。 | [GPU 变更测试](tests/unit/test_gpu.py)、[维护与预约并发测试](tests/integration/test_booking_concurrency.py) |
