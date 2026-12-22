# RentWise

<a name="项目简介"></a><a name="核心功能"></a><a name="四大核心业务"></a>

RentWise 帮助年轻租房者和准备迁居的人认识城市、比较生活条件，练习处理租房风险。你可以从一篇街巷故事进入两城对照，也可以直接登录 My RentWise，开始一次租房风险诊断。

**[本地运行指南](docs/engineering/local-run.md) · [源码与架构](#当前微服务架构) · [API 契约](docs/engineering/api-v0.4.md) · [开发者文档](docs/README.md)**

| 业务 | 可以体验什么 | 入口 |
| --- | --- | --- |
| **Explore** | 八座城市各有一份档案和一篇居住故事。地图与目录共享选择，地图不可用时仍可阅读。 | [八城内容与摄影](docs/product/explore/city-sources.md) |
| **Living** | 居住空间、生活方式、居住好物三个栏目，各有四篇专题，共十二篇。 | [专题目录与来源](docs/design/living-v0.1.md) |
| **Compare** | 在八城中选两城，按六个维度并列阅读。京沪苏保留九条定性资料。2025 年居民收入覆盖八城，消费支出覆盖六城，黄山与哈尔滨的消费支出标为缺失。可另用自己的金额计算月度与入住预算。 | [比较规则与数据范围](docs/design/compare-v0.1.md) |
| **Learn** | 登录后完成十题诊断，查看五主题画像，再做薄弱项训练和五题阶段测评。My RentWise 支持查看个人答题历史和只读错题复习。 | [学习接口与恢复状态](docs/engineering/api-v0.4.md) |

<a name="技术栈"></a><a name="前端"></a><a name="后端"></a>

登录后可在城市故事或 Living 文章旁收藏原文，在 Compare 保存一对城市，再从 My RentWise 打开。最近阅读由用户自行开启，默认关闭。重新打开城市组合时读取最新统计；个人预算只在页面内计算。[个人空间说明](docs/design/personal-workspace.md)

**技术栈**　Vue 3、TypeScript、Vite、Pinia、Vue Router · Java 17、Spring Boot 3.5.16、Spring Cloud Gateway、LoadBalancer、RestClient · Spring Security、JWT、MySQL 8。Nacos Discovery / Config、Sentinel、SkyWalking 与 Seata AT 按运行模式启用。[后端依赖](pom.xml) · [前端依赖](frontend/package.json)

<a name="6-本地运行"></a><a name="普通开发启动"></a><a name="本地运行"></a><a name="1-环境要求"></a><a name="2-初始化数据库"></a><a name="3-配置环境变量"></a><a name="4-启动后端"></a><a name="5-启动前端"></a><a name="技术答辩持续运行环境2026-12-03"></a><a name="完整微服务答辩环境"></a>

## 选择运行方式

| 想做什么 | 从这里开始 |
| --- | --- |
| 第一次看产品 | [前端静态预览](docs/engineering/local-run.md#static-preview)。仅需 Node.js 和 npm，可直接浏览首页、八城故事和 Living 专题。 |
| 开发或体验真实业务 | [普通完整运行](docs/engineering/local-run.md#full-stack)。用[初始化器](tools/init_databases.py)创建全新三库，再用本地启动器运行 Vue 5179 → Gateway 8780。普通模式无需 Nacos 或 SkyWalking。 |
| 复核后端工程证据 | [Foundation 联合验收](docs/engineering/local-run.md#foundation)。仓库内脚本在隔离库上验证真实闭环与跨进程追踪。 |
| 用容器运行 | [Docker Compose](docs/engineering/local-run.md#compose-local) 运行独立的 MySQL、Nacos、四服务与前端，支持可选追踪。 |
| 演示服务发现、追踪和报告归档 | [本机技术模式](docs/engineering/local-run.md#portable) 使用独立 Nacos 组、SkyWalking 和 [Seata 2.5.0](tools/seata/README.md)。 |
| 复核历史证据 | [原答辩机启动记录](docs/engineering/local-run.md#defense) 仅适用于原版本和环境。当前演示使用 `tools/local_run.py`。 |

<a name="工程目录"></a><a name="系统架构"></a>

## 当前微服务架构

首页、Explore 和 Living 的编辑内容随前端提供。比较查询和学习请求经过 Gateway，按路径分发给独立模块。

```mermaid
flowchart LR
    Web["Vue 前端"] -->|同源地图请求| M["Node 地图代理 · 未配置时保留目录"]
    Web --> GW["Gateway · JWT / CORS"]
    GW -->|"/api/content/**"| C["Content · 城市比较"]
    GW -->|"其他获准的 /api/**"| L["Learning · 注册名 training-service"]
    C --> CD[("内容库")]
    L --> LD[("学习库 · 账号 / 答案 / Outbox / 计划 / 个人空间")]
    L -->|"读取画像 / 同步快照"| P["Profile · 五主题画像"]
    P --> PD[("画像库 · 掌握度 / checkpoint / 测评快照")]
    L -.->|报告主记录| TC["Seata TC · 仅归档模式"]
    P -.->|报告快照| TC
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
- **测评报告。** 归档只使用测评完成时绑定的画像版本。Learning 写报告、Profile 存五主题快照，Seata AT 协调两个分支。两次提交和两种中途失败均在隔离 MySQL 上核对过分支、终态、答题记录和历史页面。日常答题继续使用 Outbox。[事务边界与四例验证](docs/engineering/report-archive.md)
- **入口与运行治理。** Gateway 验证 JWT，Learning 复核数据归属。实测同一 Gateway 进程的目录缓存从 0 秒刷新至 37 秒。Sentinel 限流返回 429，下游熔断打开返回 503。SkyWalking 捕获了 Gateway → Content 和 Gateway → Learning → Profile 的跨进程引用。[鉴权与配置](docs/engineering/backend-04-security-config.md) · [追踪](docs/engineering/backend-05-observability.md) · [限流与熔断](docs/engineering/backend-06-sentinel.md)
- **前端加载。** Integration v0.4-C 的同条件 Edge 冷启动测量中，按需导入后首页初始 JS 从 1,103,406 B 降至 200,031 B，CSS 从 373,061 B 降至 13,057 B。[测量条件与构建对照](docs/design/integration-v0.1.md#可重复的构建与加载测量)

Foundation 本地联合验收记录了诊断、训练、测评各 10、1、5 条事实，学习 revision、画像 checkpoint、计划版本均为 16。同批四个 JAR 的定向补验确认了京沪比较的跨进程引用。[联合验收记录](docs/architecture/current/v0.4.md#本地分布式追踪)

## 页面预览

<p><strong>首页</strong> · 从城市故事进入居住探索与租房学习。</p>
<p><a href="docs/assets/showcase/homepage-1440x900.png"><img src="docs/assets/showcase/homepage-1440x900.png" width="100%" alt="RentWise 桌面首页首屏，顶部为四业务导航，主标题与庭院住宅摄影左右并列"></a></p>
<p><a href="docs/assets/showcase/homepage-1440x900.png">查看 1440 × 900 原图</a> · 庭院摄影 Erwan Hesry，<a href="https://unsplash.com/photos/uj3VsJLhWE4">作品原页</a> · <a href="https://unsplash.com/license">Unsplash License</a></p>

<details>
<summary>Explore · 丽江《山水之间的院落生活》</summary>
<p><a href="docs/assets/showcase/explore-lijiang-1440x900.png"><img src="docs/assets/showcase/explore-lijiang-1440x900.png" width="100%" alt="丽江故事阅读页，文章标题、关于天地院的导语与玉湖村洛克旧居院落摄影"></a></p>
<p>正文节选：“读丽江古城的街道，可以从黑龙潭往下游找。”</p>
<p><a href="docs/assets/showcase/explore-lijiang-1440x900.png">查看一屏原图</a> · <a href="docs/assets/showcase/explore-lijiang.png">查看全文长图</a></p>
<p>摄影 G41rn8，《Lijiang Oct 2007 232》，玉湖村洛克旧居院落。页面采用等比缩略图。<a href="https://commons.wikimedia.org/?curid=47588185">作品原页</a> · <a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a></p>
</details>

<details>
<summary>Living ·《小房间，也可以有呼吸感》</summary>
<p><a href="docs/assets/showcase/living-room-to-breathe-1440x900.png"><img src="docs/assets/showcase/living-room-to-breathe-1440x900.png" width="100%" alt="Living 居住空间专题，标题与编辑导语下方为自然光中的卧室书桌"></a></p>
<p>正文节选：“把桌上的杯子放到一张白纸上。现在看杯耳围住的小洞，再看杯子与墙之间露出来的纸。”</p>
<p><a href="docs/assets/showcase/living-room-to-breathe-1440x900.png">查看一屏原图</a> · <a href="docs/assets/showcase/living-room-to-breathe.png">查看全文长图</a></p>
<p>摄影 Gabriel Beaudry，《NY loft bedroom》。页面沿用已审核的 4:3 封面裁切。<a href="https://commons.wikimedia.org/?curid=61724267">作品原页</a> · <a href="https://creativecommons.org/publicdomain/zero/1.0/">CC0 1.0</a></p>
</details>

[截图来源、采集基线与逐图许可](docs/design/assets-attribution.md#showcase-20261205)

<a name="后续演进"></a><a name="已知限制"></a><a name="版本说明"></a>

## 当前进度与已知限制

[三条用户旅程评审](docs/engineering/release-readiness.md)保留原始验收记录。个人空间随 PR #39 进入开发分支。当前答辩候选的新增改动仅在本地。Search 和 Living 返回时恢复筛选，个人空间的账号读取失败可重试。

v0.4 已集成首批八城故事、Living 十二篇和 Backend Foundation。批次 B 提供公共知识检索和内容校验。本分支的 [D1 训练题库](docs/product/learn-cases.md)纳入 30 道已获人工批准的仅训练题。新库合计 40 道启用题，诊断仍使用原 10 道。已有安装按需手动升级。批次 A 补齐本地安装与交付工具，验证边界见[交付记录](docs/engineering/delivery-a.md)。Compare 新安装种子含 14 条已核居民收支观察，D3 增量仅在隔离库验收，Redis 与 RocketMQ 未接入。新库使用 Learning V005、Profile V002。普通 Compose 不启动 Seata。地图画布过窄时保留目录和横屏提示。窄屏原生版权、地图生产授权、全站人工与真机验收、生产部署仍待确认。[阶段与退出条件](docs/product/roadmap.md) · [地图发布边界](docs/design/explore-integrated-validation.md)

<a name="主要-api"></a><a name="项目文档"></a><a name="权威资料"></a>

[产品愿景](docs/product/vision.md) · [API 与错误响应](docs/engineering/api-v0.4.md) · [当前架构](docs/architecture/current/v0.4.md) · [按任务查文档](docs/README.md) · [变更记录](CHANGELOG.md)
