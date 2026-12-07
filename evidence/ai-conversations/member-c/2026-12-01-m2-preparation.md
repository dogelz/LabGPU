# LabGPU 成员 C 的 M2 准备

2026-12-01 同步了远端跟踪分支。A 分支最新提交 `969b1e3` 记录 M1 已通过，课堂具体评审版本和反馈待补录。主分支仍为 `da50b8e`。成员 C 同意采用 B 的 `2ae443c` 作为当前开发依据，含架构、5 条 ADR 和接口契约。 [B 实施契约](https://github.com/dogelz/LabGPU/blob/2ae443c/docs/implementation-contract.md) [M1 记录](https://github.com/dogelz/LabGPU/blob/969b1e3b8f53abb6195f49489c1104a4151dbd22/evidence/research/m1-review-draft.md) · [B 的开工检查](https://github.com/dogelz/LabGPU/blob/af19fe6a117c269a88337d7d58b022d2eb47b61f/evidence/ai-conversations/member-b/2026-12-01-preflight.md)

## M2 输入与待确认事项

| 提供方 | 缺项 | C 收到后的动作 |
| --- | --- | --- |
| A | M1 实际审阅的 PRD 提交、反馈与对应处理。尤其是待审占用、维护或停用后已有预约的处理、NFR-02 的意外失败口径 | 核对 Story 断言和实验指标，记录团队实际判断。 |
| B | `2ae443c` 的规划文件已收到。B1 的 `requirements.txt`、数据库会话、模型和 Alembic 迁移尚未入库 | C 已补 FR-06 与 FR-08 的 ADR 链，等待 B1 后验证实际导入、迁移与事务。 |
| A、B、C | BMAD 项目配置、实际版本、工作流和产物路径 | 正式宿主工作流待配置验证。C 使用官方 v6.12.1 脚本生成与校验 Sprint 跟踪文件，记录执行结果。 |
| C 本机 | 可用的 Docker Compose | 当前终端找不到 `docker`，常见 Docker Desktop 安装路径也未找到该程序。C1 已按契约预先实现，容器构建和迁移验证需要可用的 Docker Compose 和 B1 文件。 |
| 老师与小组 | 第 3 周正式变更与小组实际取舍，实验 A 的配对确认 | 收到正式变更再填写原文与影响分析。实验 A 的候选 Story 和指标已写入设计草稿。 |

## 两个 Sprint 的候选安排

- Sprint 1 候选主链为 S1.1、S1.2、S1.3、S2.1、S2.2、S2.3。C1 在 B1 之后，A 认证及 GPU 之后才进入 B2。M3 要展示可运行版本，需在 M2 确认由谁提供最小应用入口、需要哪些 C2 集成内容及合入时点。
- Sprint 2 候选范围为剩余 Story、已接受的正式变更、最终集成验收、两项实验报告及复盘。如果 A 或 B2 的相应代码随其模块一同合入，按实况调整 Story 排期与状态。
- 依照成员 C 确认的开发基线建立 `sprint-status.yaml`。`ready-for-dev` 表示 Story 卡和验收标准已就绪，具体开工依赖仍以卡片为准。实施、评审、完成状态依据实际证据推进。

## 评审时优先核对

1. FR-06 和 NFR-01 的占用状态、冲突断言与数据库计数是否完全一致。
2. FR-08、FR-09 与 NFR-03 的审批、取消原因、事务原子性和权限验证是否能分别追溯到团队确认的 ADR、Story 与测试。
3. NFR-02 明确统计窗口、合格样本、超时和意外失败处理。测试数据量及阈值以评审后的 PRD 为准。
