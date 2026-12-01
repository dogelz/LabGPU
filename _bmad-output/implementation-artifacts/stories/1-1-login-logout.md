# S1.1 登录与退出

**状态** ready-for-dev，验收与接口依据已对齐。实际开工受下列依赖约束。
**实现负责人** 成员 A。
**需求** FR-01，NFR-03。
**前置依赖** B1 的用户模型，C1 运行骨架。
**架构决定** [ADR-001](https://github.com/dogelz/LabGPU/blob/2ae443c/docs/adr/ADR-001-modular-monolith.md)、[ADR-004](https://github.com/dogelz/LabGPU/blob/2ae443c/docs/adr/ADR-004-jinja2.md)。

访客需要登录，实验室成员需要在使用完毕后退出。

## 验收断言

- 有效账号登录后可访问受保护接口，登录轮换 CSRF 令牌。
- 未知、停用账号或错误密码的 JSON 登录统一返回 401。
- 退出后携带旧会话访问受保护 JSON 接口返回 401。

## 接口与证据

- 契约接口为 `GET /login`、`POST /login`、`POST /logout`。
- 计划的测试位置为 `tests/unit/test_auth.py`。测试尚未运行。执行后补实际测试用例、提交和证据链接。
