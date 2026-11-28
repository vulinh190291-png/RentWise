# RentWise Integration v0.1｜公共布局与设计系统

> Version: 0.1
> Status: Draft（实现完成，待用户视觉评审）
> Implementation: Partial（定向浏览器契约、TypeScript与构建已验证；真实登录与生产环境未复验）
> Baseline: feat/v0.4-microservices / 9fcce40
> Branch: feat/integration-v0.1
> Owner: TBD
> Updated: 2026-11-28
> Source: 2026-11-28全站只读审计、用户确认的实施范围、当前Vue源码及本文件记录的测试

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
