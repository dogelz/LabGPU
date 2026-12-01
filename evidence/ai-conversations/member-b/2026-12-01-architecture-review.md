# LabGPU 成员 B 架构评审准备

**日期** 2026-12-01（北京时间）

**输入** [A 的 PRD `9017a7c`](https://github.com/dogelz/LabGPU/blob/9017a7c2550410ab6042bcaf02684eb037011858/_bmad-output/planning-artifacts/PRD.md)、[A 的 M1 结论及 M2 交接 `969b1e3`](https://github.com/dogelz/LabGPU/blob/969b1e3/evidence/research/m1-review-draft.md)、课程讲义及 A/B/C 分工。

**评审材料** [架构](../../../_bmad-output/planning-artifacts/architecture.md)、[共享契约](../../../docs/implementation-contract.md)。

成员 B 在本会话确认可略过课堂 M1，随后核对到 A 的交接提交已记录 M1 通过。该提交的变更为评审交接记录，PRD 正文与 `9017a7c` 相同。实际评审日期、审阅版本及反馈由 A 补录。技术提案由小组在 M2 决定是否采纳或修改。

## BMAD 架构核对

参照课程采用的 [BMAD v6.12.1](https://github.com/bmad-code-org/BMAD-METHOD/releases/tag/v6.12.1) 官方 `bmad-help` 和 `bmad-architecture` 指南，检查跨成员易产生分歧的设计。当前交付为 Codex 整理的评审提案，完整宿主工作流及团队评审待执行。

| 设计分歧 | 架构提案 | 评审与事后验证 |
| --- | --- | --- |
| 待审占位及维护例外尚待确认 | 当前方案沿用待审和批准均占位，维护保留已有预约并阻止新建与批准 | 若改变占位时机，同步复核 FR-05/06、NFR-01、ADR-003、Story 和断言。由小组记录通知与例外责任 |
| A 的 GPU 维护与 B 的申请、审批可同时发生 | 统一先锁 GPU 行，在 READ COMMITTED 下重新读取状态。备选为在此基础上增加数据库排他约束 | A 和 B 核对写入口，B 测量同 GPU 和不同 GPU 的并发行为；记录团队判断并更新 ADR-003 |
| C 独立审计事务可能在预约写入回滚后留下成功事件 | 审计使用调用方事务，失败向上抛出 | B 和 C 确认异常行为，故障注入后验证业务与审计计数共同回滚 |
| 可用时段可能返回完整的原预约窗口或查询窗口内的交集 | A、B、C 对同一跨边界示例确定期望起止值 | B 更新契约与断言，C 将规则写进相关 Story |
| NFR-02 仅统计成功样本的延迟 | 记录请求总数、意外失败和成功样本 P95 | A、C 确认超时与意外错误如何影响验收，C 以原始压测输出复验 |

以上问题的状态为待小组评审。评审后记录参与人、依据、结论、影响文件和复验链接。B1 迁移、B2 预约与并发数据均待实施和实际验证。
