# S3.1 查看并筛选待审预约

**状态** done，已合入并在软件验收版本 `687c44f` 复核。
**实现负责人** 成员 C。
**需求** FR-08，NFR-03。
**前置依赖** A 的管理员权限，B2 的管理端读取接口。
**架构决定** [ADR-001](https://github.com/dogelz/LabGPU/blob/2ae443c/docs/adr/ADR-001-modular-monolith.md)、[ADR-002](https://github.com/dogelz/LabGPU/blob/2ae443c/docs/adr/ADR-002-postgresql.md)、[ADR-004](https://github.com/dogelz/LabGPU/blob/2ae443c/docs/adr/ADR-004-jinja2.md)。

管理员需要看到待审申请和详情，以便决定如何处理预约。

## 验收断言

- 管理员打开列表默认只见 `pending`，指定状态时只返回匹配记录。
- 管理员可查看预约详情，未知 ID 返回 404，普通用户访问管理预约入口返回 403。

## 接口与证据

- 契约接口为 `GET /admin`、`GET /admin/bookings`、`GET /admin/bookings/{booking_id}`。
- 验证见 [`integration/test_admin.py`](../../../tests/integration/test_admin.py)、[`unit/test_booking.py`](../../../tests/unit/test_booking.py)。参见[最终验收记录](../../../evidence/nfr/final/acceptance.md)及[pytest 原始结果](../../../evidence/nfr/final/pytest.xml)。
