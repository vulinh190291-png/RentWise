# Backend 04 · Gateway 入口鉴权与 Nacos Config

> Version: 1.1
> Status: Implemented
> Implementation: Verified（Backend 04 本地阶段验收完成）
> Baseline: feat/backend-04-security-config，实现提交 4ae6147，基于 PR #24 合并点 b3b4de9
> Owner: RentWise 项目维护者
> Updated: 2026-12-01
> Source: Gateway 与 Learning 的实际源码、父 POM、Gateway 定向测试、首次启动记录、维护者提供的实际 HTTP 结果及同组 Nacos 日志与清理复核

## 请求边界

| Gateway 请求 | 行为 |
| --- | --- |
| POST `/api/auth/register`、`/api/auth/login` | 公开。Learning 校验表单及登录凭据。 |
| GET `/api/content/cities`、`/api/content/cities/{slug}`、`/api/content/compare` | 公开。slug 采用小写字母、数字及分隔用连字符。公开入口剥离 Authorization，允许持过期会话的用户浏览或重新登录。 |
| 其余 `/api/**` | 转发前要求单个 Bearer JWT，固定 HS256，校验签名、有效期、正整数 subject、用户名及 Learning 可签发的角色。缺失或无效返回 401、Bearer challenge 和原有 JSON 错误形状。 |
| `/internal/**`、`/api/internal/**` | 普通请求在入口返回 404。服务间继续直连，控制器自行验证内部密钥。Swagger 仍仅在 Learning 侧提供。 |
| CORS | 在 Gateway 校验具体 Origin。默认允许 localhost 和 127.0.0.1 的 5173 端口，可用逗号分隔的 `CORS_ALLOWED_ORIGINS` 覆盖。允许 GET、POST 及 Authorization、Content-Type、Accept。合法跨域预检先于 JWT 处理，失败返回 403。 |

Gateway 与 Learning 从外部环境读取同一 `JWT_SECRET`（至少 32 个 UTF-8 字节）。Gateway 保留受保护请求的已验证 Bearer，清除客户端传入的 `X-*` 与 `Remote-User` 头。Learning 独立解析令牌，沿用原有授权及所属用户检查。训练 requestId 仍在请求体。部署时应限制下游端口的网络可达性。[Gateway 实现](../../gateway-service/src/main/java/com/rentwise/gateway/GatewayAccessFilter.java) · [Learning 安全配置](../../learning-service/src/main/java/com/rentwise/security/SecurityConfig.java)

## 一项可刷新的业务配置

公开的八城目录更新频率低。仅对城市目录 GET 的 200 响应设置浏览器私有缓存时长，保留上游已有 Cache-Control，并跳过带 Set-Cookie 的响应。该设置不缓存用户信息、学习数据或错误响应。客户端已经收到的响应仍遵循当时的缓存时长。

| 模式 | 使用方式 |
| --- | --- |
| 本地默认 | `NACOS_CONFIG_ENABLED=false`，使用 `CITY_DIRECTORY_CACHE_SECONDS`（默认 0）。Discovery 可按 Backend 01 独立启用。 |
| 配置中心 | Gateway 设置 `NACOS_CONFIG_ENABLED=true`，复用 `NACOS_SERVER_ADDR` 与 `NACOS_NAMESPACE`；`NACOS_CONFIG_GROUP` 默认取 `NACOS_GROUP`。Data ID 为 `city-directory-cache-seconds`，文本内容为 0–3600 的一个整数，例如 `37`。访问凭据由 `NACOS_CONFIG_USERNAME` / `NACOS_CONFIG_PASSWORD` 外部注入。 |
| 更新与回退 | 首次读取并订阅，更新在同一 JVM 生效。删除配置恢复本地值。运行中收到非法值保留上次有效值。首次配置非法或客户端初始化报错则启动失败，显式回到本地模式需要调整开关并重启。 |

父工程 Alibaba BOM 2025.0.0.0 管理 Nacos Java SDK 3.0.3。Gateway 使用 ConfigService 的 `getConfigAndSignListener` 只订阅一个标量，配置文本不进入 Spring Environment，避免远程配置覆盖 JWT、路由或内部密钥。实例关闭时移除监听并关闭客户端。其余服务沿用现有配置。[订阅实现](../../gateway-service/src/main/java/com/rentwise/gateway/DirectoryConfigSubscription.java) · [Nacos 官方 SDK 说明](https://nacos.io/en/docs/latest/manual/user/java-sdk/usage/)

## 本地验收记录

| 项目 | 2026-12-01 结果 |
| --- | --- |
| 自动化 | 6 项通过，0 失败、0 跳过。WebFlux 测试覆盖公开方法和路径、合法及缺失/过期/错签/格式非法/缺 exp 的 JWT、伪造头剥离、内部路径、预检和拒绝来源。回调测试覆盖配置更新、拒绝越界、删除回退及缓存响应范围。回调测试使用本地对象。 |
| 构建 | Java 17，Maven 离线编译与测试通过。工作目录重打包时遇到文件占用。独立目录用相同源码成功生成可执行 JAR，SHA-256 为 `4a92c1c16ceed99d800add7ae6db7ad2dd8fc375640600f9f1a2c7b6f1671dfe`。 |
| 首次启动（历史） | 现有 Learning 8282 匿名访问 me 返回 401，Content 8084 城市目录返回 200，Nacos 8848/9848 TCP 可达。临时 Gateway 8480 尝试启动一次；Nacos gRPC 客户端创建 selector 时出现 `Unable to establish loopback connection / Invalid argument: connect`，订阅初始化报告 `Client not connected, current status:STARTING` 并退出。 |
| 人工真实鉴权 | 专用账号注册、登录、合法 JWT 访问 me 均为 200。缺失及非法 JWT 返回 401，内部接口 404，OPTIONS 预检 200。过期 JWT 的证据来自上列自动化用例。 |
| 人工真实刷新 | Gateway PID 16180 持续运行，公开目录保留八城，Cache-Control 的 max-age 从 0 变为 37。本地真实鉴权与无重启刷新两项退出条件均已满足。 |

### 临时配置与进程清理

核对对象为 public 命名空间、`RENTWISE_B04_2bd28ef2cf76` 分组的 `city-directory-cache-seconds`。以下均为 2026-12-01 本机时间，依据 Nacos 访问日志、config-client-request.log 和 config-dump.log。

| 时间 | 对应操作与可见结果 |
| --- | --- |
| 22:31:56.003 | DELETE 返回 200，服务端记录删除成功。 |
| 22:31:56.032 | 删除后第一次 GET 返回 200，读取到旧值 37；第 87 行要求这次 GET 立即返回 404，触发复合断言。 |
| 22:31:56.096–.097 | Nacos 先后移除磁盘缓存与 JVM 缓存。 |
| 22:33:04 | 定向 GET 返回 404，正文为 `config data not exist`。PID 16180 已退出，8480 无监听，检查时仅余 TIME_WAIT 连接。 |

验收脚本现在仅在值仍为 37 时发送一次 DELETE。收到成功确认后限时轮询同一项，读到旧值时等待，读到明确的配置缺失响应时结束。异常响应、值变化或到期均报错。7 个清理夹具通过，覆盖延迟可见、已删除、删除前后值变化、删除被拒、无关 404 及超时。另以只读方式运行修订后的清理函数，对原分组一次 GET 即确认已删除。此次收尾没有重放业务请求或重新发布配置。

### 已完成验收的复现入口

保持 Learning 8282、Content 8084 和本机 Nacos 运行，在已继承 Learning 同一 JWT_SECRET 的本机 PowerShell，从仓库根目录执行以下命令。此处使用独立打包的 Backend 04 产物。其他工作区可传入其本地独立构建的可执行 JAR。

```powershell
python gateway-service/src/test/python/backend04_live.py gateway-service/target/backend04-acceptance/gateway.jar
```

[验收脚本](../../gateway-service/src/test/python/backend04_live.py)仅监听 127.0.0.1:8480，以 Spring SimpleDiscoveryClient 指向两个真实下游，单独接入真实 Nacos Config。它创建一个专用账号，验证登录后 me 的身份、拒绝请求和 CORS，随后向随机独立组发布 37，核对同一 PID、相同八城和缓存头从 0 变为 37。结束时释放临时 Gateway、清除本次配置，保留测试账号。凭据只在进程内使用。脚本适配本轮本机可用的 Nacos v1 配置 API。记录验收时仅保留脱敏状态码与刷新结果。

**既有 Gateway 的重启路径。** 8280 在本轮检查时仍返回 401。原默认 target 路径因运行中被占用，重打包留下薄 JAR，原子还原也被拒绝。已从 b3b4de9 独立重建旧版本到 `gateway-service/target/backend03-restart/gateway.jar`，SHA-256 与 Backend 03 原始记录完全一致（`f1853448ee65436e873f8bf0f44d6e617cbe84700ffd3647bd4d5079b384f1bd`）。下次有计划地重启旧 8280 时，原启动参数中的 JAR 路径改为这个旧包即可。两份独立 JAR 都是本地构建产物。
