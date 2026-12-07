# S1.2 浏览 GPU 列表

**状态** ready-for-dev，验收与接口依据已对齐。实际开工受下列依赖约束。
**实现负责人** 成员 A。
**需求** FR-02，NFR-02。
**前置依赖** S1.1，GPU 模型。
**架构决定** [ADR-002](https://github.com/dogelz/LabGPU/blob/2ae443c/docs/adr/ADR-002-postgresql.md)、[ADR-004](https://github.com/dogelz/LabGPU/blob/2ae443c/docs/adr/ADR-004-jinja2.md)、[ADR-005](https://github.com/dogelz/LabGPU/blob/2ae443c/docs/adr/ADR-005-manual-gpu.md)。

登录用户需要查看实验室资源及状态，以便选择可用 GPU。

## 验收断言

- 列表公开名称、主机名、型号、显存和状态，包含启用、维护、停用三类，空列表可正常显示。
- 按 NFR-02，在 500 条预约背景数据、50 个已登录虚拟用户下，稳态 `GET /gpus` 的目标 P95 ≤ 2 秒，并记录样本量、意外错误与超时。按 C 的验收草案，出现意外失败须单列为未通过。

## 接口与证据

- 契约接口为 `GET /gpus`。
- 计划的测试位置为 `tests/unit/test_gpu.py`、`tests/performance/locustfile.py`。测试尚未运行。执行后补实际测试用例、提交和证据链接。
