# S2.3 查询本人预约

**状态** ready-for-dev，验收与接口依据已对齐。实际开工受下列依赖约束。
**实现负责人** 成员 B。
**需求** FR-07。
**前置依赖** S1.1、S2.1。
**架构决定** [ADR-002](https://github.com/dogelz/LabGPU/blob/2ae443c/docs/adr/ADR-002-postgresql.md)、[ADR-004](https://github.com/dogelz/LabGPU/blob/2ae443c/docs/adr/ADR-004-jinja2.md)。

预约人需要查看自己的记录和状态，以便判断是否需要取消或调整实验。

## 验收断言

- 用户列表和详情仅显示本人预约，查询他人 ID 返回 404。
- 管理员使用个人预约入口时也只看见自己的记录。

## 接口与证据

- 契约接口为 `GET /bookings`、`GET /bookings/{booking_id}`。
- 计划的测试位置为 `tests/unit/test_booking.py`、`tests/integration/test_e2e.py`。测试尚未运行。执行后补实际测试用例、提交和证据链接。
