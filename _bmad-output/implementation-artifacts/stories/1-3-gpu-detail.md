# S1.3 查看 GPU 详情与占用时段

**状态** ready-for-dev，验收与接口依据已对齐。实际开工受下列依赖约束。
**实现负责人** 成员 A。
**需求** FR-03。
**前置依赖** S1.1，GPU 和 Booking 模型，占用区间契约。
**架构决定** [ADR-004](https://github.com/dogelz/LabGPU/blob/2ae443c/docs/adr/ADR-004-jinja2.md)、[ADR-005](https://github.com/dogelz/LabGPU/blob/2ae443c/docs/adr/ADR-005-manual-gpu.md)。

登录用户需要查看资源详情和占用时段，以便寻找可申请的窗口。

## 验收断言

- 未知 GPU ID 返回 404，维护和停用的 GPU 页面隐藏申请入口。
- 占用查询只返回相交记录的开始与结束时间，响应无预约人、用途或审批信息。暂按 C 的对齐口径返回原预约区间。查询 10:00–11:00 且预约为 09:30–10:30 时，返回 09:30–10:30。

## 接口与证据

- 契约接口为 `GET /gpus/{gpu_id}`、`GET /gpus/{gpu_id}/availability`。
- 计划的测试位置为 `tests/unit/test_gpu.py`。测试尚未运行。执行后补实际测试用例、提交和证据链接。
