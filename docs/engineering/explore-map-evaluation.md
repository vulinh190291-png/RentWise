# Explore 0.1 地图技术验证

> 2026-11-29 现行决策摘要：已采用高德JS API 2.0与独立Node本地安全代理，并已集成三城故事；见[集成验收](../design/explore-integrated-validation.md)。窄容器版权问题暂停排查，正式授权与生产代理安全仍待确认。下文候选、未加载SDK等为早期比较记录；路线以[Product Roadmap](../product/roadmap.md)为准，不重新启动选型或版权调试。

> Document version: 0.1
> Status: Draft
> Implementation: Partial（资料核验完成，SDK 实机接入未验证）
> Project version: v0.4 / Explore 0.1
> Baseline: ffc2bd0
> Updated: 2026-11-14
> Source: 下列官方文档与本轮前端约束

## 本轮决定

### 2026-11-15 / Explore 0.2 复核

暂推荐高德 JS API 2.0 作为候选，尚未最终启用。官方[服务协议](https://lbs.amap.com/pages/terms/)区分个人研究学习与商业用途，需根据项目实际用途核对许可和额度；[技术服务许可协议](https://lbs.amap.com/pages/authorization/)也不由本报告代为接受。Key 不是许可替代品。安全密钥按下方官方代理建议留在服务端，浏览器 Key 与安全密钥须区分。

天地图全国文档本次再次超时，许可及部署条件仍需平台确认；不依赖第三方教程推断免费商用。Leaflet 官方仍支持移动端、标记与缩放，但其引擎许可不覆盖第三方瓦片。候选性能未实测，不新增依赖。中国公开地图要求按[地图管理条例](https://xzfg.moj.gov.cn/front/law/detail?LawID=421)及[地图审核管理规定](https://www.moj.gov.cn/pub/sfbgw/flfggzbmgz/202101/t20210105_146368.html)针对发布形态核验，不自行裁切版图或遮挡版权/审图信息。

具体接入步骤、坐标要求和降级设计见 [Explore 0.2 准备报告](../design/explore-0.2-validation.md)。以下保留 0.1 比较与历史决定。

交付城市列表和详情，不装地图依赖、不请求地图瓦片、不绘制中国轮廓或伪地理节点。用户明确允许在授权、Key 或部署条件未具备时降级。本轮没有已确认的项目地图服务授权、域名配置和可验证的 Key；不查找系统中其他项目的密钥，不使用网上示例密钥。地图选择、缩放及移动地图/列表切换仍未实现。

## 方案比较

| 方案 | 数据、授权与 Key | Vue 3 与交互 | 性能/移动端 | 世界扩展 |
| --- | --- | --- | --- | --- |
| 高德 JS API 2.0 | 服务商底图；需应用 Key 和安全配置，须核对项目使用场景、额度与条款 | 原生 SDK 可在 mounted 初始化、卸载时销毁；标记事件同步选中城市，地图中心/缩放联动侧栏 | SDK/外部网络增加开销；触摸能力需设备验证，不承诺实测帧率 | 平台有世界地图产品入口，但覆盖、授权、坐标与能力需独立确认 |
| 天地图 JS API 4.0 | 官方平台，申请服务许可 Key；域名、额度和服务条件待控制台核对 | SDK 地图与标记可封装为 Vue 组件；全国站文档本轮超时，不能宣称完整 API 验证通过 | 网络与瓦片开销待实测；移动交互要验证触摸冲突 | 全球底图资源可作为候选，但不可据此推断所有世界内容可任意再分发 |
| Leaflet + 获许可底图 | 引擎开源，BSD-2-Clause；不自带可用于本项目的地图数据授权；Key 由底图商决定 | 标记、弹窗、缩放与事件适合八城市侧栏联动；不必增加 Vue 包装依赖 | 官方强调轻量和移动端；实际应用仍需测瓦片、网络、内存与触摸 | 可换全球底图，须分别核实数据与境界表达 |
| MapLibre GL JS + 获许可矢量瓦片 | 引擎 BSD-3-Clause；样式、字体、瓦片和地形各自有授权；Key 依提供方 | 原生事件、Marker 与相机控制可联动 Vue；适合复杂矢量样式 | WebGL 带来更强样式能力，也增加 GPU/Worker/CSP 与低端设备验证成本 | 世界扩展灵活，但开源引擎不等于合法可用全球底图 |

以上性能为技术取舍，不是本项目基准测试结果。没有安装或下载 SDK，因此不存在 SDK 运行、节点定位或缩放通过的结论。

## 推荐接入路径

国内第一版优先评估高德或天地图的正式服务底图；八节点不需要自行管理全国行政区 GeoJSON。项目负责人确认账户授权、上线用途、域名与额度后再选定提供方。高德官方建议安全密钥通过服务代理配置，不将服务端秘密打包入 VITE 变量；本轮禁止改后端及服务配置，因此不擅自搭建代理。

将来建立独立地图组件，通过 cityId 与页面共享选中状态；坐标附来源和坐标系，不能混用 WGS84/GCJ-02。地图加载失败自动保留完整列表；无需地图也可完成全部内容阅读。移动端保留列表替代、触摸按钮与键盘选择，不依赖 hover。资源按路由懒加载，离开时清理实例、事件与请求。

## 中国地图部署核验

《地图管理条例》第 8–12、15、21–22 条涉及地图表示、公开地图审核及审图号等要求。上线前需要针对实际发布形态核查适用要求，使用服务商合规底图并不由本报告自动豁免发布方责任。保留底图来源、版权与审图信息，不遮挡、裁去必要附图或自行更改国界/行政区界线；不以“装饰图”代替准确版图。开放世界地图也需重新核查边界表达与来源。

## 官方来源（访问核验 2026-11-14）

- [高德准备与 Key](https://lbs.amap.com/api/javascript-api-v2/prerequisites)
- [高德安全密钥与代理建议](https://lbs.amap.com/api/javascript-api-v2/guide/abc/jscode)
- [天地图全国开发文档](https://lbs.tianditu.gov.cn/api/js4.0/guide.html)：本轮请求超时，未完成内容核验。
- [天地图天津官方使用说明](https://tianjin.tianditu.gov.cn/static/help/note.html)：开发许可、应用与域名配置参考，不将地方说明当作全国统一商业许可。
- [湖北自然资源厅天地图服务说明](https://zrzyt.hubei.gov.cn/bmdt/zrzyyw/202109/P020210913416524745240.pdf)
- [Leaflet 官方能力](https://leafletjs.com/) · [许可证](https://github.com/Leaflet/Leaflet/blob/main/LICENSE)
- [MapLibre 官方文档](https://maplibre.org/maplibre-gl-js/docs/) · [许可证](https://github.com/maplibre/maplibre-gl-js/blob/main/LICENSE.txt)
- [国家行政法规库：地图管理条例](https://xzfg.moj.gov.cn/front/law/detail?LawID=421)

[文档导航](../README.md) · [实施计划](explore-0.1-plan.md)

## 2026-11-15 接入决策更新

以上“未加载 SDK／不搭建代理”为早期阶段记录。用户已提供项目专用环境变量并授权独立 Node 本地代理，本轮选用高德 JS API 2.0 + 官方 serviceHost 代理方式。复用已有城市资料与状态接口，不引入地图库依赖或行政区 GeoJSON。代理与 Java、Gateway 完全隔离，保留目录降级；真实运行、网络失败及生产前置条件见[Explore 0.2 验收](../design/explore-0.2-validation.md)，启动方法与坐标来源见[代理说明](amap-local-proxy.md)。这次本地技术接入不替代用途许可、域名白名单、公开地图发布要求或世界地图覆盖核验。
