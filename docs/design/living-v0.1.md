# Living v0.1 唯一实施规格与验收

> Version: 0.1 / Phase 03-C 内容建设完成
> Status: Approved（Phase 03-C 两批原创稿件已审定，第二批按授权随机定封面）
> Implementation: 公开目录、分类和阅读页已实现；三个栏目各四篇，共十二篇专题已在本地分支接入
> Project: RentWise v0.4
> Baseline: feat/phase03-living-content，开发起点 35aaff9，首批内容提交 bcd06fe
> Updated: 2026-12-23
> Source: 项目负责人确认的离线审稿、逐图许可及本地浏览器验收

## 定位和范围

Living是公开的居住灵感编辑内容，不是Living Picks购物或商品推荐系统。本规格是本轮唯一Living实施依据；既有Living Picks构想保留规划状态。

已实现：公共/living精选专题、三类筛选和目录；/living/:slug独立阅读、摄影或标注占位、正文、实用观察、作者/来源、返回目录及其他文章入口。无效slug显示明确空状态。首页导航和Living预览接通真实目录。路由按需加载，不引入地图SDK或新框架。

MVP 初版三类各一篇：居住空间（动线观察）、生活方式（户外停留观察）、居住好物（已有物件使用观察）。内容是RentWise原创编辑建议与示例，不是专业结论、商品测评或效果保证。不提供价格、排名、购买链接。数据模型含稳定slug、分类联合类型、标题/摘要、精选标识、作者/日期、可选摄影引用、分节正文、建议和来源；新增内容须补齐署名与授权。

首批专题扩充见下节。内容 CMS 为历史候选。明确不开发商品热点、商城、推荐算法、评论、交易和新后端。

## Phase 03-C 首批内容

首批完成时，每个栏目各有两篇。三篇定稿追加到现有目录，原三篇和目录精选《给日常，留一条从容的动线。》继续使用。公共首页沿用原 Living 介绍和单个目录入口。Living Picks 是本次「居住好物」栏目的编辑名称。[产品愿景](../product/vision.md) · [总体路线](../product/roadmap.md) · [正文、建议与摄影数据](../../frontend/src/data/phase03Living.ts)

| 栏目、定稿与阅读地址 | 资料依据 | 封面作品、作者与处理 |
| --- | --- | --- |
| 居住空间《把窗边留给生活》 · `/living/life-by-the-window` | [OSHA 工作站环境指南](https://www.osha.gov/etools/computer-workstations/workstation-environment)支持屏幕摆位与眩光段落。试坐与桌面练习为编辑建议。 | SP-01 · Nirzar Pangarkar，[Round table in a bright room](https://commons.wikimedia.org/?curid=61845603)。[作者原发布页](https://unsplash.com/photos/CswKfD546Z8)及作品页存档记录其历史 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) 授权。1280 × 853 缩略图左右各裁 72px、底部裁 1px，成图 1136 × 852。 |
| 生活方式《一个人住，也可以好好吃饭》 · `/living/dinner-for-one` | [美国环保署家庭减少食物浪费指南](https://www.epa.gov/recycle/preventing-wasted-food-home)支持先盘点库存、按在家餐数安排采购。文中菜式和餐桌安排为编辑示例。 | LS-01 · Geoffreyrabbit，[Homemade fried rice noodles in cantonese style](https://commons.wikimedia.org/?curid=82765873)，[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)。1280 × 960 等比缩略，保留完整画幅。 |
| 居住好物《搬家时也能带走的家具》 · `/living/furniture-that-moves` | [欧盟家具生态标签准则附录 9.3–9.4](https://eur-lex.europa.eu/eli/dec/2016/1332/oj?locale=en)提供备件与拆装的观察维度。文中未对照片中的家具作认证或产品测评。 | LP-01 · Kai Kemmann，[魏玛学生空间咖啡馆院内的叠放矮凳](https://commons.wikimedia.org/?curid=193573178)，[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)。从 1280 × 971 缩略图上裁 5px、下裁 6px，成图 1280 × 960，衍生版沿用原许可。 |

封面依审稿画幅保存为本地 4:3 JPEG，保留原色。阅读页通过 EditorialPhoto 简列作者及许可，展开可读作品页、许可与改动说明。正文资料及其适用段落集中在文末，编辑建议单列。[Integration 摄影规范](integration-v0.1.md)

**本地验收**（2026-12-02）：TypeScript 与 Vite 生产构建通过。在生产预览中以 Edge 158.0.4370.45 的 1440、390、320px 模拟视口核对全部六条目录记录、每个分类两条、三篇新增专题入口与返回。逐篇核对已审正文、编辑建议、资料链接、摄影署名、作品及许可链接；封面成功解码并按 4:3 显示，三个宽度均无横向溢出。桌面和手机截图在外层 `04_版本交付/Phase03-Living-首批专题/`。验收范围为上述新增内容与布局，真机和生产部署未在本轮验证。

## Phase 03-C 收尾 · 六篇定稿

项目负责人已审定以下六篇正文，并委托从每篇的三个候选封面中随机选择一张。下表记录实际抽取的编号。新增六篇均沿用现有分类、目录行和阅读页，封面按对应审稿图居中取景，等比缩放至 1200 × 900，保留原色。摄影授权依据为各作品页留存的历史 CC0 记录，阅读页可展开作者、作品、许可和裁切说明。

| 栏目、专题与阅读地址 | 正文依据 | 定稿封面与逐图授权 |
| --- | --- | --- |
| 居住空间《小房间，也可以有呼吸感》 · `/living/room-to-breathe` | [盖蒂博物馆 · Vocabulary for Describing an Artwork](https://www.getty.edu/education/k-12-learning/describe-listen-draw/vocabulary-for-describing-an-artwork/) | SP-05 · Gabriel Beaudry，[NY loft bedroom](https://commons.wikimedia.org/?curid=61724267) · [原发布页](https://unsplash.com/photos/WuQME0I_oZA) · [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| 居住空间《用材质与色彩重新认识一个房间》 · `/living/textures-and-colour` | [盖蒂博物馆 · Vocabulary for Describing an Artwork](https://www.getty.edu/education/k-12-learning/describe-listen-draw/vocabulary-for-describing-an-artwork/) | SP-07 · Anete Lūsiņa，[Knit scarf and camera](https://commons.wikimedia.org/?curid=62328990) · [原发布页](https://unsplash.com/photos/Hp-fOmSHe34) · [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| 生活方式《回到家之后的一个小时》 · `/living/the-first-hour-home` | [国家统计局 · 第三次全国时间利用调查公报（第一号），2024-10-31](https://www.stats.gov.cn/zwfwck/sjfb/202410/t20241031_1957217.html) | LS-04 · Sylwia Bartyzel，[Tea cup](https://commons.wikimedia.org/?curid=61793703) · [原发布页](https://unsplash.com/photos/EYv7-gjMfZ4) · [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| 生活方式《在有限的预算里建立生活美学》 · `/living/beauty-on-a-budget` | [美国环境保护署 · What You Can Do About Climate Change — Waste](https://www.epa.gov/climate-change/what-you-can-do-about-climate-change-waste) | LS-08 · Igor Ovsyannykov，[Sewing Supplies](https://commons.wikimedia.org/?curid=62087909) · [原发布页](https://unsplash.com/photos/Buon-qF7xgc) · [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| 居住好物《一盏灯，三种生活场景》 · `/living/one-lamp-three-scenes` | [加拿大职业健康与安全中心（CCOHS） · Lighting Ergonomics – General](https://www.ccohs.ca/oshanswers/ergonomics/lighting/lighting_general.html) | LP-05 · Jez Timms，[Vintage lamp and books](https://commons.wikimedia.org/?curid=58867312) · [原发布页](https://unsplash.com/photos/8muUTAmcWU4) · [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| 居住好物《收纳的目的不是藏起所有东西》 · `/living/storage-in-plain-sight` | [美国环境保护署 · Lean Thinking and Methods – 5S](https://www.epa.gov/sustainability/lean-thinking-and-methods-5s) | LP-07 · Jarosław Ceborski，[Kitchen drawer](https://commons.wikimedia.org/?curid=62119968) · [原发布页](https://unsplash.com/photos/yw3UaP-5ybM) · [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |

本地验收（2026-12-02）使用生产构建与 Edge 158.0.4370.45。1440、390、320px 模拟视口下均有 12 个不同的目录入口，每类筛出 4 篇。逐一点击六个新增入口，对照审稿页核验导读、正文、建议、资料链接及指定作品署名和许可；六张封面均解码为 1200 × 900，显示比例为 4:3，返回目录与横向溢出检查通过。TypeScript 和 Vite 生产构建通过。截图保存在外层 `04_版本交付/Phase03-Living-六篇专题/`。本轮验收覆盖本地内容与响应式阅读布局，真机与生产部署沿用既有待办。

## 视觉与交互

2026-12-23 在 `feat/living-editorial-polish`（起点 `ad181c2`）调整专题排版。沿用暖白与石墨黑，保留原精选、三个栏目、十二篇正文及首页展示规模。

- 目录首屏将精选大图与导语并列。下方按桌面三列、平板两列、手机单列展示，全部专题的首行各取一个栏目。图片和标题共用一个阅读链接，摄影署名可独立展开。分类按钮保留 44px 触控高度和 `aria-pressed` 状态。
- 十一篇有摄影的文章在正文中穿插一张与段落相关的既有配图，逐图保留署名和许可。[排版与配图对应表](../../frontend/src/views/living/journal.ts)独立于内容数据。《留下那些，真的会用到的物件。》用文内摘句排版，保留摄影待补充提示。
- 文末保留实用建议、资料来源和跨业务延伸阅读，另选两篇同栏目文章并提供完整目录入口。浏览器返回时恢复分类和滚动位置。

本地 Edge 检查覆盖十二篇阅读页，目录在 1440、1024、390 和 320px 验证分类、图片点击、键盘和返回。收藏与阅读记录使用接口夹具。手机尺寸为模拟视口，视觉效果待用户确认。

## MVP 初版素材（2026-11-24）

复用[已有素材许可记录](assets-attribution.md)和[housingShowcase.ts](../../frontend/src/data/housingShowcase.ts)：Christian公寓摄影、Erwan Hesry法国乡间院落摄影，随图展示作品原页及Unsplash License，不新增下载或修改图像。照片为场景参考，不代表具体文章案例或房源。居住好物尚无已核验对应摄影，显示文字占位。原创正文来源声明与摄影许可分开，不把摄影来源当作正文研究证据。

## MVP 初版验收与边界（2026-11-24）

TypeScript及生产构建通过，既有主包警告仍在（约950.47kB）。Living回归覆盖320/390/1024/1440px、三类筛选、键盘、三篇详情/返回、来源署名、占位、无效slug和加载失败；受影响Homepage测试更新Living入口预期，Compare仍只使用介绍锚点。

截图保存于外层资料库04_版本交付/Living-v0.1/2026-11-24，living-{width}.png与三篇slug-{width}.png。浏览器模拟视口，不冒充物理手机验收。未重新运行真实数据库联调；认证、Java、数据库、地图适配器未修改。人工视觉与内容评审、真实设备仍待完成。
