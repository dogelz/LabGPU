# LabGPU 共享实施契约

**状态：M2 评审提案。** 依据 A/B/C 实施说明的共同技术基线、[A 的 PRD `9017a7c`](https://github.com/dogelz/LabGPU/blob/9017a7c2550410ab6042bcaf02684eb037011858/_bmad-output/planning-artifacts/PRD.md) 及 [M2 交接 `969b1e3`](https://github.com/dogelz/LabGPU/blob/969b1e3/evidence/research/m1-review-draft.md)。待小组确认需求、接口与契约基线。[架构和验收矩阵](../_bmad-output/planning-artifacts/architecture.md)。

## 数据字典与迁移

ID 与外键为整数，主键由数据库生成。时间列使用 PostgreSQL `timestamptz`，`created_at` 由数据库默认生成。下表除明确可空的列外均必填。外键保留历史，MVP 通过状态管理资源。Alembic 为唯一迁移入口。

| 模型及表 | 字段和约束 |
| --- | --- |
| User / `users` | `id`，`username` 唯一、去首尾空白后 1–80 字符、区分大小写，`password_hash` 使用 Argon2id，`role` 为 user/admin，`is_active` 默认 true，`created_at` |
| GPU / `gpus` | `id`，`name`、`hostname`、`model` 各 1–120 字符，`vram_gb` 为正整数，`status` 为 active/maintenance/inactive、默认 active，`created_at`。唯一键 `(hostname, name)` |
| Booking / `bookings` | `id`，`user_id → users.id`，`gpu_id → gpus.id`，`start_at`，`end_at`，`purpose` 去首尾空白后 1–500 字符，`status` 为 pending/approved/rejected/cancelled、默认 pending，`created_at`，可空 `reviewed_by → users.id`、`reviewed_at`、`decision_reason`（≤ 500 字符）。数据库约束 `start_at < end_at` |
| AuditLog / `audit_logs` | `id`，`actor_id → users.id`，`action`，`target_type` 为 booking/gpu，`target_id` 为对应实体 ID，`detail` 为 JSONB，`created_at` |

B1 候选索引为预约 `(gpu_id,status,start_at)` 和本人列表索引，以及审计时间与常用筛选索引。列顺序和具体组合以实际列表 SQL 及 `EXPLAIN` 验证结果确认。测试数据库 fixture 在迁移前确认独立的 PostgreSQL 库身份。

## 时间、状态与授权

输入时间必须包含时区，JSON 输出为 ISO 8601 UTC，页面标识 Asia/Shanghai。区间左闭右开，新申请开始时间须不早于服务端当前时间。pending 和 approved 占位，rejected 和 cancelled 释放。相邻窗口可共存。availability 只公开与查询窗口相交的已占用预约区间，按开始时间和 ID 排序。区间采用原区间或截到查询窗边界，待 A、B、C 在 M2 中明确并统一测试。

待审即占位为本提案沿用的 PRD 规则。小组如改为批准后占位，需同步重新定义申请冲突及 NFR-01 的并发验收目标。

| 动作 | 来源 → 目标 | 主体与条件 |
| --- | --- | --- |
| 提交 | 新建 → pending | 登录用户，GPU active，无占位重叠 |
| 批准 | pending → approved | 管理员，GPU active，排除自身后无重叠，原因可空 |
| 拒绝 | pending → rejected | 管理员，原因必填 |
| 个人取消 | pending/approved → cancelled | 预约本人 |
| 管理取消 | pending/approved → cancelled | 管理员，原因必填，写入审计 detail 并保留之前的审批字段 |

批准或拒绝记录审批人、审批时间和原因。rejected/cancelled 为终态。维护或停用时保留预约，可拒绝或取消，GPU 页面隐藏申请入口。恢复 active 保留已有预约状态。个人入口对所有账号应用本人范围，对他人预约返回 404。管理入口查全部。

## HTTP

| 授权 | 方法与路径 | 输入及说明 |
| --- | --- | --- |
| 公开 | GET `/`、`/healthz`、`/login` | 首页跳转；健康检查固定 JSON；登录页或获取 CSRF |
| 公开 | POST `/login` | `username`、`password`，登录 CSRF |
| 已登录 | POST `/logout` | 清空 Session |
| 已登录 | GET `/gpus`、`/gpus/{gpu_id}`、`/gpus/{gpu_id}/availability` | availability 使用 `start_at`、`end_at` |
| 管理员 | GET `/admin/gpus`、`/admin/gpus/new`、`/admin/gpus/{gpu_id}/edit` | 后两者为表单 |
| 管理员 | POST `/admin/gpus`、`/admin/gpus/{gpu_id}`、`/admin/gpus/{gpu_id}/deactivate` | 创建/更新收 GPU 业务字段，创建时 status 可省略，停用走专用端点 |
| 已登录 | GET `/bookings`、`/bookings/{booking_id}`、`/bookings/new` | 个人列表与详情；表单支持 `?gpu_id={gpu_id}` 预填 |
| 已登录 | POST `/bookings`、`/bookings/{booking_id}/cancel` | 创建接收 `gpu_id`、`start_at`、`end_at`、`purpose` |
| 管理员 | GET `/admin`、`/admin/bookings`、`/admin/bookings/{booking_id}` | 管理首页 HTML，列表 `status` 默认 pending |
| 管理员 | POST `/admin/bookings/{booking_id}/approve`、同前缀 `/reject`、`/cancel` | `decision_reason`，拒绝和管理取消必填 |
| 管理员 | GET `/admin/audit-logs` | `action`、`target_type`、`target_id` 筛选，`limit` 默认 50、最大 100，`offset` 默认 0，按时间和 ID 倒序 |

- 表单静态路径先于动态 ID 注册。浏览器 GET 默认 HTML，表单写入成功后 303。JSON 用 `Accept: application/json`，有请求体时用 `Content-Type: application/json`。
- JSON 成功结构为 `{"data": ...}`，创建 GPU 或预约为 201，其余为 200。列表 data 为数组，登出 data 为 null。首页按登录态跳转 `/gpus` 或 `/login`。登录 GET 返回 `data.csrf_token`，POST 另返回 `data.user`。公开 User 字段为 `id`、`username`、`role`。健康成功为 `data.status = "ok"`，失败 503。
- JSON 错误为 `{"error":{"code":"…","message":"…"}}`。HTML 错误使用相应状态的提示页，可保留有效输入并清空密码。未登录访问受保护 HTML 页 303 至 `/login`。
- 权限先于业务和 CSRF 判定。登录提交使用签名 Session 中的登录 CSRF。表单传 `csrf_token`，JSON 传 `X-CSRF-Token`。登录成功时轮换令牌，退出清空 Session。Cookie `labgpu_session` 使用 HttpOnly、SameSite=Lax，HTTPS 启用 Secure。Session 保存 user_id 与 CSRF 信息，角色每次由服务端复核。

| 状态 | 错误码 |
| --- | --- |
| 401 | `authentication_required`、`invalid_credentials` |
| 403 | `forbidden`、`csrf_invalid` |
| 404 | `not_found` |
| 409 | `booking_conflict`、`invalid_transition`、`gpu_unavailable`、`gpu_duplicate` |
| 422 | `validation_error` |
| 503 | `database_unavailable` |

## 服务边界和事务

| 提供方 | 文件与入口 |
| --- | --- |
| B1 | `app/db/session.py` 提供 `SessionLocal`、`get_db()`，`app/models` 导出 User、GPU、Booking、AuditLog。`app/core/web.py` 提供 `templates`、`wants_json(request)`、`AppError(status_code, code, message)`、`install_error_handlers(app)` |
| C1 | `app/services/audit_service.py` 提供 `record_event(db, *, actor_id, action, target_type, target_id, detail)`，使用调用方事务 |
| A | `app/services/auth_service.py` 提供 `hash_password`、`verify_password`、`Principal(id, username, role)`，`app/routers/auth.py` 提供 `require_user`、`require_admin`、`require_csrf(request)` |
| B2 | `app/services/booking_service.py` 提供 `create_booking(*, actor, gpu_id, start_at, end_at, purpose)`、`transition_booking(booking_id, *, actor, target_status, reason=None, mode="self")`、`list_admin_bookings(*, status="pending")`、`get_admin_booking(booking_id)`。管理端路由先校验管理员，再以 `mode="admin"` 调用状态转换 |
| C2 | `app/main.py` 提供 `create_app()` 和 `app`，配置 Session、模板和错误工具并注册路由 |

写 Service 开启并结束自己的事务。既有 GPU 更新、预约创建和状态转换在 PostgreSQL READ COMMITTED 下按 GPU 行锁 → 重新读取当前数据 → 业务写入 → 审计 → 提交顺序执行。状态转换先查询 GPU ID 再拿锁，批准排除当前预约后检查重叠。业务与审计一起提交或回滚。事件为 `booking.created`、`booking.approved`、`booking.rejected`、`booking.cancelled`、`gpu.created`、`gpu.updated`、`gpu.deactivated`。detail 至少含 `result="success"`，按动作记录可用旧/新状态与原因，过滤密码、密钥、Cookie 和令牌。

GPU 从其他状态转为 inactive 时记一次 `gpu.deactivated`，对已经 inactive 的 GPU 重复执行停用时保留原状态与审计计数。C 的审计 Service 只追加，由写业务的 Service 在同一事务提交。

B1 提供 `.env.example`，包括 `DATABASE_URL`、`TEST_DATABASE_URL`、`SESSION_SECRET`、`SESSION_SECURE`、`LABGPU_ADMIN_PASSWORD`、`LABGPU_DEMO_PASSWORD` 的配置说明。连接和密码使用本机配置。B2 的 `python -m app.db.seed --demo` 幂等新增 demo 数据并保留已有密码，`--performance` 在专用环境幂等准备总数可核对的 500 条合成背景预约。
