# S3.2 批准或拒绝待审预约

**状态** done，已合入并在软件验收版本 `687c44f` 复核。
**实现负责人** 成员 C。
**需求** FR-08、FR-09，NFR-03。
**前置依赖** S3.1，A 的权限与 CSRF，B2 的状态转换服务。
**架构决定** [ADR-001](https://github.com/dogelz/LabGPU/blob/2ae443c/docs/adr/ADR-001-modular-monolith.md)、[ADR-002](https://github.com/dogelz/LabGPU/blob/2ae443c/docs/adr/ADR-002-postgresql.md)、[ADR-003](https://github.com/dogelz/LabGPU/blob/2ae443c/docs/adr/ADR-003-gpu-row-lock.md)、[ADR-004](https://github.com/dogelz/LabGPU/blob/2ae443c/docs/adr/ADR-004-jinja2.md)、[ADR-005](https://github.com/dogelz/LabGPU/blob/2ae443c/docs/adr/ADR-005-manual-gpu.md)。

管理员需要批准或拒绝待审申请，以便让使用者知道预约结果。

## 验收断言

- 合法批准或拒绝更新状态，并写入审批人和时间。拒绝缺原因返回 422。
- 非法转换或批准非启用 GPU 的申请返回 409。权限通过但令牌无效的写入返回 403。
- 一次成功转换追加一条对应审计，写入失败时业务与审计共同回滚。

## 接口与证据

- 契约接口为 `POST /admin/bookings/{booking_id}/approve`、`POST /admin/bookings/{booking_id}/reject`。
- 验证见 [`integration/test_admin.py`](../../../tests/integration/test_admin.py)、[`integration/test_e2e.py`](../../../tests/integration/test_e2e.py)、[`integration/test_booking_concurrency.py`](../../../tests/integration/test_booking_concurrency.py)。参见[最终验收记录](../../../evidence/nfr/final/acceptance.md)及[pytest 原始结果](../../../evidence/nfr/final/pytest.xml)。
