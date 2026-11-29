# 文档治理与迁移验收报告

> Status: Draft
> Implementation: Not applicable
> Baseline: v0.4 / 25e67be3b43dc2dae35af57bd0da94acd86ecec9
> Owner: TBD
> Updated: 2026-11-13
> Source: 本地仓库、配置、源码与工作目录原稿

## Phase 0 审计
真实仓库位于工作目录的 `项目实施/RentWise`。原分支 feat/v0.4-microservices，工作区干净；创建 chore/docs-governance。本地 main 仍包含 src 单体结构，未切换或改动。未联网刷新远程。
读取 README、CHANGELOG、架构/API/MVP，枚举文档与授权工作目录资料（排除依赖与构建目录），核对配置、Controller 和 RemoteProfileFacade。未运行服务或业务测试。

## Phase 1–3 变更表
| 原位置 | 处理/目标 |
| --- | --- |
| README.md、CHANGELOG.md | 保留正文，增加导航/治理事件 |
| docs/architecture.md、docs/api.md、docs/product/mvp.md | 原位保留正文，添加历史提示 |
| 工作目录 RentWise_Explore_v0.1.md | 原件保留，正文导入 docs/product/explore/overview.md |
| 工作目录 RentWise_Living_Picks_模块初步构想_v0.1.docx | 原件保留，正文和表格转入 docs/product/explore/living-picks.md；不保留 Word 版式，无嵌入媒体 |
| 新增 | docs/README.md、docs/architecture/current/v0.4.md、AGENTS.md、本报告 |

无已跟踪文件移动，无删除，因此未使用 git mv。产品稿明确为 Draft / Not started 并互链。

## 保留与未处理清单
- docs/versions 四份历史文档、docs/assets 三张图片原位保留，不作为当前 UI 基线，图片授权待核对。
- 独立 UI/UX 规范和 v1.0 目标架构、服务清单、API/DB、阶段验收原稿未找到，待导入；未制造占位原稿。Explore 中的视觉方向不能代替完整规范。
- 工作目录 `03-教育场景-需求文档.docx`、`RentWise_调研笔记_v1.docx`、`RentWise_选题报告_v1.docx`、`RentWise_MVP最小需求清单_v1.docx` 保留，课程用途和版本待确认。
- `RentWise_Explore_v0.1说明.docx` 保留作导出参考，未认定与 Markdown 完全相同。
- `用户故事地图.png`、`用户原型1.png`、`用户原型2.png` 保留，用途/重复关系/授权待确认。
- `项目实施/README_backup_v03.md`、`项目实施/RentWise_初代作品源码_v0.4.zip` 保留，不解包、不移动、不覆盖。
- 治理指南原件保留，未扫描授权目录以外私人文件。

## Phase 4 验收
历史文档对比 Git HEAD 时归一化 CRLF/LF；三份旧正文完整保留，四份版本文档内容一致，三张图片字节一致。仅 Markdown 改动，不修改业务代码、配置、SQL、图片或交付包。
根入口、索引、历史区分、产品互链、维护规则已建立。UI/UX 独立规范与目标设计缺失，整体材料验收为部分完成，不能宣称全部齐备。
本轮未运行 Maven/npm，当前服务运行状态仍待复验。未提交、推送或创建 PR。

[文档导航](README.md)

静态检查：37 个本地链接/图片路径存在且大小写匹配，0 错误；git diff --check 通过。历史保留核验 7 个文件通过。外部 URL 与页面锚点未联网验证。

## 第二轮复核（2026-11-13）
开始分支 chore/docs-governance，HEAD 25e67be3b43dc2dae35af57bd0da94acd86ecec9，保留上一轮未提交文档；未提交、推送或合并。

| 本轮文件 | 变化 |
| --- | --- |
| docs/engineering/api-v0.4.md | 新建：11 个业务与 3 个内部接口、DTO、认证、requestId、SYNCED/PENDING、错误与运行验证边界 |
| docs/external-imports.md | 新建：UI/UX、v1.0 架构/服务/调用、API/DB、课程验收及图片待导入条件 |
| docs/architecture/current/v0.4.md | 原有配置描述一致；追加本地画像模式、测试局限、同步重试及当前 API 链接 |
| docs/README.md | 增加当前 API 和外部清单索引 |
| docs/governance-report.md | 保留此前内容，追加本轮记录 |

产品稿核验通过：Explore 完整包含原 Markdown 正文；Living Picks 的 364 段 Word w:t 文本按顺序保留，表格转为 Markdown，不声称保留 Word 版式。两份均正确标为 Draft / Not started，本轮未改写。
历史 API 保留原位；新 API 所列接口均存在源码实现，运行均为 Unverified。重要差异是训练答题必填 UUID requestId、同步状态与空画像响应、内部接口不使用 ApiResponse 包装。

剩余问题：独立 UI/UX 与 v1.0 目标原稿仍缺失；课程版本、图片许可待确认。远程画像、Gateway/Nacos、重试故障恢复尚未联调，本轮未运行业务测试或 HTTP 请求。未修改业务代码、配置、数据库或交付物，未删除历史文件。外部资料只核对授权工作目录，不编造缺失正文。

最终静态验收：92 个本地链接/图片路径存在且大小写匹配，14 个 Controller 路由覆盖通过；git diff --check 通过，跟踪差异仅 Markdown。外部 URL 与页面锚点未验证。

## 最终可提交性检查（2026-11-13）

结论：**当前文档治理变更达到可提交状态**，适合作为独立文档提交。此结论只覆盖本地文档质量、源码静态一致性和历史保留；不代表产品开发、运行联调或缺失设计原稿已完成。尚未暂存、提交、推送或创建 PR。

检查覆盖 Git 已跟踪修改和未跟踪新增共 13 个 Markdown 文件，未依赖 git diff 单独判断新增文件质量。核查 UTF-8、冲突标记、围栏闭合、新文档元数据、相对路径与大小写。Markdown 原稿中的双空格换行按语法保留。

本轮必要修正：AGENTS.md 补充状态/版本/来源；external-imports.md 修正误用的 Source 元数据；历史 api.md 增加当前 API 直达链接；当前架构补充本地 ProfileService 的 matchIfMissing 条件。其余既有未提交内容保留。

### 建议提交的完整文件清单
| Git 状态 | 文件 | 用途 |
| --- | --- | --- |
| 修改 | CHANGELOG.md | 文档治理记录 |
| 修改 | README.md | 根导航入口 |
| 修改 | docs/api.md | 历史 API 提示与当前 API 链接 |
| 修改 | docs/architecture.md | 历史架构提示 |
| 修改 | docs/product/mvp.md | 历史 MVP 提示 |
| 新增（未跟踪） | AGENTS.md | 长期维护规则 |
| 新增（未跟踪） | docs/README.md | 分类索引 |
| 新增（未跟踪） | docs/architecture/current/v0.4.md | 当前源码架构与验证边界 |
| 新增（未跟踪） | docs/engineering/api-v0.4.md | 当前 API 与 DTO 说明 |
| 新增（未跟踪） | docs/external-imports.md | 外部原稿待导入清单 |
| 新增（未跟踪） | docs/governance-report.md | 审计、迁移与验收结果 |
| 新增（未跟踪） | docs/product/explore/overview.md | Explore Draft 原稿 |
| 新增（未跟踪） | docs/product/explore/living-picks.md | Living Picks Draft 原稿文字与表格 |

### 已完成与遗留事项
- 父 POM 的三模块、Java 17、Spring Boot 3.5.16 与架构一致；服务端口、注册名、Gateway 路由、数据库默认值、固定 URL、远程/本地模式及测试配置已核对。
- 14 个 Controller 路由全部被 API 文档覆盖；23 个 DTO record 声明与当前源码一致。接口源码实现和运行 Unverified 分开标注。
- Explore 原 Markdown 主体完整；Living Picks 364 段 Word 文本顺序完整；两稿 Draft / Not started 保持不变。
- 3 份历史正文完整保留，4 份版本文档与 3 张历史图片保持原内容。未删除或迁移文件。
- UI/UX 独立规范、v1.0 目标架构/API/DB/验收原稿仍待提供；课程版本与图片授权待确认。缺失项已明确，不阻塞本次文档治理提交，但不能据此宣布全套项目资料齐备。
- 未运行 Maven/npm 或 HTTP 联调；外部 URL 未联网验证，不以文档检查替代运行验收。

最终验证：93 个本地 Markdown 链接/图片引用存在且大小写匹配；未发现需要单独核验的本地锚点引用。git diff --check 通过（仅涵盖跟踪差异），8 个未跟踪文件另行完成上述静态检查。本轮前后 SHA-256 对比仅上述五份必要修正文档发生变化；业务代码、配置及其他未提交文档保持原样。


## 2026-11-29 产品规划治理

> Version: 1.0（本轮记录）
> Status: Draft（执行记录；产品方向批准状态见愿景与路线）
> Implementation: Not applicable（仅文档治理）
> Project: RentWise v0.4
> Baseline: docs/product-governance / 459cdd2
> Owner: 项目负责人（维护人待指定）
> Updated: 2026-11-29
> Source: 用户已确认的愿景和五阶段路线、上一轮只读审计、当前Git状态与定向配置核对

### 基线与边界

开工已在docs/product-governance，工作区干净，无需新建或切换分支。基线459cdd2包含Integration v0.1/v0.2；feat/integration-v0.3指向d874911，未合入本分支。本轮不重复全站审计、不合并业务分支、不刷新远程、不启动应用或运行全量测试；只校正必要文档。未读取真实密钥、修改业务代码、配置、数据库或外层交付资料。

### 文档变更清单

| 文件 | 处理 |
| --- | --- |
| [vision.md](product/vision.md) | 新建唯一愿景：目标人群、四业务并列、独立居住世界观、六原则、个人空间和非交易边界 |
| [roadmap.md](product/roadmap.md) | 新建唯一五阶段路线：前端优先、状态/依赖/退出条件、规格入口和候选事项 |
| [根README](../README.md)、[AGENTS](../AGENTS.md)、[导航](README.md)、[CHANGELOG](../CHANGELOG.md) | 同步定位、文档优先级、当前结构、阶段记录与维护规则 |
| [当前架构](architecture/current/v0.4.md) | 增加四模块/三库、Content路由、静态内容及地图代理边界；完整保留11月13日原始核验文本 |
| [API入口](engineering/api-v0.4.md) | 增加3个Content公共查询索引，明确与14个学习/内部接口的权限及包装边界；契约细节仍引用Compare唯一规格 |
| [Explore原稿](product/explore/overview.md)、[Living Picks原稿](product/explore/living-picks.md) | 仅增加现行关系提示，保留历史原文及未批准构想 |
| [Homepage规格](design/homepage-v0.1.md)、[ADR](design/homepage-adr-001.md) | 同步愿景权威关系、当前Login状态和历史未决项的时间边界 |
| [Living](design/living-v0.1.md)、[Compare](design/compare-v0.1.md)、[Integration](design/integration-v0.1.md) | 增加现行摘要、阶段归属和分支区别，不改功能契约或历史验收结果 |
| [地图评估](engineering/explore-map-evaluation.md)、[旧PR文案](engineering/explore-draft-pr.md) | 更新当前决策入口，旧PR草稿标Archived，保留版权与生产待办 |
| [外部资料清单](external-imports.md) | 明确历史查找日期和新愿景/路线不是找回的原稿，不编造缺失材料 |
| 本报告 | 追加本轮操作、验证与剩余事项，历史记录不覆盖 |

### 剩余事项

- 用户已确认五阶段方向，Integration v0.4的具体范围、阶段负责人/日期和Phase 01正式签收仍待确认；本轮未代为批准。
- 当前前端优先；Phase 03内容/指标清单、Phase 04学习历史/检索/Redis等技术细节、Phase 05部署交付方案需在对应阶段明确。
- Integration v0.3未来安全集成时，需同时保留本轮治理提示与其新增规格/验收章节，不能整份覆盖同名Integration文档。
- 保留窄容器地图版权、生产授权/代理审查、主包体积警告、真实统计缺失、完整学习历史及404共用状态等边界；不借文档更新宣布问题已解决。
- 独立UI/UX和v1.0目标原稿未重新查找，不制造替代原稿；本轮无公网发布、业务测试或生产验收结论。


### 本轮静态验收

- 覆盖19份新增/修改Markdown（含2份未跟踪的新总纲）；本地链接/图片路径283处、文内锚点2处检查通过，包含Windows路径大小写核对。14处外部链接保留原来源，本轮未联网验证。
- 两份总纲的Version、Status、Implementation、Project、Baseline、Owner、Updated、Source完整；五阶段顺序与前端优先一致。实现/规划/验收及v0.3独立分支状态已人工复核。
- Explore与Living Picks原稿剔除新增提示后与HEAD全文一致；11月13日架构原记录完整保留。未发现新增冲突标记、未闭合围栏或编码替换字符。
- 新增文本的私钥/JWT/常见凭据赋值模式检查无匹配；未加载实际环境密钥，不将此检查宣称为生产安全审计。
- git diff --check通过；变更仅Markdown，未修改业务源码、配置、数据库、依赖或测试。没有运行应用、TypeScript、构建或业务回归。
- 仅创建本地文档提交，不推送、创建PR或合并。提交SHA以Git日志及本轮交付回复为准，避免在提交正文中自引用尚未生成的SHA。


## 2026-11-29 Integration v0.3合并补充

> Version: 1.0（合并记录）
> Status: Draft（实施与发布验收状态未扩大）
> Implementation: Not applicable（文档冲突处理）
> Project: RentWise v0.4 / Integration v0.3
> Baseline: 治理6072e72 + 开发基线65fe3d2（PR #19，含d874911）
> Updated: 2026-11-29
> Source: 当前MERGE_HEAD、Git父提交关系及双方文档

用户已发起合并，本轮仅完成该合并。65fe3d2是PR #19合并提交，父提交包含d874911；此前“v0.3未合入”是上一节治理时点记录，现已被本节更新，不改写当时验收证据。

- docs/README.md：保留治理愿景/路线入口及报告链接，采用v0.3当前实现摘要。
- docs/design/integration-v0.1.md：保留治理提示并更新合并状态，版本为0.3；v0.3及v0.2/v0.1全部实施和验收正文保留，原Baseline/Branch用于追溯实施来源。
- 同步README、Roadmap、当前架构、CHANGELOG和本报告，共7份文档。Phase 02仍优先，v0.4范围、人工/真机/生产验收和原有风险未关闭。
- 不使用ours/theirs整体覆盖；不修改任何业务代码。合并携带的13份前端源码/测试文件来自65fe3d2，保留其内容，不作为本轮新开发或新测试结果。
- 仅检查冲突标记、文档链接、状态、历史正文保留及Git差异；不重复规划审计，不运行应用或业务测试，不推送。

静态验收：7份处理文档的167处本地链接/路径、1处锚点通过（含大小写）；无冲突标记、未解决索引条目或Git空白错误。Integration从v0.3正文起与65fe3d2全文一致，旧治理记录和Product Vision保留；业务文件在工作区/暂存区均与合入目标一致。现行摘要不再声明v0.3未集成，历史记录仍保留原时点。合并SHA见Git日志，不将上述检查解释为业务回归。
