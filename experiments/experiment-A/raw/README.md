# 实验 A 原始证据

2026-12-07 的 X/Y 实际对照均使用原创研讨室预约示例。报告保留实际数据和实验范围。 [实验报告](../report.md)

| 证据 | X 组 | Y 组 |
| --- | --- | --- |
| 模型收到的输入 | [X 输入](synthetic-run/X-input.txt) | [Y 输入](synthetic-run/Y-input.txt) |
| 会话事件和模型原文 | [X 会话](synthetic-run/X-events.jsonl) | [Y 会话](synthetic-run/Y-events.jsonl) |
| 执行时间和模型 | [X 环境记录](synthetic-run/X-run.json) | [Y 环境记录](synthetic-run/Y-run.json) |
| 原样应用的补丁 | [X 补丁](synthetic-run/X.patch) | [Y 补丁](synthetic-run/Y.patch) |
| 测试日志 | [X 测试](synthetic-run/X-tests.log) | [Y 测试](synthetic-run/Y-tests.log) |

[共同基线与两组提交](synthetic-run/revisions.json)、[共同基线代码](synthetic-run/studyroom_lab.py)、[验收测试](synthetic-run/verify_studyroom.py)、[首次评审](synthetic-run/review.md) 与 [Git bundle](synthetic-run/experiment.bundle) 可供复核。会话文件保留线程标识、轮次边界、模型原文与用量，不含本机诊断日志。
