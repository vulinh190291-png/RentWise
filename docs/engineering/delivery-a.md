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

## A6 · 首轮集成检查与发布边界（截至 fb7aea0）

- A5 提交 `c59dc02`。保留本地基线 `a668172` 的业务代码、答辩提交、前端恢复提示、内容素材及截图；此次交付的变更集中在启动、初始化、CI、部署与现行文档。发布摘要见 [CHANGELOG](../../CHANGELOG.md)。
- 本批次**未取得端到端业务通过证据**。宿主机 Profile 的回环监听失败，Docker Engine 的对照容器也未开始执行，故未向未就绪的环境注册账号或提交答案。此前 Foundation 的 10/1/5 条事实与五主题画像是历史证据。
- 启动失败回收后，再次只读检查 A2 隔离库：用户、会话、答案、Outbox、checkpoint 均为 0；十题、五卡及 15 条 Content 观察值保留。该项验证了失败退出后的种子保留，未验证正常服务停机后的业务记录持久化。
- 真正的退出条件是同一独立环境中的首页、双城比较、注册登录、诊断十题、一次训练、测评五题、五主题画像均成功；正常关闭、保留卷、重新启动后仍能读到该次记录。待 Docker Engine 或独立本机终端可用时，按[运行指南](local-run.md#compose-local)补验。工作流需以后经授权推送方能取得 GitHub runner 结果。未启动批次 B。

- 已提供[一次性正向冒烟与停启后只读核对](../../frontend/tests/delivery-compose.cjs)。脚本语法通过；未指定项目、非法项目名、不存在的项目及无效复核摘要均在预检失败。重启复核使用的五个只读查询均已在本批次新库上通过 MySQL EXPLAIN。没有实际可运行的完整栈，本轮未声称该脚本正向流程或重启后复核通过。

## 最终运行补验 · fb7aea0 基线

| 验收对象 | 本轮实际观察 | 证据边界 |
|---|---|---|
| 隔离宿主机 | 复核同一构建指针下四份 JAR 与源码一致。只读预检确认 Learning V003、0 用户、0 答案、0 个待处理或领取中任务、10 题、5 卡；Profile 的掌握度和 checkpoint 均为 0；Content 的 8 城、15 条观察及其中 6 条数值仍在。 | 未重新初始化、构建或写入已有业务库。 |
| 独立 PowerShell 启动 | Codex 发起的运行 `138c8831aa1a4f9b905dc8373c63fd1d` 到达 Profile 启动阶段。日志记录 JPA 初始化成功，随后出现 `Unable to establish loopback connection` 和 `Invalid argument: connect`。 | 没有达到 ready。监督和子进程均已退出，5179、8780、8782、8783、8784 无监听。原 MySQL 与独立 Content 18884 仍在运行。 |
| Docker | Desktop Linux Engine 29.10.1 可查询，两套 Compose 配置均通过 `config -q`。复用缓存 Python 镜像的单个只读根文件系统探针，无网络、无挂载，启动等待 25 秒后仍为 Created，PID 0，启动时间为零，Engine 错误字段为空。 | 已按名称及本轮标识移除探针，两个原命名卷保留。故障可脱离 RentWise 配置复现，具体根因未知。未重建或启动完整容器栈。 |
| CI | 工作流与 A4 提交 `e227344` 一致。保留本地 Maven 85 项通过、16 项外部测试跳过及 TypeScript、生产构建证据。 | 本轮未重跑，也未触发 GitHub 托管 CI。 |

**普通业务模式，操作者本机 PowerShell。** 使用相同四包和三库，运行 `2be50f0f918244349ea39819cf21379b` 到达 ready。验收脚本核对了五个监听的进程归属，从 MySQL 连接核对 Learning、Profile、Content 各自使用的隔离库。Edge 从首页进入 Compare，京沪消费支出为 50,667 和 54,765，收入为 89,090 和 91,987。通过真实注册和登录后，新账号从无画像开始，完成十题诊断、一次训练、五题测评。三次完成或提交均返回 SYNCED，Dashboard 读取的五主题画像与测评结果一致。

首次验收脚本在浏览器检查之后的 SQL 计数处退出。原因是局部训练响应变量遮蔽了学习库名。已修正[冒烟脚本](../../frontend/tests/delivery-compose.cjs)中的命名；保留首次 incomplete 记录，未重复注册、提交答案或重新初始化。启动器执行正常 stop，监督进程和五个受管子进程全部退出，五个端口均释放。停启后记录保留使用[只读对照](local-run.md#final-host-check)单独判定。

**停机后的数据库基准。** 首次正常停止后、下一次启动前，使用只读事务核对同一专用账号。诊断、训练、测评分别为 10、1、5 条，两个会话均为 FINISHED，共五个画像主题。Learning revision、计划 profile_revision、Profile checkpoint 均为 16。账号 ID、答案与案例 ID、会话状态、三个版本以及五个主题得分的 SHA-256 为 `29c71cece1b2f9e1889733801f328a701a7cf879ee805e9a5b2ab7b11d96d639`。本机脱敏证据 `host-db-before-restart.json` 含首次浏览器记录及停止记录的摘要。

第一次重启请求在临时验收辅助脚本的预检阶段中止，没有产生新的 Java 运行编号。首次空库要求待处理任务为零，辅助脚本误将此条件用于已有学习记录的库。只读实查发现三条 Outbox 均属于本次测试账号，其中两条 DONE、一条 PENDING，均无租约。调整辅助脚本区分首次写入与重启复读后，同库只读预检通过。未清理任务，未关闭 Worker，未改变仓库启动器。

**重启与最终回收通过。** 第二次成功启动取得新运行编号 `19f0658d26f249d6b3dfcf163170ba93`。在五个进程重新 ready、JDBC 连接仍指向原隔离库后，仅执行只读核对。10/1/5 条事实、两个 FINISHED 会话、三个版本 16 及五主题画像均与基准一致，SHA-256 完全相同。没有重新注册或答题。最终 stop 后监督进程和五个子进程全部退出，五个验收端口释放；原有 MySQL 3306 和独立 Content 18884 仍监听。复核使用本机脱敏文件 `host-retained-final.json` 和 `accept-20261206-232254-fe8402.json`，后者记录 ready、verified、stop 并标记 passed。

宿主机普通模式的端到端闭环、正常停启和数据保留均已通过。Docker 完整业务运行与 GitHub 托管 CI 仍独立待验；未重跑 Foundation 或 Backend 01–06。
