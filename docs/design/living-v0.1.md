# Living v0.1 唯一实施规格与验收

> 2026-11-29 现行状态：Living是[愿景](../product/vision.md)定义的独立兴趣型业务，当前MVP范围不变；专题扩充进入[Phase 03](../product/roadmap.md)，CMS与Living Picks不自动获批。下文验收里的“Compare仍只使用介绍锚点”为2026-11-24记录，当前Compare已有真实入口；公共布局与账号行为见[Integration](integration-v0.1.md)。人工内容/真机评审仍需独立确认。

> Version: 0.1
> Status: Draft（待用户视觉与内容评审）
> Implementation: Partial（前端MVP；验收见下）
> Project: RentWise v0.4
> Updated: 2026-11-24
> Source: 用户本轮需求、Homepage源码、Explore故事阅读结构及既有摄影许可记录

## 定位和范围

Living是公开的居住灵感编辑内容，不是Living Picks购物或商品推荐系统。本规格是本轮唯一Living实施依据；既有Living Picks构想保留规划状态。

已实现：公共/living精选专题、三类筛选和目录；/living/:slug独立阅读、摄影或标注占位、正文、实用观察、作者/来源、返回目录及其他文章入口。无效slug显示明确空状态。首页导航和Living预览接通真实目录。路由按需加载，不引入地图SDK或新框架。

三类各一篇：居住空间（动线观察）、生活方式（户外停留观察）、居住好物（已有物件使用观察）。内容是RentWise原创编辑建议与示例，不是专业结论、商品测评或效果保证。不提供价格、排名、购买链接。数据模型含稳定slug、分类联合类型、标题/摘要、精选标识、作者/日期、可选摄影引用、分节正文、建议和来源；新增内容须补齐署名与授权。

规划但未实现：内容CMS、专题扩充。明确不开发商品热点、商城、推荐算法、评论、交易和新后端。

## 视觉与交互

沿用Homepage暖白/石墨黑。桌面精选图文双栏、目录分行；手机单栏，分类按钮换行，最小44px高，aria-pressed表达选中状态，原生键盘操作。借鉴Explore的长文阅读、来源分区与失败反馈，不复制其地图逻辑。复用EditorialPhoto，图片等比显示并保留全部署名链接；图片失败仍可阅读全文。

## 素材

复用[已有素材许可记录](assets-attribution.md)和[housingShowcase.ts](../../frontend/src/data/housingShowcase.ts)：Christian公寓摄影、Erwan Hesry法国乡间院落摄影，随图展示作品原页及Unsplash License，不新增下载或修改图像。照片为场景参考，不代表具体文章案例或房源。居住好物尚无已核验对应摄影，显示文字占位。原创正文来源声明与摄影许可分开，不把摄影来源当作正文研究证据。

## 验收与边界

TypeScript及生产构建通过，既有主包警告仍在（约950.47kB）。Living回归覆盖320/390/1024/1440px、三类筛选、键盘、三篇详情/返回、来源署名、占位、无效slug和加载失败；受影响Homepage测试更新Living入口预期，Compare仍只使用介绍锚点。

截图保存于外层资料库04_版本交付/Living-v0.1/2026-11-24，living-{width}.png与三篇slug-{width}.png。浏览器模拟视口，不冒充物理手机验收。未重新运行真实数据库联调；认证、Java、数据库、地图适配器未修改。人工视觉与内容评审、真实设备仍待完成。
