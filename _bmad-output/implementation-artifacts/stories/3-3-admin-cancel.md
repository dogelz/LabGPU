# S3.3 管理端取消预约

**状态** in-progress，C2 管理路由和模板已实现，待接入 A 的认证和 B2 的预约服务。
**实现负责人** 成员 C。
**需求** FR-08、FR-09，NFR-03。
**前置依赖** S3.1，A 的权限与 CSRF，B2 的状态转换服务。
**架构决定** [ADR-001](https://github.com/dogelz/LabGPU/blob/2ae443c/docs/adr/ADR-001-modular-monolith.md)、[ADR-002](https://github.com/dogelz/LabGPU/blob/2ae443c/docs/adr/ADR-002-postgresql.md)、[ADR-003](https://github.com/dogelz/LabGPU/blob/2ae443c/docs/adr/ADR-003-gpu-row-lock.md)、[ADR-004](https://github.com/dogelz/LabGPU/blob/2ae443c/docs/adr/ADR-004-jinja2.md)。

管理员需要取消无法履行的预约并说明原因，以便释放资源并留痕。

## 验收断言

- 管理员可取消待审或已批准预约，缺原因返回 422。
- 成功取消保留原审批信息，并在一条对应审计中保存取消原因。非法转换返回 409。

## 接口与证据

- 契约接口为 `POST /admin/bookings/{booking_id}/cancel`。
- 计划的测试位置为 `tests/integration/test_admin.py`、`tests/integration/test_e2e.py`。测试尚未运行。执行后补实际测试用例、提交和证据链接。
