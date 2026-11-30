# Backend 01：服务通信标准化

> Version: 1.1（本地阶段验收收尾）
> Status: Implemented（用户确认结束Backend 01本地阶段）
> Implementation: Verified（限本地阶段：真实正常链路、双实例、读请求故障恢复、fixed及discovery恢复；不包含真实慢响应与生产验收）
> Baseline: feat/backend-01-service-discovery / 7795abc（实现；基于b1fc3dd）
> Project: RentWise v0.4
> Updated: 2026-11-30
> Source: 用户Backend 01任务及本地阶段收尾授权、7795abc实现、2026-11-30真实HTTP/脱敏访问日志与既有夹具证据（分别标注）

## 本地阶段交付结论

**Backend 01本地阶段验收完成。** 正常学习闭环、Nacos同组发现、双实例选择、单实例剩余服务、无实例502、恢复后画像一致、fixed定向调用与恢复discovery均有下文真实证据。用户14完成真实诊断/训练/测评；用户15仅完成诊断并复用于协同读请求检查。保持四模块、服务注册名、API/内部密钥、事务及Outbox边界，不把这些读请求结果扩展为一致性专项通过。

本次收尾只核对文档、链接、Git差异及秘密值风险，不重新运行应用、接口、构建或测试，不启停服务，不清理数据库测试账号。历史失败与脚本中断记录完整保留；本地阶段完成不等于合并、发布或生产就绪。

| 保留待办 | 已有证据与未覆盖范围 |
| --- | --- |
| 真实慢响应 | Socket HTTP夹具超时与504契约通过；真实Profile慢响应/连接超时故障注入未验证，不升级为真实运行证据 |
| 生产环境 | 部署网络、Nacos权限与可达性、密钥管理、负载/稳定性、备份恢复等另行验收；本机临时组不代表生产可用 |
| Backend 02/03一致性专项 | Outbox积压恢复、任务竞争、提交重放、快照版本并发及部分画像缺失等仍待专项设计和验收；不自动批准实施 |

### 临时认证上下文清理

本次仅清理本轮创建的Windows DPAPI加密临时会话文件，并重置持有密码/JWT的测试JavaScript运行上下文；不修改服务环境变量、密钥或数据库账号。脱敏证据和测试账号13/14/15及学习记录继续保留。清理实核记录见外层协同证据目录`auth-context-cleanup.json`，记录文件不存在与运行上下文重置结果，不含凭据。此项不宣称磁盘取证级擦除，也不通过改认证规则撤销服务器端JWT。

## 技术设计及实施步骤

保持四模块注册名。统一Nacos地址、开关、命名空间、分组、注册地址；默认关闭发现，保留本机固定URL模式。Profile默认仅监听loopback，可显式覆盖监听地址与端口用于本机多实例测试。

Learning远程画像客户端以`fixed`/`discovery`显式选择；fixed保持PROFILE_SERVICE_URL，discovery以profile-service为逻辑服务名，经Spring Cloud LoadBalancer调用。失败不自动切回固定地址，不增加HTTP重试；既有Outbox继续负责同步补偿。连接/读取超时默认2000/5000ms，必须为正数。超时504，其余上游连接/HTTP异常502；GET缺失画像404和POST失败502保持原契约。

不调整事务、答题规则、幂等、Outbox、认证、前端或Backend 02/03一致性边界。

- [x] 超时契约先观察到预期504/实际502；补齐发现、固定地址、无实例、内部头和HTTP夹具测试。
- [x] 提取专用RestClient配置，接入LoadBalancer并设置超时。
- [x] 统一四模块Discovery配置，保留fixed默认及remote-enabled=false本地画像模式。
- [x] 完成后端测试与打包；首次新进程启动阻塞保留，人工启动后的真实链路与协同补验已完成，见下文。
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

## 2026-11-30首次验证记录（历史保留）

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

### 首次交付时的人工补验步骤（历史保留）

1. 在本机终端使用当前分支新构建；保留已有DB_PASSWORD、PROFILE_DB_PASSWORD、JWT_SECRET、INTERNAL_API_KEY，不粘贴进聊天或命令参数。仅设置进程级NACOS_ENABLED=true、NACOS_GROUP=RENTWISE_BACKEND01，以及SPRING_JPA_HIBERNATE_DDL_AUTO=validate。命名空间与注册IP保持本机一致。
2. 在两个终端分别启动Profile（同一组、同一专用画像库和内部密钥）：
   `java -jar profile-service/target/profile-service-0.4.0-SNAPSHOT.jar --server.port=8183`
   和同命令`--server.port=8186`。可在专用验收目录启用Tomcat accesslog，pattern仅用`%p %m %U %s`，不记录请求头、Cookie或Token。核对Nacos同组profile-service有两个健康实例。
3. 第三终端设置PROFILE_CLIENT_MODE=discovery、SERVER_PORT=8182，再运行`java -jar learning-service/target/learning-service-0.4.0-SNAPSHOT.jar`。第四终端运行Gateway jar并指定`--server.port=8180`，保持同一Nacos组。不要把专用组实例混入当前DEFAULT_GROUP。
4. 使用专用测试账号，通过8180完成登录、未诊断404、诊断/画像200、训练及测评；API载荷复用[当前API](api-v0.4.md)。重复读取画像，在8183/8186安全accesslog中核对两实例均接收请求。随后仅停止这两个临时Profile，等待发现列表更新，再检查Learning画像502；恢复后检查200。**不得停止现有8083或清理用户记录。**
5. fixed兼容验证：仅重启临时Learning，PROFILE_CLIENT_MODE=fixed、PROFILE_SERVICE_URL=http://127.0.0.1:8183；确认真实画像读取。慢响应已由HTTP夹具验证，真实Profile慢响应未验证；不通过修改真实库/服务制造故障。验证结束仅停止自行启动的临时进程。

若还需复核Content/Gateway本轮注册配置，另以同组启动Content 8184（CONTENT_PORT=8184及本机CONTENT_DB_PASSWORD）；经8180查询/api/content/cities。当前进程没有CONTENT_DB_PASSWORD，未猜测或复用其他密码。

## 遗留与验收结论

首次交付时新构建因环境阻塞未完成真实联调；该历史结论由下方人工启动及协同补验更新。**Backend 01本地阶段验收完成，真实慢响应及生产相关待办保留**；读请求故障恢复及fixed模式已完成真实补验。没有新增服务、前端、数据库迁移或中间件；生产网络、注册权限、密钥管理不因本地阶段完成而视为验收通过。

## 人工启动后的真实补验（2026-11-30 22:14，UTC+8）

来源：用户确认四个新构建临时服务已启动；本轮通过真实HTTP与两份脱敏Tomcat访问日志验收，无mock、无伪造JWT。源码提交为7795abc，本轮只更新本文及外层脱敏证据，不提交/推送，不运行构建或夹具测试，不启动、停止或重启服务。

| 检查 | 实际结果 |
| --- | --- |
| 连通性与注册 | 8180未登录users/me返回401；Nacos中RENTWISE_BACKEND01组gateway-service=8180、training-service=8182、profile-service=8183/8186，均healthy/enabled |
| 注册、登录、身份 | 新专用账号userId=14，经8180注册/登录200，真实返回JWT仅驻留进程内存；users/me身份与注册一致 |
| 初始画像 | /api/profile/me返回404、success=false、data=null；没有默认画像 |
| 诊断 | sessionId=17，十次答题200，answerId=125–134；finish200；独立读取画像200、五主题，与完成响应一致 |
| 训练 | 真实推荐和答题200；answerId=135、caseId=1、syncStatus=SYNCED，反馈、更新画像和下一题均非空 |
| 测评 | sessionId=18；提交五个不同主题案例1/3/5/7/9，finish200；独立画像与测评响应一致 |
| 画像核对 | 只读取新用户14的8182内部答题快照，version=140，五主题事实数4/3/3/3/3，共16；按现行权重、最近窗口、等级与连续错误规则独立重算，与画像逐项一致 |
| 真实负载均衡 | 所有业务提交与12次重复画像GET均经8180；等待访问日志缓冲落盘，按新用户路径过滤并比较前后增量：8183记录6次GET200，8186记录6次GET200；12次画像内容完全一致 |

最终五主题分数依次为：押金返还80、提前退租100、维修责任75、费用承担100、违约责任75；等级为MASTERED/MASTERED/NORMAL/MASTERED/NORMAL，连续错误0/0/0/0/1，最后难度均EASY。诊断后五主题均100，训练与测评后发生真实变化。这里的16条为**真实内部快照中的答题事实数量**，并非本轮直接SELECT的物理表计数；本轮未查询数据库，也未查询其他用户数据。

### 中断记录与证据

首次脚本在22:13创建专用用户13并开始诊断，因验收脚本误用CaseView.id（实际为caseId）在答题前停止。该次注册、登录、身份及404有效，不能算完整闭环。修正仅发生在外层临时验收脚本；随机凭据未落盘，随后用用户14完整执行。两个测试账号及记录均保留，未删除或重置数据。

外层`04_版本交付/Backend-01/2026-11-30/`：

- `live-20261130-221408/real-acceptance.json`：成功闭环、逐请求状态/耗时、快照重算及日志增量。
- 同目录`profile-accesslog-excerpts.txt`：仅用户14、端口/方法/路径/状态和来源行号，无头部/Cookie/凭据。
- 同目录`acceptance-report.md`：本轮摘要与后续人工步骤。
- `live-20261130-221329/real-acceptance.json`：用户13脚本字段错误的原始中断记录。

原日志只读自用户授权的`$env:TEMP/RentWise-backend01-8183/logs/`与`RentWise-backend01-8186/logs/`，未搬运整份日志。密码、JWT、内部密钥均未输出或写入证据。凭据在脚本结束后释放；后续验收使用操作者自己掌握凭据的专用账号，不能从报告恢复本轮随机密码。

### 22:14时点的人工待办（历史保留，后续结果见协同验收）

1. **故障与恢复**：人工仅停止临时8183/8186两个Profile，保持8180、8182及原有808x服务不变；确认同组无可用Profile、发现缓存更新后，使用已诊断专用账号请求8180画像，预期502且无伪画像。重新启动原来的两个临时Profile，待同组恢复健康，再请求同一账号画像，预期200且内容不变。可选先单停8186核对剩余8183仍可服务；缓存过渡期失败需单独记录，不要求瞬时无损切换。
2. **fixed模式**：人工仅重启临时Learning8182，在该终端设置PROFILE_CLIENT_MODE=fixed、PROFILE_SERVICE_URL=http://127.0.0.1:8183，保持NACOS_ENABLED=true及原分组、内部密钥与数据库环境不变。连续读取同一账号画像，确认200、内容一致且只有8183日志增量，8186为0。完成后由人工恢复discovery并重启8182、确认注册健康。
3. **证据与范围**：只测试已完成诊断的专用账号，不对现有业务库执行清理/DDL；不发送密码或Token。上述只读故障恢复不等于Outbox积压、业务重放或Backend 02/03一致性验收，慢响应仍只有HTTP夹具证据，不能扩大结论。

## 同账号人工协同验收（2026-11-30，已恢复discovery）

用户人工操作服务启停/模式切换；代理只检查HTTP、同组Nacos列表与脱敏访问日志，未自行启停服务，未修改业务代码，未重跑构建/夹具，未操作既有账号或清理数据库。本轮另建专用用户15，诊断会话19、十题完成后记录五主题基准；不重复训练/测评。验收期间密码仅在测试进程及外层Windows DPAPI CurrentUser加密临时上下文中保存，JWT仅驻留内存；协同检查复用同一账号，不输出凭据。本次收尾已清理该临时上下文，见本文清理记录。

| 场景 | 真实结果 |
| --- | --- |
| 正常基准 | 注册、登录、身份验证及诊断成功；画像404→200、五主题完整，多次读取内容一致；baseline.json记录规范化画像摘要 |
| 人工停止8186 | Nacos仅8183可用；校正后的连续6次GET200且与基准完全一致；日志8183增加6次、8186为0 |
| 人工再停止8183 | 同组Profile实例列表为空；账号15身份接口仍200，连续3次画像均502、success=false、data=null；没有伪造默认画像 |
| 人工恢复8183/8186 | 两实例重新健康；6次画像GET均200、内容与故障前一致；两实例日志各增加3次 |
| 人工将8182切为fixed→8183 | 两个Profile仍健康；12次画像GET均200且与原基准一致；8183日志增加12次，8186为0。模式配置来自用户确认，定向流量由访问日志证实 |
| 人工将8182恢复discovery | Gateway8180、Learning8182、Profile8183/8186同组健康；账号15身份200，12次画像GET均200且与原基准完全一致；8183/8186日志各增加6次，证明双实例分配已恢复 |

单实例阶段曾因验收脚本的跨调用辅助函数作用域产生ReferenceError，未将那一段请求算作画像比对通过；错误记录保留，修正顶层测试上下文后重新完成6次有效比对。它不是服务故障，未修改业务实现。

脱敏证据统一位于外层`04_版本交付/Backend-01/2026-11-30/collaborative-20261130142641/`：`baseline.json`、`single-profile.json`、`no-profile.json`、`recovery.json`、`fixed-mode.json`、`discovery-restored.json`及`collaborative-summary.json`。其中日志仅保留用户15对应路径、端口、HTTP方法、状态和来源行号；不复制其他用户日志或认证头。

**环境收尾已完成**：用户已将临时Learning8182恢复discovery，同账号画像和双实例分配复验通过；代理未自行启停任何服务。协同验收当时未提交或推送；本次用户授权结束本地阶段，仅创建文档验收提交。真实慢响应尚未注入验证，生产安全/部署不在本地阶段通过范围；这些读请求恢复检查不证明Outbox积压恢复、并发重放或Backend 02/03一致性。账号与诊断数据均保留。

## 来源

- [Spring Cloud Commons RestClient与LoadBalancer](https://docs.spring.io/spring-cloud-commons/reference/spring-cloud-commons/common-abstractions.html)
- [Spring Framework 6.2请求工厂超时API](https://docs.spring.io/spring-framework/docs/6.2.1/javadoc-api/org/springframework/http/client/SimpleClientHttpRequestFactory.html)
- [唯一路线](../product/roadmap.md) · [当前架构](../architecture/current/v0.4.md)
