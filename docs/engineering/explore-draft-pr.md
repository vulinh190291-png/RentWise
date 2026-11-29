# Explore 0.2 Draft PR 准备

> 2026-11-29 历史归档：本文是旧地图分支PR准备材料，正文和发布风险原样保留，不作为当前推送/创建PR指令。地图已通过后续Explore集成进入开发基线；当前状态见[集成报告](../design/explore-integrated-validation.md)，阶段顺序见[路线](../product/roadmap.md)。

> Version: 1.0
> Status: Archived（旧PR准备文案）
> Implementation: Partial（功能已实现，版权与生产条件待确认）
> Project: v0.4 / Explore 0.2.1
> Updated: 2026-11-16
> Source: 本地分支差异与真实验收记录

标题：feat: add Explore interactive city map (Draft: mobile attribution pending)

Base: feat/v0.4-microservices
Head: feat/explore-map-v0.2

## 可复制的 PR 描述

为 Explore 城市目录接入真实高德 JS API 2.0，提供八城市节点、搜索/列表与地图共享选择、全国视角、详情联动、原生标签避让和响应式布局。保留服务不可用时的完整目录体验。手机详情切换时保留隐藏画布尺寸，修复返回后视野错误。

地图功能已在本地真实 SDK 验证。320/390px 下原生版权文字为空，独立无项目 CSS 对照同样复现，尚无官方确认的修复；本 PR 必须保持 Draft，不代表完整地图合规验收或生产安全审计通过。

范围：Vue Explore 页面与地图组件、共享状态、经核验的八城市坐标、独立 Node 本地安全代理、地图专用 Vite 转发、测试及工程/验收文档。没有 Java、MySQL、JWT、Nacos、Gateway 或学习业务变更；不新增城市或交易功能。

验证：四视口真实地图交互及降级、TypeScript、生产构建、首页/Explore 回归、8 项模拟 HTTP 画像契约、代理安全单元测试通过。版权专项未通过。既有主包大于 500 kB 警告保留。完整证据及失败边界见[验收报告](../design/explore-0.2-validation.md)。

待办：取得高德官方窄容器版权展示方案并复验；确认正式部署许可、域名、额度、静态坐标使用条件与生产代理安全审查。不得把本地代理直接公开部署。

## 临时公开展示的评估（未实施）

优先让未核准的手机视口不创建地图实例、不加载 SDK，直接保留八城市列表和详情；若从桌面缩窄到该范围，应销毁地图并恢复列表，而不是仅隐藏版权。可先按现有手机断点 <768px 保守禁用，并以实际容器宽度/设备测试复核；这不是从本轮证据推断出 SDK 的精确缺陷阈值。仍需确保桌面与公共部署的许可和安全前置条件。当前仅评估，没有更改已批准的展示行为，也没有公开部署。

## 提交范围复核

本地开发基线比较，远程可能变化；创建 PR 前应 fetch 并重新核验，当前不推送或创建 PR。原准备、真实接入、测试整理、视觉精修提交保留，不改写历史。
