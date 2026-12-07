# RentWise v0.4 本地发布候选评审

> 文档版本 1.0 · Status: Draft · Implementation: 本地版本收敛 · 更新于 2026-12-07
>
> 依据为 Git 提交图、当前源码、[批次 A 实测](delivery-a.md)、[批次 B 学习接口与证据](api-v0.4.md#我的学习历史)及本轮定向检查。此记录用于评审，不代表已经发布。总体优先级继续由[产品路线](../product/roadmap.md)维护。

## C0 · 评审起点

从干净的 `feat/product-business-enhancement`、`c870e19` 建立 `feat/release-readiness`。实际 fetch 后，`origin/feat/v0.4-microservices` 和 `origin/main` 同为 `bf405d4`。远端开发分支是本地基线祖先，起点评审范围有 21 个本地提交、80 个差异文件，远端独有提交为零。没有合并、推送或改写历史。

产品边界维持 Explore、Living、Compare、Learn 四业务和 My RentWise 个人空间。宿主机真实闭环及停启保留沿用 A 的证据，Learning 历史真实 HTTP/JWT 沿用 B 的证据。容器、托管 CI、物理真机与生产部署各自验收。
