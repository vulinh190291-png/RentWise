# RentWise 文档导航

> Status: Draft
> Implementation: Not applicable
> Baseline: v0.4 文档治理
> Owner: TBD
> Updated: 2026-12-03
> Source: 本地仓库与实际原稿

## 唯一产品依据与当前优先级

[Product Vision｜唯一产品愿景](product/vision.md) · [Product Roadmap｜唯一总体路线](product/roadmap.md)。四核心业务为Explore、Living、Compare、Learn，My RentWise为个人空间；面向年轻人及有迁居需求的人群，帮助建立独立的居住世界观。

**当前：Backend Foundation 本地验收已完成；Phase 03-B Explore 八城八篇、03-C Living 三栏目十二篇已在当前内容分支完成。2026-12-03 答辩准备优先，业务与内容扩充冻结；Compare 统计调查尚未入库。** 联合业务冒烟与同批四包的 Compare 追踪补验证据见[当前架构](architecture/current/v0.4.md#本地分布式追踪)。

历史阶段记录：2026-11-30用户已调整为后端优先、前端冻结扩展；[Backend 01服务通信标准化](engineering/backend-01-service-discovery.md)本地阶段验收完成；真实慢响应、生产环境及后续一致性专项待办保留。Phase 02人工/真机验收继续保留，[Backend 02本地持久化与并发正确性验收完成](engineering/backend-02-business-consistency.md)，保留迁移及单/双实例真实证据；Backend 02已随PR #23合入8c47f67；[Backend 03唯一规格](engineering/backend-03-failure-recovery.md)记录本机 V003、五实例联调与独立环境自动恢复，历史 502 精确归因移交 Backend Final。Backend 04 已完成真实鉴权与无重启刷新的本地验收。Integration v0.1–v0.3已集成；v0.3实现d874911经PR #19合入开发基线65fe3d2，此前与文档治理6072e72共同经PR #20进入ed53351；v0.4-A/B/C视觉动效、移动交互及组件/性能优化已随PR #21合入b1fc3dd，定向验证证据保留，见Integration规格；其余v0.4范围仍待确认。每阶段依赖、退出条件及候选事项只在路线维护。

权威分工：愿景管定位，路线管阶段，模块规格管契约，架构/API管当前事实，验收报告管特定基线证据，ADR管历史决策。历史提案不覆盖现行要求；代码存在、通过测试、人工签收、已合并和生产发布分别标注。

## 当前、目标与历史
技术答辩的持续启动、停止、控制台地址及备用证据清单见[README 答辩运行说明](../README.md#技术答辩持续运行环境2026-12-03)。本轮以演示环境准备为优先，业务开发冻结。

先读[项目入口](../README.md)、愿景与路线，再读当前架构和相关模块规格。新文档统一填写 Status、Implementation、Baseline、Owner、Updated、Source。Status 使用 Draft / Approved / Implemented / Archived；Implementation 使用 Not started / Partial / Verified / Not applicable。未知事实标 Unverified；Approved 不等于已开发。

| 分类 | 入口 | Status / Implementation | Baseline |
| --- | --- | --- | --- |
| 产品总纲 | [愿景](product/vision.md) | Approved / Not applicable；定位与原则已确认 | 1.0 |
| 总体路线 | [五阶段路线](product/roadmap.md) | Approved / Partial；Foundation 本地完成、首批 Explore/Living 内容完成，答辩期冻结扩充 | 1.15 |
| 当前 | [架构、代码与测试证据](architecture/current/v0.4.md) | Draft / Partial；四模块三库，历史运行证据与生产边界分开 | v0.4 |
| 当前 | [v0.4 API总入口](engineering/api-v0.4.md) | 学习14接口+Content公开3接口；历史验证范围见各模块报告 | v0.4 |
| 当前 | [运行说明](../README.md) | 普通开发、Foundation 复现与本地答辩入口；答辩包装脚本尚未纳入文档提交 | v0.4 |
| 历史提案/内容来源 | [Explore 构想](product/explore/overview.md) · [城市来源](product/explore/city-sources.md) | 原稿保留；现行目录、地图与故事见集成验收 | Explore 0.1–0.3 |
| 历史候选 | [Living Picks](product/explore/living-picks.md) | Draft / Not started | proposal v0.1 |
| 历史 | [架构](architecture.md)、[API](api.md) | Archived / Not applicable | v0.3 |
| 历史 | [MVP](product/mvp.md) | Archived / Not applicable | v0.1 |
| 历史 | [设计](versions/v0.1/design.md)、[实现](versions/v0.1/implementation.md) | 历史索引分类 / Not applicable | v0.1 |
| 历史 | [认证设计](versions/v0.2/auth-security-design.md)、[认证实现](versions/v0.2/auth-security-implementation.md) | 历史索引分类 / Not applicable | v0.2 |
| 治理 | [迁移与验收报告](governance-report.md) | Draft / Not applicable；历史记录及本轮规划治理 | 2026-11-13 / 2026-11-29 |

治理首轮文档 Owner 为 TBD、Updated 为 2026-11-13；后续更新以各文档元数据为准，历史原始版本保持不变。

## Backend 06 服务稳定性

[Sentinel 规格与验收](engineering/backend-06-sentinel.md)记录本地开关、目录 429、画像熔断和恢复边界，以及一条真实验收命令。

## Backend 05 本地追踪

四服务本地真实追踪已于 2026-12-02 通过验收。启动命令、三条拓扑边、两次请求的耗时及画像 404 定位证据见 [SkyWalking 工程规格](engineering/backend-05-observability.md)。

## Backend 04 当前交付

[认证安全与配置中心](engineering/backend-04-security-config.md)记录公开接口、入口 JWT、跨域、城市目录缓存配置及已完成的本地验收与清理证据。

## Backend 03 本地交付

[最终一致性与故障恢复唯一规格](engineering/backend-03-failure-recovery.md)：Implemented / Partial；本地代码与隔离MySQL、HTTP夹具、子JVM租约恢复证据分开记录。V003维护窗口、Profile先行升级、API兼容和最少人工补验均在同一规格维护。

## 待导入与规划
- v1.0 目标架构、服务清单、API/DB 及分阶段验收原稿未找到，不制造假正文。
- 独立 UI/UX 规范未找到；Explore 内含 Apple-inspired 方向，但不替代完整规范。`docs/design/uiux-guidelines.md` 待原稿提供后导入。
- F07情境模拟、F08决策复盘、F09学习路径为历史规划候选；与世界图鉴、Living Picks等统一进入路线候选清单，不自动批准实施。
- 课程Word、交付ZIP和外部图片的保留/查找记录以治理报告所记日期为准，本轮未重新盘点外层目录；不创建空目录或占位 PRD。

## Homepage v0.1 现行首页设计

[唯一现行首页规格](design/homepage-v0.1.md) · [轻量决策 ADR-001](design/homepage-adr-001.md)。Editorial Lifestyle × Interactive Exploration；方向与五区结构已确认，[首轮公共首页桌面与手机视觉方向已通过](design/homepage-v0.1-validation.md)，公共导航与真实学习闭环自动化、只读数据库对照已通过；人工点击仍待独立验证。Explore集成已合入开发基线、Learn已实现、Living前端MVP已实现、Compare内容服务与前端MVP已实现（历史运行证据见各模块与Integration规格，本次仅文档检查）。下方UI 0.1资料保留历史依据，不作为并行的新首页规格。

## UI 0.1 历史前端实施

[批准的首轮规格](design/RentWise_UI_0.1_首页与设计系统_Codex开发规格_v0.1.md) · [实施与验收](design/ui-0.1-validation.md) · [素材来源](design/assets-attribution.md)。首页与设计系统、真实认证链路及诊断初始化已验收；UI 0.1.1 已导入核验来源的摄影，完整 UI/UX v1.0 原稿仍缺失。画像状态修复与学习闭环补充验收由独立 Fix PR 交付。

[UI 0.1.1 视觉精修验收](design/ui-0.1.1-validation.md)：桌面首屏、响应式与授权摄影；该阶段报告保留当时评审状态，当前首页与登录分别以Homepage和Integration规格为准。

## Explore 当前实现与历史阶段

当前内容规模为八城档案、空间样本与八篇故事；新增五篇沿用原阅读页，首页保持三城精选。现行内容与摄影记录见[八城内容规格](product/explore/city-sources.md)。下列 0.1–0.3 报告保留各自日期与当时规模。

[Explore 0.2 地图接入与验收](design/explore-0.2-validation.md)：真实高德 SDK 本地接入；0.2.1 同排布局、原生标签避让与静态坐标核验，320/390px 原生版权显示仍阻塞完整验收，详见最终检查；公网部署仍未验收。

[高德本地代理启动与接入](engineering/amap-local-proxy.md)：仅本机开发；真实 SDK 联调结果以 Explore 0.2 验收追加记录为准。

[实施与验收](design/explore-0.1-validation.md) · [地图技术验证](engineering/explore-map-evaluation.md) · [实施计划与取舍](engineering/explore-0.1-plan.md) · [内容来源](product/explore/city-sources.md)。这是0.1历史交付：当时先做公开列表与详情；随后已接入地图并集成故事。世界地图仍为候选，Living Picks未实施，房源搜索不属于现行范围。

## 历史图表与参考
[故事地图](assets/user-story-map.png) · [流程原型](assets/wireframe-flow.png) · [主界面原型](assets/wireframe-main.png)。仅供追溯，不作为新 UI 基准；来源与授权待核对。

完整[外部资料待导入清单](external-imports.md)记录缺失原稿、目标路径与导入条件。

## 缺陷调查与业务验收

[新用户画像502调查与真实学习闭环](engineering/profile-502-investigation.md) · [只读数据库核对SQL](engineering/profile-readonly-check.sql)。独立修复分支已通过 48 项后端测试、8 项浏览器契约检查及重启后的真实业务闭环；Workbench 对照计数与验证边界见报告。

[旧Explore 0.2 Draft PR文案](engineering/explore-draft-pr.md)（Archived，仅供追溯；不作为当前PR操作指令）。
[Explore 0.3 城市故事验收](design/explore-0.3-validation.md)：三城市独立阅读体验，三城授权摄影与文化内容，原比例排版及阅读导航；无地图依赖。

[Explore 地图与城市故事集成验收](design/explore-integrated-validation.md)：已合入开发基线，地图与三城阅读链路；窄屏版权问题暂停排查，仍为发布前待确认事项。

## Living 居住灵感

[唯一Living v0.1规格与验收](design/living-v0.1.md)：公共分类目录与三篇编辑专题已实现，待视觉和内容评审；不是Living Picks商品推荐。

## Compare 城市生活图鉴

[唯一Compare规格、API与启动验收](design/compare-v0.1.md)：独立内容服务与六维前端已实现；真实服务注册和Gateway8085联调已通过，数值资料与生产验收待补。

## Integration 全站公共体验

[唯一 Integration 规格与验收（当前v0.4-C）](design/integration-v0.1.md)：共享公共布局、导航与安全登录返回；v0.3加入城市比较参数、编辑式延伸阅读、继续探索与返回位置恢复；真实只读检查、认证夹具与既往学习闭环分开记录。

本轮治理范围与静态验收见[治理报告最新记录](governance-report.md#2026-11-29-产品规划治理)。不以本轮文档提交代替产品、真机或生产验收。

Integration v0.4-A：保留成熟构图的视觉/动效精修，已有定向夹具与构建结果、前后截图索引；待用户视觉评审，不替代真实业务或生产验收。

Integration v0.4-B：移动菜单与断点焦点、Compare选择/六维导航/重试状态、登录注册表单可读性；保留A构图，模拟视口与夹具验证见同一规格，真机验收待完成。

Integration v0.4-C：组件与样式按页导入、三处来源列表共享、屏外摄影连接与失败尺寸、静态目录缓存；原大包警告消除，原始性能测量及超时调查见同一规格，生产性能不由本机模拟结果代替。
