# S2.4 取消本人预约

**状态** ready-for-dev，验收与接口依据已对齐。实际开工受下列依赖约束。
**实现负责人** 成员 B。
**需求** FR-06、FR-07。
**前置依赖** S2.1、S2.3，C1 审计接口。
**架构决定** [ADR-002](https://github.com/dogelz/LabGPU/blob/2ae443c/docs/adr/ADR-002-postgresql.md)、[ADR-003](https://github.com/dogelz/LabGPU/blob/2ae443c/docs/adr/ADR-003-gpu-row-lock.md)、[ADR-004](https://github.com/dogelz/LabGPU/blob/2ae443c/docs/adr/ADR-004-jinja2.md)。

预约人需要取消不再使用的预约，以便释放该 GPU 时段。

## 验收断言

- 本人可取消 `pending` 或 `approved` 的预约，取消后可重订相同未来时段。
- 操作他人 ID 返回 404，重复取消终态预约返回 409 且状态不变。

## 接口与证据

- 契约接口为 `POST /bookings/{booking_id}/cancel`。
- 计划的测试位置为 `tests/unit/test_booking.py`、`tests/integration/test_e2e.py`。测试尚未运行。执行后补实际测试用例、提交和证据链接。
