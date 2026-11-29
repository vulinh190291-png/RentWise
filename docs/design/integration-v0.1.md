# RentWise Integration｜公共布局与个人学习空间（当前 v0.3）

> 2026-11-29 路线关系（合并状态更新）：本文件继续作为唯一Integration规格，复用现有路径；[愿景](../product/vision.md)明确My RentWise是个人空间，不是第五业务。[Phase 02](../product/roadmap.md)覆盖Integration v0.1–v0.4。v0.3实现d874911已通过PR #19合入开发基线65fe3d2，本次合并将该基线与文档治理提交6072e72共同保留。下方Baseline/Branch标识原实施起点和来源分支，验收记录原样保留，不代表本次重新测试。v0.4具体范围待确认；全站视觉、人工/真机及生产验收尚未统一签收。

> Version: 0.3
> Status: Draft（实现完成，待用户视觉评审）
> Implementation: Partial（v0.3跨业务路径、真实内容只读请求与夹具边界已验证；人工视觉、真机及生产验收待完成）
> Baseline: feat/v0.4-microservices / 459cdd2（含Integration v0.2 / 0afcdcc）
> Branch: feat/integration-v0.3
> Owner: TBD
> Updated: 2026-11-29
> Source: 2026-11-28全站只读审计、用户确认的实施范围、当前Vue源码及本文件记录的测试

## v0.3 跨业务联动（现行增量）

本文件继续作为唯一Integration规格，沿用文件路径以保持历史链接。v0.2学习闭环及v0.1公共布局记录保留在后文。本轮不改学习规则、认证机制、后端、数据库、地图SDK或代理，不新增依赖。

### 路径与内容依据

- Explore城市档案和已有三城故事可进入`/compare?left=<slug>`。Compare根据实际内容服务城市清单选择不同的第二城市；明确提供两城档案与已有故事的返回入口。其余五城不产生不存在的故事链接。
- `/explore?city=<slug>`基于实际八城目录校验并选中城市，手机直接展开对应详情。目录选择同步slug；搜索匹配仍然有效时保留搜索词，跨城返回需要时才清空筛选。修复了搜索watch与路由初始化竞争导致手机版详情被关闭的问题。
- 参数验证集中在[cityParams](../../frontend/src/router/cityParams.ts)：重复参数数组、未知slug、相同左右城市不进入后端比较请求，提示并恢复有效组合。空清单、少于两城、重复城市标识及服务异常不伪造比较结果。Compare请求可取消，12秒超时提示；原缺失/不可比指标状态保留。
- Learn入口统一到现有`/dashboard`，未登录经现有安全返回机制进入Login，成功后到My RentWise；不承诺自动进入某道题或按城市生成课程。

关联由[显式编辑清单](../../frontend/src/data/crossBusiness.ts)维护，不是推荐算法，不新增外部事实：

| 起点 | 延伸阅读 | 依据与边界 |
| --- | --- | --- |
| 北京院落故事 | Living「把片刻户外，放进一天里」 | 庭院的室内外关系与专题的户外观察/使用边界；不把历史住宅等同当前房源 |
| 上海里弄故事 | Living「给日常，留一条从容的动线」 | 住宅空间组织与日常动线观察；不是户型或生活方式的普遍判断 |
| 苏州宅园故事 | Living「把片刻户外，放进一天里」 | 户外空间阅读；明确历史园林不等同普通住宅 |
| 上述Living专题 | 反向链接对应城市故事 | 同一编辑清单双向生成，避免两侧失配 |
| 动线专题/户外专题 | Learn | 既有“租住改动先与房东确认”及“共享空间维护责任”内容支持 |
| 居住好物专题 | 无城市或Learn关联 | 现有物件观察内容不足以支持关联，不展示空模块或编造推荐 |
| Compare住房/成本维度及阅读结束 | Learn | 引导核对维修、使用、费用与违约责任，城市资料不替代合同核对 |

来源仍为[城市故事](../../frontend/src/data/cityStories.ts)及[Living内容](../../frontend/src/data/living.ts)中已有来源与编辑说明；没有移动或复制正文。

### 组件与体验

[RelatedReading](../../frontend/src/components/content/RelatedReading.vue)使用编辑式文本列表；My RentWise的「继续探索」采用摄影与三业务入口的非对称组合。城市详情侧栏、故事文末、Compare维度与结束区域保持各自构图，不变成重复商品卡片。摄影复用现有Erwan Hesry院落素材，署名和Unsplash许可随图显示。

共用EditorialPhoto提供轻微透明度悬停，保留比例及署名。延伸阅读滚动渐显、Compare内容切换使用已有时间变量；无IntersectionObserver时正文可见，键盘焦点进入即显示，reduced-motion关闭位移/过渡；卸载清理观察器。

[readingScroll](../../frontend/src/router/readingScroll.ts)仅用于公共内容及Dashboard，保持最多40个地址的内存滚动位置；浏览器后退/前进优先使用savedPosition，显式返回已读地址复用本次位置。等待异步布局高度最多4秒，用户滚轮、触摸或键盘输入立即取消延迟恢复；不接管诊断、训练、测评及结果页滚动。不保存账号或阅读数据至磁盘。

### v0.3 定向验收（2026-11-29）

- [跨业务夹具脚本](../../frontend/tests/cross-business.mjs)：34项通过。覆盖八城初始化、非法/重复/同城参数、档案及故事双向比较入口、Explore/Living双向阅读、无关联隐藏、过滤后跨城返回、1440/1024/390/320px、缺数据与失败重试、空城市列表、登录返回、继续探索三入口、reduced-motion、普通与异步Compare浏览器返回位置。
- [真实只读脚本](../../frontend/tests/cross-business-real.mjs)：11项通过，8次内容HTTP请求全部200。实际Explore→Compare→城市档案、两档公开页面截图及Compare→Learn认证跳转通过；无pageerror。不创建账号、不写答题或数据库记录。
- 认证成功与My RentWise截图使用明确HTTP夹具；不把它们计作本轮真实登录或学习闭环复验。真实学习闭环证据仍见下方v0.2记录。
- TypeScript与生产构建通过；既有主包约941kB警告保留。仅定向测试，未重复无关地图、学习闭环或后端全量回归。
- 截图归档：外层`04_版本交付/Integration-v0.3/2026-11-29/`，`real-compare/story/living/city-1440/390.png`为真实内容服务与静态内容截图；`dashboard-related-fixture-1440/390.png`为账号夹具截图。均为本机Edge模拟视口，非物理真机。
- 运行方式：复用已有`PLAYWRIGHT_MODULE`，设置`UI_BASE_URL`及`UI_SCREENSHOT_DIR`，分别运行两个脚本。真实脚本需要内容服务/Gateway；不读取或保存密钥。

待用户视觉评审、真机和生产环境验收。极慢内容超过4秒时滚动恢复以当时可用高度为限。城市资料缺失、历史记录接口缺失、高德版权及生产授权边界保持原有说明；本轮不扩充城市或未经核实的关联。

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
