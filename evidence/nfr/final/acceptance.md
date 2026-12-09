# LabGPU 全栈验收记录

2026-12-07 在本机两个独立的 Docker Compose 项目运行功能验收和性能验收。功能测试使用独立 `test-db`，演示及 HTTP 验收使用开发库。压测使用新建的专用数据库和同一个 Web 镜像。实际环境为 Docker Engine 29.10.1、Docker Compose 5.8.1、Python 3.11.18、PostgreSQL 16.16 和 Locust 2.43.3。

验收组合为 B2 `5c01598` 和 C2 `8181fa5`，对应 Git tree `7d0ef24c7f7f6bad703e4724f94c6db797537577`。B2 经 [PR #4](https://github.com/dogelz/LabGPU/pull/4) 合入 `b57239a`。C2 同步该提交后的程序及配置文件与验收组合一致。

| 验收项 | 实际结果 | 原始证据 |
| --- | --- | --- |
| Docker Compose 与迁移 | Web 构建成功，两个 PostgreSQL 服务健康，空库升级至 `20261207_0001`，`alembic check` 无新增操作 | [pytest 结果](pytest.xml)、[宿主健康检查](host-health.log) |
| 全量测试 | 47 项通过，3 条依赖弃用警告。包含真实预约、管理端和两个端到端用例 | [pytest 输出](pytest.log) |
| 实际 Web HTTP 链路 | 登录、GPU 列表、预约、审批、审计、管理员取消和重订通过。验证普通用户审批和缺 CSRF 请求返回 403 | [HTTP 结果](http-smoke.log) |
| NFR-01 同一时段并发 | 20 个账号同时申请，1 个 HTTP 201，19 个 HTTP 409 `booking_conflict`。数据库只留下 1 条预约和 1 条创建审计 | [并发测试输出](pytest.log) |
| NFR-02 性能 | 专用库连续两次播种后均为 500 条。50 个会话全部登录后测量 `GET /gpus`。5,694 次请求、0 失败、P95 11 ms，课设上限为 2,000 ms | [种子行数](seed.log)、[统计](nfr02_stats.csv)、[时序](nfr02_stats_history.csv) |
| NFR-03 权限与审计 | 未登录访问受保护 JSON 为 401，普通用户和缺 CSRF 的管理员被拒绝，返回 403。状态转换和对应审计一同提交，审计写入失败后的业务回滚通过 | [认证测试](../../../tests/unit/test_auth.py)、[端到端结果](pytest.xml)、[并发及回滚测试](../../../tests/integration/test_booking_concurrency.py) |

实际执行 `python -m pytest -q -rs -s -p no:cacheprovider`。性能运行使用 `locust -f tests/performance/locustfile.py --headless -u 50 -r 10 -t 2m --stop-timeout 10 --host http://web:8000 --csv /app/evidence/nfr/final/nfr02 --csv-full-history`。时序记录中可观测的 50 用户稳态采样窗口为 111 秒。功能验收与测试账号均使用合成数据。
