# Compare v0.1 · 城市居住生活图鉴

> 文档版本 0.4 · Status: Draft（现行产品规格） · Implementation: Partial（2025 年收入覆盖八城，消费支出覆盖六城）
> 对应 RentWise v0.4，D3 原文核验日期为 2026-12-08。产品定位及阶段范围见[愿景](../product/vision.md)和[路线图](../product/roadmap.md)。初版与首批入库证据按原日期保留。

## 双城阅读与预算入口（2026-12-23）

本地分支 `feat/living-editorial-polish` 在 `1bd682c` 上继续调整 [Compare](../../frontend/src/views/compare/Compare.vue)。页首插画在宽屏与标题并列，在窄屏置于标题下方。个人预算以浅色折叠区呈现，可用回车或空格切换，收起再展开保留本页输入。「双城对照」另起标题，分组呈现选择与保存操作。六维导航仍只链接六项城市资料。

地理环境按城市显示[实景横幅与署名](assets-attribution.md#compare-页首插画与地理摄影)、地形气候短文、资料链接及原核验日期。地理文字优先取自 Content，缺少文字时引用 [Explore 档案](../../frontend/public/data/explore-cities.json)的地理部分。原文与档案引用相同来源时才合并气候描述。档案加载失败时保留接口原文，双方都缺资料时标明缺失。照片仅代表画面中的局部地点。

定性描述省去空统计期和通用的单位、口径标签。来源核验日与有实际值的资料时期分别展示。收入与消费等数值指标继续保留单位、时期、范围和方法。图文补充不写入数据库，不改变接口的缺失与可比状态。

在本机 Edge 通过前端代理只读检查京沪、沪京、穗厦、苏哈、丽江与黄山五组，覆盖 1440 与 390px 模拟视口、八城图片解码与资料归属。另用夹具核对摄影和档案加载失败、预算展开收起、计算与清空、登录返回及个人方案保存。未做物理真机验收。

## 个人居住预算（批次 B）

在双城选择器前展开「算一算我的居住预算」。七项金额初始均为空。收入与四项月度费用为必填，没有费用可输入 0。押金和搬家费可留空。输入以元为单位，内部以整数分计算，显示保留两位小数。

| 输出 | 计算口径 |
|---|---|
| 每月总支出与结余 | 房租＋日常消费＋交通＋水电及其他固定费用；结余为到手收入减总支出，可为负数 |
| 房租占收入、费用构成 | 房租除以月到手收入；每类月度费用除以月总支出。分母为零时不显示百分比 |
| 入住时需备资金 | 假设入住时交首月房租，一次性准备首月房租＋押金＋搬家费。首月房租仅在不同时间口径下分别显示，不能把两张合计再相加 |

押金可能返还，搬家是一次性消费，两项均不计入经常性月支出。不填入居民统计作为默认值，不作负担评级，不发送或持久化个人输入。预算不依赖 Content 接口就绪。计算测试见[边界用例](../../frontend/tests/budget.mjs)，六维导航和 390/1440px 操作见[浏览器夹具](../../frontend/tests/budget-ui.mjs)。

## 2025 全年居民收支

每个数值均为 **2025 全年、全市行政区域内全体常住居民、城乡合计、元/人·年**。下表列出各市收入与消费两项的原文位置。发布日期为资料发布日，八行实际核验日均为 2026-12-08。京沪苏六条原始记录保持首次入库核验日 2026-12-06，本次对照原文无数值或口径差异，未重写记录。

| 城市及官方来源 | 网页发布日期 | 原文位置 | 全体居民人均可支配收入 | 全体居民人均消费支出 |
|---|---|---|---:|---:|
| [北京](https://tjj.beijing.gov.cn/tjsj_31433/tjgb_31445/ndgb_31446/202603/t20260326_4566469.html) | 2026-03-25 | 十、人民生活和社会保障，全市居民收入段及其后的消费支出段 | 89,090 | 50,667 |
| [上海](https://tjj.sh.gov.cn/tjgb/20260330/e0772941e8e041eaaad2df850b44ef98.html) | 2026-03-30 | 十四、人民生活和社会保障，首段抽样调查的两项全市值 | 91,987 | 54,765 |
| [苏州](https://tjj.suzhou.gov.cn/sztjj/tjgb/202604/3dc4b574cabd4e86b36ec5d3280e927c.shtml) | 2026-04-30 | 十一、人口、人民生活和社会保障，“居民收支增势稳定”段中的全体居民值 | 80,796 | 50,196 |
| [广州](https://tjj.gz.gov.cn/stats_newtjyw/tjsj/tjgb/qstjgb/content/post_10800227.html) | 2026-05-10 | 《2025年广州市国民经济和社会发展统计公报》第九节，图 9 前后分别给出居民收入、居民家庭消费支出的全市人均值，随后列城乡分项 | 80,591 | 49,177 |
| [厦门](https://tjj.xm.gov.cn/tjzl/ndgb/202603/t20260325_2991064.htm) | 2026-04-15 | 《2025年厦门市国民经济和社会发展统计公报》第九节「居民收入」首段、图 10 前。全年居民人均生活消费支出与城乡分项分别列示 | 77,762 | 51,352 |
| [哈尔滨](https://www.harbin.gov.cn/haerbin/c104569/202606/c01_1129059.shtml) | 2026-06-03 | 《2025年哈尔滨市国民经济和社会发展统计公报》附件第九节，印刷页 12 载全年全体居民抽样调查收入。印刷页 16 注 6 说明改为全市口径 | 39,817 | 缺失 |
| [丽江](https://www.lijiang.gov.cn/ljsrmzf/c102168/202602/1c3d668336f84078807cc0cdf06ace39.shtml) | 2026-02-24 | 《2025年丽江市国民经济和社会发展统计公报》第十一节，附件印刷页 11 给出全体居民两项年值。注 6、7 说明调查队、家庭常住人口分母及消费内容 | 28,556 | 22,082 |
| [黄山](https://tj.huaibei.gov.cn/group3/M00/06/4D/CqETMmmfmCiAAhSoABIh8Iyodqw933.pdf#page=55) | 2026-02-26 | 淮北市统计局[《2025年12月份淮北统计月报》发布页](https://tj.huaibei.gov.cn/ztzl/tjsjxz/58020483.html)所附《淮北市12月份统计数据资料手册》。印刷页 51（PDF 第 55 页）「居民可支配收入（季度）」的**黄山市行、1—12 月累计列**。后两表分城乡列数 | 39,114 | 缺失 |

**D3 口径审核与排除记录**

- 广州的「居民家庭人均消费支出」与厦门的「居民人均生活消费支出」均列居民日常消费的人均总额，随后分别列出城乡组。结合[广州年鉴人民生活篇调查说明](https://tjj.gz.gov.cn/datav/admin/home/www_nj/2025/pdfs/8%E7%AE%80%E8%A6%81%E8%AF%B4%E6%98%8E.pdf#page=2)与国家住户调查定义，按同一指标记录。未把广州城镇支出 51,860、厦门工资性收入 55,483 或厦门城镇支出 52,326 取作全体收支。厦门网址目录的 3 月也未取作发布日期。
- 丽江采用调查队公布的全体居民值，未使用城镇/农村支出 30,178/17,606。哈尔滨公报中的 33,480/21,021 分属城镇/农村。已核资料未给出同年度全体居民消费支出，旧市本级口径也不能接续本表。只有取得明确列示全市城乡合计消费金额的调查队资料、公报或年鉴才补入。
- 黄山收入来自官方分市统计表。其城乡分项 50,221/26,689 均不替代合计。黄山市统计局门户的访问检查未能通过，未从二手公报镜像采用消费数字。淮北月报的已核分市收入表不能证明消费金额。待黄山官方公报附件或安徽省官方分市表可核对**年份、全市居民总体和消费原数**后复审。
- 同一指标只有两侧均有同口径观察才计 `COMPARABLE`。按有向比较计，收入 56 对可比，消费 30 对可比、26 对 `MISSING`。即使两个城市的口径相容，辖区内城乡人口、物价和住房结构仍可能不同。未作购买力调整、生活条件排名或个人预算推断。

**可比依据。** 三地公报均区分城乡分组与全市总量，采用相同统计期、居民总体、指标定义及金额单位。[国家统计局的指标解释和调查方法](https://www.stats.gov.cn/sj/zxfb/202601/t20260119_1962321.html)说明住户调查如何采集收支及计算人均金额。可支配收入涵盖工资性、经营净、财产净和转移净收入，消费支出涵盖满足家庭日常生活的消费。地方依据可交叉核对[北京调查总队解读](https://tjj.beijing.gov.cn/tjsj_31433/sjjd_31444/202601/t20260121_4451962.html)、[上海年度住户收支资料](https://www.shanghai.gov.cn/nw48810/20260203/2bed33e23b324e27ae846d3a88bade53.html)、[苏州调查制度](https://tjj.suzhou.gov.cn/sztjj/tjzd/202412/2535a5aa91534fd3b9dbf4b7fb6962fd.shtml)及[苏州 1—12 月收支表](https://tjj.suzhou.gov.cn/sztjj/jdsj/202602/778e053c484b4f3d81a52c7fb2c6427c.shtml)。共同方法只记到住户调查、年度人均金额这一层级，不假定各地抽样户数、误差相同，不进行购买力折算。

- `3 / cost` 保留“居住成本”导航，正文显示“全体居民人均消费支出”。居民整体消费支出不等于个人租房预算或租金。
- `5 / employment` 保留“就业发展”导航，正文显示“全体居民人均可支配收入”。全体居民人均可支配收入不等于就业人员平均工资。
- 条长采用同组双城较大值作为共同上限。缺一侧仍可阅读已有值及其来源，不显示双城比较条。现有四种状态与 API 结构保持不变。

### 数据库应用与核对

从仓库根目录运行。目标须已有[四表基础种子](../../sql/compare-v0.1.sql)，使用 MySQL 8.0.16 或以上。先在单独的 Content 测试库验证，再对目标库预检。以下查询可在写入前后各执行一次，包含尚无记录的目标位置。

```sql
SELECT DATABASE();
SELECT COUNT(*) AS observations, COUNT(numeric_value) AS numeric_observations FROM city_metric_value;
SELECT c.slug,m.id,m.code,m.name,v.numeric_value,v.text_value,v.period,v.unit,v.scope,v.method,
       s.title,s.url,s.checked_at
FROM city c CROSS JOIN metric m
LEFT JOIN city_metric_value v ON v.city_id=c.id AND v.metric_id=m.id
LEFT JOIN source s ON s.id=v.source_id
WHERE m.id IN (3,5)
ORDER BY c.slug,m.id;
```

[首批增量](../../sql/compare-households-2025.sql)确立两项居民指标的完整名称、来源及京沪苏六条记录。[D3 增量](../../sql/compare-households-2025-d3.sql)只新增其他城市已核的 8 条记录。新库入口按基础、首批、D3 顺序执行。已有首批数据的隔离库先运行上面的只读查询，再只执行 D3。每个文件用一个新连接，遇错退出，不加 `--force`。D3 按 slug 和指标 code/ID 定位，以可串行化事务核对来源 ID、URL、观察 ID、城市指标组合及已有值的所有数据字段。完全相同则跳过，冲突则整批失败。没有持久表结构变化，也不会在应用启动时升级既有库。

```powershell
# 将库名替换为已确认且已具备首批数据的隔离 Content 库。密码在终端提示时输入。
cmd /c "mysql --default-character-set=utf8mb4 -u CONTENT_USER -p --database=rentwise_content_test_example < sql\compare-households-2025-d3.sql"
```

### D3 隔离验收 · 2026-12-08

| 层次 | 证据 |
|---|---|
| 全新 Content 库及增量 | 从空测试库走三文件初始化。八城、六指标、17 个来源、23 条观察（14 条数值、9 条定性）。升级前的城市、指标、12 个来源、15 条观察及版本记录均保持原值。重复执行四表逐行一致 |
| 写入保护 | [MySQL 定向用例](../../tools/test_compare_d3_mysql.py)覆盖同来源 ID 异 URL、同 URL 异 ID、数值被改、同城同指标异 ID 和同 ID 异指标，五种情形均命中命名 CHECK。测试副本在来源写入后注入异常，验证事务回滚，不留部分来源。仅在新建的隔离 Content 库写入 |
| 真实 API 与页面 | 18885 的独立 Content 经本机 PowerShell 启动。8 份档案、56 个有向组合、336 个指标项通过。广州/厦门的收入与支出在 1440×900 和 390×844 模拟视口按真实 API 渲染，核对元数据、资料链接、数值条及左右归属。真实缺失保持空值，单边无比较条。脱敏响应矩阵与四张截图在外层资料库 `04_版本交付/D3-Compare/real/` |
| 规则与构建 | Content 比较规则单测通过。浏览器夹具另验异期、异范围、异方法和缺失时不画直接对比图。内容校验、初始化工具定向检查、TypeScript 和 Vite 生产构建通过。未调整产品页面、个人预算或 API，未运行物理设备、容器及历史后端专项 |

人工复核时可在已配置客户端的本机设 `RW_D3_MYSQL=1` 并运行 `python -B tools/test_compare_d3_mysql.py -v`（会创建并保留测试库）。真实 API 复查使用[只读验收脚本](../../frontend/tests/compare-real.mjs)，`COMPARE_API_BASES` 指向隔离 Content 的回环 origin，`UI_BASE_URL` 指向代理该服务的前端。已有业务库须另行授权与预检，本次未应用。

### 本机定向验收 · 2026-12-06（首批历史记录）

| 检查层 | 实际结果 |
|---|---|
| 隔离 MySQL | 首次运行后 15 条观察值、其中 6 条数值。重复执行前后四表内容一致。已有异值触发 `ck_import_matching_values`，末段主键冲突触发 1062，事务未留下部分改名或来源。 |
| 本机 Content 库 | 应用前 8 城、6 指标、9 条定性观察、0 条数值。六个目标位置均空，苏州实际 ID 为 4。应用后 12 个来源、15 条观察；原有九条定性资料及来源逐条不变。未操作 Learning 或 Profile。 |
| 真实 HTTP 与浏览器 | Content Controller 直连本机内容库，21 个有序双城组合包含三城全部正反向及三城各与五个未覆盖城市的组合。逐项核对数值、归属、单位、年份、口径、原文链接与核验日。生产前端经本机代理读取该接口，Edge 桌面 1440×900、手机模拟视口 390×844 的数值条、来源、切城、缺失显示和故事返回均通过。 |
| 夹具与构建 | Content 的比较规则单测覆盖不同时期、范围、方法、单位及缺失。另在浏览器替换三次响应，确认异期或异口径时保留金额、隐藏比较条。TypeScript 与 Vite 生产构建通过。 |

最终验收使用人工启动的标准 Content JAR（127.0.0.1:18884）。先确认监听和八城目录 HTTP 200，再经同一实例完成上表的 API 及两档浏览器检查。此前 Codex 启动标准 NIO 遇到 Windows loopback 错误，曾用临时 NIO2 连接器在 18885 直连验收。两次 21 个组合的 JSON 完全一致，未改仓库服务配置，未重复导入目标库。标准 JAR 的响应及四张截图保存在外层资料库 `04_版本交付/Compare-v0.1/2026-12-06/standard-18884/`。未重验 Gateway、Nacos、物理手机或生产环境。浏览器检查可复用[定向脚本](../../frontend/tests/compare-real.mjs)，以 `COMPARE_API_BASES` 指定 Content 或 Gateway 的 origin，`UI_BASE_URL` 指向代理至同一数据库的前端，`PLAYWRIGHT_MODULE` 指向本机 Playwright，`UI_SCREENSHOT_DIR` 可选。

## 产品和实现

公开页面 `/compare` 支持双城市选择、六维并列阅读和吸顶导航。切换城市时清空旧结果，避免标题与数据错配。加载、失败、重试和缺失状态可见。保留减少动效偏好和原有城市故事入口。页面不提供总分、排名或预测。

2026-12-23 在 `feat/living-editorial-polish` 的 `a19201c` 为「住房建筑」选用独立的[八城风光摄影](assets-attribution.md#compare-八城风光)。按城市 slug 在名称下展示同尺寸横幅，地点与摄影署名随图显示。该版使用接口原有住房摘要，后续选读见下节。

本地 Edge 通过真实接口按北京与上海、广州与厦门、苏州与哈尔滨、丽江与黄山四组检查八城图片，在 1440px 和 390px 模拟视口核对两侧归属、加载与布局。异常与缺失状态另用浏览器夹具验证。

六维呈现：地理文字背景、住房摄影、成本数字区域、交通侧栏信息、就业Bento双栏、文化故事链接。只有NUMBER且COMPARABLE并为非负数时显示meter图表和短暂展开动画；不显示缺失数值，不把定性材料换算成数字。仅基础种子时此处没有数值。应用两批 2025 居民收支增量后，只有两侧本项均有同期同口径数值时才显示双城数值条。

新增content-service，Java17/Spring Boot3.5.16，默认8084，Nacos注册名content-service，JdbcTemplate只读查询。Gateway增加更高优先级/api/content/** → lb://content-service；学习/api/**与认证代码不变。前端路由懒加载，无新动画库。

## 当代住宅、通勤参考与文化选读（2026-12-23）

本地分支在 `a19201c` 后按城市 slug 补充[图文资料](../../frontend/src/data/compareReadings.ts)。住宅栏写一处具体住宅和一个看房时可以核对的问题。风景照说明拍摄地点，不据此认定画面中的楼栋或可租房源。Explore 保留原有传统住宅故事。以下取样资料与上方 2025 年居民收支分开。

| 城市 | 当代住宅资料 | 单程均值（分钟） | 单程均值（公里） | 通勤取样范围或接驳实例 |
| --- | --- | ---: | ---: | --- |
| 北京 | [中国国际贸易中心 · 国贸公寓](https://www.cwtc.com/gmgy.html) | 41.96 | 12.21 | 主城区 |
| 上海 | [新鸿基地产 · 滨江凯旋门项目介绍](https://www.shkp.com/zh-CN/our-business/mainland-and-other-properties/shanghai-arch) | 37.17 | 10.09 | 主城区 |
| 广州 | [南方+ · 海珠青年居住社区](https://pc.nfnews.com/38/2253783.html) | 32.20 | 7.99 | 主城区 |
| 苏州 | [苏州工业园区 · 金鸡湖街道嘉怡苑](https://www.sipac.gov.cn/szghjswyh/gzdt/202312/e632a7732602486c87cb2be39fd1b981.shtml) | 29.88 | 6.97 | 市辖区 |
| 厦门 | [厦门安居集团 · 观音山公寓](https://www.xmanju.com/project.php?sub_id=13&type_id=30) | 30.95 | 6.92 | 市辖区 |
| 丽江 | [丽江融媒 · 古城区公共租赁住房走访](https://www.lijiang.cn/article/165490.html) | — | — | [2023 年 4 路](https://www.lijiang.cn/article/119637.html) |
| 黄山 | [中安在线 · 屯溪区柏山社区](https://szah.anhuinews.com/xxsz/202011/t20201113_4957445.html) | — | — | [2025 年 21 路](https://www.thepaper.cn/newsDetail_forward_30574432) |
| 哈尔滨 | [黑龙江省工信厅 · 群力新城社区服务](https://gxt.hlj.gov.cn/gxt/c107056/202410/c00_31773984.shtml) | 32.39 | 9.33 | 市辖区 |

**行业样本。** 2026-12-23 核对[百度地图《2024 年度中国城市交通报告》附件 3，第 22 页](https://huiyan.baidu.com/cms/report/2024annualtrafficreport/百度地图《2024年度中国城市交通报告》.pdf#page=22)。统计工作日高峰期居住地与工作地之间的多种出行方式，至少一端在表列范围内。国家中心城市与其他城市的取样边界不同。只列时耗、距离和来源，不据此排名或预测个人通勤。丽江、黄山未列入该表，保留均值空缺，仅举已公布的公交线路，乘车前需另核当前线路。

仅当交通行状态为 `MISSING` 且两侧都没有观察值时使用上述补充资料。接口任一侧有值时沿用接口状态与原有展示，不用行业均值补齐另一侧。住宅与文化使用选读标签，不生成同口径可比结论。原九条定性观察、十四条收支数值与个人预算的输入规则均保持原状。

**文化选读。** 北京从北大红楼、箭杆胡同写到国家大剧院，依据[北京东城区 · 红色文化路线](https://www.beijing.gov.cn/ywdt/gqrd/202312/t20231220_3505946.html)和[国家大剧院 · 周末音乐会](https://www.beijing.gov.cn/renwen/sy/whkb/202301/t20230116_2901026.html)。上海从西式建筑写到露天咖啡座与 2025 年演出，依据[上海市政府 · 外滩建筑](https://www.shanghai.gov.cn/citywalk/20260625/9dfb6f86b9664e018607b5cc9ec9a53c.html)、[黄浦区 · 九江路咖啡外摆](https://www.shanghai.gov.cn/nw17239/20250722/e95b0a456e354f86a92db1a49d88e259.html)与[解放日报 · 外滩音乐节](https://www.shanghai.gov.cn/nw4411/20251018/70f842c557a8474385eee6c082ccb587.html)。既往活动仅作生活实例。两地[摄影许可](assets-attribution.md#compare-文化摄影)独立列明，其他六城复用城市故事导语和来源入口。

**本地验证。** 通过本机前端代理只读核对八城档案、56 个有序组合的六维响应和无效参数。Edge 检查 1440、390px 下的城市归属、来源、署名、统计条和返回路径，京沪另查 1024、320px。浏览器夹具覆盖交通单侧有值、不同口径、加载失败和预算。上述尺寸均为模拟视口。

## 数据及比较契约

[初始化SQL](../../sql/compare-v0.1.sql)仅作用于rentwise_content_v04：city（slug唯一）、metric（code唯一、dimension索引）、source、city_metric_value（city/metric唯一，外键与source索引）。本版每城每指标一个当前观察值，不支持多时期历史选择。INSERT IGNORE用于保留已有行，更新资料须单独审查，不能据重复导入宣称更新成功。

Content 接口复用八城slug。北京/上海/苏州地理、住房、文化共9条定性摘要，来源来自[既有城市核验记录](../product/explore/city-sources.md)，保留2026-11-14核验日，不宣称本轮重新核验网页。统计时期未明确时写UNSPECIFIED，不将核验日期假作统计时期。住房范围限定具体历史样本，不概括全城。其他城市在这些定性维度仍无入库观察。居民收支按上方八城表单独覆盖。

服务按metric匹配并聚合。状态优先级：任一侧无值→MISSING；单位、范围、方法为空或不同→INCOMPARABLE；时期未知→INCOMPARABLE；有效时期不同→DIFFERENT_PERIOD；全部相同→COMPARABLE。对比结论不代表来源精度或城市优劣；指标录入者仍需保证相同口径字符串代表相同定义。

## 公共API

- GET /api/content/cities：返回八城slug/name数组。
- GET /api/content/cities/{slug}：城市基本信息与六指标value（含缺失null）。未知slug404。
- GET /api/content/compare?left=beijing&right=shanghai：leftCity/rightCity及metrics数组；每项含code/name/dimension/kind、left/right值、status。每个非空值含textValue/numericValue、period、unit、scope、method、sourceTitle/sourceUrl、checkedAt。
- 缺少参数400，相同城市400，未知城市404。未设计鉴权写接口；这些接口不经过学习JWT过滤链。数据库不可用不能包装成成功空数据。

## 本地启动

1. 使用有建库权限的本机MySQL账户执行sql/compare-v0.1.sql，先确认目标为独立内容库，不修改现有业务库。本轮初始化后查询8城/6指标/9来源/9值。
2. 在独立终端设置CONTENT_DB_PASSWORD（不写入Git），可选CONTENT_DB_USERNAME、CONTENT_DB_URL；默认连接本机rentwise_content_v04。设置NACOS_ENABLED=true，再执行mvn -pl content-service spring-boot:run。
3. 启动Nacos后，在另一个终端以NACOS_ENABLED=true启动Gateway：mvn -pl gateway-service spring-boot:run。当前运行的旧Gateway需要重启才读取新增路由；不要擅自停止其他用户进程。
4. 验收可临时设置SERVER_PORT=8085启动备用Gateway；前端终端设置RENTWISE_API_PROXY=http://127.0.0.1:8085，再npm --prefix frontend run dev。默认仍代理localhost:8080；变量只在Vite进程使用，不含凭据。
5. curl实际公共API，核实Nacos中content-service健康实例与Gateway转发。代理通了不等于生产授权、安全或性能验收完成。

## 2026-11-28 初版验收与当时限制

- TypeScript与生产构建通过；原有主包警告约951.74kB保留。
- mvn -pl content-service -am test通过：同口径、异时期、异单位、缺失侧、未知时期规则。未伪造真实接口通过。
- MySQL独立库初始化成功，四表和种子计数实测；未执行学习业务库写入。
- Codex启动content-service和备用Gateway均因Java本机loopback错误退出：Unable to establish loopback connection / Invalid argument: connect。已请求本机终端启动。真实8084/8085接口、Nacos注册、Gateway完整链路仍未验证；当前不是完整交付验收通过。
- 前端夹具测试使用现有城市来源构造响应，不是真实后端。覆盖四档尺寸、六维、切换、缺失、错误提示、首页入口及故事链接；截图名称明确标注fixture。物理设备、人工视觉、真实数字图表仍待验证。
- 外层截图目录：04_版本交付/Compare-v0.1/2026-11-28，compare-fixture-{1440,1024,390,320}.png。不纳入Git，不含密钥。

## 2026-11-28 初版尚未实现

数值统计原稿核验、真实数值可比图表验收、多时期选择、生产部署与负载测试。无Redis、爬虫、新认证逻辑或地图变更。


## 本机服务就绪后补充验收

2026-11-28用户从本机终端启动服务后，真实验证通过：8084及Gateway8085的cities均返回8城；cities/suzhou返回6指标；compare返回相同六维结果与3个MISSING；同城/缺参数400，未知城市404。Nacos实际查询返回content-service实例127.0.0.1:8084、healthy=true。没有重启8080的既有学习Gateway；正式使用默认端口前仍需按授权重启加载路由。

compare-real.mjs直接访问两端并在真实浏览器验证双城选择、故事跳转/返回、1440/390布局，未mock。证据在外层目录real-api.json、compare-real-1440.png、compare-real-390.png；与fixture截图明确区分。修复加载状态作为Transition key导致重新挂载的问题后通过；重新构建通过。

首页回归首次因重复goto当前首页后返回导航到about:blank失败；测试改为在已处于首页时直接点击故事，并等待目标路由，不改业务；四档首页、Living/Compare导航、故事返回与学习守卫回归通过。两份测试都保留失败历史于本轮执行记录，不将mock认证当作真实学习验收。

仍未完成：真实数字统计资料、数字图表独立分支测试、真机/人工评审、生产部署与负载。该版本可评审，不宣称所有比较场景和生产就绪。
