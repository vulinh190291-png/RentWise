# Backend 06 · Sentinel 微服务稳定性治理

> Version: 1.1
> Status: Implemented
> Implementation: 本地专项验收完成（定向测试及实际 HTTP、MySQL 恢复）
> Baseline: feat/backend-06-sentinel，继承 dd7fdfa / PR #26
> Owner: RentWise 项目维护者
> Updated: 2026-12-02
> Source: 项目 BOM、Sentinel 发行源码、Gateway 和 Learning 实现、定向测试与临时服务启动日志

## 接入和本地配置

Java 17、Spring Boot 3.5.16、Spring Cloud 2025.0.0 沿用现行基线。Spring Cloud Alibaba 2025.0.0.0 对应 Boot 3.5 / Gateway 2025 系列，其依赖 BOM 管理 `sentinel-core` 1.8.9。Gateway 与 Learning 直接使用 Core 的资源和规则 API；其他服务无需加载 Sentinel。规则在各 JVM 启动时安装，无控制台、HTTP 规则管理端口或额外存储。[官方发行说明](https://github.com/alibaba/spring-cloud-alibaba/releases/tag/2025.0.0.0) · [官方资源与规则 API](https://sentinelguard.io/en-us/docs/basic-api-resource-rule.html)

| 变量 | 进程 | 默认值与含义 |
| --- | --- | --- |
| `SENTINEL_ENABLED` | Gateway、Learning 各自设置 | `false`。设为 `true` 后重启对应进程启用，改回 `false` 后重启即停用。 |
| `SENTINEL_DIRECTORY_QPS` | Gateway | 20，每实例每秒允许的城市目录请求数，整数至少 1。 |
| `SENTINEL_PROFILE_FAILURE_LIMIT` | Learning | 3，单个 10 秒统计桶内使熔断器打开的失败次数，整数至少 2。 |
| `SENTINEL_PROFILE_OPEN_SECONDS` | Learning | 5，打开后等待多少秒允许一次半开探测，整数至少 1。 |

这些值是本地初始设置。多实例分别计数，实际容量与生产阈值仍需独立测量。

## 请求与恢复契约

- Gateway 在既有访问策略之后，只对 `GET /api/content/cities` 做 QPS 准入。超额返回 429、`Retry-After: 1`、`Cache-Control: no-store` 和 `success=false, data=null` 的 JSON。预检、城市详情、比较、登录及学习接口沿用原路径。准入在当前线程结束后才转发异步请求。[Gateway 实现](../../gateway-service/src/main/java/com/rentwise/gateway/CityDirectoryLimit.java)
- Learning 的画像读取与快照同步共用一个下游资源。真实 HTTP 故障沿用 502/504，非法画像或过期确认沿用 502，计入熔断。GET 的业务 404 原样返回，在半开时也可证明下游已响应。POST 的 404 属于同步失败。熔断打开时直接返回 503；窗口结束后仅允许一次探测，成功关闭，失败再打开。Sentinel 1.8.9 的异常数判断为严格大于规则值，代码将配置的第 N 次失败映射为规则值 N−1。[熔断器](../../learning-service/src/main/java/com/rentwise/profile/service/ProfileCircuit.java) · [调用边界](../../learning-service/src/main/java/com/rentwise/profile/service/RemoteProfileFacade.java) · [官方状态机源码](https://github.com/alibaba/Sentinel/blob/1.8.9/sentinel-core/src/main/java/com/alibaba/csp/sentinel/slots/block/degrade/circuitbreaker/ExceptionCircuitBreaker.java)
- 诊断和测评完成事务已经落库时，熔断拒绝返回 503 及原 `factsCommitted=true, syncStatus=PENDING` 信封。训练已提交答案时沿用 200/PENDING，保留答案及反馈，画像和推荐字段为空。Outbox 由原 Worker 按租约及退避策略恢复，只有画像与计划成功后才标记 DONE。原请求重放、有限重试及耗尽后的 FAILED 处理沿用既有契约。[Backend 03 恢复机制](backend-03-failure-recovery.md) · [API 入口](api-v0.4.md)

## 一条命令完成真实验收

在仓库根目录使用本机 PowerShell 执行：

```powershell
python -B tools/backend06/live.py
```

[验收脚本](../../tools/backend06/live.py)需要 Java 17、Maven、Python、MySQL 客户端和本机 3306 上已有的数据。由现有环境提供 `DB_PASSWORD`、`PROFILE_DB_PASSWORD` 及相应用户名；Content 使用 `CONTENT_DB_PASSWORD`，同一数据库用户可复用学习库密码。签名密钥、内部密钥及测试账号密码在本次运行中随机生成。

默认使用已保留的 `rentwise_backend03_fault_learning_20261201_1730` 与配对的 `rentwise_backend03_fault_profile_20261201_1730`，Content 只读既有八城目录。可通过 `B06_LEARNING_SCHEMA`、`B06_PROFILE_SCHEMA` 指向等价的空闲隔离库（已有 V003、十题数据及 Profile 结构）。应在独占该隔离库的窗口运行，使用能检查既有连接的本机数据库账号。脚本检查端口、隔离库连接及未结任务，采用 validate，独立打包，保留专用账号、事实和脱敏摘要。四个回环端口依次为 Gateway 8680、Learning 8682、Profile 8683、Content 8684。

验收要求如下：

1. 目录在 1 QPS 配置下出现 200、429、窗口恢复后的 200，期间城市详情仍可用。
2. 新账号的十题准备完成，连续三次未初始化 GET 均为 404。停止本次临时 Profile 后先观测真实 502，再观测熔断 503。诊断首次完成得到已提交的 PENDING，数据库中保留十条事实和一条待恢复任务。
3. 恢复同端口的 Profile。先观察 Worker 自动置 DONE，再读取五主题画像，核对 checkpoint、计划和 Learning revision。最后重放完成请求，核对十条事实、一条任务和 revision 均保持一致。只有全部判据满足才在脚本打印的临时目录写入 `evidence.json`。

## 2026-12-02 证据

| 环境 | 已观察结果 |
| --- | --- |
| Gateway / Learning 定向测试 | 两项 JUnit 测试通过。真实 Sentinel Core 规则配合模拟 WebFlux 请求及 RestClient 响应，覆盖 429、非目录放行、连续 GET 404、POST 404 和非法响应触发熔断、打开时无 HTTP 调用、已提交完成请求的恢复异常、半开失败再打开以及业务 404 探测恢复。[Gateway 测试](../../gateway-service/src/test/java/com/rentwise/gateway/CityDirectoryLimitTest.java) · [Learning 测试](../../learning-service/src/test/java/com/rentwise/profile/service/ProfileCircuitTest.java) |
| 独立打包及数据库预检 | 四个 Boot JAR 打包成功。隔离库检查时无既有连接或待领取任务，原一条 DONE 任务保留。 |
| 一次本机服务启动尝试 | 临时目录 `rentwise-backend06-602zglyo`。三个 Servlet 服务曾通过 TCP 端口探测，但其日志也出现 Java loopback 错误。Gateway 在 Netty 创建 selector 时报告 `Unable to establish loopback connection / Invalid argument: connect`，未进入 HTTP 探针。四个端口随后均无监听，未创建本轮测试账号，未生成通过证据。启动器已改为核对本次启动日志与监听状态，遇到该错误直接退出。 |
| 后续本机实测 | `rentwise-backend06-7utziwua/evidence.json` 为 `passed`，SHA-256 为 `e4d3f404baa20cb1ffc27714e4103838bddebba56d0526e8bc791fc0ff6c1ff1`。目录 200→429→200，连续三次未初始化画像均为 404。Profile 停机后画像读取 502→502→503，诊断完成请求返回 503，事实已提交，状态 PENDING。恢复后 Outbox 为 DONE，十条答案、一条任务，revision、checkpoint 与计划版本均为 10，原完成请求重放为 SYNCED。 |
| 退出条件 | 上述真实结果满足 Backend 06 本地专项退出条件。该次使用固定下游地址，联合 Discovery、Config 与追踪的验收另见[四服务运行说明](../../README.md#6-本地运行)。 |
