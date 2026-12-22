# RentWise 文档导航

[了解项目](#了解项目) · [运行项目](#运行项目) · [理解后端](#理解后端) · [查看 API](#查看-api) · [技术答辩](#技术答辩) · [继续开发](#继续开发)

> 版本 1.0 · Status: Draft · Implementation: Not applicable · 工程 v0.4，个人空间已在开发分支 `54a7055` 集成，答辩候选独立维护。更新于 2026-12-22，依据当前源码、模块规格及已归档的验收记录。

## 了解项目

### 唯一产品依据与当前优先级

RentWise 帮助年轻人和迁居者认识居住环境、比较城市差异并学习租房知识。Explore 覆盖八城八篇故事，Living 有三栏目十二篇专题，Compare 提供八城六维结构，Learn 已走通诊断、训练与测评闭环。My RentWise 承接个人学习状态。本地交付工作的验收边界见[批次 A 检查点](engineering/delivery-a.md)，Compare 最新数值范围见[指标规格](design/compare-v0.1.md)。[页面截图与架构概览](../README.md) · [Product Vision](product/vision.md) · [Product Roadmap](product/roadmap.md)

## 运行项目

从[本地运行指南](engineering/local-run.md)选择一种模式。指南覆盖公开内容预览、宿主机业务与技术模式、[Docker Compose](engineering/local-run.md#compose-local)，并保留 Foundation 与原机答辩入口。

[前端静态预览](engineering/local-run.md#static-preview) · [普通完整业务运行](engineering/local-run.md#full-stack) · [Foundation 技术验收](engineering/local-run.md#foundation) · [本机持续答辩](engineering/local-run.md#defense)

从零搭建先使用[三库初始化器](../tools/init_databases.py)创建新库和公开种子，再按[可配置启动步骤](engineering/local-run.md#portable)运行。已有学习库按版本分别查阅 [V002](engineering/backend-02-business-consistency.md)、[V003](engineering/backend-03-failure-recovery.md) 与 [V004 维护窗口](engineering/local-run.md#learning-v004)。

部署维护可直接查看[Linux 安装与停启](engineering/compose-operations.md)、[三库备份与隔离恢复](engineering/database-recovery.md)、[Learning V004 迁移](engineering/v004-personal-workspace.md)、[版本校验与回退](engineering/local-run.md#release-rollback)及[周期 E 验收证据](engineering/delivery-e.md)。

## 理解后端

从 Gateway 的路由跟随一次请求。城市比较走 Content，学习与画像走 Learning（注册名 `training-service`），再由 Learning 调用 Profile。各模块配置、库表归属和可选组件都有对应源码入口。[当前架构](architecture/current/v0.4.md) · [父 POM](../pom.xml) · [Gateway 路由](../gateway-service/src/main/resources/application.yml) · [Learning 调用 Profile 的 RestClient](../learning-service/src/main/java/com/rentwise/profile/service/ProfileClientConfiguration.java)

<a name="backend-06-服务稳定性"></a>
<a name="backend-05-本地追踪"></a>
<a name="backend-04-当前交付"></a>
<a name="backend-03-本地交付"></a>

| 想了解的问题 | 实现与证据 |
| --- | --- |
| 如何按服务名选中两个 Profile 实例中的一个？ | [Backend 01 · 服务发现与 LoadBalancer](engineering/backend-01-service-discovery.md) |
| 两个 Learning 同时提交同一会话时，如何只保存一份答案？ | [Backend 02 · 事务、唯一约束与重放](engineering/backend-02-business-consistency.md) |
| 答案已落库，画像服务暂时不可用时如何恢复？ | [Backend 03 · Outbox、租约与版本确认](engineering/backend-03-failure-recovery.md) |
| 谁校验 JWT，哪些非敏感配置能在线刷新？ | [Backend 04 · 入口鉴权与 Nacos Config](engineering/backend-04-security-config.md) |
| 如何从同一次请求定位下游异常？ | [Backend 05 · SkyWalking 跨进程引用](engineering/backend-05-observability.md) |
| 目录限流、画像熔断与半开恢复怎样影响业务？ | [Backend 06 · Sentinel](engineering/backend-06-sentinel.md) |

## 查看 API

| 从这里查 | 对照实现 |
| --- | --- |
| [v0.4 API 总入口](engineering/api-v0.4.md)，含公开和内部接口、认证要求、响应与恢复契约 | [Gateway 入口过滤器](../gateway-service/src/main/java/com/rentwise/gateway/GatewayAccessFilter.java) |
| [城市目录、档案与双城比较](design/compare-v0.1.md#公共api)，含缺失、不可比和时期不同的返回状态 | [ContentController](../content-service/src/main/java/com/rentwise/content/ContentController.java) |
| [学习 DTO 与字段](engineering/api-v0.4.md#dto-字段与源码依据)，含诊断、训练、测评与画像 | [学习 Controller](../learning-service/src/main/java/com/rentwise/training/controller/) · [Profile 内部 Controller](../profile-service/src/main/java/com/rentwise/profilesvc/ProfileInternalController.java) |

## 技术答辩

当前答辩以[可配置启动器](engineering/local-run.md#portable)为入口。升级前查[两库版本与恢复](engineering/database-recovery.md#assessment-upgrade)，Learning V005、Profile V002 均须匹配。演示时区分[答题同步与重试](engineering/backend-03-failure-recovery.md)和[测评报告跨库归档](engineering/report-archive.md)。协同组件见[本地 TC](../tools/seata/README.md)和[隔离 Nacos 工具](../tools/nacos_lab.py)。旧答辩机脚本仅作历史依据。

演示前按运行指南确认模式、端口和就绪状态。讲解时可从双城比较和学习闭环挑选一条路线，先展示页面，再沿同一请求说明服务边界。Foundation 的联合业务验收和同批四包的 Compare 追踪补验记录了学习事实 10/1/5、五主题画像及三个版本均为 16 的结果。[运行与控制台入口](engineering/local-run.md) · [脱敏联合证据](architecture/current/v0.4.md#本地分布式追踪) · [Foundation 验收脚本](../tools/backend_foundation.py)

### 缺陷调查与业务验收

新用户画像调查保留了历史 502、业务 404 与数据库对照。后续 Outbox 及幂等恢复契约见 Backend 03，原缺陷调查仍可按当时环境复查。[画像问题与真实学习闭环](engineering/profile-502-investigation.md) · [只读核对 SQL](engineering/profile-readonly-check.sql)

## 继续开发

[v0.4 批次 C 发布候选评审](engineering/release-readiness.md)记录集成范围、用户旅程、修复证据与发布前置条件。

### 维护内容与公开检索

从仓库根目录执行 `python -B tools/check_content.py`。使用项目已有的 Python、Node.js 和锁文件中的前端依赖；新检出先执行 `npm --prefix frontend ci`。校验读取仓库数据和本地图片，使用内存中的 SQLite 读取 Compare 种子字面量，不连接业务数据库。诊断信息带有数据集合、标识、图片路径或具体字段。对外部链接只检查地址格式，资料真实性、摄影使用权及统计可比性仍需编辑复核。

| 新增或修改 | 编辑与审查步骤 |
|---|---|
| Explore | [城市档案](../frontend/public/data/explore-cities.json)使用唯一城市 ID。[故事](../frontend/src/data/cityStories.ts)复用该 ID，注明段落来源索引，`-1` 仅代表编辑观察。同步[来源清单](product/explore/city-sources.md)。 |
| Living | 在[专题集合](../frontend/src/data/living.ts)或其导入的内容集中填写唯一 slug、栏目、简介、正文、建议和来源。用于两业务的图片先确认逐图作者、原作、许可、修改说明和本地文件；缺少授权时使用现有文字占位。若增加跨业务编辑关联，核对两个端点都已存在。 |
| Compare | 按[指标规格](design/compare-v0.1.md)记录来源原文及核验日期，先确认单位、时期、范围、统计对象和方法。修改[公开种子](../sql/fresh/content.sql)或增加独立增量；将新格式纳入[内容检查](../tools/check_content.py)。不得用未审核值补齐缺失项。隔离库导入及真实 API 核对独立执行。 |
| Learn | 查看 [D1 训练题与人工批准记录](product/learn-cases.md)。1001–1030 已获准仅用于训练，已有库升级方式见[运行指南](engineering/local-run.md#d1-content-upgrade)。后续新增或修订内容应保留原稿、记录批准版本，并核对种子与校验入口。 |

公共入口 `/search` 从城市档案、故事和专题中读取标题、简介及分类标签。[统一索引](../frontend/src/data/publicSearch.ts)另含五个公开学习主题的编辑简介，入口沿用现有登录保护。不将题目答案、个人学习记录或画像加入公开索引。新增内容后检查检索结果数量、链接及实际阅读页；[浏览器定向用例](../frontend/tests/public-search.mjs)覆盖正常访问、未登录跳转和档案加载失败重试。


[批次 A 本地交付检查点](engineering/delivery-a.md)按里程碑记录验证证据和未验证项。先按 Roadmap 确认阶段范围，再从受影响的页面和路由定位规格、数据或服务。前端人工点击、物理真机、地图版权与生产部署按各自验收记录跟进。[维护规则](../AGENTS.md) · [总体路线](product/roadmap.md) · [前端路由](../frontend/src/router/index.ts)

<a name="homepage-v01-现行首页设计"></a>
<a name="explore-当前实现与历史阶段"></a>
<a name="living-居住灵感"></a>
<a name="compare-城市生活图鉴"></a>
<a name="integration-全站公共体验"></a>

| 方向 | 规格与验收 | 源码或数据入口 |
| --- | --- | --- |
| 首页与公共体验 | [首页规格](design/homepage-v0.1.md) · [Integration 唯一规格](design/integration-v0.1.md) | [首页页面](../frontend/src/views/home/Home.vue) · [公共组件](../frontend/src/components/) |
| Explore 城市档案与文化故事 | [八城内容与摄影来源](product/explore/city-sources.md) · [地图及城市故事集成](design/explore-integrated-validation.md) | [城市档案](../frontend/public/data/explore-cities.json) · [故事集合](../frontend/src/data/cityStories.ts) |
| Living 三栏目十二篇专题 | [Living 规格、逐图许可与验收](design/living-v0.1.md) | [专题集合](../frontend/src/data/living.ts) · [Phase 03 文稿](../frontend/src/data/phase03Living.ts) |
| Compare 双城六维 | [指标契约与真实接口验收](design/compare-v0.1.md) | [页面](../frontend/src/views/compare/Compare.vue) · [独立内容库种子](../sql/compare-v0.1.sql) |
| Learn 与 My RentWise | [学习与画像 API](engineering/api-v0.4.md) · [收藏、最近阅读与双城方案](design/personal-workspace.md) · [个人空间与学习体验](design/integration-v0.1.md) | [个人空间](../frontend/src/views/dashboard/Dashboard.vue) · [学习业务](../learning-service/src/main/java/com/rentwise/training/) |

### 当前、目标与历史

愿景说明产品定位，路线管理阶段和退出条件，模块规格记录契约，验收报告记录对应基线及环境。新文档依照维护规则记录状态、实现程度、基线、维护人、更新时间和来源。可从下列原始材料追溯历次取舍。

<a name="ui-01-历史前端实施"></a>

| 历史阶段或资料 | 保留入口 |
| --- | --- |
| 初版与旧架构 | [v0.1 MVP](product/mvp.md) · [设计](versions/v0.1/design.md) · [实现](versions/v0.1/implementation.md) · [v0.2 认证设计](versions/v0.2/auth-security-design.md)及[实现](versions/v0.2/auth-security-implementation.md) · [v0.3 架构](architecture.md)及[API](api.md) |
| Homepage 与 UI | [首页 ADR](design/homepage-adr-001.md) · [首页验收](design/homepage-v0.1-validation.md) · [UI 0.1 规格](design/RentWise_UI_0.1_首页与设计系统_Codex开发规格_v0.1.md) · [UI 0.1 验收](design/ui-0.1-validation.md) · [UI 0.1.1 验收](design/ui-0.1.1-validation.md) · [素材与截图署名](design/assets-attribution.md) |
| Explore 目录、地图与独立故事页 | [0.1 实施取舍](engineering/explore-0.1-plan.md)及[验收](design/explore-0.1-validation.md) · [地图选型](engineering/explore-map-evaluation.md) · [0.2 地图验收](design/explore-0.2-validation.md)及[本地代理](engineering/amap-local-proxy.md) · [0.3 故事验收](design/explore-0.3-validation.md) · [归档 PR 草案](engineering/explore-draft-pr.md) |
| 文档迁移与归档 | [治理报告](governance-report.md) · [历史变更](../CHANGELOG.md) |

### 待导入与规划

缺少的目标架构和完整 UI/UX 原稿登记在外部资料清单。世界图鉴、商品热点等早期构想保留为候选，其实际阶段以路线为准。[待导入清单](external-imports.md) · [Explore 原提案](product/explore/overview.md) · [Living Picks 原提案](product/explore/living-picks.md)

### 历史图表与参考

早期故事地图和原型保留供追溯，来源与授权待核对。[故事地图](assets/user-story-map.png) · [流程原型](assets/wireframe-flow.png) · [主界面原型](assets/wireframe-main.png)
