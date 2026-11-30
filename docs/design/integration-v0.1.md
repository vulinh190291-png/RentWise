# RentWise Integration｜公共体验与视觉完善（当前 v0.4-B）

> Version: 0.4-B
> Status: Draft（本轮实施范围已获用户授权，视觉结果待评审）
> Implementation: Partial（v0.4-A/B已实现并完成定向浏览器/构建检查；用户视觉、真机及生产验收待完成）
> Project: RentWise v0.4 / Phase 02
> Baseline: feat/integration-v0.4 / fb68bb6（本轮起点，完整保留v0.4-A）
> Owner: 项目负责人
> Updated: 2026-11-30
> Source: 用户本轮范围、既有业务设计规格、当前Vue/CSS与实际浏览器前后对照

## v0.4-B 移动端与交互优化（2026-11-30）

> Status: Draft（用户已授权实施，待视觉及真机评审）
> Implementation: Partial（本地实现与定向检查完成；人工/真机/生产验收未完成）
> Baseline: feat/integration-v0.4 / fb68bb6（完整保留v0.4-A）
> Source: 本轮用户范围、现行愿景/路线及320/390px Edge夹具基线复现

### 实施计划与决策

使用现有Vue、CSS、原生选择器与公共布局，不增加依赖。只修复复现的问题，不重新裁图或重做业务布局。Compare同一指标下按城市一、城市二连续阅读，保留全部来源；不在320px强行把长文挤入两栏。导航采用单行横向滚动，保留键盘可达，不变成隐藏菜单。当前摄影原比例、Living筛选和Explore返回焦点检查通过，保留。

- [x] `SiteHeader.vue`：焦点从菜单按钮向后离开时关闭；跨移动/桌面断点重置展开状态，必要时恢复到可见控件；卸载清理监听。验证Escape、Shift+Tab、resize及原认证返回。
- [x] `Compare.vue`：移动选择器等宽并排、按钮独占下一行；六维导航紧凑且可滚动；键盘激活定位并聚焦指标标题；重试后聚焦结果/状态；选择待提交不同时显示无数据。保留加载、错误、真实空响应及每指标两城语义，不改接口/匹配规则。
- [x] `global.css`：移动表单16px及清晰错误/占位文字，保留验证规则、自动填充和提交互斥。
- [x] `integration-mobile.mjs`先复现再验证上述问题；复用现有公共导航/认证返回、跨业务滚动恢复和v0.4-A视觉脚本。320/390/1024/1440模拟视口、键盘与对比度；运行TypeScript/构建，保存截图，检查Git与文档链接后本地提交。

验证仅为模拟视口和明确HTTP夹具；不宣称iOS键盘、真实触摸设备、读屏软件或真实数据库联调通过。v0.4-A历史记录原样保留于下方。

### v0.4-B 实际修改与证据

- Compare移动端城市选择器等宽并排，提交按钮44px以上，六维入口由换行改为单行可横向滚动；各入口44px以上，可Tab抵达所有六维。激活后定位并聚焦指标标题，不新增浏览历史记录或重新请求数据。每项仍包含城市一/城市二及完整来源，未增加评分、指标或虚假数据。
- 重试后将焦点落在当前组件的结果标题、错误或空状态；用户在慢请求期间移到其他控件时不抢焦点，组件离开后不操作其他页面。城市选择待提交与真正空响应分开，空状态以status通知；API、取消与匹配逻辑保持原样。
- 移动菜单支持从按钮Shift+Tab离开关闭、Escape返回按钮及跨断点清理展开状态。补测确认Chromium可能在media回调前因隐藏桌面导航而失焦，现保留该焦点事件并转到可见菜单按钮；反方向转到主导航。监听卸载时清理。
- Login/Register移动输入为16px；错误文字#9b3333、占位文字#74746e在白底达到4.5:1以上。只变共享样式，验证规则、认证返回、安全校验、API和提交逻辑没有修改。移动输入放大行为仍需真实iOS设备验证。
- Homepage、Explore、Living、My RentWise、Learn现有阅读顺序与摄影保留；未发现需要本轮改动的溢出或焦点问题，不为扩大变更量重裁摄影/改布局。作者/许可、地图实例与学习逻辑均未改动。

| 本轮检查 | 结果 / 边界 |
| --- | --- |
| [移动交互专项](../../frontend/tests/integration-mobile.mjs) | 30项通过，含320/390选择器/导航/键盘、菜单跨断点焦点、重试成功/错误/空/不抢焦点、表单字号与指定颜色对比度、Living筛选、Explore返回焦点；HTTP夹具 |
| [公共布局与认证返回](../../frontend/tests/integration.mjs) | 53项通过；四宽度、菜单、站内返回、拒绝外部目标、过期身份与专注学习布局；认证夹具 |
| [跨业务与返回位置](../../frontend/tests/cross-business.mjs) | 34项通过，含异步Compare后退位置、城市参数、失败重试及跨业务入口；HTTP夹具；未修改该脚本/滚动恢复实现 |
| [v0.4-A视觉动效](../../frontend/tests/integration-polish.mjs) | 51项通过，九类页面×320/390/1024/1440模拟宽度；图片、reduced-motion、键盘渐显、画像/比较数值保持；18张截图；无记录的pageerror或地图SDK加载 |
| TypeScript / 生产构建 | `npm --prefix frontend run build`（vue-tsc -b + vite build）通过；主包941.12kB，保留既有>500kB警告 |
| 代码复核 | 独立只读复核未发现需修复项；其建议的断点焦点、重试空/错误、注册字号用例已补测 |

基线22项中12项失败、10项通过，修复后通过；后续新增用例复现慢重试抢焦点、跨断点失焦，再修正至最终30项通过。测试首次因预期菜单失败后未复位而中断，已修正测试步骤。最初截图未等待渐显结束，不用于最终视觉判定；最终采集正常逐段滚动、等待图像与动画完成，未修改页面DOM或截图内容。v0.4-A记录的间歇性超时本轮原脚本未复现，不宣称该历史问题已查明根因。

提交前检查：9个文件，3个运行时代码/样式文件、1个测试脚本、5份必要状态/规格文档。126个本地文档文件链接有效，Git diff --check、冲突标记与密钥模式扫描通过；v0.4-A及更早的历史正文逐字保留。未修改依赖、认证/学习/地图实现、后端或数据库。

### v0.4-B 截图与复现

外层持久目录：`04_版本交付/Integration-v0.4-B/2026-11-30/`。`review.html`为截图索引；`after/`含320/390 Compare和Login、错误/空状态、Living筛选、Explore空结果及30项results.json；`pages/`含九类页面1440/390截图和51项evidence.json；`navigation/`含公共导航截图。`before/`及`focus-before/`为失败过程证据，不作为最终视觉稿。

运行方式：使用已有PLAYWRIGHT_MODULE，UI_BASE_URL指向本地Vue，UI_SCREENSHOT_DIR指向持久目录，运行对应node测试脚本；无需账号凭据或新增依赖。本轮本机Edge 158.0.4370.45（原始版本记录见results.json/evidence.json），Windows模拟视口，不是真实移动设备。

仍待用户手机/桌面视觉评审，真机触摸、软键盘、VoiceOver/TalkBack、系统字体缩放及生产验收。本轮颜色比值检查只覆盖实际修改的错误/占位文字，不是全站WCAG审计。真实认证/学习/数据库未重测，既有证据保留；地图窄屏版权与生产许可、Compare资料缺失及主包体积边界不变。Phase 02未整体签收，不提前开展后端阶段。

## v0.4-A 设计决策与实施计划

遵循[愿景](../product/vision.md)与[路线](../product/roadmap.md)。保留四业务各自构图和成熟公共布局；本次只是视觉层级、阅读节奏与克制动效精修，不批准v0.4其他子阶段或新业务。

- Homepage：保留Hero标题、按钮、三城非对称摄影与五区结构；提升小字与正文层级，按章节/城市条目逐段渐显，不使用整页滑动或滚动劫持。
- Explore：保留地图画布、尺寸、SDK和双栏；只调整外围介绍摄影署名、城市文本和选中反馈。城市故事延续原比例摄影，改善正文段落呼吸感。
- Living：保留生活化大图与行式目录；目录切换使用短淡入，正文按段阅读。不增加装饰卡片或商品功能。
- Compare：保留理性六维布局与现有可比性规则；加强标题/来源/缺失值层级，渐显仅影响呈现。图表只动画已有COMPARABLE非负真实响应值的表现，不补造数据或计数；数值动画分支使用明确夹具验证。
- Login：保留摄影/表单双栏与手机表单优先；缩减桌面无效高度、改善说明文字；认证脚本不改。
- My RentWise / Learn：保留Bento、真实画像与专注答题布局；提升数字对齐、阅读宽度及反馈层级。进度保留后端/已答状态驱动；不修改API、认证、提交规则或学习记录。

### 实施路径（本轮唯一计划）

1. 保存1440/390px前态；320/1024px作为响应式边界检查。公共静态内容和HTTP夹具分别标识。
2. 提取小范围可复用渐显指令与运动变量，内容默认可见；无IntersectionObserver、reduced-motion和键盘焦点均可直接阅读，卸载清理观察器及监听。
3. 在现有组件/样式中接入章节渐显、短交错与内容切换；只做有依据的局部排版修正。复用现有摄影及完整署名，不引入依赖。
4. 验证动画降级、数据值不变、路由/筛选及四档响应式；运行受影响的已有定向回归、TypeScript与生产构建；保存同尺寸后态，记录真实结果和限制后本地提交。

新视觉提案由本轮实现选择，仍待用户评审。前后截图使用同一内容/夹具，不把自动化或模拟视口当作人工/物理设备验收。不启动Java服务或读写业务数据库；不调试既知高德版权问题。

## v0.4-A 实施与验收（2026-11-29至11-30）

### 实际变化

- 新增[渐显指令](../../frontend/src/directives/reveal.ts)和[运动样式](../../frontend/src/styles/motion.css)，替换RelatedReading与Compare各自的观察器；首页章节/城市条目、Living阅读段落、城市故事及My RentWise按需显现。位移12px、420ms，交错最多135ms；无滚动劫持、持续动画或地图容器变换。键盘进入立即显示，减少运动时不等待观察器，卸载清理监听。
- Compare原观察器缺少无IntersectionObserver保护；本次统一后该环境仍能正常显示内容，不再把呈现失败误作资料加载失败。原请求、参数、可比性、响应数值及原生meter语义保留，图表只在可比有效值出现时做短展开，数字不计数伪造。
- 首页正文与说明小字层级提升，保持Hero、五区结构、三城原图比例和手机顺序。Living/故事正文采用680px阅读宽度与章节留白，目录短淡入；无新增卡片或素材。
- Explore仅改外围摄影署名、城市文字和选择反馈；地图组件、SDK、代理、坐标及地图画布尺寸处理逐文件无差异，未进行真实地图复验。
- Login桌面减少无效纵向间距，授权摄影保持原比例，手机仍表单优先；认证script与基线逐字一致。My RentWise保留Bento和真实状态，统一数字对齐及已确认回执的弱化呈现；Learn仅调整共享样式，学习页面脚本、API和提交规则不变。
- 所有照片文件及内容数据未改动，作者、许可与来源链接保留；不添加新字体、配色体系或依赖。

### 定向验证

| 检查 | 结果与证据边界 |
| --- | --- |
| [视觉与动效脚本](../../frontend/tests/integration-polish.mjs) | 51项通过：九种页面×1440/1024/390/320响应式、比较meter和画像值不变、键盘揭示、动态reduced-motion、Living筛选/阅读、无IntersectionObserver。全部API请求被明确夹具接管，不写真库 |
| [跨业务回归](../../frontend/tests/cross-business.mjs) | 34项通过：城市参数、跨业务导航、错误/缺失、认证返回、滚动恢复与减少运动；内容/账号均夹具 |
| [学习边界](../../frontend/tests/learning-experience.mjs) | 11项通过：空/加载、键盘选项、提交锁定、响应进度、减少运动、PENDING/不确定状态与回执隔离；HTTP夹具 |
| [画像契约](../../frontend/tests/profile-state.mjs) | 8项通过：Dashboard/Results的未初始化、正常、服务错误与网络错误；HTTP夹具 |
| TypeScript与生产构建 | npm --prefix frontend run build（vue-tsc -b + vite build）通过；主包940.67kB，既有>500kB警告保留；新reveal独立小块0.72kB |
| 只读代码复核 | 未发现需修复的问题；范围、渐显降级/清理、业务逻辑隔离已复核，不代替视觉评审 |

前态采集36项四档宽度检查通过，保存18张；后态保存同样18张。首次快速脚本未等待懒路由挂载、分类切换断言未等待Vue过渡，现已改为等待实际DOM状态。跨业务回归存在间歇性等待失败：首次并行运行等待登录提示收起超时；收尾原脚本一次在Compare异步返回位置等待超时。独立诊断运行及最后未改动原脚本的独立复跑均34项通过，未稳定复现原因；保留风险，未修改认证、路由恢复或既有跨业务脚本，不宣称相关缺陷已修复。

静态范围检查：Login/Explore的script与基线一致，Dashboard仅新增渐显指令import；路由、认证store、API、学习页面脚本、地图、依赖、后端和配置无改动。5份修改文档的122个本地文件链接全部存在；历史Integration正文保留。Git空白/冲突标记检查通过；变更新增文本的私钥、JWT及密钥赋值模式扫描无命中。

### 前后对照与复现

外层持久目录：`04_版本交付/Integration-v0.4-A/2026-11-29/`（任务开始日期；完成于11月30日）。`review.html`并列展示18组原始前后截图；`before/`和`after/`各有18张PNG与evidence.json。页面标识包括home、explore、living、story、living-article、compare-fixture、login、dashboard-fixture、learn-fixture；每类均有1440/390px。

环境：Windows、本机Edge 158.0.4370.45，自动化模拟视口；不是物理手机或用户人工点击。Compare数值、账号与学习页面明确标记fixture，代表UI状态，不是真实城市统计或业务联调。公开内容使用既有静态资料，未加载地图SDK。源截图不裁改，复用摄影许可随图可见。

同内容对照：390px Compare夹具页由7192px缩短为6258px，主要收敛过大的缺失提示；1440px Login由1165px缩短为1076px。390px首页由4828px到4964px，正文更可读但略增高度，保留成熟构图，交用户评审，不继续无依据压缩。

复跑仅需已有PLAYWRIGHT_MODULE、UI_BASE_URL和UI_SCREENSHOT_DIR；运行`node frontend/tests/integration-polish.mjs`。前态采集另设POLISH_CAPTURE_ONLY=1；POLISH_QUICK=1仅跑7项动效交互，不计作完整51项。测试不启动后端、不读取真实凭据；需要正常启动当前Vue服务。截图不加入Git。

### 剩余事项与范围

- 本轮完成v0.4-A实现与定向检查，仍待用户视觉评审、真实设备和全站最终人工验收；不宣称整个Phase 02或v0.4全部完成。
- 原有真实认证/学习闭环证据保留在下方v0.2，不将本轮夹具冒充真实业务重验。没有进行MySQL、Nacos、Java或真实地图验收。
- 高德窄屏版权/生产授权与代理安全、Compare真实数值资料及主包体积待办未改变。

## v0.3 来源与历史记录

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
