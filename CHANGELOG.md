## v0.4 本地答辩候选 · 未发布

- 同源地图代理接入 Vite 和 Nginx。未配置或画布太窄时保留八城目录，不伪造地图署名。
- 诊断同会话同选项重试返回已有答案，原选择不明或改变时返回冲突。训练恢复记录绑定本人并拦截退出后的迟到响应。
- 新增[阶段报告](docs/engineering/report-archive.md)。只在匹配的学习库 V005 与画像库 V002、启用协调器的本机模式下归档。原学习流程不依赖 TC。
- [本地运行](docs/engineering/local-run.md#portable)使用当前源码构建。首次安装及已有库升级分开，升级前先停写并演练恢复。未授权更改既有业务库。

## v0.4 周期 F · 个人居住知识空间（PR #39）

- Explore 与 Living 支持收藏。最近阅读由用户开启，可逐条删除或清空。Compare 支持保存双城组合，重新打开时按首次方向读取最新统计。[使用与验收](docs/design/personal-workspace.md)
- Learning 升级至 V004，新增四张用户私有表。新库初始化、旧库预检、停启及三库恢复随版本更新。[升级与备份](docs/engineering/local-run.md#learning-v004)

## v0.4 周期 E · 隔离工程交付（PR #38）

- Linux Compose 支持按提交标记应用镜像、离线配置检查、日志轮转、恢复副本切换。
- 增加受保护的三库备份、新目标恢复及逐表回读，提供发布前数据库、镜像检查和应用回退方式。[实际证据与边界](docs/engineering/delivery-e.md)。

## v0.4 Learn D1 · 训练内容批准（2026-12-08，本地）

- 依据人工批准，微调 1005、1006、1019、1024、1029。五主题共 30 道正式获得训练资格，题号、难度与预设答案均保留。可逐题查看[批准版题文](docs/product/learn-cases.md)。
- 全新安装读取正式种子。已有 Learning 库使用[独立预检及升级入口](docs/engineering/local-run.md#d1-content-upgrade)。未改动真实业务库、表结构、原十道诊断题、五张学习卡、测评和训练规则。

## v0.4 批次 C · 本地发布候选（未发布）

- 修复 Search 和 Living 返回列表时丢失筛选、从导航重新进入后沿用旧滚动位置。公共关键词不写入地址或浏览器历史状态。
- 个人空间区分暂时读不到账号资料和认证失效；支持键盘重试，保留 401 登录返回行为。未更改后端认证或学习接口。
- 收录三条用户旅程的[本轮证据和发布前置条件](docs/engineering/release-readiness.md)，更新现行 API 和架构摘要；[30 道候选逐题清单](docs/product/learn-cases.md#c4-逐题审核清单)待人工审核，均未启用。没有业务迁移或中间件变更。

## v0.4 批次 B · 产品业务深化（本地，未发布）

- Learn 五个主题各补六道原创候选，三十题均停用，原诊断与测评规则保留。宿主机和 Compose 的全新安装读取同一候选种子。现有数据库不自动升级。
- My RentWise 新增按本人答题事实分页、筛选、统计、详情及只读错题复习；历史选择缺失时明确标识。接口和隔离 MySQL 实测见[学习历史](docs/engineering/api-v0.4.md#我的学习历史)。
- 公共导航新增知识检索，Explore、Living 和 Learn 公开简介共 33 条；[内容维护入口](docs/README.md#维护内容与公开检索)提供离线校验。Compare 增加只在当前页面计算的个人居住预算。
- 未增加后端服务、生产索引、数据表或缓存。Docker Engine 运行、GitHub 托管 CI 和生产部署沿用批次 A 的独立待验状态。

## v0.4 批次 A · 本地工程交付（未发布）

- 新安装可在独立 MySQL 上建立 Learning V003、Profile 和 Content，使用公开学习案例、八城资料及三城两项居民收支。新库入口拒绝接管已有库，原版本升级仍走维护窗口。
- 新增宿主机普通与技术展示模式、最小 GitHub Actions 配置及本地 Compose 入口。Compose 使用独立数据卷，默认保持管理端和应用入口在回环地址，SkyWalking 按需启用。
- 本次不更改四业务页面、认证、学习算法及 Outbox 契约。操作见[本地运行指南](docs/engineering/local-run.md)，本地通过项、阻塞与待验项分别见[交付记录](docs/engineering/delivery-a.md)。未发布远端 Release。

## 开发者运行指南与入口 · 2026-12-04

- 将四种运行方式集中到[本地运行指南](docs/engineering/local-run.md)，列出数据库基线、端口、就绪信号和退出方式。全新三库的统一初始化仍待验证，本机答辩包装器独立于仓库内的 Foundation 脚本。
- 根 README 保留实装截图、逐图许可、架构与验收证据，并增加源码入口和旧运行章节兼容链接。[文档索引](docs/README.md)按六类读者任务导航。

## 对外项目文档更新 · 2026-12-03（仅文档）

- 按当前源码与既有证据重整根 README：四业务真实内容规模、精选实装截图、四服务 Mermaid 架构、技术栈、工程亮点及启动流程。
- 同步导航、维护规则、当前架构和 Roadmap 的现行摘要；保留后续历史条目的原日期、失败结果与当时状态。Backend Foundation 本地完成不代表生产交付；Compare 统计调查尚未入库。
- 答辩持续启动脚本仍为未提交本地工作，不纳入本次文档提交；README 区分本地包装器与仓库内 Foundation 验收入口。已核验截图按原文件复制，保留逐图署名、许可和脱敏范围。
- 仅做文档链接、Git 差异与敏感信息静态检查；未启停服务、构建、测试或修改业务代码。

## Backend 03本地实现与隔离验证 · 2026-12-01

- Profile checkpoint用户锁、重复/旧版本幂等及ack版本确认；推荐计划原子版本upsert。
- Outbox原子领取、租约与令牌隔离、有界退避和FAILED留档；恢复画像及推荐计划，提交后失败明确PENDING。
- 提供V003预检/DDL/受控重入队和备份恢复说明；现有业务库未迁移，原服务未启停。
- 隔离MySQL、HTTP故障夹具及子JVM租约恢复证据分开保留；历史502精确根因和新版完整服务联调未关闭。详见[Backend 03规格](docs/engineering/backend-03-failure-recovery.md)。

## Backend 02本地阶段交付 · 2026-12-01（仅文档收尾）

- 依据2689a4a实现及既有V002迁移、单/双Learning证据，完成本地持久化与并发正确性验收；同步唯一规格、Roadmap、当前架构/API和导航状态。
- 双实例同载荷测评首次完成的Profile同步502、未确认根因及跨服务恢复边界移交Backend 03；原始失败保留，不宣称全链路或生产通过，移交不代表授权实施。
- 本轮不修改业务代码、不重复测试、不启停服务；仅做文档、Git及敏感信息检查，本地提交不推送。

## 文档治理与Integration v0.3合并 · 2026-11-29

- 将origin/feat/v0.4-microservices的65fe3d2（PR #19，含d874911）合入docs/product-governance，保留6072e72治理成果及双方历史。
- 逐段解决导航与Integration规格冲突，完整保留v0.3实现/验收正文及唯一愿景、路线入口；同步README、Roadmap和架构中的当前集成状态。
- 下方治理记录的“独立分支”是6072e72编制时事实。当前Phase 02仍进行中、v0.4范围待定；本次仅文档静态检查，没有重新执行既有业务测试。

## 产品规划治理 · 2026-11-29（仅文档）

- 建立唯一Product Vision和五阶段Product Roadmap；四业务并列，My RentWise为个人空间，当前Phase 02前端优先。
- 同步根入口、维护规则、导航、当前四模块三库架构与Content公共API入口；保留学习契约和历史验收。
- 标记历史Explore/Living Picks、首页旧状态及地图PR草稿；长期构想不自动批准。当前基线459cdd2，Integration v0.3 / d874911仍在独立本地分支，v0.4范围待确认。
- 仅做文档链接、状态和Git差异检查；不修改或运行代码、服务、数据库，不将历史测试结果当作本轮运行结果。

## UI 0.1 联调 · 2026-11-14

- 验证真实注册、登录、JWT恢复、退出与学习入口；真实诊断初始化后五主题画像成功。
- 新账户未初始化画像502作为既有后端边界记录，不修改后端。
- 按路由懒加载，补充真实/模拟回归脚本与持久截图来源说明。

## UI 0.1 · 2026-11-13（本地待验收）

- 新增中性设计 tokens、住宅科普轮播/详情与合体登录首页，统一注册页样式。
- 保留真实认证与学习路由，增加表单提交防护、键盘焦点与图片降级。
- 当前使用标注占位素材；真实后端联调和最终摄影待完成。

## 文档治理 · 2026-11-13（不改变代码版本）

- 建立导航、当前架构证据与维护规则；保留历史正文，导入产品原稿并列出缺失材料。

# Changelog


## v0.3.0

### Added

- Vue 3 + TypeScript 前端
- 用户注册、登录和学习中心页面
- 十题初始诊断流程
- 五主题学习画像可视化
- 自适应训练与即时反馈
- 五题阶段测评流程

### Improved

- 打通前端与后端学习业务闭环
- 展示个性化训练推荐
- 统一处理受保护接口的 401 认证失效
- 完善项目启动和交付说明

### Architecture

- 保留模块化单体架构
- 复用 User / Training / Profile / Plan 模块
- 暂不引入分布式中间件

---

## v0.2.0

### Added

- Username/password registration and login
- BCrypt password hashing
- JWT access-token authentication
- Spring Security stateless authentication
- LEARNER / CONTENT_EDITOR / ADMIN roles
- Authenticated CurrentUser context
- Diagnosis and assessment session ownership validation

### Changed

- Learner-facing APIs no longer trust client-provided userId
- Diagnosis, training, profile and assessment flows use authenticated identity

### Fixed

- Concurrent duplicate username registration returns 409 Conflict
- Unlisted endpoints default to authenticated access

---

## v0.1.0

### Added

- Modular monolith MVP
- Initial diagnosis workflow
- Five-topic Mastery profile
- Weak-topic adaptive training
- Learning feedback and learning cards
- Stage assessment workflow
- User / Training / Profile / Plan module boundaries
