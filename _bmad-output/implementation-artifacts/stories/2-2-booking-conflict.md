# S2.2 检测预约冲突

**状态** ready-for-dev，验收与接口依据已对齐。实际开工受下列依赖约束。
**实现负责人** 成员 B。
**需求** FR-06，NFR-01。
**前置依赖** 与 S2.1 共同验收，依赖 PostgreSQL 并发方案和最终占用状态规则。
**架构决定** [ADR-002](https://github.com/dogelz/LabGPU/blob/2ae443c/docs/adr/ADR-002-postgresql.md)、[ADR-003](https://github.com/dogelz/LabGPU/blob/2ae443c/docs/adr/ADR-003-gpu-row-lock.md)。

预约人需要同一 GPU 的重叠申请被拒绝，以便避免重复占用。

## 验收断言

- 同一 GPU 的有效重叠申请返回 409 `booking_conflict`，数据库不新增记录。相邻时段和不同 GPU 可并存。
- 拒绝或取消后可重订相同未来时段。
- 20 个独立账号与会话同时申请同一 GPU 和时段，目标恰有 1 个 201、19 个冲突，并仅留下 1 条有效预约和 1 条创建审计。

## 接口与证据

- 契约接口为 `POST /bookings` 和预约事务。
- 计划的测试位置为 `tests/unit/test_booking.py`、`tests/integration/test_booking_concurrency.py`。测试尚未运行。执行后补实际测试用例、提交和证据链接。
