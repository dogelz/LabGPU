# S2.1 提交预约

**状态** ready-for-dev，验收与接口依据已对齐。实际开工受下列依赖约束。
**实现负责人** 成员 B。
**需求** FR-05。
**前置依赖** S1.1、S1.2、S2.2 的冲突契约，C1 审计接口。
**架构决定** [ADR-001](https://github.com/dogelz/LabGPU/blob/2ae443c/docs/adr/ADR-001-modular-monolith.md)、[ADR-002](https://github.com/dogelz/LabGPU/blob/2ae443c/docs/adr/ADR-002-postgresql.md)、[ADR-003](https://github.com/dogelz/LabGPU/blob/2ae443c/docs/adr/ADR-003-gpu-row-lock.md)、[ADR-004](https://github.com/dogelz/LabGPU/blob/2ae443c/docs/adr/ADR-004-jinja2.md)、[ADR-005](https://github.com/dogelz/LabGPU/blob/2ae443c/docs/adr/ADR-005-manual-gpu.md)。

登录用户需要用指定时间和用途预约启用的 GPU，以便安排实验。

## 验收断言

- 合法 JSON 申请返回 201，持久化为 `pending`。
- 资源未知返回 404，维护或停用返回 409。无时区、过去开始时间、结束不晚于开始或非法用途返回 422。

## 接口与证据

- 契约接口为 `GET /bookings/new`、`POST /bookings`。
- 计划的测试位置为 `tests/unit/test_booking.py`、`tests/integration/test_e2e.py`。测试尚未运行。执行后补实际测试用例、提交和证据链接。
