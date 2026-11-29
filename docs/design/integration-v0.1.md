# RentWise Integration｜公共布局与个人学习空间（当前 v0.2）

> 2026-11-29 路线关系：本文件继续作为唯一Integration规格，复用现有路径；[愿景](../product/vision.md)明确My RentWise是个人空间，不是第五业务。[Phase 02](../product/roadmap.md)覆盖Integration v0.1–v0.4。本分支459cdd2已包含v0.1/v0.2；v0.3实现与同路径增量文档仅在feat/integration-v0.3 / d874911，本轮未合入。v0.4具体范围待确认，不新增虚构功能。下方历史各轮待办以其日期理解；当前全站视觉、人工/真机验收尚未统一签收。

> Version: 0.2
> Status: Draft（实现完成，待用户视觉评审）
> Implementation: Partial（真实认证与学习闭环、定向UI边界已验证；人工视觉、真机及生产验收待完成）
> Baseline: feat/v0.4-microservices / 9ba5345（含Integration v0.1 / 1507813）
> Branch: feat/integration-v0.2
> Owner: TBD
> Updated: 2026-11-29
> Source: 2026-11-28全站只读审计、用户确认的实施范围、当前Vue源码及本文件记录的测试

## v0.2 个人空间与学习融合（现行增量）

沿用本文件作为唯一Integration规格，文件名保留v0.1以维持既有链接。下方v0.1章节为公共布局基础与历史验收；本节描述当前增量，其他公共业务页面不变。

- Login：授权公寓摄影（Christian / Unsplash，原[素材记录](assets-attribution.md)不变）与真实认证表单双栏，手机优先表单。移除住宅轮播与重复科普；保留字段校验、注册入口、错误/提交状态及安全返回机制。
- My RentWise：保留`/dashboard`和认证守卫；非对称Bento呈现画像可用状态、已返回主题平均掌握度、后端训练推荐、阶段测评入口和本次提交回执。空主题不显示零分；画像缺失、服务失败、读取中有独立状态。
- [LearningFrame](../../frontend/src/components/learning/LearningFrame.vue)为诊断、训练、测评和结果提供统一专注头部、阅读宽度、返回个人空间入口。保留所有原路由、API、答题与提交规则；诊断提交过程中锁定选项，防止显示选项与已发送答案不一致。
- [学习样式](../../frontend/src/styles/learning.css)局限于`.learning-experience`，使用现有暖白、石墨变量，新增局部鼠尾草绿。渐显、Bento交错进入、选项过渡、反馈Transition、进度宽度过渡只响应真实页面状态；reduced-motion关闭这些动画。未改变其他公共页面、全局tokens、地图、依赖或后端。
- [提交回执](../../frontend/src/stores/learningReceipts.ts)只记录成功API响应中的会话/答题编号、题数与SYNCED/PENDING状态，去重后最多20项。本次访问内跨路由保留，刷新/退出清空；按当前认证会话隔离。没有公开历史列表接口，因此不承诺完整历史或累计学习时长；没有补造历史记录、完成百分比或日期。

### 实施顺序与验证依据

登录呈现 → My RentWise → 共用学习布局与提交状态 → 真实业务链路 → 定向异常与动画测试 → 构建/差异核查。业务脚本仅增加成功响应的显示回执调用；未修改API模块、认证Store、路由规则或请求结构。

### 真实接口验收（2026-11-28）

[真实浏览器脚本](../../frontend/tests/integration-learning-real.mjs)无HTTP模拟，创建专用账号：

- 最终测试userId=12：注册/登录200；Dashboard刷新恢复；退出清除认证并受路由保护。
- 未诊断时Gateway8080与Learning8082画像均404；诊断会话14的10条逐题提交及完成均200，之后画像均200且五主题结果一致。
- 训练提交200，answerId=119，SYNCED；实际反馈文字和更新后的掌握度显示。
- 阶段测评会话15的5题批量提交200；独立GET画像与测评返回画像一致，返回My RentWise正常。训练和测评回执经SPA页面入口回到个人空间可见，刷新清空边界已核对。
- 1440/1024/390/320px对登录、Dashboard、诊断题目、训练反馈、测评、结果及学习入口检查，无横向溢出；无pageerror。浏览器自动化不是人工点击或物理手机验收。
- 首次userId=11运行已完成诊断与训练，脚本直接导入Router导航时未进入测评，故记录失败；修正为真实页面入口后以userId=12完成闭环。未删除测试用户或记录。初次失败证据保留在外层归档，不能计为完整通过。
- 本轮没有执行MySQL只读计数；证据是实际HTTP响应、独立画像重读与刷新恢复，不宣称数据库行数已核对。

### 夹具与工程验收

- [学习UI边界](../../frontend/tests/learning-experience.mjs)：11项通过，覆盖空主题、加载、键盘选项/aria-pressed、提交锁定、真实响应进度绑定、reduced-motion、提交不确定、PENDING同步、回执与退出隔离。此项采用HTTP夹具，不是后端成功证据。
- [既有画像状态契约](../../frontend/tests/profile-state.mjs)：8项通过，Dashboard/Results各覆盖missing、initialized、unavailable、network。
- TypeScript与生产构建通过；既有主包约939kB警告保留。没有执行无关Explore、Living、Compare或后端全量测试。
- 截图及脱敏响应证据位于外层`04_版本交付/Integration-v0.2/2026-11-28/final/`：`real-login-1440.png`、`real-login-390.png`、`real-dashboard-1440.png`、`real-dashboard-390.png`以及诊断/训练/测评/结果双档截图。测试账号为专用生成账号；密码和JWT未落盘。截图记录真实运行当时状态，后续只进行了说明文案微调。
- 运行真实脚本需显式`RENTWISE_REAL_TEST=1`、已有`PLAYWRIGHT_MODULE`、`EVIDENCE_DIR`及本机服务；会创建专用账号和答题记录，不清理数据库。可用`FRONTEND_URL`、`GATEWAY_URL`、`LEARNING_URL`指定地址。边界脚本不写数据库。

### 当前剩余事项

用户视觉评审、真机键盘/触摸与生产环境验收待完成。完整历史记录需要未来公开只读接口支持，本轮不新增后端。高德版权、部署授权与主包优化仍保持原有独立待办。

## v0.1 公共布局基础（历史范围与验收）

## 唯一规格与边界

本文件维护Integration公共体验契约，不替代[首页规格](homepage-v0.1.md)、[Living规格](living-v0.1.md)、[Compare规格](compare-v0.1.md)或[Explore集成验收](explore-integrated-validation.md)。延续暖白、石墨黑、编辑式阅读；不调整业务内部网格，不新增依赖、后端接口或学习功能。

选用App级公共布局：共享Header、Footer与移动菜单，路由白名单决定是否包裹。相比逐页面复制组件，可避免漏接页脚及账号状态；相比所有路由强制套壳，可保持答题专注体验。地图和故事仍按路由/组件懒加载。

## 实施步骤与结构

1. 抽取PublicLayout、SiteHeader、SiteFooter及navigation配置，移除各页重复站点头尾；保留文章上下篇、回目录和业务声明。
2. 统一现有tokens中的暖白/石墨色、辅助焦点色、字体、间距、容器、按钮及基础过渡；摄影署名提升至13px，授权链接与原始照片不变。
3. 路由守卫携带原目标，登录/注册往返和认证过期使用同一安全返回规则；认证API、JWT与学习请求语义不变。
4. 四档视口检查公共入口、菜单和焦点；测试正常及非法返回路径；TypeScript、生产构建和差异核查后本地提交。

组件：[公共布局](../../frontend/src/components/layout/PublicLayout.vue)、[Header](../../frontend/src/components/layout/SiteHeader.vue)、[Footer](../../frontend/src/components/layout/SiteFooter.vue)、[导航配置](../../frontend/src/components/layout/navigation.ts)、[公共样式](../../frontend/src/styles/public-layout.css)、[设计变量](../../frontend/src/styles/tokens.css)。

## 路由与公共交互契约

- 公共壳覆盖`/`、`/explore`、`/explore/stories/:cityId`、`/living`、`/living/:slug`、`/compare`、`/login`、`/register`、`/dashboard`。
- Explore/Living/Compare子页面保持对应导航激活；Learn沿用`/dashboard`。诊断、训练、测评、结果页不套公共壳，继续使用原有返回入口与业务逻辑。
- 移动端767px及以下采用展开式菜单，非遮罩弹窗；关闭时链接不可聚焦。支持Escape关闭并返回菜单按钮、Tab自然离开关闭、路由变化关闭。不阻断正文滚动。
- 共享账号入口使用现有Pinia/sessionStorage会话状态，保持刷新恢复语义；不把Token存在等同服务端身份有效。401仍由既有拦截器清除会话并转登录。未增加新鉴权机制。
- 登录成功返回经过校验的原站内地址，保留query/hash；默认Dashboard。只接受已匹配的具名路由，拒绝外部URL、双斜线、反斜线（含编码）、控制符、非法编码、未知路径及login/register循环目标。
- 校验：[returnTarget](../../frontend/src/router/returnTarget.ts)。注册绕行保留校验后的目标。受保护页面退出回首页；公共页退出保留当前阅读位置。
- Header品牌恒定返回`/`，Footer提供四业务入口。登录页内部“跳至登录表单”保留。

## 当前业务状态

| 模块 | 真实状态与边界 |
| --- | --- |
| Homepage | 五区编辑式公共首页已实现；本轮统一公共壳，不重做内容结构 |
| Explore | 八城目录、地图与三城故事已合入开发基线；窄屏版权与生产授权仍待确认 |
| Living | 三类编辑专题与阅读页已实现；不是Living Picks推荐或商城 |
| Compare | 独立内容服务与六维前端已实现；缺失数值不补造，运行需内容服务 |
| Learn | Dashboard、诊断、画像、训练、测评已实现；本轮不复验数据库闭环 |

## 本轮验收（2026-11-28）

- TypeScript及生产构建通过；主包约939kB，超过500kB的既有警告保留。
- [定向浏览器脚本](../../frontend/tests/integration.mjs)：53项检查通过。覆盖1440/1024/390/320px、公共头尾唯一性、无横向溢出、四导航/子页激活、菜单关闭与Escape焦点恢复、品牌回首页、跳至正文焦点、Living专题激活、登录失败与401过期、登录目标传递、注册绕行、退出、非法目标拒绝、四个学习专注路由、减少运动和首页不加载地图SDK。
- 登录与学习相关请求使用显式契约夹具，模拟Token只存在测试浏览器；不是真实后端登录、数据库读写或人工点击验收。Compare错误状态为夹具，不作为服务健康结论。
- 截图由本机Edge模拟视口采集；不是物理手机。待用户视觉评审与真实登录返回的独立联调。
- 未运行全量学习、地图或后端回归；未改变地图版权DOM、SDK、代理配置、摄影素材及授权内容。

复跑：设置`PLAYWRIGHT_MODULE`为已有Playwright模块位置、`UI_BASE_URL`为本地Vue服务地址，执行`node frontend/tests/integration.mjs`。可设`UI_SCREENSHOT_DIR`保存截图。无需安装依赖。`npm --prefix frontend run build`包含TypeScript检查。

截图归档在项目外层`04_版本交付/Integration-v0.1/implementation-2026-11-28/`：`integration-home-1440.png`、`integration-home-390.png`、`integration-menu-390.png`；不纳入Git重复存储。

## 遗留事项

用户视觉评审、真机触摸和真实账号返回路径联调待完成。学习正文沿用既有布局及部分蓝色状态样式，本轮不重构。高德窄屏版权、生产部署与授权审查、Compare数据补充及主包优化仍为独立事项。没有新增隐私政策、备案号或虚构业务链接。
