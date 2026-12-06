# RentWise v0.4 可复现交付 · 批次 A 执行记录

> 范围为本地工程交付，基线 `a668172`，日期 2026-12-06。此处仅记录本批次执行及验收；产品优先级见[唯一 Roadmap](../product/roadmap.md)，操作步骤见[本地运行指南](local-run.md)。各阶段的独立提交可用 `git log --oneline a668172..HEAD` 查到。

## A1 · Compare 数据收尾

- 已确认基线继承 `3b04b1e`、`6147a83`、`c717f36`。执行前 fetch 后，远端 main 和开发集成分支均为 `bf405d4`，本地基线领先 6 个提交。
- 对现有内容库只作只读查询。北京、上海、苏州的 6 条观察值及单位、年度、住户调查口径仍与[已审核公报及 Compare 规格](../design/compare-v0.1.md#2025-全年居民收支)一致。未重复导入。
- 标准 JAR 18884 的 21 组实际 HTTP 证据和两档 Edge 截图已在上一轮取得。本轮重读 21 组 JSON，SHA-256 为 `0c9a35d65df8d6a5105c1d47376db9cba6141222e4855ee46e65368f957ea70b`。未重跑相同浏览器用例，未扩大数据范围。
- 后续验证使用全新隔离库，已有业务库不参与初始化或冒烟写入。

## A2 · 全新三库

- 以现行实体及 V002/V003 约束建模，使用既有公开案例和学习卡。未导出账号、口令散列、答题事实或画像。Learning 与 Profile 之间保留服务边界，Content 的三条外键保留。
- MySQL 8 新隔离库后缀 `delivery_a_20261206_ask2dk`，Learning/Profile/Content 表数（含各自版本表）为 11/3/5。实测 0 用户、10 题、5 卡，画像为空，Content 八城六指标、12 来源、15 观察值。重复使用该后缀退出 1，没有写入。初始化器四项定向单测通过。
- 初始化与已有库升级分开；JPA 启动及业务读写验收在 A3/A6 记录。

## A3 · 可配置宿主机启动

- A1 提交 `5a0b386`，A2 提交 `dd518dd`。另用两份生产 JAR 中的 Hibernate 和实际映射实体，向 A2 两库建立只读 JDBC 会话，Learning（10 个实体）与 Profile（2 个实体）均完成 validate。该检查不监听 HTTP。
- `local_run.py build` 复用隔离构建并验证四包摘要，未占用原有 Content 进程打开的 JAR。普通模式预检通过，标准启动在 Profile 的 Windows Java loopback 处失败，未进入 ready，status 如实返回失败。五个预定端口均释放，原 MySQL 及独立 Content 进程保留。
- 启动器 5 项定向测试通过，包括普通/展示配置、端口/库名校验、跨进程互斥和 stop 仅回收本次五个夹具子进程。真实 Java 服务正常停机及技术模式在新启动器上的联合运行仍待验证。历史答辩与 Foundation 证据保留在[运行指南](local-run.md)，不并入本次实测。

## A4 · 基础 CI

- A3 提交 `12605c5`。新增 [GitHub Actions 工作流](../../.github/workflows/verify.yml)。使用只读仓库权限，三个官方 Action 固定到已核对的发行提交。CI 在 Ubuntu 上运行 Git 差异检查、[配置保护检查](../../tools/check_delivery_config.py)、初始化器与启动器定向测试、Java 17 Maven verify 以及 Node 22 的锁定安装、TypeScript 和生产构建。
- 本机在全新临时源码目录以 Java 17 成功构建四模块，101 项中 85 项通过、16 项按已有外部 MySQL 条件跳过。首轮 Windows 调用留下空的 Backend 02 测试变量，隔离库保护按预期拒绝；改在干净子进程真正移除变量后，全量默认 verify 成功，未削弱保护规则。
- 独立前端目录用锁文件 `npm ci` 后执行 `npm run build` 成功（本机 Node 26）。工作流 YAML、触发方式、只读权限、Action SHA 和配置检查的拒绝样例已在本地核对。未推送、未运行 GitHub 托管任务；本地结果不代表远端 CI 已绿。

## A5 · 本地容器部署

- A4 提交 `e227344`。同一份 [Compose 配置](../../compose.yaml)运行独立 MySQL、Nacos、四服务和同源前端；[追踪覆盖文件](../../compose.tracing.yaml)增加 OAP/UI 与四个 Agent。初次安装复用 A2 SQL，应用账号按库授权，管理端与前端只向宿主机回环发布。生成的私密环境文件未纳入 Git。
- Docker Desktop Linux Engine 29.10.1 / Compose 5.8.1 实际解析两套配置。五个普通应用镜像（四服务、前端）及四个带 Agent 的服务镜像均构建成功，Maven 四包和 Linux Vue 生产构建完成。MySQL、Nacos、SkyWalking 的固定版本镜像可拉取。
- 独立项目 `rw-a5-20261206b` 创建网络、卷和容器后，MySQL、Nacos 长时间停在 Created，PID = 0，无启动时间、进程日志或具体 Engine 错误。无卷、无网络的独立 Python 对照容器也未运行。原因未确定，不能据可用内存推定故障根因。
- `down --timeout 8` 返回 0，本轮八个容器、对照容器及项目网络已回收。两个专用命名卷保留；MySQL 未曾运行，未取得卷内已写业务数据的证据。完整容器健康、服务发现、HTTP、重启后数据和可选 OAP 链路仍待运行验收。
