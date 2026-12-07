# ADR-004 采用 Jinja2 服务端渲染

**状态** Proposed

**对应需求** FR-01、FR-02、FR-03、FR-05、FR-07、FR-08、NFR-02（对照 PRD 草稿，待小组评审）

**关联** [架构与验收](../../_bmad-output/planning-artifacts/architecture.md) · [实施契约](../implementation-contract.md)

## 背景和约束

课程演示需要清楚展示登录、资源、表单和审批。自动验收还需要稳定的 JSON 状态、字段与错误码。

## 候选与建议

- 建议 Jinja2 与 Bootstrap 5，HTML 和 JSON 共用业务逻辑。HTML 表单写入后 303，JSON 通过 Accept 协商，复用角色、CSRF 和错误定义。
- 候选弃选为单独 SPA 与 API。适合交互密集界面，但增加构建、部署和跨端状态的联调工作。
- 候选弃选为仅提供 JSON。便于接口测试，但无法覆盖浏览器端课程演示及其表单流程。

## 代价和验证

HTML/JSON 两种响应都需覆盖，避免权限、错误和 CSRF 逻辑分叉。验证有效写入的 303/201、相同业务错误在两种客户端的表现、会话 CSRF 轮换、静态表单路径解析。性能测试注明响应类型并由 C 固定实际测量口径。
