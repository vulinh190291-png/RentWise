# RentWise Product Roadmap｜唯一总体开发路线

> Version: 1.26（本地答辩候选）
> Status: Approved（五阶段框架保留，2026-12-02 确认下一阶段为 Phase 03 内容与数据体系建设）
> Implementation: Partial（Backend Foundation 本地验收完成，生产部署、全站人工与真机验收待完成）
> Project: RentWise v0.4 及后续演进
> Baseline: `fe48938`（周期 E 已集成），个人空间已随 PR #39 进入开发分支 `54a7055`
> Owner: 项目负责人（阶段执行与验收负责人待指定）
> Updated: 2026-12-22
> Source: 用户确认的五阶段路线、既有规划审计与模块规格；Backend 01本地阶段收尾与Backend 02明确授权，历史验收保留原日期与环境

2026-12-08，D1–D3 已同步至开发分支和 main。周期 E 的宿主机隔离 MySQL 恢复及托管 Ubuntu 普通 Compose 安装、浏览器业务闭环、停启和三库恢复均通过，部署 PR 待审。[周期 E 检查点](../engineering/delivery-e.md)保留成功、失败及回滚边界。Phase 05 的公网、生产密钥、地图授权和物理设备仍需另行确认。

2026-12-09，周期 E 随 PR #38 合入。周期 F 在 Phase 04 范围内实现三类个人资料，沿用 Phase 05 的隔离部署与恢复验收。交付边界为一个待人工评审的 PR。物理真机、地图生产授权、跨版本生产回退与正式部署仍需独立验收。[个人空间与验收检查点](../design/personal-workspace.md)

## 当前优先级与状态口径

2026-12-22，候选版在 Phase 04/05 范围内修复诊断同选项重放和训练换号隔离，完善真实地图同源请求，新增[测评报告归档](../engineering/report-archive.md)。学习事实仍走 Outbox，归档另用 Seata AT。首轮隔离实测两次提交、两次回滚通过。新库 Learning V005、Profile V002。现场模式、最终包与解压复查按本次交付证据分别签收。原生窄屏版权、物理真机、地图生产授权与正式部署仍待独立确认。

2026-12-08，D3 完成 Compare 2025 年居民收支扩充。八城收入、六城消费共 14 条数值在隔离 Content 库完成核验，保留原 9 条定性观察。哈尔滨未核到全体居民消费合计，黄山消费尚待核到官方原件。既有业务库未写入。来源、维护口径及 56 个有向组合的真实接口结果见[Compare 规格](../design/compare-v0.1.md#2025-全年居民收支)。

2026-12-08，D2 本地浏览器走查、定向修复及真实学习旅程 C/D 已完成。隔离账号实际作答原题 1 和 D1 新增训练题 1001，诊断、训练、测评共留存 17 条答题事实及五主题画像。再次登录可查错题、继续训练并返回公共内容，Supervisor 已正常停止。公共阅读、真实 Content 比较、高德本机地图及学习异常状态的夹具证据分别保留。物理手机和平板体验、高德窄屏版权及公开展示条件仍待确认，见[体验评审与十分钟真机清单](../engineering/release-readiness.md#d2-体验评审)。五阶段路线不变。

2026-12-08，D1 的 30 道 Learn 案例经项目负责人批准。五处表述微调已纳入正式训练种子。新库训练可选 40 道，其中原 10 道可用于诊断，测评规则未变。已有库须单独安排内容升级，此次不自动写入。见[逐题记录](learn-cases.md)与[升级步骤](../engineering/local-run.md#d1-content-upgrade)。本批准仅涉及 D1。

历史记录 · 2026-12-07 批次 C 完成本地集成审查和三个用户旅程的浏览器评审，保留原五阶段路线。候选版修正目录返回、账号资料临时故障提示及过时摘要。当时待办为开发分支人工审查、候选案例签审和独立部署验收。[版本范围、遗留项与集成顺序](../engineering/release-readiness.md) · [候选题审稿表](learn-cases.md#c4-逐题审核清单)。本轮不批准生产发布或新的产品专项。

历史记录 · 批次 B 本地实施收尾时，五主题各六道候选录入独立种子，当时均未启用。[候选审稿](learn-cases.md) · [内容维护与公共检索](../README.md#维护内容与公开检索)。My RentWise 已支持私有历史与只读错题，Learning 在真实 MySQL/JWT 环境核对了两个账号的分页、筛选、详情与归属。32,000 条合成事实的查询测量未显示需要部署候选索引，保留 V003。[API 与测量](../engineering/api-v0.4.md#我的学习历史)。Compare 的个人预算仅在前端本地计算，见[预算口径](../design/compare-v0.1.md)。本次完成 B0–B6 的限定范围；不代表 Phase 03/04 整体签收。

批次 B 从本地 `17ad74c` 开始。批次 A 的宿主机真实学习闭环与重启保留已通过，Docker Engine 和托管 CI 仍独立待验。本轮恢复 Phase 03 的五主题训练候选与内容维护，并限定实施 Phase 04 的个人只读历史、错题阅读、公共内容检索与查询测量。Compare 仅增加本地个人预算。候选稿需人工审核，维持原十道诊断题和测评规则。不建设 CMS、缓存或新的总体路线。

2026-12-06，批次 A 在不扩展业务内容的前提下补齐本地工程交付。范围为独立新库、可配置启动、基础 CI 和本地 Compose；各项的实际运行证据与发布前限制见[交付检查点](../engineering/delivery-a.md)。远端 CI、生产安全、备份恢复及发布签收仍独立验收，不因此进入下一批次。

2026-12-06，Phase 03-D 本批授权限于北京、上海、苏州的 2025 全年居民人均可支配收入和消费支出。六条观察值已入本机 Content 库，三组双城正反向比较及缺失侧已验证。其余城市、指标及后续更新责任待确认。见[Compare 规格及公报原文](../design/compare-v0.1.md#2025-全年居民收支)。

2026-12-06，诊断与测评已在本地分支接入 Backend 03 完成结果提示，原请求重放和桌面、移动模拟视口的浏览器夹具验证通过。真实浏览器与后端联调、人工体验仍待验。[恢复契约与本轮验收](../engineering/backend-03-failure-recovery.md#诊断与测评的完成结果提示2026-12-06)

历史状态（2026-12-03）：当时确认技术答辩准备优先，当前业务开发及 Phase 03 内容扩充冻结。沿用现有 Foundation 能力整理持续运行环境与证据，答辩后恢复内容建设需另行确认。操作入口见[本机持续答辩说明](../engineering/local-run.md#defense)，五阶段路线和历史验收记录继续有效。

**内容阶段进度（答辩冻结前）：Phase 03 内容与数据体系建设。** Explore 首批八城档案已各自关联一篇居住故事，Phase 03-C Living 的三个栏目各四篇。两批内容均已进入开发集成基线 d4ce3ec（含 PR #31）。其余业务内容范围、Compare 指标口径及维护责任待确认，前端人工点击与真机验收继续保留。[Explore 内容规格](explore/city-sources.md) · [Living 规格与逐图授权](../design/living-v0.1.md)

遵循[唯一产品愿景](vision.md)。**2026-11-30用户已确认后端优先、前端冻结功能扩展；Backend 01服务通信标准化本地阶段验收完成。** 这明确调整此前前端优先要求，但不表示Phase 02/03/04整体完成；2026-12-01用户确认Backend 02本地持久化与并发正确性验收完成；随后用户授权Backend 03，已完成本机 V003、正常五实例联调与隔离整服务故障恢复，本地阶段验收完成。历史 Profile 502 精确归因移交 Backend Final。Backend 04 已获授权，Gateway 鉴权、CORS 与 Nacos Config 已实现，6 项定向测试通过。真实登录链路及同一 Gateway 进程的 Nacos 刷新已通过，临时配置和进程已确认清理，Backend 04 本地阶段结束。Redis 等后续专项仍待授权。见[Backend 01规格与证据](../engineering/backend-01-service-discovery.md)。

2026-12-02，Backend 05 本地阶段验收完成。OAP 匹配四服务注册及三条调用边。八城目录返回 200（客户端 420.8 ms），未初始化画像返回 404（384.7 ms），同一条画像 trace 经 Learning 的 RestClient 到达 Profile，并在 Profile 入站定位到 404。注册、登录、目录和画像四类样本通过隐私检查。[Backend 05 规格与证据](../engineering/backend-05-observability.md)

Backend 06 的两项定向测试及本机固定地址专项已通过。真实目录限流、画像熔断及 Worker 恢复均已取得脱敏证据。[Backend 06 唯一规格](../engineering/backend-06-sentinel.md)

2026-12-02，Backend Foundation 达到本地退出条件。联合运行 `rentwise-foundation-g2eajo8x` 验证了 Nacos Discovery/Config、Gateway JWT、Sentinel、四服务 Agent 注册、京沪比较及学习闭环。同批四包的 `rentwise-foundation-_ukado6y` 定向补验取得京沪比较 Gateway → Content 的真实跨进程引用。Phase 04 业务深化及 Phase 05 生产交付保留各自退出条件。[联合验收与 Trace 证据](../architecture/current/v0.4.md#本地分布式追踪) · [Foundation 运行说明](../engineering/local-run.md#foundation)

历史本地交付：[Backend 02业务正确性与并发控制](../engineering/backend-02-business-consistency.md)。本地退出条件已满足：保留重复/并发/异载荷/状态/回滚/快照乱序定向证据，V002已于2026-11-30迁移至本机学习库，单实例正常闭环与双实例首次完成竞争完成实测。隔离MySQL证明回滚/MVCC等边界，真实HTTP证明所列单/双实例场景，二者不混写。

Backend 03移交输入：双Learning同载荷测评首次完成时8187出现一次Profile InternalServerError→502，本地仅保存一份事实/Outbox；后续画像可读不等于失败请求自动恢复。原始失败、时间、userId=17/会话23及证据路径保留于Backend 02规格；具体根因需Profile脱敏异常堆栈确认。当前交付：[Backend 03最终一致性与故障恢复](../engineering/backend-03-failure-recovery.md)，已完成用户checkpoint锁、Outbox原子领取/租约/令牌隔离、有界重试/FAILED保留、画像与推荐计划恢复。本地退出条件已满足：业务库 V003、双 Learning 首次完成竞争、双 Profile 停机及受控重入队均有真实记录；独立库与完整服务的任务 75 在慢响应和持有者进程中断后，由另一 Worker 自动接管，画像与计划追平。原五实例已复核正常。历史 502 堆栈缺失、生产容量/告警及人工提示验收等边界移交 Backend Final，详见规格。

Backend 01退出证据：真实正常学习链路、双实例分配、单实例可用/无实例502、恢复后画像一致、fixed定向调用与discovery环境恢复；凭据临时上下文已按规格清理，脱敏记录和数据库测试账号保留。真实慢响应仍仅有HTTP夹具/契约证据，生产环境及后续一致性专项待办不关闭；不将本地阶段完成解释为生产发布或后续专项实施授权。

前端人工待办保留：全站视觉及实际点击、物理真机、键盘/无障碍人工复核、地图版权与授权、生产部署验收。自动化或历史HTTP结果不能替代人工签收。

“已实现”需对应代码基线；“已验证”限定报告中的环境与用例；“已集成”只指核对过的分支历史；“已发布”需独立部署验收。历史报告的通过结果不转写为本轮重新通过。

历史合并证据：Integration v0.3的 `d874911` 已通过PR #19进入开发基线 `65fe3d2`，此前将其合入 `docs/product-governance`，保留治理提交 `6072e72`。v0.1–v0.3的实现及既有验收记录均已集成；这不等于全站人工、真机或生产验收完成。2026-11-30前端实施时点（历史）：用户已授权Integration v0.4-A全站视觉与动效精修，基于ed53351在feat/integration-v0.4完成本地实现与定向检查，待视觉评审；随后v0.4-B移动端与交互优化已获授权，在fb68bb6基础上完成本地实现与定向验证；C组件治理/性能优化也已获授权并基于01ac580完成本地实现，原大包警告已消除，测量边界见规格；其他v0.4子阶段尚未批准。具体决策、前后截图与证据见[唯一Integration规格](../design/integration-v0.1.md)。

历史时点：6072e72编制时基线为459cdd2，v0.3当时只在独立分支；该记录见[治理报告](../governance-report.md)，不再作为当前未集成状态。此前合并轮只处理文档语义冲突；本轮v0.4-A/B/C定向视觉/夹具验证见Integration规格，不等于重跑真实业务。

## 五阶段路线

五阶段框架保留。2026-11-30 起先行实施的后端基础专项已完成本地验收，2026-12-02 确认下一阶段为 Phase 03。

| 阶段 | 范围 | 当前状态 | 进入依赖 | 退出条件 | 现有规格与证据 |
| --- | --- | --- | --- | --- | --- |
| Phase 01 | 四大核心业务 MVP 与基础架构 | MVP主体已落地，已有局部真实验收；正式阶段签收待确认，不是生产完成 | 四业务边界、内容来源、学习契约及独立数据归属明确 | 四业务核心路径可用；MVP证据和例外清楚；未实现/未验证项进入待办，不伪造完整内容或可比数据 | [Explore集成](../design/explore-integrated-validation.md)、[Living](../design/living-v0.1.md)、[Compare](../design/compare-v0.1.md)、[学习API](../engineering/api-v0.4.md)、[当前架构](../architecture/current/v0.4.md) |
| Phase 02 | 前端产品完善：Integration v0.1–v0.4、全站视觉交互验收 | 实现已合入b1fc3dd；**冻结功能扩展、保留人工验收待办**；其余v0.4待定义 | Phase 01可用业务及真实数据契约；保留学习规则、素材许可和公共布局 | v0.3集成项已完成；v0.4-A/B/C按已授权范围验收，其余范围先确认再实施；四业务/个人空间导航、登录返回、响应式、键盘、动效和异常状态验收；用户全站视觉与人工交互签收，真机结果和遗留项明确 | [Integration唯一规格](../design/integration-v0.1.md)、[Homepage](../design/homepage-v0.1.md)、[首页验收](../design/homepage-v0.1-validation.md)；v0.3实施与验收已保留于同一规格 |
| Phase 03 | 四业务内容与真实数据体系建设 | **进行中，D1 的 30 道 Learn 案例已获准用于训练，已有库按需升级。已提供离线内容校验**。Explore 首批八城档案、住宅样本与八篇故事及 Living 三栏目十二篇已进入开发集成基线 d4ce3ec；Compare 在九条定性资料基础上已核八城收入、六城消费 | Explore、Living 本轮内容范围已确认；其余业务的内容范围及维护责任待明确 | 各业务约定的首批内容范围完成评审；摄影许可可追溯；Compare所选指标有来源、时期、单位、口径；缺失/不可比正常表达；建立更新责任和复核规则 | [城市与摄影来源](explore/city-sources.md)、[素材记录](../design/assets-attribution.md)、[Living](../design/living-v0.1.md)、[Compare数据契约](../design/compare-v0.1.md) |
| Phase 04 | Java后端业务深化：学习历史、内容检索、Redis、SQL优化、服务稳定性 | Backend 01 本地验收完成，Backend 02本地持久化与并发正确性验收完成，Backend 03 本地最终一致性与故障恢复验收完成；[Backend 04](../engineering/backend-04-security-config.md) 本地阶段验收完成；[Backend 05](../engineering/backend-05-observability.md) 本地真实追踪验收完成；[Backend 06](../engineering/backend-06-sentinel.md) 本地稳定性专项已通过，Foundation 联合业务与跨进程追踪本地验收完成 | Backend 01依用户授权先行；批次 B 已授权个人学习历史、公共内容检索与查询实测，其余业务深化另行确认 | 学习历史/检索的约定契约及真实数据链路通过；Redis用途、失效与降级经过验证；SQL优化有前后测量依据；故障、重试、超时与数据一致性达到约定标准 | [Backend 01本地验收](../engineering/backend-01-service-discovery.md)、[Backend 02](../engineering/backend-02-business-consistency.md)、[Backend 03](../engineering/backend-03-failure-recovery.md)、[API入口](../engineering/api-v0.4.md)、[架构](../architecture/current/v0.4.md)、[画像边界](../engineering/profile-502-investigation.md)、[Compare](../design/compare-v0.1.md)；其他专项方案尚待制定 |
| Phase 05 | Linux、Docker、生产部署与项目交付 | 已开展本地可复现交付子项，生产验收未完成 | 前述阶段交付清楚；目标环境、授权、密钥管理、数据备份及发布责任明确 | Linux/Docker部署可复现；生产配置、健康检查、备份恢复与回滚有证据；地图许可/版权/代理安全完成发布审查；部署、运行及交付资料齐备并经确认 | [本地运行指南](../engineering/local-run.md)、[本地地图代理边界](../engineering/amap-local-proxy.md)、[地图发布待办](../design/explore-integrated-validation.md)、[外部资料清单](../external-imports.md)；生产方案待制定 |

Phase 04中的Redis是后续路线方向；缓存对象、TTL、失效策略及引入必要性仍需专项设计，不提前安装或宣称已接入。本轮后端先行依据用户明确授权，Backend 03 已经 PR #24 合入，Backend 04 限定为入口鉴权和配置刷新。

## 现有成果与必须保留的边界

| 业务/能力 | 现有成果 | 尚未完成或不得扩大声明的部分 |
| --- | --- | --- |
| Explore | 八城目录、真实地图本地接入、本地内容分支八城各一篇故事与逐图授权；首页精选北京、上海、苏州 | 世界地图及更多城市未实现；窄容器原生版权文字问题暂停排查，仍待官方确认；生产授权和代理安全未验收 |
| Living | 三类各四篇专题，分类与独立阅读，Phase 03-C 本地内容建设完成 | 初版居住好物示例仍使用已标注摄影占位；不是Living Picks商品热点或推荐算法 |
| Compare | 独立content-service和四表内容库、双城六维与可比性状态、真实本机联调与本地个人预算工具 | 九条定性资料及 14 条居民收支数值已在隔离库验收。黄山与哈尔滨的全体居民消费、八城通勤数值待核验；真机与生产验收待完成 |
| Learn | 认证、诊断、画像、训练、测评，个人只读历史与错题复习 | 没有历史题目快照，未留存的原始选择不推算；临时回执刷新/退出清空；未初始化与部分画像缺失共用404 |
| 公共体验 | 编辑式首页、统一公共布局、My RentWise和专注学习体验；v0.3跨业务实现及既有验收已集成 | v0.4-A/B/C已随PR #21合入b1fc3dd，冻结扩展，其余范围未批准；人工/真机/生产验收不能由夹具测试代替；C已消除原>500kB分块警告；首屏摄影与生产性能仍需独立验收 |

## 历史长期构想与候选事项

以下保留讨论价值，**不自动批准、不承诺版本或顺序**：

- Explore全部目标城市覆盖、世界居住文化图鉴、主题图层与国际化：原[Explore提案](explore/overview.md)。城市范围、内容能力、地图授权及来源需要另行确认。
- Living Picks场景热点、商品外链或商业合作：原[Living Picks提案](explore/living-picks.md)。它不是当前Living定位的替代品；不得直接启动电商交易。
- F07情境模拟、F08决策复盘、F09学习路径：历史索引中的学习构想，尚缺独立现行规格；本次不批准算法或新学习规则。
- User/Training/Profile/Plan进一步独立仍为历史候选。服务发现已按 Backend 01 落地，Seata 限于本地测评报告。SkyWalking 和 Sentinel 的本地实施范围分别见 Backend 05、06。
- 内容CMS、收藏、个性化推荐、多时期城市比较：按真实需要另行定义，不因数据模型可扩展就视为承诺。

## 阶段确认与维护

待项目负责人确认：Phase 01正式签收及例外、Integration v0.4-A/B/C视觉与交互签收及其余v0.4范围、全站人工/真机验收清单、Phase 03其余业务首批内容和指标口径、Phase 04技术量化目标、Phase 05部署与交付环境；具体负责人和日期尚未指定。不得填入虚构期限。

路线变更须同步当前状态、依赖、退出条件和对应规格；历史验收保留原日期与环境。模块文档不再维护相互竞争的总体路线。Backend 01已随PR #22集成；Backend 02本地阶段已完成并随PR #23进入8c47f67，Backend 03 已完成本地阶段验收，非阻塞项移交 Backend Final，前端人工验收作为独立待办保留；此前前端优先和A/B/C实施记录为历史，不覆盖本次调整。本机 V003 已在单独授权的维护窗口完成，生产部署仍按 Phase 05 验收，Backend 04 已满足一次真实鉴权链路及一次无重启刷新的本地退出条件，其他专项仍需单独授权。

[产品愿景](vision.md) · [文档导航](../README.md)
