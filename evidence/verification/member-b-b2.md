# B2 预约交接与验收记录

- 上游 `main` 为 `fc16ae894511a76b22e2e211729cfce9a9ec9e28`，包含 B1、C1 和 A。
- 被测 B2 代码为 `a16948b51c12c541dfaaa5a6171e14d2b0f2f230`。没有新增迁移，空库迁移至 `20261207_0001`。
- 对应 [共享实施契约](../../docs/implementation-contract.md)、[ADR-003](../../docs/adr/ADR-003-gpu-row-lock.md)、Story 1.3 与 2.1–2.4、FR-03/05–07、NFR-01。性能种子为 NFR-02 提供数据。

## C2 接口

`app.routers.bookings.router` 注册个人列表、详情、申请表单、提交、取消及 GPU 占用查询。占用查询返回相交预约的原始区间，响应只有 `start_at` 和 `end_at`。

| `app.services.booking_service` 入口 | 返回与调用规则 |
| --- | --- |
| `list_admin_bookings(*, status="pending")` | `list[BookingPublic]`，按创建时间和 ID 倒序 |
| `get_admin_booking(booking_id)` | `BookingPublic \| None`，由 C2 将缺失映射为 404 |
| `transition_booking(booking_id, *, actor, target_status, reason=None, mode="self")` | `BookingPublic`。管理端先校验管理员，再传 `mode="admin"`。拒绝及管理取消需提供原因 |

每次写入沿用 PostgreSQL READ COMMITTED，在读取当前预约状态和判断冲突前锁定 GPU 行。预约与审计共用事务。管理取消保留审批字段，取消原因记录在审计中。

## 真实验证

- Python 3.11.18，PostgreSQL 16.16，本机一次性实例，开发库和独立测试库分别迁移。B2 分支运行 `python -m pytest -q -s tests`，42 项通过。
- 将 B2 和 C2 `8181fa5ab5a6681dbaca544504d16743b728de74` 临时合检为 `add7c61b8cad00d65e38a2b22940535eae7e926c`。同一命令 47 项通过，含 C2 最终应用的两个实际审批端到端用例。最终应用下的 20 并发结果与 B2 局部应用一致。
- 20 个普通账号完成真实登录，20 个独立 HTTP 客户端经屏障发起同一 GPU 的同一时段申请。测试会话使用 `NullPool`，每个会话独立建连。HTTP 结果为 1 个 `201`、19 个 `409 booking_conflict`。SQL 核实 1 条 pending 预约及 1 条 `booking.created`。屏障超时为 15 秒，收集请求结果的等待上限为 30 秒，数据库语句超时为 20 秒。
- 验证了相邻区间和不同 GPU 均可提交，以及拒绝或取消后可重订。用 `pg_blocking_pids` 观察到审批与取消、维护与申请确实争用 GPU 锁。审计写入故障后业务与审计一起回滚，恢复后可重试。
- 在空白开发库执行并复跑两种种子模式。修改环境中配置的演示密码后，原密码仍能登录，新配置未覆盖已有密码。PostgreSQL 实查 `bookings` 共 500 条合成预约，复跑后的数量仍为 500。

## 复跑命令

在独立本地环境配置 `DATABASE_URL`、`TEST_DATABASE_URL`、`LABGPU_ADMIN_PASSWORD`、`LABGPU_DEMO_PASSWORD`。如果使用项目 Compose，可在根目录配置 `.env` 后运行以下命令。

```sh
docker compose up -d --wait db test-db
docker compose build web
docker compose run --rm web python -m alembic upgrade head
docker compose run --rm web python -m app.db.seed --demo
docker compose run --rm web python -m pytest -q -s tests/unit/test_booking.py tests/integration/test_booking_concurrency.py
```

在独立性能验收数据库执行 `python -m app.db.seed --performance`，或用同样的 Compose 命令前缀运行。全新性能库会得到 500 条合成预约。C2 可用最终应用复跑同一并发用例。

本次复跑使用本机 Python 和 PostgreSQL。Docker Compose 启动及 Locust 负载由 C2 全栈验收记录。
