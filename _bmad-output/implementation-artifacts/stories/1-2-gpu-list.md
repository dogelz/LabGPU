# S1.2 浏览 GPU 列表

**状态** done，已合入并在软件验收版本 `687c44f` 复核。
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
- 验证见 [`unit/test_gpu.py`](../../../tests/unit/test_gpu.py)、[`integration/test_e2e.py`](../../../tests/integration/test_e2e.py)。性能实测见[压测统计](../../../evidence/nfr/final/nfr02_stats.csv)。参见[最终验收记录](../../../evidence/nfr/final/acceptance.md)及[pytest 原始结果](../../../evidence/nfr/final/pytest.xml)。
