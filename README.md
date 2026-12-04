# RentWise

<a name="项目简介"></a><a name="核心功能"></a><a name="四大核心业务"></a>

RentWise 帮助年轻租房者和准备迁居的人认识城市、比较生活条件，练习处理租房风险。你可以从一篇街巷故事进入两城对照，也可以直接登录 My RentWise，开始一次租房风险诊断。

**[本地运行指南](docs/engineering/local-run.md) · [源码与架构](#当前微服务架构) · [API 契约](docs/engineering/api-v0.4.md) · [开发者文档](docs/README.md)**

| 业务 | 可以体验什么 | 入口 |
| --- | --- | --- |
| **Explore** | 八座城市各有一份档案和一篇居住故事。地图与目录共享选择，地图不可用时仍可阅读。 | [八城内容与摄影](docs/product/explore/city-sources.md) |
| **Living** | 居住空间、生活方式、居住好物三个栏目，各有四篇专题，共十二篇。 | [专题目录与来源](docs/design/living-v0.1.md) |
| **Compare** | 在八城中选两城，按六个维度并列阅读。已入库的是北京、上海、苏州九条定性资料，页面标明缺失、异期和不可比项。 | [比较规则与数据范围](docs/design/compare-v0.1.md) |
| **Learn** | 登录后完成十题诊断，查看五主题画像，再做薄弱项训练和五题阶段测评。My RentWise 承接个人学习状态。 | [学习接口与恢复状态](docs/engineering/api-v0.4.md) |

<a name="技术栈"></a><a name="前端"></a><a name="后端"></a>

**技术栈**　Vue 3、TypeScript、Vite、Pinia、Vue Router · Java 17、Spring Boot 3.5.16、Spring Cloud Gateway、LoadBalancer、RestClient · Spring Security、JWT、MySQL 8。Nacos Discovery / Config、Sentinel 和 SkyWalking 按运行模式启用。[后端依赖](pom.xml) · [前端依赖](frontend/package.json)

<a name="6-本地运行"></a><a name="普通开发启动"></a><a name="本地运行"></a><a name="1-环境要求"></a><a name="2-初始化数据库"></a><a name="3-配置环境变量"></a><a name="4-启动后端"></a><a name="5-启动前端"></a><a name="技术答辩持续运行环境2026-12-03"></a><a name="完整微服务答辩环境"></a>

## 选择运行方式

| 想做什么 | 从这里开始 |
| --- | --- |
| 第一次看产品 | [前端静态预览](docs/engineering/local-run.md#static-preview)。仅需 Node.js 和 npm，可直接浏览首页、八城故事和 Living 专题。 |
| 开发或体验真实业务 | [普通完整运行](docs/engineering/local-run.md#full-stack)。Vue 5173 → Gateway 8080，使用已准备好的学习、画像与内容三库。当前缺少**已验证的从空库统一初始化三库的入口**。 |
| 复核后端工程证据 | [Foundation 联合验收](docs/engineering/local-run.md#foundation)。仓库内脚本在隔离库上验证真实闭环与跨进程追踪。 |
| 在原答辩机持续演示 | [本机持续答辩](docs/engineering/local-run.md#defense)。前端 5178、Gateway 8680、SkyWalking UI 18080。启动包装脚本和核验过的资源只在原答辩机上。 |

<a name="工程目录"></a><a name="系统架构"></a>

## 当前微服务架构

首页、Explore 和 Living 的编辑内容随前端提供。比较查询和学习请求经过 Gateway，按路径分发给独立模块。

```mermaid
flowchart LR
    Web["Vue 前端"] --> GW["Gateway · JWT / CORS"]
    GW -->|"/api/content/**"| C["Content · 城市比较"]
    GW -->|"其他获准的 /api/**"| L["Learning · 注册名 training-service"]
    C --> CD[("内容库")]
    L --> LD[("学习库 · 账号 / 答案 / Outbox / 计划")]
    L -->|"读取画像 / 同步快照"| P["Profile · 五主题画像"]
    P --> PD[("画像库 · 掌握度 / checkpoint")]
```

| 从请求找到源码 | 模块职责 |
| --- | --- |
| [前端路由](frontend/src/router/index.ts) · [页面](frontend/src/views) · [编辑内容](frontend/src/data) | 公共浏览、受保护的学习页面、按需加载 |
| [Gateway 路由](gateway-service/src/main/resources/application.yml) · [入口实现](gateway-service/src/main/java/com/rentwise/gateway) | JWT、CORS、公开路径、服务发现与目录限流 |
| [Content 查询](content-service/src/main/java/com/rentwise/content) · [种子 SQL](sql/compare-v0.1.sql) | 城市及指标读取、时期与口径匹配 |
| [Learning 业务](learning-service/src/main/java/com/rentwise) · [迁移脚本](sql/migrations) | 会话、答题幂等、用户 revision、Outbox 和训练计划 |
| [Profile 实现](profile-service/src/main/java) | 同步五主题画像，用 checkpoint 防止旧快照覆盖新结果 |

<a name="测试"></a>

## 工程亮点与证据

- **调用链。** Gateway 根据 Nacos 注册名路由。Learning 经 RestClient 和 LoadBalancer 访问 Profile，也支持 fixed 地址。双 Profile 的访问日志记录了两个实例实际接收请求。[服务发现验收](docs/engineering/backend-01-service-discovery.md)
- **并发与恢复。** 答案唯一约束、会话锁和完成指纹防止重复落库。答题事实、用户版本与 Outbox 任务在本地事务提交。远端暂时失败时保留 PENDING，Worker 按租约重试并核对画像与计划版本，耗尽后保留 FAILED。[事务与重放](docs/engineering/backend-02-business-consistency.md) · [故障恢复](docs/engineering/backend-03-failure-recovery.md)
- **入口与运行治理。** Gateway 验证 JWT，Learning 复核数据归属。实测同一 Gateway 进程的目录缓存从 0 秒刷新至 37 秒。Sentinel 限流返回 429，下游熔断打开返回 503。SkyWalking 捕获了 Gateway → Content 和 Gateway → Learning → Profile 的跨进程引用。[鉴权与配置](docs/engineering/backend-04-security-config.md) · [追踪](docs/engineering/backend-05-observability.md) · [限流与熔断](docs/engineering/backend-06-sentinel.md)
- **前端加载。** Integration v0.4-C 的同条件 Edge 冷启动测量中，按需导入后首页初始 JS 从 1,103,406 B 降至 200,031 B，CSS 从 373,061 B 降至 13,057 B。[测量条件与构建对照](docs/design/integration-v0.1.md#可重复的构建与加载测量)

Foundation 本地联合验收记录了诊断、训练、测评各 10、1、5 条事实，学习 revision、画像 checkpoint、计划版本均为 16。同批四个 JAR 的定向补验确认了京沪比较的跨进程引用。[联合验收记录](docs/architecture/current/v0.4.md#本地分布式追踪)

## 页面预览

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

三张图均来自 2026-12-02 的公开页面验收。[截图尺寸、文件摘要与摄影许可](docs/design/assets-attribution.md#对外-readme-实装截图2026-12-03)。

<a name="后续演进"></a><a name="已知限制"></a><a name="版本说明"></a>

## 当前进度与已知限制

v0.4 已集成首批八城故事、Living 十二篇和 Backend Foundation。当前优先准备技术答辩，Phase 03 内容扩充暂停。Compare 的新增统计指标仍在核验，Redis、Seata、RocketMQ 均未接入。高德地图的窄屏版权显示与生产授权、全站人工与真机验收、生产部署仍待确认。[阶段与退出条件](docs/product/roadmap.md) · [地图发布边界](docs/design/explore-integrated-validation.md)

<a name="主要-api"></a><a name="项目文档"></a><a name="权威资料"></a>

[产品愿景](docs/product/vision.md) · [API 与错误响应](docs/engineering/api-v0.4.md) · [当前架构](docs/architecture/current/v0.4.md) · [按任务查文档](docs/README.md) · [变更记录](CHANGELOG.md)
