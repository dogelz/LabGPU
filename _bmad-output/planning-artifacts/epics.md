# LabGPU 史诗与用户故事

A 已记录 M1 通过。当前使用 A 分支 `969b1e3` 的 PRD 文件作为规划输入。成员 C 确认将 B 的 `2ae443c` 纳入当前开发依据。课堂评审证据另按实际记录。 [B 架构](https://github.com/dogelz/LabGPU/blob/2ae443c/_bmad-output/planning-artifacts/architecture.md) · [B 实施契约](https://github.com/dogelz/LabGPU/blob/2ae443c/docs/implementation-contract.md) [PRD](https://github.com/dogelz/LabGPU/blob/969b1e3b8f53abb6195f49489c1104a4151dbd22/_bmad-output/planning-artifacts/PRD.md) · [M1 记录](https://github.com/dogelz/LabGPU/blob/969b1e3b8f53abb6195f49489c1104a4151dbd22/evidence/research/m1-review-draft.md)

| Epic | 交付目标 | Story |
| --- | --- | --- |
| E1 用户与 GPU | 登录后查看 GPU 状态和可用时段，管理员维护资源 | S1.1–S1.4 |
| E2 预约 | 提交与查看预约、处理冲突和本人取消 | S2.1–S2.4 |
| E3 管理端 | 待审查询、审批与取消、审计查询 | S3.1–S3.4 |

## 需求追溯

| Story | 需求 | 执行成员 | 验证入口 |
| --- | --- | --- | --- |
| [S1.1 登录与退出](../implementation-artifacts/stories/1-1-login-logout.md) | FR-01、NFR-03 | A | `tests/unit/test_auth.py` |
| [S1.2 浏览 GPU 列表](../implementation-artifacts/stories/1-2-gpu-list.md) | FR-02、NFR-02 | A | `tests/unit/test_gpu.py`、`tests/performance/locustfile.py` |
| [S1.3 查看 GPU 详情与占用时段](../implementation-artifacts/stories/1-3-gpu-detail.md) | FR-03 | A | `tests/unit/test_gpu.py` |
| [S1.4 新增、编辑和停用 GPU](../implementation-artifacts/stories/1-4-gpu-management.md) | FR-04、FR-09、NFR-03 | A | `tests/unit/test_gpu.py`、`tests/integration/test_admin.py` |
| [S2.1 提交预约](../implementation-artifacts/stories/2-1-booking-create.md) | FR-05 | B | `tests/unit/test_booking.py`、`tests/integration/test_e2e.py` |
| [S2.2 检测预约冲突](../implementation-artifacts/stories/2-2-booking-conflict.md) | FR-06、NFR-01 | B | `tests/unit/test_booking.py`、`tests/integration/test_booking_concurrency.py` |
| [S2.3 查询本人预约](../implementation-artifacts/stories/2-3-own-bookings.md) | FR-07 | B | `tests/unit/test_booking.py`、`tests/integration/test_e2e.py` |
| [S2.4 取消本人预约](../implementation-artifacts/stories/2-4-own-cancel.md) | FR-06、FR-07 | B | `tests/unit/test_booking.py`、`tests/integration/test_e2e.py` |
| [S3.1 查看并筛选待审预约](../implementation-artifacts/stories/3-1-admin-pending.md) | FR-08、NFR-03 | C | `tests/integration/test_admin.py` |
| [S3.2 批准或拒绝待审预约](../implementation-artifacts/stories/3-2-admin-decision.md) | FR-08、FR-09、NFR-03 | C | `tests/integration/test_admin.py`、`tests/integration/test_e2e.py` |
| [S3.3 管理端取消预约](../implementation-artifacts/stories/3-3-admin-cancel.md) | FR-08、FR-09、NFR-03 | C | `tests/integration/test_admin.py`、`tests/integration/test_e2e.py` |
| [S3.4 筛选与分页查看审计](../implementation-artifacts/stories/3-4-audit-query.md) | FR-09、NFR-03 | C | `tests/integration/test_admin.py` |

FR-06 → [ADR-002](https://github.com/dogelz/LabGPU/blob/2ae443c/docs/adr/ADR-002-postgresql.md)、[ADR-003](https://github.com/dogelz/LabGPU/blob/2ae443c/docs/adr/ADR-003-gpu-row-lock.md) → S2.2、S2.4 → `tests/integration/test_booking_concurrency.py` 和时段释放验收。FR-08 → [ADR-001](https://github.com/dogelz/LabGPU/blob/2ae443c/docs/adr/ADR-001-modular-monolith.md)、[ADR-003](https://github.com/dogelz/LabGPU/blob/2ae443c/docs/adr/ADR-003-gpu-row-lock.md)、[ADR-004](https://github.com/dogelz/LabGPU/blob/2ae443c/docs/adr/ADR-004-jinja2.md)、[ADR-005](https://github.com/dogelz/LabGPU/blob/2ae443c/docs/adr/ADR-005-manual-gpu.md) → S3.1–S3.3 → `tests/integration/test_admin.py`、`tests/integration/test_e2e.py`。测试路径为执行计划。

统一的覆盖范围及验收版本见[项目收尾复盘](../../retrospective.md)，单张 Story 包含实际测试和原始结果的链接。

## Epic 1: 用户与 GPU

### Story 1.1: login-logout

[登录与退出](../implementation-artifacts/stories/1-1-login-logout.md)

### Story 1.2: gpu-list

[浏览 GPU 列表](../implementation-artifacts/stories/1-2-gpu-list.md)

### Story 1.3: gpu-detail

[查看 GPU 详情与占用时段](../implementation-artifacts/stories/1-3-gpu-detail.md)

### Story 1.4: gpu-management

[新增、编辑和停用 GPU](../implementation-artifacts/stories/1-4-gpu-management.md)

## Epic 2: 预约

### Story 2.1: booking-create

[提交预约](../implementation-artifacts/stories/2-1-booking-create.md)

### Story 2.2: booking-conflict

[检测预约冲突](../implementation-artifacts/stories/2-2-booking-conflict.md)

### Story 2.3: own-bookings

[查询本人预约](../implementation-artifacts/stories/2-3-own-bookings.md)

### Story 2.4: own-cancel

[取消本人预约](../implementation-artifacts/stories/2-4-own-cancel.md)

## Epic 3: 管理端

### Story 3.1: admin-pending

[查看并筛选待审预约](../implementation-artifacts/stories/3-1-admin-pending.md)

### Story 3.2: admin-decision

[批准或拒绝待审预约](../implementation-artifacts/stories/3-2-admin-decision.md)

### Story 3.3: admin-cancel

[管理端取消预约](../implementation-artifacts/stories/3-3-admin-cancel.md)

### Story 3.4: audit-query

[筛选与分页查看审计](../implementation-artifacts/stories/3-4-audit-query.md)
