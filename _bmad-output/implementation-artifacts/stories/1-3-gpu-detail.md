# S1.3 查看 GPU 详情与占用时段

**状态** done，已合入并在软件验收版本 `687c44f` 复核。
**实现负责人** 成员 A。
**需求** FR-03。
**前置依赖** S1.1，GPU 和 Booking 模型，占用区间契约。
**架构决定** [ADR-004](https://github.com/dogelz/LabGPU/blob/2ae443c/docs/adr/ADR-004-jinja2.md)、[ADR-005](https://github.com/dogelz/LabGPU/blob/2ae443c/docs/adr/ADR-005-manual-gpu.md)。

登录用户需要查看资源详情和占用时段，以便寻找可申请的窗口。

## 验收断言

- 未知 GPU ID 返回 404，维护和停用的 GPU 页面隐藏申请入口。
- 占用查询只返回相交记录的开始与结束时间，响应无预约人、用途或审批信息。返回原预约区间。查询 10:00–11:00 且预约为 09:30–10:30 时，返回 09:30–10:30。

## 接口与证据

- 契约接口为 `GET /gpus/{gpu_id}`、`GET /gpus/{gpu_id}/availability`。
- 验证见 [`unit/test_gpu.py`](../../../tests/unit/test_gpu.py)、[`integration/test_booking_concurrency.py`](../../../tests/integration/test_booking_concurrency.py)。参见[最终验收记录](../../../evidence/nfr/final/acceptance.md)及[pytest 原始结果](../../../evidence/nfr/final/pytest.xml)。
