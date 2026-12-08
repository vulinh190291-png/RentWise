# RentWise 维护规则

> Status: Draft
> Implementation: Not applicable
> Baseline: v0.4 文档治理规则 v1.0
> Owner: TBD
> Updated: 2026-12-04
> Source: 用户授权范围与项目文档治理指南

- 先读根 README.md、docs/README.md，再读对应模块资料。环境要求、启动命令、端口和停止方式统一维护在 [本地运行指南](docs/engineering/local-run.md)。产品定位只以 docs/product/vision.md 为准，总体阶段/优先级只以 docs/product/roadmap.md 为准，不创建并行愿景或路线。
- Explore、Living、Compare、Learn是并列核心业务；My RentWise是个人空间。Living不等于历史Living Picks，不以房源或电商交易为核心。
- 当前工程入口见[本地运行指南](docs/engineering/local-run.md)。新安装只用独立空库基线，已有库走版本化升级。Compare 新库的居民收入覆盖八城、消费支出覆盖六城。逐项依据与缺失项见[Compare 规格](docs/design/compare-v0.1.md#2025-全年居民收支)。
- 历史状态（2026-12-03）：Backend 01–06 与 Foundation 本地阶段完成；Explore 八城八篇、Living 三栏目十二篇内容已随 PR #31 进入开发集成基线 d4ce3ec，Compare 统计调查尚未入库。答辩准备优先，业务及内容扩充冻结；优先级与退出条件只在 Roadmap 维护，生产与人工验收边界保留。
- 历史阶段记录：2026-11-30用户已调整为后端优先、前端冻结功能扩展；Integration v0.4-A/B/C已随PR #21进入b1fc3dd，人工/真机/生产验收待办保留。Backend 01已完成本地验收并经PR #22合入3a7551b；2026-12-01 Backend 02本地持久化与并发正确性验收完成，见docs/engineering/backend-02-business-consistency.md；Backend 02已随PR #23合入8c47f67；Backend 03 已完成本地验收并随 PR #24 合入 b3b4de9。Backend 04 已授权实施入口安全与配置中心，验收边界见 docs/engineering/backend-04-security-config.md。后续专项按 Roadmap 确认。总体优先级仍只在Roadmap维护。
- Status 与 Implementation 分开：Draft 不是开发验收要求；Implemented 需代码和验证证据及提交基线，不确定项标 Unverified。
- 当前 Maven 模块 learning-service，注册名 training-service，不得擅自改名。实际架构见 docs/architecture/current/v0.4.md。
- Explore 不是房源搜索/交易；Living Picks 不做购物车、支付、订单；不得应用已否定的绿色插画首页方案。
- 代码任务先确认 API 和相关测试；文档任务不修改业务代码、数据库、依赖或服务配置。
- 现行规格、历史提案、实现状态、验收证据分开；记录分支与提交，不把其他分支的实现宣称为当前已合入。历史长期构想需另行批准；状态变化更新当前摘要并保留历史证据。
- 新文档同步索引；移动已跟踪文件用 git mv；核查链接、图片及大小写，保留历史原文。
- 用户未要求不改课程交付产物及外部文件，不删除用途不明的资料。
- 完成文档变更后运行 git diff --check，核对变更范围及历史完整性；仅文档变更不要求全量业务测试。
