# Living v0.1 唯一实施规格与验收

> Version: 0.1 / Phase 03-C 首批内容
> Status: Approved（本批三篇稿件及对应封面已审定）
> Implementation: 公开目录、分类和阅读页已实现；六篇专题已在本地分支接入
> Project: RentWise v0.4
> Baseline: feat/phase03-living-content，开发起点 35aaff9
> Updated: 2026-12-02
> Source: 项目负责人确认的离线审稿、逐图许可及本地浏览器验收

## 定位和范围

Living是公开的居住灵感编辑内容，不是Living Picks购物或商品推荐系统。本规格是本轮唯一Living实施依据；既有Living Picks构想保留规划状态。

已实现：公共/living精选专题、三类筛选和目录；/living/:slug独立阅读、摄影或标注占位、正文、实用观察、作者/来源、返回目录及其他文章入口。无效slug显示明确空状态。首页导航和Living预览接通真实目录。路由按需加载，不引入地图SDK或新框架。

MVP 初版三类各一篇：居住空间（动线观察）、生活方式（户外停留观察）、居住好物（已有物件使用观察）。内容是RentWise原创编辑建议与示例，不是专业结论、商品测评或效果保证。不提供价格、排名、购买链接。数据模型含稳定slug、分类联合类型、标题/摘要、精选标识、作者/日期、可选摄影引用、分节正文、建议和来源；新增内容须补齐署名与授权。

首批专题扩充见下节。内容 CMS 为历史候选。明确不开发商品热点、商城、推荐算法、评论、交易和新后端。

## Phase 03-C 首批内容

截至 2026-12-02，每个栏目各有两篇。三篇定稿追加到现有目录，原三篇和目录精选《给日常，留一条从容的动线。》继续使用。公共首页沿用原 Living 介绍和单个目录入口。Living Picks 是本次「居住好物」栏目的编辑名称。[产品愿景](../product/vision.md) · [总体路线](../product/roadmap.md) · [正文、建议与摄影数据](../../frontend/src/data/phase03Living.ts)

| 栏目、定稿与阅读地址 | 资料依据 | 封面作品、作者与处理 |
| --- | --- | --- |
| 居住空间《把窗边留给生活》 · `/living/life-by-the-window` | [OSHA 工作站环境指南](https://www.osha.gov/etools/computer-workstations/workstation-environment)支持屏幕摆位与眩光段落。试坐与桌面练习为编辑建议。 | SP-01 · Nirzar Pangarkar，[Round table in a bright room](https://commons.wikimedia.org/?curid=61845603)。[作者原发布页](https://unsplash.com/photos/CswKfD546Z8)及作品页存档记录其历史 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) 授权。1280 × 853 缩略图左右各裁 72px、底部裁 1px，成图 1136 × 852。 |
| 生活方式《一个人住，也可以好好吃饭》 · `/living/dinner-for-one` | [美国环保署家庭减少食物浪费指南](https://www.epa.gov/recycle/preventing-wasted-food-home)支持先盘点库存、按在家餐数安排采购。文中菜式和餐桌安排为编辑示例。 | LS-01 · Geoffreyrabbit，[Homemade fried rice noodles in cantonese style](https://commons.wikimedia.org/?curid=82765873)，[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)。1280 × 960 等比缩略，保留完整画幅。 |
| 居住好物《搬家时也能带走的家具》 · `/living/furniture-that-moves` | [欧盟家具生态标签准则附录 9.3–9.4](https://eur-lex.europa.eu/eli/dec/2016/1332/oj?locale=en)提供备件与拆装的观察维度。文中未对照片中的家具作认证或产品测评。 | LP-01 · Kai Kemmann，[魏玛学生空间咖啡馆院内的叠放矮凳](https://commons.wikimedia.org/?curid=193573178)，[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)。从 1280 × 971 缩略图上裁 5px、下裁 6px，成图 1280 × 960，衍生版沿用原许可。 |

封面依审稿画幅保存为本地 4:3 JPEG，保留原色。阅读页通过 EditorialPhoto 简列作者及许可，展开可读作品页、许可与改动说明。正文资料及其适用段落集中在文末，编辑建议单列。[Integration 摄影规范](integration-v0.1.md)

**本地验收**（2026-12-02）：TypeScript 与 Vite 生产构建通过。在生产预览中以 Edge 158.0.4370.45 的 1440、390、320px 模拟视口核对全部六条目录记录、每个分类两条、三篇新增专题入口与返回。逐篇核对已审正文、编辑建议、资料链接、摄影署名、作品及许可链接；封面成功解码并按 4:3 显示，三个宽度均无横向溢出。桌面和手机截图在外层 `04_版本交付/Phase03-Living-首批专题/`。验收范围为上述新增内容与布局，真机和生产部署未在本轮验证。

## 视觉与交互

沿用Homepage暖白/石墨黑。桌面精选图文双栏、目录分行；手机单栏，分类按钮换行，最小44px高，aria-pressed表达选中状态，原生键盘操作。借鉴Explore的长文阅读、来源分区与失败反馈，不复制其地图逻辑。复用EditorialPhoto，图片等比显示并保留全部署名链接；图片失败仍可阅读全文。

## MVP 初版素材（2026-11-24）

复用[已有素材许可记录](assets-attribution.md)和[housingShowcase.ts](../../frontend/src/data/housingShowcase.ts)：Christian公寓摄影、Erwan Hesry法国乡间院落摄影，随图展示作品原页及Unsplash License，不新增下载或修改图像。照片为场景参考，不代表具体文章案例或房源。居住好物尚无已核验对应摄影，显示文字占位。原创正文来源声明与摄影许可分开，不把摄影来源当作正文研究证据。

## MVP 初版验收与边界（2026-11-24）

TypeScript及生产构建通过，既有主包警告仍在（约950.47kB）。Living回归覆盖320/390/1024/1440px、三类筛选、键盘、三篇详情/返回、来源署名、占位、无效slug和加载失败；受影响Homepage测试更新Living入口预期，Compare仍只使用介绍锚点。

截图保存于外层资料库04_版本交付/Living-v0.1/2026-11-24，living-{width}.png与三篇slug-{width}.png。浏览器模拟视口，不冒充物理手机验收。未重新运行真实数据库联调；认证、Java、数据库、地图适配器未修改。人工视觉与内容评审、真实设备仍待完成。
