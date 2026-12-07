# S3.1 查看并筛选待审预约

**状态** in-progress，C2 管理路由和模板已实现，待接入 A 的认证和 B2 的预约服务。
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
- 计划的测试位置为 `tests/integration/test_admin.py`。测试尚未运行。执行后补实际测试用例、提交和证据链接。
