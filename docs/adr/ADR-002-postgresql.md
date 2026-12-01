# ADR-002 采用 PostgreSQL 16 与 Alembic

**状态** Proposed

**对应需求** FR-05、FR-06、FR-07、FR-09、NFR-01、NFR-02、NFR-03（对照 PRD 草稿，待小组评审）

**关联** [架构与验收](../../_bmad-output/planning-artifacts/architecture.md) · [实施契约](../implementation-contract.md)

## 背景和约束

预约需要真实并发事务、时区字段、外键与状态约束。课程需重现 NFR-01，并提供开发库与测试库隔离的证据。

## 候选与建议

- 建议 PostgreSQL 16，以 SQLAlchemy 2.x 和 psycopg 3 连接，用 Alembic 管理版本，使用独立的开发与测试数据库。
- 候选弃选为 SQLite。容易本地启动，写锁与 PostgreSQL 行锁语义不同，无法充当约定的并发验收环境。
- 候选弃选为运行时 `metadata.create_all()`。适合初建表，逐版本升级、可查证的迁移 head 和回退验证仍需独立维护。

## 代价和验证

环境多一个数据库服务，测试配置错误可能误触开发数据。B1 复验空库升级、约束、已有迁移升级和迁移 head。测试 fixture 校验测试库身份。B2 跑同 GPU 20 并发；C 以同技术栈完成带合成背景数据的性能复验。
