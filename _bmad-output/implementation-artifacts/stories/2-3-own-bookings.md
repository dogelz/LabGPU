# S2.3 查询本人预约

**状态** done，已合入并在软件验收版本 `687c44f` 复核。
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
- 验证见 [`unit/test_booking.py`](../../../tests/unit/test_booking.py)、[`integration/test_booking_concurrency.py`](../../../tests/integration/test_booking_concurrency.py)。参见[最终验收记录](../../../evidence/nfr/final/acceptance.md)及[pytest 原始结果](../../../evidence/nfr/final/pytest.xml)。
