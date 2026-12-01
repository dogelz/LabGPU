# S1.4 新增、编辑和停用 GPU

**状态** ready-for-dev，验收与接口依据已对齐。实际开工受下列依赖约束。
**实现负责人** 成员 A。
**需求** FR-04、FR-09，NFR-03。
**前置依赖** S1.1，B1 模型和 C1 审计接口。
**架构决定** [ADR-003](https://github.com/dogelz/LabGPU/blob/2ae443c/docs/adr/ADR-003-gpu-row-lock.md)、[ADR-005](https://github.com/dogelz/LabGPU/blob/2ae443c/docs/adr/ADR-005-manual-gpu.md)。

管理员需要维护资源清单和状态，以便在资源维护或停用期间管理申请。

## 验收断言

- 管理员通过合法 JSON 请求新增返回 201，编辑或停用返回 200，表单成功返回 303。
- 相同主机名与资源名返回 409，非法显存或状态返回 422。
- 停用保留已有预约，重复停用不新增第二条状态事件。普通用户提交管理写入返回 403。

## 接口与证据

- 契约接口为 `/admin/gpus` 下的新增、编辑和停用入口。
- 计划的测试位置为 `tests/unit/test_gpu.py`、`tests/integration/test_admin.py`。测试尚未运行。执行后补实际测试用例、提交和证据链接。
