# LabGPU 项目约束

规则以当前 PRD 和成员 C 确认采用的 B 提交 `2ae443c` 为开发依据。 [共享契约](https://github.com/dogelz/LabGPU/blob/2ae443c/docs/implementation-contract.md) · [架构](https://github.com/dogelz/LabGPU/blob/2ae443c/_bmad-output/planning-artifacts/architecture.md) [PRD](https://github.com/dogelz/LabGPU/blob/969b1e3b8f53abb6195f49489c1104a4151dbd22/_bmad-output/planning-artifacts/PRD.md) · [B 的开工检查](https://github.com/dogelz/LabGPU/blob/af19fe6a117c269a88337d7d58b022d2eb47b61f/evidence/ai-conversations/member-b/2026-12-01-preflight.md)

## 技术栈与版本

项目目标使用 Python 3.11、FastAPI、Pydantic 2、SQLAlchemy 2.x、psycopg 3、PostgreSQL 16、Alembic、Jinja2、Bootstrap 5、Pytest、Locust 和 Docker Compose v2。依赖精确版本以 B 提交的锁定文件及实际镜像为准。冲刺状态采用 B 引用的 BMAD v6.12.1 格式，Story 卡位于 `_bmad-output/implementation-artifacts/stories/`。本仓库的 BMAD 宿主配置仍待安装验证。

## 可检查的实现规则

1. 时间输入必须带时区，JSON 输出用 UTC，页面标明 Asia/Shanghai。测试覆盖缺省时区拒绝和带偏移时间的转换。
2. 预约区间左闭右开，允许相邻时段。待审与已批准占用时段，拒绝与取消释放。
3. 同一 GPU 的预约与相关状态写入在 READ COMMITTED 下先锁 GPU 行，再用新查询读取状态、完成业务和审计写入。按 [ADR-003](https://github.com/dogelz/LabGPU/blob/2ae443c/docs/adr/ADR-003-gpu-row-lock.md) 验证。
4. 业务写入和审计在同一事务提交或回滚。审计追加函数使用调用方事务，集成测试覆盖审计写入失败时业务变更回滚。
5. 个人预约查询与取消按当前用户范围执行，访问他人 ID 返回 404。管理入口复用管理员校验，普通用户访问返回 403。
6. 写请求按契约检查 CSRF，登录成功轮换令牌。对已通过权限检查但令牌无效的写入验证 403，并核对数据库和日志无写入。
7. HTML 表单和 JSON 响应使用约定的状态码及错误结构。按 B 的共享契约验证成功、校验失败和冲突，JSON 错误用 `error.code` 和 `error.message`。
8. 审计展示限管理员，敏感字段如密码、密钥、Cookie 和令牌不得进入日志。测试覆盖筛选、顺序、分页和脱敏。
9. 本地凭据与会话密钥通过环境变量设置，仓库只包含无真实凭据的示例配置。数据库结构以 Alembic 迁移为入口。
10. 自动化测试使用独立 PostgreSQL 测试库。验证记录关联真实 SHA、环境、命令、实际结果和证据路径。
11. Story 进入完成状态需要可执行的验收断言、真实测试结果、评审与提交证据。Sprint 状态随实际流转更新。

## C 对齐给 A、B 的两个细节

- 可用时段暂按返回相交预约的完整区间设计。查询窗口只筛选，不裁剪。例为查询 10:00–11:00，已占用 09:30–10:30，返回 09:30–10:30。请 A、B 将同一断言同步到实现与契约。
- NFR-02 保留成功请求 P95 ≤ 2 秒的原指标，同时报告意外错误和超时。C 的集成验收草案将意外失败单独标为未通过，待 A 同步正式口径。
