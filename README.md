# RentWise

**认识居住世界，理解自己的选择。**

面向年轻人及有迁居需求人群的居住探索与租房学习项目。以内容激发兴趣，再引导用户使用工具：认识一座城市、阅读一种生活、比较现实差异，最后掌握独立租住所需的知识。

[产品愿景](docs/product/vision.md) · [总体路线](docs/product/roadmap.md) · [文档导航](docs/README.md) · [当前架构](docs/architecture/current/v0.4.md) · [API](docs/engineering/api-v0.4.md)

> 文档版本：2026-12-03 / 工程 v0.4。Status: Implemented（当前功能概览）；Implementation: Partial（本地验收与生产交付分开）。内容基线：`156fe0e`；后端能力以 Backend 01–06 和 Foundation 既有证据为准。本轮仅核对源码与文档，未重新运行服务、构建或测试。

## 四大核心业务

| 业务 | 用户可以做什么 | 当前真实规模与边界 |
| --- | --- | --- |
| **Explore · 认识居住世界** | 浏览城市档案、住宅空间样本与独立故事；城市搜索、地图选择与阅读联动 | **八城、八篇故事**：北京、上海、广州、苏州、厦门、丽江、黄山、哈尔滨。高德地图已本地接入，失败时保留目录与故事；生产授权未验收。 |
| **Living · 发现生活灵感** | 按居住空间、生活方式、居住好物筛选专题并阅读建议 | **三栏目、各四篇，共十二篇**。原创编辑建议与事实来源分开，摄影逐图记录许可；不提供购物链接或商品排名。 |
| **Compare · 理解现实差异** | 双城并列阅读地理环境、住房建筑、居住成本、交通通勤、就业发展、文化生活 | **八城标识、六维结构**。当前种子是北京、上海、苏州九条定性资料；统计调查尚未入库，不把缺失值画成真实数字图表。 |
| **Learn · 掌握租房知识** | 注册登录、十题诊断、五主题画像、薄弱项训练、反馈与五题阶段测评 | **真实学习闭环已在本机验证**，事实、画像与计划有数据库对照；学习用于风险识别教育，不提供法律意见或自动合法性判断。 |

**My RentWise 是个人空间，不是第五个核心业务。** 首页、Explore、Living、Compare 可匿名浏览；个人空间与答题页面受登录保护。产品不以房源交易、电商、城市评分排名或实时租金预测为核心。

Compare 明确保留 `COMPARABLE`、`DIFFERENT_PERIOD`、`INCOMPARABLE`、`MISSING` 四种状态：真实资料也可能因时期、范围或调查方法不同而不可比。Explore / Living 正文仍由前端静态内容承载，尚未迁入 Content 数据库或 CMS。

## 页面预览

以下复用 **2026-12-02 已留存的浏览器实装截图**，不是概念图或新一轮验收。统一展示宽度、保留原始比例与署名，不裁改页面；长文截图折叠展示。仅选择公开静态内容页面，不以夹具中的学习指标或比较数字作为产品实测展示。

**首页 · 三城精选**（页面区域截图，首页精选仍为北京、上海、苏州）

<img src="docs/assets/showcase/homepage-city-stories.png" width="800" alt="RentWise 首页北京、上海、苏州三城居住故事区域实装截图">

摄影：FLASHPACKER TRAVELGUIDE（[作品](https://commons.wikimedia.org/?curid=74453627)，[CC BY-SA 2.0](https://creativecommons.org/licenses/by-sa/2.0/)）；© Peter Potrowl（[作品](https://commons.wikimedia.org/?curid=10301155)，[CC BY 3.0](https://creativecommons.org/licenses/by/3.0/)）；kevinmcgill（[作品](https://commons.wikimedia.org/?curid=31690106)，[CC BY-SA 2.0](https://creativecommons.org/licenses/by-sa/2.0/)，苏州封面已裁切）。[逐图处理与署名规范](docs/design/integration-v0.1.md#首页居住故事封面选图2026-12-02-已定稿)

<details>
<summary>Explore · 丽江《山水之间的院落生活》</summary>

<img src="docs/assets/showcase/explore-lijiang.png" width="800" alt="Explore 丽江故事完整阅读页，包括正文、来源和篇章导航">

摄影：G41rn8，《Lijiang Oct 2007 232》，玉湖村洛克旧居院落（[作品](https://commons.wikimedia.org/?curid=47588185)，[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)）。页面使用等比缩略图，历史样本不代表全城住宅。[正文与许可记录](docs/product/explore/city-sources.md)

</details>

<details>
<summary>Living ·《小房间，也可以有呼吸感》</summary>

<img src="docs/assets/showcase/living-room-to-breathe.png" width="800" alt="Living 小房间专题完整阅读页，包括编辑建议、摄影署名及资料依据">

摄影：Gabriel Beaudry，《NY loft bedroom》（[作品](https://commons.wikimedia.org/?curid=61724267)，[CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)）；封面采用已确认的 4:3 裁切。摄影是空间观察示例，不表示普通租房预算可复制图中住房。[专题与授权记录](docs/design/living-v0.1.md)

</details>

截图复制未改变像素，第三方摄影分别沿用原许可；不将截图中的素材统一声明为项目自有版权。留存批次、尺寸与文件摘要见[素材记录](docs/design/assets-attribution.md#对外-readme-实装截图2026-12-03)。

## 当前微服务架构

```mermaid
flowchart TB
    Browser["Vue 前端 · 公共内容 / My RentWise / Learn"]
    Gateway["gateway-service · JWT / CORS / 路由 / 目录限流"]
    Content["content-service · 城市资料与比较规则"]
    Learning["training-service · learning-service 模块<br/>认证 / 诊断 / 训练 / 测评 / 计划"]
    Profile["profile-service · 五主题画像 / checkpoint"]
    Nacos["Nacos · Discovery / Config"]
    OAP["SkyWalking OAP + UI · 可选 Agent 追踪"]
    LDB[("Learning MySQL<br/>事实 / revision / Outbox / 计划")]
    PDB[("Profile MySQL<br/>画像 / checkpoint")]
    CDB[("Content MySQL<br/>city / metric / city_metric_value / source")]
    Browser -->|/api| Gateway
    Gateway -->|/api/content/**| Content
    Gateway -->|其余允许的 /api/**| Learning
    Learning -->|RestClient · fixed 或 discovery + LoadBalancer| Profile
    Learning --> LDB
    Profile --> PDB
    Content --> CDB
    Learning -.->|Outbox Worker 重试快照同步| Profile
    Gateway -.->|发现及非敏感配置订阅| Nacos
    Learning -.->|服务注册与发现| Nacos
    Profile -.->|服务注册| Nacos
    Content -.->|服务注册| Nacos
    Gateway -.->|Agent| OAP
    Learning -.->|Agent| OAP
    Profile -.->|Agent| OAP
    Content -.->|Agent| OAP
```

| Maven 模块 / 注册名 | 职责 | 普通开发默认端口 / 数据库 |
| --- | --- | --- |
| `gateway-service` | 入口 JWT、统一 CORS、公开接口边界、路由、目录限流与缓存响应头配置 | 8080 / 无业务库 |
| `learning-service` / **`training-service`** | 账号与学习事实、会话、用户 revision、Outbox、推荐计划；保留自身认证授权和数据归属校验 | 8082 / `rentwise_training_v04` |
| `profile-service` | 内部画像同步、版本确认、五主题掌握度 | 8083 / `rentwise_profile_v04` |
| `content-service` | 只读城市目录、档案及指标匹配聚合 | 8084 / `rentwise_content_v04` |

四个部署模块不等于四核心产品业务各有一个服务，也不等于历史 User / Training / Profile / Plan 已分别部署。高德 SDK 按需加载，本地 Node 安全代理与 Java 服务隔离，不在上图业务调用链中。[架构细节与源码依据](docs/architecture/current/v0.4.md)

## 工程亮点与证据

| 能力 | 实际实现与本地验证 | 边界 / 证据 |
| --- | --- | --- |
| 服务发现与通信 | 同组 Nacos 注册，Learning → Profile 的 LoadBalancer RestClient；保留 fixed 模式、连接/读取超时。双 Profile 访问日志与故障恢复有真实记录 | Discovery 默认关闭，按启动模式显式启用；[Backend 01](docs/engineering/backend-01-service-discovery.md) |
| 幂等与本地事务 | 答案唯一约束、会话锁、完成指纹；同载荷重放，异载荷 409；用户级 revision 取代最大答题 ID 作为快照版本 | H2、隔离 MySQL、真实双进程竞争分别记录；[Backend 02](docs/engineering/backend-02-business-consistency.md) |
| Outbox 最终一致性 | 事实与任务同事务提交；原子领取、租约、领取令牌隔离、有界退避；Profile checkpoint 防旧版本回退，计划跟随画像版本 | 提交后远程失败明确 PENDING；FAILED 保留、受控处理，不承诺无限自动恢复；[Backend 03](docs/engineering/backend-03-failure-recovery.md) |
| 入口安全与配置刷新 | Gateway 验 JWT，阻断内部入口及伪造身份头；Learning 保留权限检查。Nacos Config 刷新目录缓存秒数，同一 Gateway 进程已验证 0→37 | 密钥仍来自外部环境；动态配置不是动态刷新所有配置；[Backend 04](docs/engineering/backend-04-security-config.md) |
| 跨进程追踪 | Gateway → Content、Gateway → Learning → Profile 有同一 trace 的跨进程父子引用、耗时与 Profile 404 定位 | Agent 可选启用；本地 OAP 内存存储，隐私检查限已检样本；[Backend 05](docs/engineering/backend-05-observability.md) |
| 稳定性治理 | 公开目录 200→429→200；Profile 故障 502→503 快速拒绝、半开恢复；事实 PENDING 后由 Worker 同步画像和计划 | Sentinel 默认关闭、按实例计数；业务 GET 404 不计故障，不返回虚假默认画像；[Backend 06](docs/engineering/backend-06-sentinel.md) |
| 前端体验与性能 | 路由及地图按需加载、组件与样式按需导入、非首屏摄影延迟加载、共享来源组件、reduced-motion 支持 | Integration v0.4-C 历史同条件测量：首页初始 JS **1,103,406→200,031 B**，CSS **373,061→13,057 B**；原 >500kB 分块警告消除。[测量方法与边界](docs/design/integration-v0.1.md#可重复的构建与加载测量) |

性能数据来自同版本 Edge、固定网络/CPU 限速、冷上下文的重复本机测量；桌面首页 LCP 中位数 10,612→3,040ms，不代表线上 Core Web Vitals 或本次内容扩充后的新测量。

**Foundation 本地阶段已完成：** 同批四包的联合运行记录了诊断/训练/测评 **10/1/5** 条事实、五主题画像以及 revision / checkpoint / plan.profile_revision 均为 **16**；随后 Compare 定向补验确认 Gateway → Content 跨进程引用。两份证据合并满足本地退出条件，原联合记录中的 incomplete 未改写为 passed。[联合证据与清理记录](docs/architecture/current/v0.4.md#本地分布式追踪)

## 技术栈

| 层次 | 当前使用 |
| --- | --- |
| 前端 | Vue 3、TypeScript、Vite、Vue Router、Pinia、Axios、Element Plus；CSS / Vue Transition / IntersectionObserver |
| 后端 | Java 17、Spring Boot **3.5.16**、Spring Web / WebFlux、Spring Security、Spring Data JPA / JdbcTemplate、Bean Validation |
| 微服务 | Spring Cloud **2025.0.0**、Spring Cloud Alibaba **2025.0.0.0** BOM、Gateway、Nacos Discovery / Config、LoadBalancer、RestClient |
| 数据与安全 | MySQL 8、版本化 SQL 迁移、JWT（JJWT）、BCrypt、内部请求密钥 |
| 可选本地治理 | Sentinel Core **1.8.9**；SkyWalking OAP / UI **10.1.0**、Java Agent **9.6.0**（启动器按角色挂载兼容插件） |
| 地图 | 高德 JS API 2.0、独立本地 Node 代理；正式接入需项目授权与安全配置 |
| 工程与验证 | Maven、npm、Springdoc OpenAPI、JUnit / MockMvc、H2、隔离 MySQL、Python 验收脚本、Playwright 驱动的 Edge 浏览器检查 |

准确依赖以[父 POM](pom.xml)、各模块 POM、[前端清单](frontend/package.json)及锁文件为准。**Redis、Seata、RocketMQ 未接入**；当前 Outbox 使用 MySQL + Worker + HTTP，不是消息队列或分布式事务框架。未建设 Sentinel Dashboard、生产监控集群或 CMS。

## 工程目录

```text
RentWise/
├── frontend/             # Vue 页面、共享组件、静态编辑内容及浏览器验证脚本
├── gateway-service/      # 统一 API 入口
├── learning-service/     # 认证、学习事实、计划及 Outbox
├── profile-service/      # 画像与 checkpoint
├── content-service/      # Compare 只读内容服务
├── sql/                  # 初始化资料及 V002 / V003 版本化迁移
├── tools/                # Backend 专项、Foundation 等本地验收入口
├── docs/
│   ├── product/          # 唯一愿景、路线及内容来源
│   ├── design/           # 各业务规格、Integration 及验收边界
│   ├── architecture/     # 当前结构与历史目标
│   ├── engineering/      # API、Backend 01–06 及本地地图代理
│   └── assets/           # 文档图片；showcase 为精选实装截图
└── pom.xml               # 四模块 Maven reactor
```

<a id="6-本地运行"></a>

## 普通开发启动

以下命令在仓库根目录的 PowerShell 使用；是复现说明，本次文档更新未执行。普通开发无需 SkyWalking / Sentinel，但 Gateway 的 `lb://` 路由需要 Nacos 中有健康实例。

1. 准备 JDK 17、Maven、MySQL 8、Nacos（8848 HTTP、9848 gRPC）、Node.js（满足当前 Vite 要求）及 npm。专项脚本另需 Python 3 与 MySQL 客户端。
2. 准备上述三个库和案例数据。已有学习库按 [V002](docs/engineering/backend-02-business-consistency.md) → [V003](docs/engineering/backend-03-failure-recovery.md) 的预检、备份与维护窗口规范迁移；Profile 结构应与当前代码匹配，Content 按[独立内容库说明](docs/design/compare-v0.1.md#本地启动)初始化。**`sql/init.sql` 是历史资料，不能一键代替当前三库/V003 建库流程。** 新环境必须先准备匹配结构与案例；validate 失败时不要临时切到自动改表来绕过。
3. 在启动进程的环境中提供秘密值；不要把它们粘贴进仓库或截图。Gateway / Learning 共用 `JWT_SECRET`（至少 32 字节），Learning / Profile 共用 `INTERNAL_API_KEY`。数据库分别使用 `DB_PASSWORD`、`PROFILE_DB_PASSWORD`、`CONTENT_DB_PASSWORD`，可覆盖对应 `*_DB_URL` / `*_DB_USERNAME`（Learning 为 `DB_URL` / `DB_USERNAME`）。普通 Maven/JAR 启动继承当前终端环境，不自动读取之后才保存的用户环境变量。
4. 在四个独立终端分别设置以下共同的**非敏感**配置，再按表运行。避免复用其他验收组的实例。

```powershell
$env:NACOS_ENABLED = 'true'
$env:NACOS_SERVER_ADDR = '127.0.0.1:8848'
$env:NACOS_GROUP = 'RENTWISE_DEV'
$env:SPRING_JPA_HIBERNATE_DDL_AUTO = 'validate'
$env:SPRING_SQL_INIT_MODE = 'never'
```

| 顺序 / 独立终端 | 命令 | 说明 |
| --- | --- | --- |
| Profile | `mvn -pl profile-service spring-boot:run` | 8083，先启动；显式 validate 避免默认 update 自动改表 |
| Content | `mvn -pl content-service spring-boot:run` | 8084，独立内容库 |
| Learning | `$env:PROFILE_CLIENT_MODE='discovery'`，然后 `mvn -pl learning-service spring-boot:run` | 8082，按 `profile-service` 寻址；Worker 默认开启 |
| Gateway | `mvn -pl gateway-service spring-boot:run` | 8080；JWT 保持启用，Config / Sentinel 默认关闭 |

Learning 如需固定地址，在自己的终端改为 `PROFILE_CLIENT_MODE=fixed` 并设置 `PROFILE_SERVICE_URL=http://127.0.0.1:8083`；这不关闭 Gateway 对 Nacos 的依赖。四模块 Discovery 默认是 false，必须按上面显式启用。Config / Sentinel 的可选开关和阈值分别见 Backend 04 / 06，不将其默认关闭写成已持续运行。

前端使用第五个终端：

```powershell
npm --prefix frontend ci
$env:RENTWISE_API_PROXY = 'http://127.0.0.1:8080'
npm --prefix frontend run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

访问 [前端 5173](http://127.0.0.1:5173/)；`/api` 由 Vite 转发至 8080。浏览 `/explore`、`/living`、`/compare`，学习入口经 `/login` 到 `/dashboard`。地图另按[本地代理说明](docs/engineering/amap-local-proxy.md)启动 5175，安全密钥不能进入 `VITE_` 变量；未启用地图也可浏览全部目录与故事。

常见边界：Gateway 503 先查同组注册；画像 404 表示尚无完整画像，不当作服务宕机；Profile 超时 504、其他远程故障 502、熔断打开 503 按 [API 契约](docs/engineering/api-v0.4.md)区分。停止普通开发服务使用各自终端 Ctrl+C，不批量终止 Java。

<a id="技术答辩持续运行环境2026-12-03"></a>

## 完整微服务答辩环境

答辩组合启用四服务 Discovery、Learning discovery + Worker、Gateway JWT / Nacos Config、Sentinel，以及四服务 SkyWalking Agent、OAP / UI 和 Vue。**持续答辩启动脚本当前仅存在于本地未提交工作区，本次文档提交不包含 `tools/defense.ps1` / `tools/defense.py`。** 因而以下持续运行命令仅适用于已有脚本和核验资源的本机，不是仅克隆本提交即可使用的一键入口。

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File ./tools/defense.ps1 start
powershell -NoProfile -ExecutionPolicy Bypass -File ./tools/defense.ps1 status
# 演示结束后显式停止；不停止现有 MySQL / Nacos
powershell -NoProfile -ExecutionPolicy Bypass -File ./tools/defense.ps1 stop
```

前置条件是已有匹配源码的 Foundation 构建记录及四个 JAR、OAP / Agent 工具包、空闲 V003 隔离学习库及配对画像库、已初始化 Content 库、前端依赖和必要环境变量。当前本地包装器绑定既有构建与工具包位置，并核对 POM、src/main 与 JAR 哈希；它不是通用安装器，不自动重建或迁移。端口冲突时退出，不停止未知服务。持续运行至显式 stop，状态 `ready` 才代表有限冒烟通过；`running-smoke-failed` 或 `degraded` 需先排查。

| 入口 | 答辩地址 / 配置 |
| --- | --- |
| Vue | [http://127.0.0.1:5178/](http://127.0.0.1:5178/)；`/api` 转发 8680 |
| Gateway | [http://127.0.0.1:8680](http://127.0.0.1:8680) |
| Learning / Profile / Content | 8682 / 8683 / 8684，仅本机回环 |
| Nacos | [http://127.0.0.1:8848/nacos/](http://127.0.0.1:8848/nacos/)；public 命名空间、`RENTWISE_DEFENSE_V04` 分组；gRPC 9848 |
| SkyWalking UI | [http://127.0.0.1:18080/](http://127.0.0.1:18080/)；官方 UI 静态资源与本地固定 GraphQL 转发 |
| SkyWalking OAP | gRPC 11800，HTTP / GraphQL 12800；本地内存存储 |

**答辩环境当前证据边界：** 2026-12-03 在执行环境中数据库、四包与 Nacos 预检通过，OAP 随后因 Java loopback 错误中止，未完成这次答辩冒烟。此前 Foundation 联合验收通过仍有效，但不等于答辩环境当前正在运行。需由本机启动结果确认；本次文档任务未再启停或探测服务。地图代理不包含在答辩启动器中，未单独启用时展示城市目录与故事。

现场操作保持简短：

1. 浏览四业务；用专用账号演示 Learn 和 My RentWise，不展示密码或浏览器 Token。Compare 如实展示缺失与不可比。
2. Nacos 查看同组四个注册名；在同组将 `city-directory-cache-seconds` 从 `0` 改为 `37`。执行 `curl.exe -sS -D - -o NUL http://127.0.0.1:8680/api/content/cities` 观察 `Cache-Control`，记录同一 Gateway PID；演示后恢复 `0`，不改其他配置。
3. SkyWalking 选择最近时间窗，产生比较/画像请求后展开同一 trace 的跨进程引用与耗时；服务拓扑图不能代替传播证据。内存 OAP 重启后需重新产生请求。
4. Sentinel 目录限流按实例 20 QPS；一次受控短突发可观察 429，窗口恢复后单请求 200。熔断、事务和 Worker 故障场景优先使用上方 Backend 02 / 03 / 06 的脱敏证据，不在答辩现场破坏既有服务。

已纳入仓库的 [Foundation 联合验收脚本](tools/backend_foundation.py)可用于独立复现：`python -B tools/backend_foundation.py --keep`。它会构建四包、使用隔离库/临时 Nacos 分组、执行一次真实学习闭环，并在通过后等 Enter 清理；**不启动 Vue/UI，也不等同于持续答辩包装器**。使用 `--kit <工具包目录>` 指定核验过的 OAP 10.1.0 / Agent 9.6.0；已有构建可用 `--reuse-build <原验收目录>`，但必须通过源码与哈希核对。隔离库与依赖条件见 [Backend 06](docs/engineering/backend-06-sentinel.md#一条命令完成真实验收)，不得指向生产库。

## 当前进度与已知限制

- **已实现 / 本地已验证：** 四业务 MVP、Integration v0.1–v0.4-C、Explore 八篇和 Living 十二篇内容；Backend 01–06 与 Foundation 本地阶段完成，各自验收环境和例外见原规格。技术答辩准备优先，当前业务与 Phase 03 内容扩充冻结。
- **待完善的数据：** Compare 统计资料仍在调查与口径核验阶段，未入库；世界居住图鉴、CMS、完整学习历史列表、收藏/推荐等未完成，不能从页面占位或路线候选推断已上线。
- **地图发布边界：** 270/340px 窄容器下高德原生版权文字为空的问题待官方确认；不隐藏 Logo、不改版权 DOM、不硬编码审图号。正式地图授权与本地代理的生产安全审查未完成。
- **一致性边界：** 有界重试耗尽后保留 FAILED，需受控恢复；未初始化与部分画像缺失共用 404。Backend 02 历史 Profile 500/502 的原始堆栈未取得，不将后续并发修复当作历史唯一根因证明。
- **尚非生产交付：** 全站人工点击、物理真机、无障碍人工复核、Linux / Docker 部署、密钥及 Nacos 权限、备份恢复、容量、追踪持久化和告警仍需独立验收。本地模拟视口、夹具测试与真实接口证据分别记录。

## 权威资料

| 关注点 | 入口 |
| --- | --- |
| 定位与阶段 | [Product Vision](docs/product/vision.md)、[Product Roadmap](docs/product/roadmap.md) |
| 内容与授权 | [Explore 八城内容与来源](docs/product/explore/city-sources.md)、[Living 唯一规格](docs/design/living-v0.1.md)、[Compare 数据契约](docs/design/compare-v0.1.md) |
| 设计与前端 | [Homepage](docs/design/homepage-v0.1.md)、[Integration 唯一规格](docs/design/integration-v0.1.md) |
| 架构与接口 | [当前 v0.4 架构](docs/architecture/current/v0.4.md)、[API 总入口](docs/engineering/api-v0.4.md) |
| 历史与证据 | [文档导航](docs/README.md)、[CHANGELOG](CHANGELOG.md)、[治理报告](docs/governance-report.md)；原版本与失败记录保留，不用现行摘要覆盖历史 |

本文为当前工作分支的对外概览，不表示默认分支已同步，也不代表生产发布。页面摄影许可独立于代码，复用前请阅读逐图记录。
