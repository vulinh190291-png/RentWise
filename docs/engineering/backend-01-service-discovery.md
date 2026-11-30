# Backend 01：服务通信标准化

> Version: 1.0
> Status: Approved（本轮用户授权范围）
> Implementation: Partial（源码与夹具已实现；新构建真实Nacos/MySQL联调受环境阻塞）
> Baseline: feat/backend-01-service-discovery / b1fc3dd
> Project: RentWise v0.4
> Updated: 2026-11-30
> Source: 用户Backend 01任务、b1fc3dd只读技术审计、当前四模块源码

## 技术设计及实施步骤

保持四模块注册名。统一Nacos地址、开关、命名空间、分组、注册地址；默认关闭发现，保留本机固定URL模式。Profile默认仅监听loopback，可显式覆盖监听地址与端口用于本机多实例测试。

Learning远程画像客户端以`fixed`/`discovery`显式选择；fixed保持PROFILE_SERVICE_URL，discovery以profile-service为逻辑服务名，经Spring Cloud LoadBalancer调用。失败不自动切回固定地址，不增加HTTP重试；既有Outbox继续负责同步补偿。连接/读取超时默认2000/5000ms，必须为正数。超时504，其余上游连接/HTTP异常502；GET缺失画像404和POST失败502保持原契约。

不调整事务、答题规则、幂等、Outbox、认证、前端或Backend 02/03一致性边界。

- [x] 超时契约先观察到预期504/实际502；补齐发现、固定地址、无实例、内部头和HTTP夹具测试。
- [x] 提取专用RestClient配置，接入LoadBalancer并设置超时。
- [x] 统一四模块Discovery配置，保留fixed默认及remote-enabled=false本地画像模式。
- [x] 完成后端测试与打包；真实新进程启动阻塞另列，不宣称真实新链路通过。
- [x] 更新现行Roadmap/维护规则/架构/API入口，不建立平行产品路线。

## 实际调用链与配置

```text
Gateway /api/** --lb://training-service--> Learning
  fixed（默认）：RestClient --> PROFILE_SERVICE_URL
  discovery：@LoadBalanced RestClient.Builder --> Nacos Discovery实例列表
             --> Spring Cloud LoadBalancer --> profile-service实例
Profile /internal/profiles/{userId} [GET]
Profile /internal/profiles/{userId}/sync [POST]
```

四模块注册名仍为gateway-service、training-service、profile-service、content-service。不把模块learning-service改名。Gateway路由顺序不变，/api/content/**优先到Content。

| 环境变量 | 默认值 | 用途 |
| --- | --- | --- |
| NACOS_ENABLED | false | 四模块Discovery开关；开启发现模式需确保服务实例可发现 |
| NACOS_SERVER_ADDR | 127.0.0.1:8848 | 四模块同一注册中心；不是Config中心接入 |
| NACOS_NAMESPACE | 空（public） | 使用命名空间ID；四模块需一致 |
| NACOS_GROUP | DEFAULT_GROUP | 隔离部署/验收组；通信双方需一致 |
| NACOS_DISCOVERY_IP | 127.0.0.1 | 默认本机；跨主机部署必须显式设置可达地址 |
| PROFILE_REMOTE_ENABLED | true | false保留原同进程画像实现，不创建远程客户端 |
| PROFILE_CLIENT_MODE | fixed | 仅fixed/discovery；非法值启动失败，不自动选择或失败回退 |
| PROFILE_SERVICE_URL | http://127.0.0.1:8083 | 仅fixed使用；HTTP(S)，不得含凭据、查询或fragment |
| PROFILE_SERVICE_ID | profile-service | 仅discovery使用；不填写URL或IP |
| PROFILE_CONNECT_TIMEOUT_MS | 2000 | 正整数毫秒；TCP建立连接超时 |
| PROFILE_READ_TIMEOUT_MS | 5000 | 正整数毫秒；读取响应等待超时 |
| PROFILE_PORT | 8083 | Profile实例端口；原SERVER_PORT覆盖方式仍可使用 |
| PROFILE_BIND_ADDRESS | 127.0.0.1 | 默认仅本机；跨主机需另行配置与网络安全审核 |

INTERNAL_API_KEY继续只从环境配置注入，服务端常量时间比较校验不变。发现与fixed都使用同一内部头、请求路径和DTO。未启用HTTP层自动重试；原Outbox/事务/幂等保持不变。

专用请求工厂禁止所有自动重定向，3xx明确转为502，避免X-Internal-Key跟随跳转到其他目标。测试只用test-only-key；真实密钥不进入报告、源码或提交。

| 边界 | 对外表现 |
| --- | --- |
| GET画像404 | 保留404及原消息；未初始化与部分缺失仍共用该状态 |
| 无实例、连接拒绝、DNS/其他通信失败 | 502，无固定URL隐式回退 |
| Socket/HTTP连接或读取超时 | 504，消息不含URL/密钥 |
| 上游401/403/409/5xx、POST同步404、无效响应 | 保留502，不伪造成功或默认画像；上游HTTP504也仍按上游HTTP错误映射502 |
| 3xx重定向 | 502，不访问Location目标 |

这里的2s/5s是连接/读取阶段的超时，不是包含Nacos发现耗时、全部请求/多次画像读取的全链路deadline。无熔断、自动固定地址回退或新的同步补偿机制。Backend 02/03中的重放、任务竞争、快照版本及部分画像区分均未在此修改。

## 2026-11-30验证记录

| 检查 | 结果及证据边界 |
| --- | --- |
| 超时契约TDD | 首次9项画像测试中新增项失败：期望504、实际502；修改后通过 |
| 客户端测试 | 真实Spring Cloud LoadBalancer + SimpleDiscovery静态实例 + 本机阻塞Socket HTTP夹具；验证两实例轮询、fixed、内部头、POST同步、无实例不回退、连接拒绝、慢响应、配置校验。不是Nacos/MySQL联调 |
| 重定向安全TDD | 首次跨端口302被跟随并返回成功；禁用自动跳转后要求502且第二目标访问为0。详见最终测试记录 |
| 原有学习回归 | H2/本地画像测试与MockRestServiceServer契约测试；不能证明真实跨服务Outbox恢复 |
| 四模块构建 | 四模块package成功；首次离线package在55项Learning测试通过后因缺少jar插件传递依赖失败，允许下载既有插件依赖后打包成功，未新增POM依赖 |
| 其余模块测试 | Profile/Gateway编译成功但没有测试用例；Content现有ComparisonTest 1项通过 |
| 现有真实环境，只读 | Nacos返回四服务8080/8082/8083/8084均healthy/enabled；使用内存中的原内部密钥读取既有专用用户10画像200、5主题。未查询数据库，未新增账号或学习记录 |
| 新构建真实启动 | 新Profile jar尝试8183、独立组RENTWISE_BACKEND01、ddl-auto=validate；Tomcat启动失败：Unable to establish loopback connection → SocketException: Invalid argument: connect。进程已退出，8183未监听，无新注册成功证据 |
| 环境诊断 | JDK HttpServer夹具也在Selector/Pipe初始化处同样失败，单次IPv4进程对照未解决；改用阻塞Socket夹具后客户端测试可运行。未修改JDK、系统环境或生产服务器实现；系统根因仍未确认 |

本机环境为Windows 11、Java 17.0.20.1。现有服务成功不代表Codex启动的新构建可运行。本轮不关闭或重启用户现有服务，不将已有注册实例算作新配置验收通过。

最终结果：Learning **56项通过、0失败/错误/跳过**（包含客户端7项及画像契约9项，不重复相加）；Content **1项通过**。Profile/Gateway没有测试用例。最终Learning重新package通过，其余模块四模块打包及定向检查通过。独立只读代码审查发现并关闭重定向密钥边界问题，复核未发现新的本轮阻断项。

变更共15个文件：四模块application.yml；ProfileClientConfiguration与RemoteProfileFacade；两份画像客户端测试；本规格、AGENTS、根README、docs导航、Roadmap、当前架构和API入口。未改变POM依赖、SQL、前端、事务/Outbox及学习规则。文档相对文件链接、git diff --check及当前环境秘密值匹配扫描通过；扫描不是完整生产安全审计。

脱敏证据保存在外层`04_版本交付/Backend-01/2026-11-30/validation-summary.json`，只含测试计数、环境只读状态、失败原因及文件范围；不含密码、内部密钥、JWT或Cookie。原始本机测试日志保留在`05_临时文件/backend01-*.log`，不纳入Git。本轮仅本地提交，不推送。

### 最少人工真实验收步骤

1. 在本机终端使用当前分支新构建；保留已有DB_PASSWORD、PROFILE_DB_PASSWORD、JWT_SECRET、INTERNAL_API_KEY，不粘贴进聊天或命令参数。仅设置进程级NACOS_ENABLED=true、NACOS_GROUP=RENTWISE_BACKEND01，以及SPRING_JPA_HIBERNATE_DDL_AUTO=validate。命名空间与注册IP保持本机一致。
2. 在两个终端分别启动Profile（同一组、同一专用画像库和内部密钥）：
   `java -jar profile-service/target/profile-service-0.4.0-SNAPSHOT.jar --server.port=8183`
   和同命令`--server.port=8186`。可在专用验收目录启用Tomcat accesslog，pattern仅用`%p %m %U %s`，不记录请求头、Cookie或Token。核对Nacos同组profile-service有两个健康实例。
3. 第三终端设置PROFILE_CLIENT_MODE=discovery、SERVER_PORT=8182，再运行`java -jar learning-service/target/learning-service-0.4.0-SNAPSHOT.jar`。第四终端运行Gateway jar并指定`--server.port=8180`，保持同一Nacos组。不要把专用组实例混入当前DEFAULT_GROUP。
4. 使用专用测试账号，通过8180完成登录、未诊断404、诊断/画像200、训练及测评；API载荷复用[当前API](api-v0.4.md)。重复读取画像，在8183/8186安全accesslog中核对两实例均接收请求。随后仅停止这两个临时Profile，等待发现列表更新，再检查Learning画像502；恢复后检查200。**不得停止现有8083或清理用户记录。**
5. fixed兼容验证：仅重启临时Learning，PROFILE_CLIENT_MODE=fixed、PROFILE_SERVICE_URL=http://127.0.0.1:8183；确认真实画像读取。慢响应已由HTTP夹具验证，真实Profile慢响应未验证；不通过修改真实库/服务制造故障。验证结束仅停止自行启动的临时进程。

若还需复核Content/Gateway本轮注册配置，另以同组启动Content 8184（CONTENT_PORT=8184及本机CONTENT_DB_PASSWORD）；经8180查询/api/content/cities。当前进程没有CONTENT_DB_PASSWORD，未猜测或复用其他密码。

## 遗留与验收结论

源代码可本地提交，但**Backend 01真实新构建验收未完成**：实际Nacos服务名调用、多Profile实例业务读写及新Gateway完整学习链路需按上述步骤补验。没有新增服务、前端、数据库迁移或中间件；生产网络、注册权限、密钥管理不因本地夹具通过而完成。

## 来源

- [Spring Cloud Commons RestClient与LoadBalancer](https://docs.spring.io/spring-cloud-commons/reference/spring-cloud-commons/common-abstractions.html)
- [Spring Framework 6.2请求工厂超时API](https://docs.spring.io/spring-framework/docs/6.2.1/javadoc-api/org/springframework/http/client/SimpleClientHttpRequestFactory.html)
- [唯一路线](../product/roadmap.md) · [当前架构](../architecture/current/v0.4.md)
