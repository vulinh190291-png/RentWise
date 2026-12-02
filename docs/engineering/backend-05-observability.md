# Backend 05 · SkyWalking 本地分布式追踪

> Version: 1.2
> Status: Implemented
> Implementation: Verified（本机四服务真实追踪验收完成）
> Baseline: feat/backend-05-observability，验收基线 a22df55，继承 203df5f / PR #25
> Owner: RentWise 项目维护者
> Updated: 2026-12-02
> Source: 四模块可执行 JAR、Learning 请求工厂、Apache 发行包及版本文档、本机启动日志、定向夹具及 2026-12-02 人工运行的脱敏 evidence.json

## 版本与传播点

| 组件 | 本轮选择及依据 |
| --- | --- |
| OAP / UI | Apache SkyWalking APM 10.1.0，支持 Java 17，发行包自带 H2 内存存储和官方 UI。仅使用本地单节点；退出即释放内存追踪数据。[官方部署说明](https://skywalking.apache.org/docs/main/v10.1.0/en/setup/backend/backend-setup/) |
| Java Agent | 9.6.0。项目 JAR 内实际版本为 Boot 3.5.16、Spring Web 6.2.19、Gateway 4.3.0、Reactor Netty HTTP 1.2.18、Tomcat 10.1.55。该版 Agent 支持 Gateway 至 4.3.x、Tomcat 10 和 JRE HttpURLConnection。[官方支持矩阵](https://skywalking.apache.org/docs/skywalking-java/v9.6.0/en/setup/service-agent/java-agent/supported-list/) |
| Gateway | 专用进程只挂载 `apm-spring-cloud-gateway-4.x-plugin`，负责响应式入口、上下文延续与 HTTP 出站。公开城市请求到 Content，带 JWT 的画像请求到 Learning。[Gateway 插件说明](https://skywalking.apache.org/docs/skywalking-java/v9.6.0/en/setup/service-agent/java-agent/agent-optional-plugins/spring-gateway/) |
| Learning / Profile / Content | 三者使用 `tomcat-10x-plugin` 接收入站上下文。Learning 的 RestClient 显式使用 `SimpleClientHttpRequestFactory`。其底层 HTTP 出站由 `apm-jdk-http-plugin` 探测，Java 17 加 `--add-exports=java.base/sun.net.www=ALL-UNNAMED`。Spring RestTemplate 插件不能作为 RestClient 已传播的依据。[实际请求工厂](../../learning-service/src/main/java/com/rentwise/profile/service/ProfileClientConfiguration.java) · [官方 bootstrap 插件说明](https://skywalking.apache.org/docs/skywalking-java/v9.6.0/en/setup/service-agent/java-agent/bootstrap-plugins/) |

Agent 只由本地启动器通过 `-javaagent` 附加。原 Maven、JAR 和 Nacos 启动入口继续按 Backend 01–04 契约运行。脚本保留 Gateway 的 `lb://` 路由，以本地静态实例表指向验收端口；Learning 使用既有 fixed 模式访问 Profile。此处的追踪验收不涵盖 Nacos 服务发现性能。

## 本机运行

在仓库根目录、继承本机 MySQL 环境变量的终端执行：

```powershell
python -B tools/backend05/local.py
```

[启动脚本](../../tools/backend05/local.py)默认使用系统临时目录下已准备的 `rentwise-backend05-kit`。OAP 的回环端口为 11800（Agent gRPC）与 12800（GraphQL），UI 为 18080。启动器直接提供官方 UI JAR 的静态资源，并将同源 GraphQL 请求转到固定 OAP 地址，以便 UI 只监听回环。四个新实例依次使用 Profile 8583、Content 8584、Learning 8582、Gateway 8580；端口冲突时停止。验收完成或异常退出时只回收本次子进程。需要留在 UI 中查看时加 `--keep`，验收通过后按 Enter 结束。

在其他工作区复用时，使用 `--kit <目录>`。将官方 APM 10.1.0 与 Java Agent 9.6.0 的发行包核对 SHA-512 后解包为该目录下的 `apache-skywalking-apm-bin/` 和 `skywalking-agent/`。将当前基线四个可执行 Boot JAR 放入 `jars/{gateway,learning,profile,content}.jar`；也可指定 `B05_GATEWAY_JAR`、`B05_LEARNING_JAR`、`B05_PROFILE_JAR`、`B05_CONTENT_JAR`。无暂存包时从对应模块 target 读取。打包时应选独立构建目录，保留 Backend 04 已记录的旧 Gateway 运行路径。[Apache 发行与校验文件](https://skywalking.apache.org/downloads/)

MySQL 需提供已有本机三库，学习库已迁移 V003，内容库已导入八城。凭据来自 `DB_PASSWORD`、`PROFILE_DB_PASSWORD` 和 `CONTENT_DB_PASSWORD`；Content 与 Learning 配置同一 MySQL 用户时可复用该用户密码。仅向各子进程传入所需值。临时 JWT 签名密钥与内部密钥为本次运行随机生成。JPA 使用 validate，SQL 初始化和 Learning Worker 关闭。探针创建并保留一个新的专用账号，仅使用注册、登录、目录和画像接口。

## 数据最小化与验收判据

每个角色使用独立 Agent 目录和明确的插件清单。禁用 profiling、span 日志、HTTP 参数、请求头和 SQL 绑定值采集，未挂载 JDBC、日志上报、消息或方法参数插件。异常定位依靠调用引用、服务名、HTTP 状态、错误标记和耗时。验收请求仅将凭据放在相应请求头或 JSON 中，URL 只使用固定业务路径；路径和 URL 本身属于可观测元数据。[Agent 配置表](https://skywalking.apache.org/docs/skywalking-java/v9.6.0/en/setup/service-agent/java-agent/configurations/)

[精简验收脚本](../../tools/backend05/verify.py)等待四个本次实例在 OAP 出现，然后各执行业务请求一次。后续轮询仅查询 OAP。退出条件如下。

| 检查 | 要求取得的真实证据 |
| --- | --- |
| 正常跨服务调用 | Gateway → Content 的城市目录返回 200 及八城，Content Entry span 带 200；同 trace 下能从该 Entry 沿实际父引用回到这次 Gateway 请求。 |
| 下游异常定位及 RestClient | 新账号 GET 画像返回既有未初始化业务 404。要求同一 trace 中存在 Gateway → Learning → Profile 两个跨进程引用，Profile Entry 带 404。每个引用必须指向调用方实际 Exit 的 segmentId 和 spanId，并能沿父 span 或跨线程引用还原到本次 Gateway Entry。记录 Learning 出站组件。该样例验证业务异常来源，未覆盖下游宕机或超时。 |
| 拓扑与耗时 | 独立查询 OAP 的真实服务节点及三条有向调用边。分别记录客户端请求耗时、Gateway Entry 和下游 Entry 的时长，单位为毫秒。三者不相加。 |
| 敏感数据 | 在内存核对本次 trace 的标签和日志，含实际测试令牌、密码、内部密钥、用户名、违规采集字段或 span 日志即失败。输出只保留白名单摘要。成功要求注册、登录和两条探针的样本均已观测。 |

`evidence.json` 保存在脚本打印的本次临时目录。HTTP 通过后先记录 pending；只有链路、拓扑和隐私检查均满足才写 passed。摘要保留 traceId、跨进程父子标识、服务、状态及测量值。独立 trace、孤立 span 或仅有一张服务拓扑图均不足以证明 RestClient 传播。

## 2026-12-01 本地证据

| 项目 | 结果与边界 |
| --- | --- |
| 发行包 | 已核对 Apache SHA-512。APM 10.1.0 为 `1cacbfc0aaac04dc7437ab782573aa72290d07765836183e3d7e30be7b3163608c6b4b4539892412a0b4467e9ccaed378074b8bd9bd8e70ee127ac390b593a2d`；Agent 9.6.0 为 `64346286924aafcbd5e44358e4fd720a52900192bc5a32846283feee728aad90454ac8574683599b7fe4d59d587a4c1ae58744ed01028d5010847b1277906afa`。 |
| 独立检查 | 四角色插件文件与 Java 17 参数核对通过。官方 UI 首页与 JavaScript 资源实际 GET 均为 200。已核对发行包内 GraphQL schema。7 项判定夹具通过，含三段式传播、异步父引用、分裂 trace、同 trace 孤立 span、错实例、错误引用类型及脱敏。 |
| 真实启动 | 22:56 本机尝试一次。OAP 在 Netty 创建 selector 时失败，异常链为 `failed to create a child event loop → Unable to establish loopback connection → Invalid argument: connect`。原始启动证据位于本机临时目录 `rentwise-backend05-l_7hl60g/skywalking-oap-server.log`，其中 OAP 时间为 UTC。 |
| 待补验 | 本次启动在创建四个业务进程和测试账号之前退出。尚无真实拓扑、traceId、请求耗时、下游异常归属或实际追踪数据的隐私检查结论。此为当次运行的记录，最终结论见下方 2026-12-02 验收。 |

### 2026-12-01 人工启动后的注册阻塞

人工运行 `5ef811e` 时，OAP 与四服务均成功监听。原始日志位于本机临时目录 `rentwise-backend05-1zx85ejt`。四份 JVM 启动日志均记录加载本角色的 Agent JAR、配置文件及对应插件；Learning 加载了 JDK HTTP 插件。进程已退出，无法追溯操作系统当时的完整命令行。OAP 记录 gRPC 地址为 `127.0.0.1:11800`。四份配置中的服务名与验收脚本一致，共用本轮实例名 `b05-a92fb33bcb38`。

| 日志证据 | Gateway | Learning（training-service） | Profile | Content |
| --- | ---: | ---: | ---: | ---: |
| 管理客户端记录 CONNECTED 的次数 | 20 | 23 | 26 | 24 |
| Agent ERROR 行数 | 0 | 0 | 0 | 0 |

**根因。** 启动器将 `collector.properties_report_period_factor` 设为 1。Agent 9.6.0 的 `ServiceManagementClient.run()` 每个周期在属性上报和心跳之间二选一，因子为 1 时每次都上报属性。核对 OAP 10.1.0 的 `ManagementServiceHandler`，属性上报只生成 `ServiceInstanceUpdate`，心跳才额外生成供服务目录使用的 `ServiceMeta`。因此即使四个管理客户端持续连通，业务探针执行前仍缺少服务注册所需的心跳。

**查询证据与边界。** 原脚本先查 GENERAL 层服务，再用返回的 serviceId 查实例，精确匹配本轮实例名。OAP JVM 使用 UTC，实例查询窗口从探针开始前一分钟到查询时刻后一分钟。人工运行的异常证明四项匹配均未通过，旧脚本没有保存逐项 GraphQL 响应，OAP 退出后 H2 内存数据已释放，无法还原当时返回的行数。已核对四个业务 PID 全部退出，本轮进程命令行匹配数为零，七个验收端口均无监听。

**修复与定向验证。** 属性上报因子恢复为发行包默认值 10，心跳仍为 5 秒，注册截止仍为 90 秒。使用真实 Agent JAR 的管理客户端、内存 gRPC 调用夹具分别执行十个周期，旧设置得到属性上报 10 次、心跳 0 次，新设置得到属性上报 1 次、心跳 9 次。四角色生成配置均通过检查。注册门槛现在输出逐服务匹配数；定向查询夹具验证四个精确匹配可放行，缺失服务和旧实例仍会阻塞。

修复后尝试单独启动 OAP 做真实 GraphQL 对照，执行环境在创建 selector 时出现 Java loopback 错误，尚未取得新的注册响应。后续人工终端运行已通过，证据如下。

## 2026-12-02 本地阶段验收完成

人工在本机运行基线 `a22df55`。脱敏报告 `rentwise-backend05-pusww7f6/evidence.json` 的状态为 `passed`，原文件 SHA-256 为 `77776bd7357ec52e8a7ae1d176ae70bedde25003d6853aab1883631d97c7aa9a`。本次归档仅核对已有报告和退出状态。

OAP 的 GENERAL 层注册检查在发起业务请求前已通过。Gateway、Learning（注册名 `training-service`）、Profile、Content 均匹配本轮实例标识 `b05-a430f7c37bc2`。报告保留了实例标识和通过结果，逐服务匹配计数仅输出到当时的终端。OAP 拓扑查询同时得到下表中三条有向调用边。

| 真实请求及结果 | Trace ID | 客户端 | Gateway 入站 | 最下游入站 |
| --- | --- | ---: | ---: | --- |
| `GET /api/content/cities`，八城目录 200 | `34d04ae44ed248e588c2ca495ce922d1.39.17961820499370001` | 420.8 ms | 406 ms | Content 363 ms，HTTP 200，错误标记 false |
| `GET /api/profile/me`，新账号尚无画像 404 | `34d04ae44ed248e588c2ca495ce922d1.42.17961820504110001` | 384.7 ms | 316 ms | Profile 202 ms，HTTP 404，错误标记 true |

每列耗时均为该次请求在对应位置的观测值。以下保留同一请求内已匹配的跨进程父子引用，格式为 `segmentId / spanId`。

| 请求 | OAP 拓扑边 | 出站组件 | 调用方 Exit | 下游 Entry |
| --- | --- | --- | --- | --- |
| 城市目录 | Gateway → Content | `spring-cloud-gateway` | `34d04ae44ed248e588c2ca495ce922d1.39.17961820499500022 / 1` | `be0c742509f34363acb06ed410250238.43.17961820499750000 / 0` |
| 未初始化画像 | Gateway → Learning | `spring-cloud-gateway` | `34d04ae44ed248e588c2ca495ce922d1.42.17961820504120022 / 1` | `d6525563f9fa471db80c878aac8cecbf.47.17961820504130000 / 0` |
| 未初始化画像 | Learning → Profile | `JdkHttp` | `d6525563f9fa471db80c878aac8cecbf.47.17961820504130000 / 1` | `d7563d68bab540ab8a87386c98fbabfd.46.17961820505130000 / 0` |

画像 trace 在同一 Learning segment 内由入站 span 0 延续到 RestClient 出站 span 1，随后到达返回 404 的 Profile。客户端也收到预期的未初始化业务状态。本次异常定位覆盖该业务 404，部署范围为本地单节点 OAP、fixed 模式的 Learning → Profile。

**隐私与清理。** `privacyChecked` 包含 `register`、`login`、`cities`、`uninitialized_profile`。这些样本的 span 中未检出本次检测的 JWT、签名密钥、内部密钥、密码、测试用户名、禁采标签或 span 日志。清理核对显示，四个业务 PID 均已退出，匹配本轮运行目录或启动器的 Java/Python 进程为 0，8580、8582、8583、8584、11800、12800、18080 七个端口的监听数为 0。
