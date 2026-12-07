# LabGPU 架构

**状态：M2 评审提案。** 以 [A 的 PRD `9017a7c`](https://github.com/dogelz/LabGPU/blob/9017a7c2550410ab6042bcaf02684eb037011858/_bmad-output/planning-artifacts/PRD.md) 为设计输入。[A 的 M1 结论与 M2 交接 `969b1e3`](https://github.com/dogelz/LabGPU/blob/969b1e3/evidence/research/m1-review-draft.md) 记录 M1 通过，并保留待补录的需求反馈。本文与[共享契约](../../docs/implementation-contract.md)及五份 Proposed ADR 一起评审。

## 范围与角色

LabGPU 支持已登录实验室用户查 GPU 资源和可用时段、提交预约、查询和取消个人预约。管理员管理 GPU，审批或取消预约，查询审计。MVP 边界包含预约管理，范围截至人工维护的 GPU 资源台账及预约状态。

## 组件与部署

```mermaid
flowchart LR
    U[浏览器或 JSON 客户端] --> R[FastAPI 路由]
    R --> A[A 认证与角色校验]
    R --> S[A GPU 服务 / B 预约服务 / C 管理端]
    S --> C[C 审计写入]
    A --> D[B SQLAlchemy 会话]
    S --> D
    C --> D
    D --> P[(PostgreSQL 16)]
    R --> T[Jinja2 HTML 或 JSON 响应]
    M[Alembic] --> P
```

- Python 3.11、FastAPI、Pydantic 2、同步 SQLAlchemy 2.x 和 psycopg 3。Jinja2 与 Bootstrap 5 渲染页面。Alembic 管理数据库结构。
- C 管理 Docker Compose、应用入口和路由注册。开发 Web 使用 `db/labgpu`，测试连接 `test-db/labgpu_test`。测试 fixture 校验 PostgreSQL 和独立库身份后执行 Alembic。先迁移再启用应用，`GET /healthz` 查询数据库验证可达性。
- A 的认证依赖以短生命周期 Session 重新确认用户和角色，返回 `Principal`。写业务由 Service 开启事务。B 提供数据库会话、四模型、模板和统一错误工具。C 的审计服务使用调用方事务。

## 预约写入与一致性

1. 路由校验会话、角色、CSRF 和请求格式，带偏移的时间转换成 UTC。查询响应仅向相应角色公开允许的字段。
2. 创建预约时在 PostgreSQL READ COMMITTED 下获取目标 GPU 的行锁。拿锁后确认 GPU 为 active，再用独立查询读取 `pending` / `approved` 占用。区间语义为 `[start_at,end_at)`，重叠谓词为 `existing.start_at < end_at AND existing.end_at > start_at`。
3. 无冲突时插入 `pending`，flush 取得 ID，写 `booking.created` 审计。提交成功后返回 201。冲突返回 409。审计写入报错时事务回滚。
4. 状态转换先读预约关联的 GPU ID，再锁 GPU 后重新读取最新状态，验证所有权、角色、规则和原因。批准检查 active 和其他预约冲突。A 的维护、停用等 GPU 写入使用同一把行锁。
5. 所有写入路径用同一锁顺序。其他事务在获得同一行锁后，以新的 SQL 语句读取已提交的预约状态。不同 GPU 可以独立推进。

## 需求、ADR、Story 与验证

Story 编号按 C 实施说明预映射。评审后 C 补实际 Story 路径与编号，B 补测试函数、证据路径和验收 SHA。当前验证状态均为待运行。

| 需求 | 架构依据 | 候选 Story | 可验证断言 |
| --- | --- | --- | --- |
| FR-01 登录退出 | [ADR-001](../../docs/adr/ADR-001-modular-monolith.md)、[ADR-004](../../docs/adr/ADR-004-jinja2.md) | S1.1 | 登录轮换 CSRF，退出清空会话，受保护 JSON 无会话返回 401 |
| FR-02/03 GPU 列表、详情与可用时段 | [ADR-004](../../docs/adr/ADR-004-jinja2.md)、[ADR-005](../../docs/adr/ADR-005-manual-gpu.md) | S1.2–1.3 | GPU 不存在返回 404，availability 只公开区间，维护和停用 GPU 可见且隐藏申请入口 |
| FR-04 GPU 管理 | [ADR-003](../../docs/adr/ADR-003-gpu-row-lock.md)、[ADR-005](../../docs/adr/ADR-005-manual-gpu.md) | S1.4 | 普通用户 403，重复主机/名称 409，停用保留已有预约，重复停用的审计条数不变 |
| FR-05/06 提交与冲突、NFR-01 | [ADR-001](../../docs/adr/ADR-001-modular-monolith.md)、[ADR-002](../../docs/adr/ADR-002-postgresql.md)、[ADR-003](../../docs/adr/ADR-003-gpu-row-lock.md)、[ADR-004](../../docs/adr/ADR-004-jinja2.md)、[ADR-005](../../docs/adr/ADR-005-manual-gpu.md) | S2.1–2.2 | 无效时间 422，非 active GPU 409，相邻可提交，同 GPU 同窗并发 20 个请求返回 1 个 201、19 个 409，数据库仅一条有效预约及一条创建日志 |
| FR-07 个人查询与取消 | [ADR-002](../../docs/adr/ADR-002-postgresql.md)、[ADR-003](../../docs/adr/ADR-003-gpu-row-lock.md)、[ADR-004](../../docs/adr/ADR-004-jinja2.md) | S2.3–2.4 | 非本人详情和取消均 404，取消释放区间，重复取消 409 |
| FR-08/09 管理审批、取消与审计、NFR-03 | [ADR-001](../../docs/adr/ADR-001-modular-monolith.md)、[ADR-002](../../docs/adr/ADR-002-postgresql.md)、[ADR-003](../../docs/adr/ADR-003-gpu-row-lock.md)、[ADR-004](../../docs/adr/ADR-004-jinja2.md)、[ADR-005](../../docs/adr/ADR-005-manual-gpu.md) | S3.1–3.4 | 普通用户 403，拒绝或管理员取消须给原因，审批元数据保留，审计失败时业务回滚 |
| NFR-02 资源查询 | [ADR-002](../../docs/adr/ADR-002-postgresql.md)、[ADR-004](../../docs/adr/ADR-004-jinja2.md) | S1.2，性能验证由 C 集成 | 500 条合成预约，50 个已登录虚拟用户达到后进入稳态，成功的 `GET /gpus` P95 ≤ 2 秒，同时记录请求总数和意外失败 |

B2 并发测试用真实 PostgreSQL、20 个不同账号、独立客户端与会话、起跑屏障。验证不同 GPU、相邻时段、取消或拒绝后重订、审批与取消竞争、维护与申请竞争、审计失败回滚及重试。记录库版本、池配置、并发窗口、超时、计数和 SHA。B2 路由局部集成后验一次，C2 在最终应用复跑同一断言。

与 PRD 草稿约定的验证路径对齐。B 的 FR-05–07 规则用 `tests/unit/test_booking.py`，NFR-01 与事务争用用 `tests/integration/test_booking_concurrency.py`。C 以 `tests/integration/test_admin.py` 和 `tests/integration/test_e2e.py` 验证 FR-08–09、NFR-03，使用 `tests/performance/locustfile.py` 运行 NFR-02 并保存原始结果。以上路径是待实施和复验的计划。

## M2 评审议题

- **A、B、C 确认待审占位。** 本提案沿用 PRD 当前规则，待审和批准均占位。如果改为批准才占位，必须重看 FR-05、FR-06、NFR-01，并同步更新冲突检查、ADR-003、Story 和测试。
- **A 与 B 确认 GPU 写入顺序。** 审查申请、批准、取消、维护和停用入口，逐一核对 GPU 行锁及事务边界。用实际并发结果判断是否需要数据库排他约束兜底。
- **A 与 C 确认维护例外。** 本提案保留既有预约并拦截新建和批准。通知责任、管理员取消条件与例外处理以评审结论记录。
- **A 与 C 确认可用时段语义。** 用一个跨查询边界的已占用时段示例确定返回原窗口还是裁剪窗口，B 在契约和测试中使用同一断言。
- **B 与 C 确认审计故障结果。** 核对审计服务使用调用方事务，并在 C2 复验故障后无业务部分提交。由 C 记录实际 Story、Sprint 状态和技术决策。
- **A 与 C 确认 NFR-02 的失败判定。** 成功样本的 P95 和意外失败分开计量。验收如何处理超时和失败，由小组定义后写入 PRD 和测试标准。

## 实施交接与变更

- B1 把契约和迁移 head 交给 A、C，复核空库升级和已有版本的迁移路径。在一次性空库验证降级至 base 再升级。C1 接入启动和审计，A 接入认证及同一 GPU 锁。
- B2 接收 C1 和 A 的合并提交。向 C 交付预约、管理端查询及状态转换接口，注明测试 SHA、实际输出、缺测与复验条件。
- 老师正式变更到达后，结合实际基线 SHA 追踪受影响需求、ADR、接口、Story、测试和剩余工期。真实取舍经团队记录后更新相应产物，由 C 汇总。
