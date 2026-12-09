# LabGPU 项目收尾复盘

2026-12-09，倪文昊依据 Sprint 计划、Story 卡、Git 历史与真实验收输出，回顾小组三个 Epic。使用 BMAD v6.12.1 的 Git 取证脚本核对 `da50b8e..687c44f`，共 32 次提交，含 B1、C1、A、B2、C2 五次主分支合并。三个 Epic 各有 4 张已完成的 Story，状态由同版本的 Sprint 脚本校验。

## 计划与实际交付

| 规划 | 原安排 | 实际交付及验收 |
| --- | --- | --- |
| Sprint 1 | 主链 6 张 Story，登录、GPU 浏览与占用查询、预约申请、冲突和个人查询。 | A 和 B2 按模块提交。B2 同时交付个人取消，A 同时交付 GPU 管理。Sprint 1 的 6 张主链 Story 在最终版本均通过复核。 |
| Sprint 2 | 其余 6 张 Story 及最终集成、验收和复盘。 | 两张 Story 随 A、B2 的模块交付。C2 接入认证与预约服务后，交付全部 4 张管理端 Story。Sprint 2 范围内 6 张 Story 在最终版本均通过复核。 |
| 合计 | 3 个 Epic，12 张 Story。 | 3 个 Epic 和 12 张 Story 已随软件验收版本合入。 |

计划按 Story 分组，实际以模块 PR 为交付单位。验证口径采用 12 月 7 日全栈结果。[原规划](evidence/ai-conversations/member-c/2026-12-01-m2-preparation.md)、[Epic 与 Story](_bmad-output/planning-artifacts/epics.md)、[Sprint 状态](_bmad-output/implementation-artifacts/sprint-status.yaml)

## 验收结果

| Epic | 实际复核 |
| --- | --- |
| E1 用户与 GPU，4 张 Story | 验证登录轮换 CSRF、退出后旧会话失效、角色权限、资源列表详情、占用查询与 GPU 管理。GPU 列表压测 P95 为 11 ms，5,694 次请求零失败。[认证测试](tests/unit/test_auth.py)、[GPU 测试](tests/unit/test_gpu.py)、[性能原始结果](evidence/nfr/final/nfr02_stats.csv) |
| E2 预约，4 张 Story | 验证申请、个人查询与取消，20 个并发请求只有 1 次成功，留下 1 条预约和 1 条创建审计。并发测试覆盖预约与维护争用、审批和取消，以及审计失败时的业务回滚。[预约测试](tests/unit/test_booking.py)、[并发测试](tests/integration/test_booking_concurrency.py) |
| E3 管理端，4 张 Story | 验证待审列表与状态筛选、审批与取消、审计筛选与分页。在真实会话和正式服务上跑通创建、批准、审计、取消与重订。[管理端测试](tests/integration/test_admin.py)、[端到端测试](tests/integration/test_e2e.py)、[HTTP 输出](evidence/nfr/final/http-smoke.log) |

Docker Compose 构建和空库迁移通过。全量测试 47 项通过，含 3 条依赖弃用警告。未登录访问受保护 JSON 接口返回 401，普通用户审批和管理员缺 CSRF 的写请求返回 403。[验收结果与环境](evidence/nfr/final/acceptance.md)、[pytest 原始记录](evidence/nfr/final/pytest.xml)

## 协作中的得失

| 发现 | 证据与影响 |
| --- | --- |
| 先定契约保留了并行时间。 | C 使用 B 的契约先实现管理路由、页面和审计查询。A 的认证和 B2 的真实预约接口到位后，再执行真实会话的端到端用例。[C2 阶段记录](evidence/ai-conversations/member-c/2026-12-07-c2-progress.md)、[接口契约](docs/implementation-contract.md) |
| 合入前的联合运行检出了实际依赖。 | B1 更新表单依赖后验证迁移和表单解析，C1 再在真实 PostgreSQL 上核对同事务提交、失败回滚和迁移。[B1 PR](https://github.com/dogelz/LabGPU/pull/1)、[C1 复验](evidence/ai-conversations/member-c/2026-12-01-c1-handoff.md) |
| 工具安装与运行可用性需分别检查。 | Docker Desktop 安装后，旧 PowerShell 会话仍无法找到客户端。最终验收分别确认客户端、引擎、Compose、两个数据库和在线 HTTP 服务。[决策 D-003](decision-log.md)、[Host 健康检查](evidence/nfr/final/host-health.log) |
| 故事卡曾落后于代码进展。 | 初始状态用于拆分和交接，合并后仍保留开发中标记。收尾按实际部署及测试补回状态、提交和验证链接。[Sprint 状态](_bmad-output/implementation-artifacts/sprint-status.yaml)、[故事目录](_bmad-output/implementation-artifacts/stories/) |

## 实验 A 的结论

在同一脱敏研讨室预约基线和相同模型条件下，规划组与口述组各一轮完成，均通过 3 项测试，均无规则违规、ADR 冲突或返工。X 用时 102.33 秒，Y 用时 101.40 秒，差值仅反映此次会话墙钟时间。完整 LabGPU 工程内的 BMAD 流程对照未跑通，两条短任务不足以推断规划能为整个项目节省多少返工。[实测报告、局限和原始输入](experiments/experiment-A/report.md)

## 后续迭代改进

| 建议归属 | 动作与验证方式 |
| --- | --- |
| 雷振强（A） | 需求评审当场保留可引用的用户案例、变更理由和验收口径，交接时检查每条新增需求是否有来源。[M1 记录](evidence/research/m1-review-draft.md) |
| 郑文豪（B） | 在基础 PR 验收同时运行 PostgreSQL 迁移与至少一组真实浏览器表单请求，记录提交和结果。[B1 PR](https://github.com/dogelz/LabGPU/pull/1) |
| 倪文昊（C） | 将每次模块 PR 的 Story 状态、可复现命令和验收提交一同更新。提出替身测试结果时同步写明真实集成的复验入口。[C2 联调记录](evidence/ai-conversations/member-c/2026-12-07-c2-progress.md) |
