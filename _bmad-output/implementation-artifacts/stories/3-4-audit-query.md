# S3.4 筛选与分页查看审计

**状态** in-progress，C2 管理路由和模板已实现，待接入 A 的认证和 B2 的预约服务。
**实现负责人** 成员 C。
**需求** FR-09，NFR-03。
**前置依赖** C1 审计写入、A 的权限、A 与 B2 的事件产出。
**架构决定** [ADR-001](https://github.com/dogelz/LabGPU/blob/2ae443c/docs/adr/ADR-001-modular-monolith.md)、[ADR-002](https://github.com/dogelz/LabGPU/blob/2ae443c/docs/adr/ADR-002-postgresql.md)、[ADR-004](https://github.com/dogelz/LabGPU/blob/2ae443c/docs/adr/ADR-004-jinja2.md)。

管理员需要追踪变更及操作人，以便复核资源和预约的历史。

## 验收断言

- 管理员可按操作、对象类型和 ID 筛选，结果按时间及 ID 倒序，分页不重不漏。
- 结果包含操作人、动作、对象、时间和结果，展示适用的变更信息，且不含密码或令牌。普通用户访问返回 403。

## 接口与证据

- 契约接口为 `GET /admin/audit-logs`。
- 计划的测试位置为 `tests/integration/test_admin.py`。测试尚未运行。执行后补实际测试用例、提交和证据链接。
