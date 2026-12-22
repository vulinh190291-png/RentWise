# UI 0.1 素材与内容来源

> Document version: v0.2
> Status: Draft
> Implementation: Partial
> Baseline: UI 0.1.1 / v0.4 (b6c6107)
> Updated: 2026-12-23
> Source: UI 0.1 规格、当前源码、Unsplash 与 Wikimedia Commons 作品页、许可原文及本轮视觉检查

## UI 0.1 历史占位
`frontend/public/images/housing-placeholder.svg` 为本轮直接编写的几何 SVG 中性占位，无第三方图片、字体、商标或房产营销素材。它不是摄影，页面与 alt 均明确标注。UI 0.1 时三种介绍共用该占位；UI 0.1.1 已使用下述摄影，原 SVG 保留用于历史追溯。

科普文字为本轮编辑的一般性空间观察与核对建议，不是房源、法律分类、价格数据或地方性法规判断。具体住房条件需现场核实。未使用已否定的绿色插画或旧 hero.png。

## 替换条件
以后替换摄影仍需记录作者、原始来源链接、许可条款、下载日期、是否允许裁剪及商业展示。未经核实不导入。更新 housingShowcase.ts 的 image/alt，移除对应占位提示前必须确认图片确为相符摄影；重跑图片失败与移动裁剪验收。

[UI 验收](ui-0.1-validation.md) · [导航](../README.md)

## UI 0.1.1 摄影（2026-11-14 核验并导入）

三个作品页面均明确标记免费 Unsplash License，未采用 Unsplash+ 付费内容。核对[Unsplash 许可原文](https://unsplash.com/license)：允许下载、复制、修改、分发及商业/非商业使用；不得未经显著修改单独出售图片，也不得建立竞品图片库。本仓库只将三张摄影作为页面配图，详情中链接作者作品来源，不将素材称为房源或业主背书。

| 本地文件 | 作者 / 来源页面 | 画面与用途 | 导入处理 |
| --- | --- | --- | --- |
| [housing-apartment.webp](../../frontend/public/images/housing-apartment.webp) | Christian / [B5EPQVhBD70](https://unsplash.com/photos/B5EPQVhBD70) | 起居、餐厨相连的公寓室内；源页注明 SONY ILCE-7M3 | 1400×788，WebP，127582 bytes |
| [housing-duplex.webp](../../frontend/public/images/housing-duplex.webp) | Caroline Badran / [vQc0ZDy7Wv8](https://unsplash.com/photos/vQc0ZDy7Wv8) | 木楼梯与上层空间；源页注明 FUJIFILM X-T30 II | 1400×2100，WebP，384838 bytes |
| [housing-courtyard.webp](../../frontend/public/images/housing-courtyard.webp) | Erwan Hesry / [uj3VsJLhWE4](https://unsplash.com/photos/uj3VsJLhWE4) | 法国乡间住宅及前院；源页注明 SONY ILCE-7C | 1400×933，WebP，419362 bytes |

由作品页指向的 images.unsplash.com 提供缩放/转码：参数 `auto=format&fit=max&w=1400&q=80&fm=webp`。原始资源标识分别为 `photo-1680416124536-22b16c411402`、`photo-1768578927229-93ec4150fe9a`、`photo-1778158257064-e8603dc1105a`。首页通过 object-fit:cover 和逐图焦点裁剪，详情用 contain 展示完整照片；没有生成式修改。合计 931782 bytes，首图仅约 125 KiB，其余随轮播选择加载。

三张图片已查看：没有明显人物、商标或水印；不推断照片中的房屋用途、可租性或具体法律分类。照片只服务于空间观察与通用科普，不能替代现场核查。公开平台许可是本次使用依据，不声称另获房产权利人或所有入镜作品的独立背书。来源页与授权应随以后素材替换继续维护。

### 文件指纹

- `housing-apartment.webp` SHA-256：`9eeb06d310584fa33a553a1fe39a725ee7079255edda15f81ab4491757435eb6`
- `housing-duplex.webp` SHA-256：`727799de6642396765382647af6904a690e8bd8e155432a892609ba577d9b7fc`
- `housing-courtyard.webp` SHA-256：`005438e2a33afc911eeee4fac30285ff9e0fa7ae5f43db2db42908c7d1b03641`

<a name="showcase-20261205"></a>

## README 桌面视口截图（2026-12-05）

Microsoft Edge 158.0.4370.61 运行本地 Vite 提供的公开页面。采集基线为 `fcdced92015fd9863735f3d8af1a5d419167dc65`，前端 Git 树为 `25654c2ac56d1d86fc07e38fdccabcdfa805a6bb`。每张均为原生 **1440 × 900 PNG**，桌面视口、浏览器缩放 100%、设备像素比 1。等待字体就绪、可见图片解码和入场动画结束，并核对布局稳定后采集。下表的滚动距离为 CSS 像素。

| 页面与文件 | 采集位置 | SHA-256 |
| --- | --- | --- |
| [homepage-1440x900.png](../assets/showcase/homepage-1440x900.png) | `/`，纵向 0px | `d80edd9ab0b2a6118ecfc5d32373efe4db34efc242a8678043aeeb7db8470636` |
| [explore-lijiang-1440x900.png](../assets/showcase/explore-lijiang-1440x900.png) | `/explore/stories/lijiang`，纵向 278px | `4735e36577c5e6fdd169a5f17371d65f6ac26816b272b0b2415c8c81a42f9865` |
| [living-room-to-breathe-1440x900.png](../assets/showcase/living-room-to-breathe-1440x900.png) | `/living/room-to-breathe`，纵向 285px | `4eb945cd59b34fdf5a5aa1612c4b2c869ed8c4d862fa0bc2bd6cd052b4610f5c` |

- 首页来自页面顶部，包含导航、主标题、两处行动入口及庭院摄影。摄影 Erwan Hesry，页面使用入库 WebP 和原有取景。[作品原页](https://unsplash.com/photos/uj3VsJLhWE4) · [Unsplash License](https://unsplash.com/license)
- 丽江页保留标题、导语和玉湖村洛克旧居摄影的横向全幅。摄影 G41rn8，《Lijiang Oct 2007 232》，沿用等比缩略图。[作品原页](https://commons.wikimedia.org/?curid=47588185) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
- Living 页保留标题、导语和卧室书桌摄影的横向全幅。摄影 Gabriel Beaudry，《NY loft bedroom》，沿用已审核的 4:3 裁切。[作品原页](https://commons.wikimedia.org/?curid=61724267) · [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)

两篇文章在此视口中，第一节正文起点距标题顶部分别约 1167px 和 1136px。README 在图旁引用首段原文，并链接下节留存的全文长图。三张视口图均直接取自浏览器，没有拼图、缩放页面或后期裁切。

将 README 展示区原样载入 Edge，分别在 1440、390、320px 视口检查。默认仅首页图展开，三张图在 1000、374、304px 内容宽度下均保持 16:10，两侧可见。逐一点击三张一屏原图及两张历史长图，均能打开对应尺寸的 PNG。

## 对外 README 实装截图（2026-12-03）

本节保留 2026-12-03 的展示基线、文件摘要与逐图署名。新版使用上节的一屏图，两篇全文长图仍可从 README 打开。

状态：已核对并复用历史验收图；本轮没有重新截图、运行页面或扩大验收结论。对应工程 v0.4 / 内容基线 156fe0e。三张 PNG 原字节复制至 `docs/assets/showcase/`，README 统一显示宽度 800px，保留原比例，不裁切、改字或合成；截图内摄影按各自许可授权，不能统一当作项目自有素材。

| 文件 | 已有验收来源（外层资料库相对位置） | 原尺寸 | SHA-256 |
| --- | --- | --- | --- |
| [homepage-city-stories.png](../assets/showcase/homepage-city-stories.png) | `04_版本交付/城市故事封面评选/2026-12-02/首页实装-1440.png` | 1280 × 1036 | `9b4d57d07153326cb04b1ded62d91432bb7a9b1a3fcf9388125d51ac42bbb635` |
| [explore-lijiang.png](../assets/showcase/explore-lijiang.png) | `04_版本交付/Phase03-Explore-丽江黄山哈尔滨/lijiang-1440.png` | 1440 × 4221 | `64f74a36bd40ea904c40081753d5eb16eecfb46436466b1231c46d2ae6036a6c` |
| [living-room-to-breathe.png](../assets/showcase/living-room-to-breathe.png) | `04_版本交付/Phase03-Living-六篇专题/room-to-breathe-1440.png` | 1440 × 3458 | `da40a1c241b4983b45f751b1eab4eeab8f28fe632818f0344699f07f5537cfb5` |

来源与许可：

- 首页三城封面：FLASHPACKER TRAVELGUIDE / CC BY-SA 2.0、© Peter Potrowl / CC BY 3.0、kevinmcgill / CC BY-SA 2.0。原作品、作者和苏州裁切说明见[Integration 逐图规范](integration-v0.1.md#首页居住故事封面选图2026-12-02-已定稿)，README 图旁也列明作者、作品页及许可；截图未再修改摄影。
- 丽江：G41rn8，《Lijiang Oct 2007 232》，玉湖村洛克旧居院落；[作品](https://commons.wikimedia.org/?curid=47588185)，[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)。页面采用等比缩略图，详见[八城内容与摄影记录](../product/explore/city-sources.md)。
- Living：Gabriel Beaudry，《NY loft bedroom》；[作品](https://commons.wikimedia.org/?curid=61724267)，[CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)。正文封面已按审核选择裁成 4:3，截图保留实际页面展示；见[Living 规格](living-v0.1.md)。

均为真实浏览器渲染的公开静态内容，无账户登录态、JWT、密钥、地址栏、本机私人路径或数据库画面。首页是区域截图，另外两张为 1440px 模拟视口的全页截图；不能视为物理设备验证、地图运行证据或业务接口验收。原截图文件没有 PNG 文本/EXIF 元数据（本轮静态核对）；本轮不重新核验远程授权网页，沿用已审批逐图来源记录。

## Compare 八城风光

2026-12-23 逐一核对作品页并下载。用于 [Compare 住房建筑](compare-v0.1.md) 的城市环境配图，上海照片同时用于首页 Compare 入口。图片与统计资料分别署名，照片拍摄时间与统计年份无关。

北京采用原图，其余七城使用 Wikimedia Commons 提供的等比缩略图。保留原文件，网页按横向画框取景。下列许可允许商业展示和裁切，须注明作者、来源、许可与改动。涉及相同方式共享的照片，其改编图沿用原许可。页面展示信息见[配图清单](../../frontend/src/data/compareCityPhotos.ts)。

| 城市与实景 | 作品与摄影作者 | 采用许可 | 仓库文件与尺寸 |
| --- | --- | --- | --- |
| 北京 · 国贸天际线 | [Guomao Skyline.jpg](https://commons.wikimedia.org/wiki/File:Guomao_Skyline.jpg) · 郭友柏 | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | [beijing.jpg](../../frontend/public/images/cityscapes/beijing.jpg) · 1600 × 1017 |
| 上海 · 黄浦江与陆家嘴 | [Shanghai skyline Pudong.jpg](https://commons.wikimedia.org/wiki/File:Shanghai_skyline_Pudong.jpg) · Ernest Jourdier | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | [shanghai.jpg](../../frontend/public/images/cityscapes/shanghai.jpg) · 1280 × 853 |
| 广州 · 珠江与广州塔 | [Canton Tower 20220626.jpg](https://commons.wikimedia.org/wiki/File:Canton_Tower_20220626.jpg) · Tim Wu | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | [guangzhou.jpg](../../frontend/public/images/cityscapes/guangzhou.jpg) · 1280 × 853 |
| 苏州 · 苏州工业园区湖畔 | [Suzhou Industrial Park, Suzhou, Jiangsu.jpg](https://commons.wikimedia.org/wiki/File:Suzhou_Industrial_Park,_Suzhou,_Jiangsu.jpg) · 钉钉 | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | [suzhou.jpg](../../frontend/public/images/cityscapes/suzhou.jpg) · 1280 × 633 |
| 厦门 · 隔海望世茂双塔 | [从鼓浪屿上看世茂海峡大厦.jpg](https://commons.wikimedia.org/wiki/File:从鼓浪屿上看世茂海峡大厦.jpg) · Liuxingy | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | [xiamen.jpg](../../frontend/public/images/cityscapes/xiamen.jpg) · 1280 × 960 |
| 丽江 · 万古楼远眺古城 | [1 lijiang old town 2012.jpg](https://commons.wikimedia.org/wiki/File:1_lijiang_old_town_2012.jpg) · chensiyuan | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | [lijiang.jpg](../../frontend/public/images/cityscapes/lijiang.jpg) · 1280 × 420 |
| 黄山 · 屯溪滨水城区 | [18858-Huangshan](https://commons.wikimedia.org/wiki/File:18858-Huangshan_%2845740265012%29.jpg) · xiquinhosilva · [原发布页](https://www.flickr.com/photos/xiquinho/45740265012/) | [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/) | [huangshan.jpg](../../frontend/public/images/cityscapes/huangshan.jpg) · 1280 × 853 |
| 哈尔滨 · 松花江沿岸 | [哈尔滨和松花江.jpg](https://commons.wikimedia.org/wiki/File:哈尔滨和松花江.jpg) · EditQ | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | [harbin.jpg](../../frontend/public/images/cityscapes/harbin.jpg) · 1280 × 960 |

## Compare 文化摄影

2026-12-23 核对作品与许可。采用 Wikimedia Commons 的等比缩略图，保留 JPEG 文件，网页以 2:1 横幅取景。可展开摄影署名查阅原作、许可和取景说明。照片按表内许可提供，上海照片及其裁切版本沿用相同许可。

| 画面与拍摄日 | 摄影与作品 | 许可 | 本地文件 |
| --- | --- | --- | --- |
| 北京国家大剧院 · 2024-05-15 | Xiquinho Silva（xiquinhosilva）· [National Centre for the Performing Arts](https://commons.wikimedia.org/wiki/File:National_Centre_for_the_Performing_Arts.jpg) · [原发布页](https://www.flickr.com/photos/xiquinho/54446726699/) | [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/) | [culture-beijing.jpg](../../frontend/public/images/cityscapes/culture-beijing.jpg) · 1280 × 853 |
| 上海外滩建筑群 · 2014-06-14 | Ekrem Canli · [Bund Shanghai 2014](https://commons.wikimedia.org/wiki/File:Bund_Shanghai_2014.jpg) | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) | [culture-shanghai.jpg](../../frontend/public/images/cityscapes/culture-shanghai.jpg) · 1280 × 853 |

其余六城的文化选读沿用[城市故事摄影](../product/explore/city-sources.md)及逐图许可。首页 Living 入口沿用《把窗边留给生活》的[封面与许可](../../frontend/src/data/windowFeature.ts)，Learn 入口复用上文公寓摄影。

## My RentWise 学习空间摄影

2026-12-23 核验并下载 dlxmedia.hu 的 [A notebook and a pen](https://unsplash.com/photos/a-notebook-and-a-pen-pakTZIspHO0)。作品页标注免费 [Unsplash License](https://unsplash.com/license)，允许裁切、格式转换及商业展示。使用 Unsplash 提供的 1280 × 540 像素横幅 [learning-notes.webp](../../frontend/public/images/learning-notes.webp)，仅用于登录后的个人学习空间。照片展示纸笔与手机，图下可展开原作和许可链接。

## Learn 登录页摄影

2026-12-23 核验并下载 Kelly Sikkema 的[木桌上的笔记本、笔、耳机与咖啡](https://unsplash.com/photos/notebook-pen-headphones-and-coffee-on-a-wooden-desk-wl2qQ2JHMXA)。作品页标注免费 [Unsplash License](https://unsplash.com/license)，允许裁切、转换格式及商业展示。采用 Unsplash 提供的 1400 × 788 像素横向裁切版 [learn-desk.webp](../../frontend/public/images/learn-desk.webp)，仅用于共享登录页。Living 精选仍使用 Christian 的公寓摄影。

## Compare 页首插画与地理摄影

2026-12-23 在 `feat/living-editorial-polish` 增补。[双城插画](../../frontend/public/images/compare-two-banks.webp)使用内置 image_gen 生成，以河流和桥串联山脚街区与临水公寓。按原尺寸 1942 × 809 转为 WebP。插画只作装饰，不对应具体城市或地形测绘结果。

「地理环境」使用下列实景摄影。已核对 Wikimedia Commons 作品页及其许可，保留网站等比缩略文件。页面按宽度调整取景，作者旁可展开查看原作、许可与取景说明。照片及网页裁切沿用各自的原许可，CC BY-SA 作品的衍生版本须按相同方式共享。[展示元数据](../../frontend/src/data/compareLandscapes.ts)与城市地理文字来源分别维护。

| 城市与画面 | 原作、摄影与年份 | 许可 | 本地文件 |
| --- | --- | --- | --- |
| 北京 · 雁栖湖与远山 | [Yanqi Lake from the southern dam (20190915162857)](https://commons.wikimedia.org/wiki/File:Yanqi_Lake_from_the_southern_dam_%2820190915162857%29.jpg) · N509FZ · 2019 年 | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | [beijing.jpg](../../frontend/public/images/geography/beijing.jpg) · 1280 × 854 |
| 上海 · 淀山湖上的帆影 | [Dianshan Lake](https://commons.wikimedia.org/wiki/File:Dianshan_Lake.jpg) · Drew Bates · 2010 年 | [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/) | [shanghai.jpg](../../frontend/public/images/geography/shanghai.jpg) · 1280 × 720 |
| 广州 · 海珠湿地 | [A BRIDGE IN HAIZHU WETLAND](https://commons.wikimedia.org/wiki/File:A_BRIDGE_IN_HAIZHU_WETLAND.jpg) · CRCHF · 2015 年 | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | [guangzhou.jpg](../../frontend/public/images/geography/guangzhou.jpg) · 1280 × 720 |
| 苏州 · 西山远眺太湖 | [Taihu Lake, view from Xishan Island](https://commons.wikimedia.org/wiki/File:Taihu_Lake,_view_from_Xishan_Island.jpg) · Leiem · 2019 年 | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | [suzhou.jpg](../../frontend/public/images/geography/suzhou.jpg) · 1280 × 960 |
| 厦门 · 鼓浪屿暮色 | [Gulangyu at dusk](https://commons.wikimedia.org/wiki/File:Gulangyu_at_dusk.jpg) · 周流劲火 · 2019 年 | [CC BY 2.5](https://creativecommons.org/licenses/by/2.5/) | [xiamen.jpg](../../frontend/public/images/geography/xiamen.jpg) · 1280 × 720 |
| 丽江 · 玉龙雪山 | [玉龙雪山 Jade Dragon Snow Mountain - panoramio](https://commons.wikimedia.org/wiki/File:玉龙雪山_Jade_Dragon_Snow_Mountain_-_panoramio.jpg) · Ma Martin · 2016 年上传 | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) | [lijiang.jpg](../../frontend/public/images/geography/lijiang.jpg) · 1280 × 800 |
| 黄山 · 黄山群峰 | [Panorama - HuangShan](https://commons.wikimedia.org/wiki/File:Panorama_-_HuangShan.jpg) · Stephane.janel · 2012 年 | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) | [huangshan.jpg](../../frontend/public/images/geography/huangshan.jpg) · 1280 × 853 |
| 哈尔滨 · 冬季的松花江 | [Songhua River in Harbin 1](https://commons.wikimedia.org/wiki/File:Songhua_River_in_Harbin_1.jpg) · EditQ · 2023 年 | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [harbin.jpg](../../frontend/public/images/geography/harbin.jpg) · 1280 × 960 |

淀山湖地处沪苏交界，照片标注湖名，不推断拍摄者所在岸段。[淀山湖原发布页](https://www.flickr.com/photos/triplefivechina/4881421299/)。玉龙雪山记录的是原始上传年份。厦门照片依据 Commons 的作品署名与许可，未独立复核 LOFTER 原帖。
