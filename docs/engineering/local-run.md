# RentWise 本地运行指南

> Version 1.4 · Status: Implemented（运行说明） · Implementation: Partial（各模式实测范围见交付记录）
> Project v0.4 · 最终答辩候选 · Owner: RentWise 项目维护者 · Updated 2026-12-22
> 来源：四模块配置、前端锁文件、Foundation 启动器、现有验收记录和答辩机本地包装脚本。本文按源码核对命令。

首次从远端获取源码时，在 PowerShell 中执行以下两条命令。若使用交付 ZIP，先核对发布方提供的摘要与版本清单，在新目录解压，进入同时包含 `pom.xml`、`frontend/` 和 `tools/` 的工程根目录，跳过克隆。源码包与远端可能版本不同。

```powershell
git clone https://github.com/vulinh190291-png/RentWise.git
cd RentWise
```

**当前入口**　宿主机从[全新三库](#全新三库)开始，选择新的数据库后缀与项目外运行目录。用[通用启动器](#portable)从本次源码构建，先跑普通业务，停机后再切换到[技术展示](#technical-demo)。两个入口都支持解压后的源码。不要复制原机 `.env`、旧 JAR、构建目录或数据库。容器走[独立安装](#compose-local)，Git 提交与发布镜像核验另在干净 checkout 执行。此前 `c870e19` 及 C 分支评审见[历史验收](release-readiness.md)。

| 目的 | 所需资源 | 能看到的结果 |
| --- | --- | --- |
| [预览公开页面](#static-preview) | Node.js、npm | 首页、Explore 八城目录与故事、Living 十二篇专题 |
| [宿主机完整业务](#portable) | 加 Python 3.10+、JDK 17、Maven、MySQL 8 及客户端 | 使用[新建三库](#全新三库)，静态实例地址、Gateway JWT、真实学习及比较 |
| [宿主机技术展示](#technical-demo) | 另需独立 Nacos、SkyWalking OAP/UI、Java Agent、Seata 工具包 | 5179 同一网页，服务发现、配置、限流熔断、追踪和报告归档 |
| [历史 Foundation 验收](#foundation) | 加 Python 3、MySQL 客户端、独占隔离库、SkyWalking 工具包 | 同组四实例、JWT、配置、限流、真实学习事实及跨进程 trace 的验收记录 |
| [容器化本地运行](#compose-local) | Docker Engine / Desktop Linux 容器、Compose v2 或兼容版本 | 独立 MySQL、Nacos、四服务与前端，追踪可选 |
| [历史答辩包装器](#defense) | 已准备好本地包装器、匹配的四包和工具链的 Windows 答辩机 | Vue、四服务和 SkyWalking UI/OAP 持续运行，便于现场操作 |

<a name="static-preview"></a>

## 1. 前端静态预览

准备 Node.js 与 npm。仓库锁定的 Vite 8.3.5 和 Vue 插件要求 Node 20.19.0 至 21.0.0 之前，或 22.12.0 及以上。首次安装依赖需要能够访问 npm 源或已有缓存。[锁文件](../../frontend/package-lock.json) · [前端命令](../../frontend/package.json)

```powershell
npm --prefix frontend ci
npm --prefix frontend run build
npm --prefix frontend run preview -- --host 127.0.0.1 --port 4173 --strictPort
```

打开 [首页](http://127.0.0.1:4173/)，从 [Explore](http://127.0.0.1:4173/explore) 选择城市并进入故事，再从 [Living](http://127.0.0.1:4173/living) 筛选栏目并打开专题，即可检查静态数据与摄影。Compare 的数据和 Learn 的登录、提交需要下一种模式的 Gateway。地图可留在城市目录模式。结束时在预览终端按 Ctrl+C。

<a name="full-stack"></a>

## 2. 普通完整业务运行

### 全新三库

在仓库根目录使用 Python 3 和 MySQL 客户端，连接自己的 MySQL 8.0.16 或以上实例。为初始化进程通过安全环境提供 `MYSQL_PWD` 和具有创建新库权限的 `MYSQL_USER`，不要将密码写入命令或 Git。可通过 `MYSQL_BIN` 指定客户端可执行文件，通过 `MYSQL_HOST`、`MYSQL_TCP_PORT` 覆盖 127.0.0.1:3306。

```powershell
# 若终端尚未提供建库凭据，可通过提示框输入。密码不会进入命令历史。
$admin = Get-Credential -Message '用于创建全新隔离库的本机 MySQL 账号'
$env:MYSQL_USER = $admin.UserName
$env:MYSQL_PWD = $admin.GetNetworkCredential().Password
try { python -B tools/init_databases.py --suffix demo } finally { Remove-Item Env:MYSQL_PWD }
```

命令创建 `rentwise_training_test_demo`、`rentwise_profile_test_demo` 和 `rentwise_content_test_demo`，任一库已存在即停止。成功后 Learning 为 V005，含十道诊断题、五张学习卡及 [D1 的 30 道仅训练题](../product/learn-cases.md)，用户与个人空间四表为空。Profile 为 V002，含空画像与 checkpoint 表。两库分别含报告主记录与画像快照表，并各有空的 `undo_log`。Content 为 V001，含八城六维、9 条定性资料及 14 条已核验居民收支。[初始化器](../../tools/init_databases.py) · [基线 SQL](../../sql/fresh)

宿主机与 Compose 从同一份 V003 基础结构装入 [D1 批准版](../../sql/learning-approved-d1.sql)，随后执行同一份 [V004 结构迁移](../../sql/migrations/V004__personal_workspace.sql)和 [Learning V005](../../sql/migrations/V005__assessment_report.sql)，画像库执行 [Profile V002](../../sql/migrations/profile/V002__assessment_snapshot.sql)。40 道启用题中，只有原十道具备诊断资格。

MySQL DDL 不能跨三个库回滚。失败时保留已创建的库以便检查，修正原因后选择未使用的后缀，不要对半成品手工补写或删除已有卷。运行应用时使用各自数据库的账号，JPA 设为 `validate`。

<a id="d1-content-upgrade"></a>

### 已有 Learning 库的 D1 内容升级

升级工具面向已装入完整 B1 第 1 版或 D1 第 2 版停用数据的 Learning 库。D1 内容升级与结构迁移分开，已有库不会被普通启动、构建或容器重启自动升级。

先确认 MySQL 连接和目标库名。以下使用隔离库作示例，请在仓库根目录操作，凭据通过本地环境提供。预检不改持久数据，但会短暂锁表以一致地检查内容和引用。使用专用维护账号，先执行预检。

```powershell
python -B tools/upgrade_learning_cases_d1.py --database rentwise_training_test_demo
```

计划实际写入时，先停止所有写入目标库的 Learning 实例及相关写者，备份该库并核对恢复方式。维护账号须具备脚本所需的表读写、`LOCK TABLES` 及 `CREATE TEMPORARY TABLES` 权限。维护窗口内显式执行写入。

```powershell
python -B tools/upgrade_learning_cases_d1.py --database rentwise_training_test_demo --apply
```

工具只接受 `rentwise_training_v04` 或明确命名的 `rentwise_training_test_*` 库，并核对 V003。成功时报告命中版本（`v1`、`v2` 或 `approved`）及实际更新行数。对完整已知停用稿，写入应为 30 行，对完整批准版重跑应为 0 行。缺行、版本混杂、异常修改或拟覆盖的旧稿已有作答引用时，保留原数据并退出。已全部匹配批准版时重复运行不会改写历史。若预检拒绝，保留备份并查明差异，不要用手工更新或强制选项绕过保护。工具按标准 V003 的两处题目引用检查：答题事实和训练提交记录。如部署方另加了引用表或会改写数据的触发器，应先核对这些扩展。项目实际业务库没有在本次交付中执行升级。

<a id="learning-v004"></a>

### 从既有 V003 升级到个人空间

先停用目标库的应用写者与 Worker，用匹配 V003 的旧 checkout 备份三库并在新目标验证恢复。只对已授权的数据库安排维护。完整批准的 D1 题库是 V004 的前置条件，仅有原十题、未知内容或部分建表均需查明再处理。已有卷不会因容器重启而执行迁移。

在仓库根目录先运行 `python -B tools/migrate_personal_workspace.py --database rentwise_training_test_demo`。备份恢复已核验、写者已停止且确认目标后，同一命令追加 `--apply --writers-stopped`。MySQL 建表语句分别提交；遇错保留现场，核对版本记录和已建表。V003 和 V004 备份分别使用对应 checkout 恢复，应用回退前单独验证数据兼容性。[V004 迁移说明](v004-personal-workspace.md) · [三库备份与恢复](database-recovery.md)

### 已有安装升级

不要对已有库运行全新初始化。保留备份、执行原版本预检、确认恢复演练后按对应迁移升级。历史 `sql/init.sql` 与 Hibernate `update` 均不能替代维护窗口。

Learning V004 与 Profile V001 的既有安装需要[报告双库迁移](database-recovery.md#assessment-upgrade)。先用对应旧版本做停写备份和隔离恢复，仅在获准的独立库预检。即使不开启 Seata，当前应用仍需要两库的新结构。旧测评不回填历史版本。

| 默认数据库 | 启动前确认 | 依据 |
| --- | --- | --- |
| `rentwise_training_v04` | 检查学习事实 revision、Outbox 租约、计划版本、D1 题库、V004 个人空间表和 V005 报告表。按已有版本进入对应维护窗口 | [V002](backend-02-business-consistency.md) · [V003](backend-03-failure-recovery.md) · [V004](#learning-v004) |
| `rentwise_profile_v04` | 与新版 Profile 匹配的 mastery、checkpoint、V002 快照及 undo_log。已有数据需与学习库的 revision 边界匹配 | [当前架构](../architecture/current/v0.4.md) |
| `rentwise_content_v04` | 单独初始化 Compare 四表及种子。只在授权的开发 MySQL 实例按脚本指定库名执行，核对八城、六指标、九条定性值，并按 Compare 规格预检已应用的批次。全新安装按顺序包含京沪苏首批与 D3 增量，共 14 条数值；既有库不自动升级 | [Content 独立初始化 SQL](../../sql/compare-v0.1.sql) · [Compare 规格](../design/compare-v0.1.md) |

在三库分别执行只读查询 `SELECT GROUP_CONCAT(version ORDER BY version) FROM rentwise_schema_history;`，当前全新库应依次为 Learning `2,3,4,5`、Profile `1,2`、Content `1`。Learning 中 `SELECT SUM(active),SUM(active AND diagnosis_eligible) FROM training_case;` 应为 40、10。保留 JPA `validate` 与 SQL 自动初始化 `never`。

<a name="portable"></a>

### 通用本机启动器

在仓库根目录运行。准备 JDK 17、Maven、Python 3.10+、可执行的 MySQL 客户端及与锁文件兼容的 Node.js。使用上文新库后缀。先配置本次运行环境，再安装前端依赖并构建四包。

首次执行 `if (!(Test-Path .env)) { Copy-Item config/local.env.example .env }`，保留已有配置。编辑根目录 `.env`，字段见[参数模板](../../config/local.env.example)。设置 `RW_DB_SUFFIX=demo`、三个业务库各自的数据库用户名与密码、`JWT_SECRET`（随机值，至少 32 UTF-8 字节）、`INTERNAL_API_KEY`（独立随机值）。模板为 UTF-8 的 `KEY=value`，进程环境可覆盖。宿主机初始化器不创建 MySQL 应用账号。使用已获授权的本机开发账号，或请本机数据库管理员为新库创建专用账号。Learning 与 Profile 分别需要在自己的库上具备 SELECT、INSERT、UPDATE、DELETE，Content 账号仅需在自己的库上具备 SELECT。指定使用其他凭据的账号时须先授予对应权限。若 mysql 未在 PATH，设置 `RW_MYSQL_CLIENT` 为其可执行文件。若自定义 `RW_RUN_DIR`，须在 build 前设置；如已更改，应在新位置重新 build。不要发布填好的文件或启动日志。

如需地图，在 start 前参照[同源地图](#map-origin)注入项目授权配置。普通模式默认不启用 TC，测评报告请求会提示当前不可用。需要在隔离业务环境单独演示归档时，先按[技术展示](#technical-demo)第一步准备协调器，再在启动前设置 `RW_SEATA_ENABLED=true`。此选择不要求 Nacos、Sentinel 或 SkyWalking。

```powershell
npm --prefix frontend ci
python -B tools/local_run.py build
python -B tools/local_run.py start
python -B tools/local_run.py status
# 看到 ready 后打开 http://127.0.0.1:5179，体验结束后才执行下一行
python -B tools/local_run.py stop
```

普通模式的 Gateway 8780 仍使用 `lb://` 路由，通过 Spring Cloud 的本机实例列表找到 Learning 8782、Content 8784。Learning 使用 fixed 地址连接 Profile 8783。四服务均监听回环，保留 JWT、内部密钥及数据库归属，不需要 Nacos、SkyWalking 或 Sentinel 才能运行。启动器先检查端口、数据库和构建产物，并以页面、代理目录与受保护接口探针判定就绪。初次输出 starting 表示启动已受理。日志位置与失败阶段由 `status` 给出。可设 `RW_RUN_DIR` 指向私有目录；构建、启动和停止须使用同一位置。

<a id="map-origin"></a>

#### 同源地图与目录

普通模式和技术模式都会启动本机代理，默认 `127.0.0.1:5175`。启动前只在本机受控环境中提供合法项目的 `AMAP_WEB_KEY`、`AMAP_SECURITY_JS_CODE`。启动器只把这两个值交给地图代理。不要放进 `VITE_*`、截图、浏览器 URL 或日志。使用 [5179 首页](http://127.0.0.1:5179/)进入 Explore，按实际端口配置高德允许来源。代理只允许启动器指定的 `http://127.0.0.1:<前端端口>`。改用 localhost 或其他端口可能被拒。

- 通过网页端口调用 `GET /map-local/health`。配置成对存在时应返回 `{"configured":true}`。地图按钮打开后网页用 `/map-local/config` 取得浏览器 Web Key 和同源路径 `/_AMapService`。后端安全码仅供代理请求使用，不打印配置响应。服务只转发白名单路径。
- 缺少配置仍可正常浏览目录与故事，配置接口返回 503。配置齐备仍需浏览器核对底图、八城节点、缩放、故事往返和原生署名，健康探针无法证明实际绘制。320px 竖屏使用目录，横屏可重新打开地图。每次验收单独记录真图、故障恢复与版权显示。公网授权和真机体验另验。

<a id="technical-demo"></a>

#### 同版技术展示

普通模式停止后再启动 demo，复用同一组**隔离**数据库和已核验构建。两种模式不能同时占用相同端口或运行目录。`RW_RUN_DIR` 应为工程外的私有绝对路径，首次 build 前选定，后续所有命令保持相同值。以下命令在仓库或解压后的工程根目录执行。

1. 准备 JDK 17（含 javac）、[SkyWalking 工具包](backend-05-observability.md)和 [Seata AT 2.5.0](../../tools/seata/README.md)。`RW_SKYWALKING_KIT` 应指向同时包含 `apache-skywalking-apm-bin/`（10.1.0）与 `skywalking-agent/`（9.6.0）的目录。`RW_SEATA_HOME` 指向经校验的项目外目录。首次准备使用全新目标路径，后续复用同一套工具即可。

```powershell
$env:RW_SEATA_HOME = Join-Path $HOME 'rentwise-demo-seata-2.5.0'
if (!(Test-Path $env:RW_SEATA_HOME)) {
    python -B tools/seata/prepare.py --home "$env:RW_SEATA_HOME"
    if ($LASTEXITCODE -ne 0) { throw 'Seata preparation failed' }
}
$env:RW_SKYWALKING_KIT = Read-Host 'SkyWalking 工具包目录'
```

2. 准备隔离的 Nacos。已有可用的本机独占实例须支持 v1 命名和配置接口，使用 public 命名空间与全新空组，设置 `RW_NACOS_PORT` 和 `RW_NACOS_GROUP`。不要改动已有实例的鉴权或配置。以下 Windows 专用方案可独立运行，无需复用已有数据或 8848。在**另一个 PowerShell** 执行并保留窗口。

```powershell
$labRoot = Join-Path $HOME 'rentwise-t09-private'
$jar = Read-Host 'Nacos 3.0.3 原版 nacos-server.jar 的绝对路径'
python -B tools/nacos_lab.py serve --jar "$jar" --parent "$labRoot" --port 18848
```

[隔离工具](../../tools/nacos_lab.py)校验固定 JAR 摘要，在私有新目录启动独立 server，检查 PID 与回环监听。预留 HTTP 18848、gRPC 19848/19849 和可能启用的 JRaft 17848。它使用 v1 兼容接口，不开放控制台。不得复用或发布该临时实例的配置、日志或状态文件。成功时终端打印本次 port、group、pid。若只想先检查，改用 `check` 代替 `serve`，检查后该实例自动退出。

3. 回到准备工具包的**原 PowerShell**。下面的两个 Nacos 变量对应上一步 Windows 隔离方案，其他本机实例须代入自己的端口和空组。

```powershell
$env:RW_NACOS_PORT = '18848'
$env:RW_NACOS_GROUP = Read-Host '本次 serve 输出的 group'
$env:RW_SEATA_ENABLED = 'true'
python -B tools/local_run.py start --mode demo
python -B tools/local_run.py status
```

`demo` 必须启用 TC。启动器按顺序管理 Seata（默认 18991）、SkyWalking OAP（11800/12800）及 [UI](http://127.0.0.1:18080/)、Profile、Content、Learning、Gateway、地图代理与前端。Discovery、Gateway Config、Sentinel、Learning 服务名调用与四个 Agent 启用。仅在 `status=ready`、`supervisorRunning=true` 时开始演示。另核验八城比较和登录后的画像请求在 OAP 中有跨进程父子引用。启动器的注册检查不代表 Trace 验收。

4. **可选的配置演示只用于本次独立 lab**。在原终端读取启动器实际运行目录，校验就绪后执行。工具核对登记的 PID、组和 Gateway，要求 Data ID `city-directory-cache-seconds` 初始不存在，演示同进程新请求的 max-age 从 0 到 37 再恢复为 0，并确认八城内容一致。异常时保留失败信息，遇到未知配置值不要自行删除。

```powershell
$state = python -B tools/local_run.py status | ConvertFrom-Json
if ($state.status -ne 'ready' -or !$state.supervisorRunning -or $state.mode -ne 'demo') { throw 'Demo not ready' }
$labRoot = Join-Path $HOME 'rentwise-t09-private'
$runtime = Split-Path $state.logs -Parent
python -B tools/nacos_lab.py refresh --parent "$labRoot" --group "$env:RW_NACOS_GROUP" --runtime "$runtime"
```

5. 在阶段测评结果或学习历史打开测评报告，主动保存，随后从历史查看同一次测评的版本和五主题。独立归档使用 Seata，答题后的后台同步仍使用 Outbox。结果待确认时先重查，保留本次 TC 私有目录。核对两库和事务终态后执行 `python -B tools/local_run.py stop`，用 `status` 确认 stopped，再到 Nacos lab 窗口按 Ctrl+C。已有 MySQL 及其他服务不受管理。下一次普通运行若不需 TC，显式设置 `$env:RW_SEATA_ENABLED = 'false'`。

**现场证据命令**。只在上述独立 Windows lab 及空闲的同版测试库执行。新建工程外的私有目录，并将 `$evidence` 指向该目录。启动器保留 Java Agent 原生接收和查询，跳过未使用的 OpenTelemetry 基础设施指标。两条验证命令分时运行，不会连接既有业务库。

- 在 demo 为 ready 时执行 `python -B tools/verify_defense_demo.py --nacos-parent "$labRoot" --evidence "$evidence/demo.json"`。要求同一组、进程、未配置的初始 Data ID 和全新输出文件。该命令包含第 4 步的刷新与还原，会注册两位合成用户、检查真实跨进程引用并产生一次目录限流。请勿同时运行第 4 步。
- 确认 demo 正常停止后，执行 `python -B tools/verify_profile_recovery.py --evidence "$evidence/recovery.json"`。此进程自行启动和回收带独立转发器的 business 实例。只对合成账号模拟画像故障，保留真实答题事实，核对 Outbox 与读熔断。演示参数为失败 2 次、打开 3 秒，日常默认值为 3 次、5 秒。

**独立复跑四例**。在准备好同版构建、TC 工具包、隔离测试库和外置 Playwright 的空闲环境执行 `python -B tools/verify_report_archive.py`。Windows 需要 Edge，其他环境需要对应 Chromium。需要时通过进程变量 `PLAYWRIGHT_MODULE` 指向模块路径。脚本自行管理专用 business 实例与受控代理，创建两个合成账号、答题和归档。禁止指向已有业务库。检查本次运行目录中的 `archive-evidence.json`、`seata/events.jsonl` 和退出状态。两次提交、两次回滚、历史复读及权限要求见[报告契约](report-archive.md)。这些故障点仅存在于验收进程。

若 Java 在受限执行环境中报告 loopback 错误，先看失败阶段和日志，再从独立本机终端使用上述命令。启动器只管理自己的子进程，不按端口回收未知 PID，不删除数据库。[本批次验证边界](delivery-a.md)

<a name="final-host-check"></a>

**复用已有构建做停启验收。** 若从 Codex 启动的新 PowerShell 仍报 Java loopback，应改在操作者自己的 PowerShell 中启动，沿用完全相同的 `RW_RUN_DIR`、`RW_DB_SUFFIX` 和端口配置。先用 `status` 确认本次运行的 `ready / serving`、本模式的各受管理监听及对应隔离库，再在空业务记录上跑一次首页、Compare、注册登录、十题诊断、一次训练、五题测评和画像查询。记录答题事实 ID、两个 FINISHED 会话、学习/计划/画像版本与五主题画像的摘要。正常 `stop` 后核对进程及端口释放，再从相同目录 `start`；须取得新的 ready 运行编号，复查原摘要一致后正常停止。重启后的比对只读，不再注册或答题。

**批次 A 历史记录**　Windows 普通业务模式已在操作者的 PowerShell 完成真实 Edge 学习闭环。首次正常停止后、相同三库重启后，两次只读核对均为诊断 10 条、训练 1 条、测评 5 条、完成会话 2 个、画像主题 5 个。三个版本均为 16，两次摘要相同。最终停止释放了全部五个验收端口。详细运行编号和摘要见[交付记录](delivery-a.md)。

以下是本次验收机在仓库根目录使用的临时命令，现已完成，无需重跑。它使用外层验收资料、本机 Playwright/Edge 和私有配置，不随仓库分发。首次写入前核对进程、实际 JDBC 库和空业务记录。对于已有测试记录的库，依原始浏览器证据、正常停止证据及停机后的只读摘要执行重启复核。保留正常 Worker 配置及本次账号已有的 Outbox 任务，无需清空队列。

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "../../05_临时文件/phase03-delivery-a6/final-accept.ps1"
```

### 手动按服务启动（原开发环境）

准备 JDK 17、Maven、已运行的 MySQL 8 和可供四个实例注册的 Nacos。各终端由本机安全环境提供以下值，凭据仅放在对应服务进程的环境中。

| 服务 | 必需环境变量 | 可选数据库覆盖 |
| --- | --- | --- |
| Gateway | `JWT_SECRET`，与 Learning 相同，UTF-8 至少 32 字节 | — |
| Learning | `DB_PASSWORD`、`JWT_SECRET`、`INTERNAL_API_KEY` | `DB_USERNAME`、`DB_URL` |
| Profile | `PROFILE_DB_PASSWORD`、与 Learning 相同的 `INTERNAL_API_KEY` | `PROFILE_DB_USERNAME`、`PROFILE_DB_URL` |
| Content | `CONTENT_DB_PASSWORD` | `CONTENT_DB_USERNAME`、`CONTENT_DB_URL` |

在四个独立的后端终端中，各先执行同一段配置。它覆盖默认关闭的 Discovery、将实例收在同一组，并在开发机上固定为回环监听。默认使用 public 命名空间。

```powershell
$env:SERVER_ADDRESS = '127.0.0.1'
$env:NACOS_ENABLED = 'true'
$env:NACOS_SERVER_ADDR = '127.0.0.1:8848'
$env:NACOS_GROUP = 'RENTWISE_DEV'
$env:SPRING_JPA_HIBERNATE_DDL_AUTO = 'validate'
$env:SPRING_SQL_INIT_MODE = 'never'
```

| 顺序 | 在对应终端执行 | 预期就绪 |
| --- | --- | --- |
| 1 · Profile | `mvn -pl profile-service spring-boot:run` | `profile-service`，8083 |
| 2 · Content | `mvn -pl content-service spring-boot:run` | `content-service`，8084 |
| 3 · Learning | 先执行 `$env:PROFILE_CLIENT_MODE = 'discovery'`，再执行 `mvn -pl learning-service spring-boot:run` | **`training-service`**，8082 |
| 4 · Gateway | `mvn -pl gateway-service spring-boot:run` | `gateway-service`，8080 |

在 [Nacos 控制台](http://127.0.0.1:8848/nacos/) 检查 `RENTWISE_DEV` 中四个健康实例。固定地址调试可在 Learning 的终端使用 `PROFILE_CLIENT_MODE=fixed`、`PROFILE_SERVICE_URL=http://127.0.0.1:8083`。Gateway 的两条 `lb://` 路由仍通过同组服务名找到 Learning 和 Content。普通启动保留 JWT，默认关闭 Config 订阅与 Sentinel，无须挂载追踪 Agent。[Gateway](../../gateway-service/src/main/resources/application.yml) · [Learning](../../learning-service/src/main/resources/application.yml) · [Profile](../../profile-service/src/main/resources/application.yml) · [Content](../../content-service/src/main/resources/application.yml)

在第五个终端执行以下命令。若已按相同锁文件安装前端依赖，可直接从设置代理开始。

```powershell
npm --prefix frontend ci
$env:RENTWISE_API_PROXY = 'http://127.0.0.1:8080'
npm --prefix frontend run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

打开 [业务首页](http://127.0.0.1:5173/) 后，可在另一个终端用三项只读请求判定入口就绪。第一项走前端代理，应得到八城。第二项应得到六个比较维度。第三项匿名请求应返回 401。

```powershell
(Invoke-RestMethod 'http://127.0.0.1:5173/api/content/cities').Count
((Invoke-RestMethod 'http://127.0.0.1:8080/api/content/compare?left=beijing&right=shanghai').metrics.dimension | Sort-Object -Unique).Count
curl.exe -s -o NUL -w "%{http_code}" http://127.0.0.1:8080/api/users/me
```

需要检查 Learn 时，用自己的开发测试账号登录，进入 My RentWise 查看诊断与训练入口。注册和提交答案会写入开发库。可选的地图代理单独占用 5175，需合法项目 Web Key 与安全配置。先退出前端，再依次在 Gateway、Learning、Content、Profile 终端按 Ctrl+C。独立启动的地图代理在其终端停止。[前端代理配置](../../frontend/vite.config.ts) · [地图启动与许可条件](amap-local-proxy.md) · [学习 API](api-v0.4.md)

<a name="foundation"></a>

## 3. Foundation 技术验收

以下保留既有验收复现方法，仅配合当时的版本、受控测试库和工具包。当前代码用 [5179 技术展示](#technical-demo)验证，不能用 V003 库运行当前构建。

仓库内的 Python 启动器复制当前四模块的 POM 与源码到临时目录，构建同批四包。它启动 OAP 和四服务，使用随机 Nacos 分组、Discovery、Config、Gateway JWT、Sentinel 和四个 Agent。完整验收会创建专用测试账号并保留诊断、训练、测评记录。[启动器](../../tools/backend_foundation.py)

- 在 PATH 准备 Python 3、Git、JDK 17、Maven 和 MySQL 客户端。本地 3306、8848、9848 需可访问。Nacos 须支持脚本使用的本地 v1 实例与配置 API，允许创建、读取和清理临时分组的缓存配置。
- 准备独占的匹配 V003 学习与画像测试库。通过 `B06_LEARNING_SCHEMA`、`B06_PROFILE_SCHEMA` 指向实际库名。预检只接受 `rentwise_backend03_` 或 `rentwise_backend06_` 开头、仅含小写字母、数字、下划线并分别含 `learning`、`profile` 的名称。两库应无其他连接，恰好十道有效诊断题，且无 PENDING / PROCESSING 任务。Content 仅读已初始化的 `rentwise_content_v04`。[隔离库预检与默认名称](../../tools/backend06/live.py)
- 提供 `DB_PASSWORD`、`PROFILE_DB_PASSWORD` 和相应用户名，数据库账号须能查验现有连接。Content 账号不同时另设 `CONTENT_DB_PASSWORD`。本轮 JWT 及内部密钥由启动器临时生成。
- 准备经校验的 SkyWalking APM 10.1.0 与 Java Agent 9.6.0，默认放在临时目录下的 `rentwise-backend05-kit`，内含 `apache-skywalking-apm-bin/` 和 `skywalking-agent/`。可加 `--kit <实际工具包目录>`。脚本从 Agent 包选取 Gateway、Tomcat、JDK HTTP 插件。[工具包准备](backend-05-observability.md)

```powershell
python -B tools/backend_foundation.py
```

终端最后显示 `foundation passed.` 且该次 `evidence.json` 为 `scope=foundation`、`status=passed` 时，完整模式才通过。脚本检查四服务/Agent 注册、JWT、目录缓存/429、比较、真实学习写入与两条跨进程 trace。默认随执行结束关闭临时服务并清理临时配置。加 `--keep` 可在通过探针后保留进程，到提示时按 Enter 完成清理。此模式只运行后端与 OAP。

如需沿用同批四包，加 `--reuse-build <已有 Foundation 运行目录>`，启动器先校验来源及四包哈希。仅补验公开京沪比较 trace 时，可同时加 `--compare-trace-only`，该结果的范围为 `scope=compare-trace`。项目已归档的本地结论来自联合业务记录及同批 JAR 的 Compare 定向补验。[Foundation 业务与跨进程引用证据](../architecture/current/v0.4.md#本地分布式追踪)

<a name="defense"></a>

## 4. 本机持续答辩

**历史入口**　仅供配齐当时源码、构建与验收资源的 Windows 答辩机复核。 仓库提供 [PowerShell 入口](../../tools/defense.ps1) 和 [Python 监督进程](../../tools/defense.py)。当前候选版与解压包请使用[宿主技术模式](#technical-demo)。

本地包装器固定读取原 Foundation 构建目录与临时 SkyWalking 工具包，按外层项目资料目录保存状态，需要原工作区目录结构、已安装的前端依赖、隔离库及全部凭据。四包须通过当前源码及 SHA-256 核对。脚本启动前还检查独立组中无已有实例、隔离库空闲、端口可用。答辩启动器可从进程或 Windows 用户环境读取指定数据库、JWT 与内部密钥。

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File ./tools/defense.ps1 start
powershell -NoProfile -ExecutionPolicy Bypass -File ./tools/defense.ps1 status
# 结束演示时
powershell -NoProfile -ExecutionPolicy Bypass -File ./tools/defense.ps1 stop
```

`start` 等待本次监督进程登记 PID。等 `status` 显示 **ready** 再开始演示。冒烟检查同组四个健康实例及 Agent、公开目录与城市比较、未认证的 401，以及 Gateway 对内部快照路径和其 `/api` 前缀形式的 404。内部接口仅断言 HTTP 状态，允许空正文。前端检查六个 Vue 路由的入口 HTML、通过 Vite 代理取得的八城目录，并从 OAP 核对本次实例的京沪比较请求确有 Gateway 到 Content 的跨进程父子引用。页面点击仍由现场演示验证。

`running-smoke-failed` 表示进程在线但冒烟失败，`degraded` 表示子进程已退出。监督进程已经离线且历史记录仍显示运行时，`status` 显示 `offline`，同时保留上次状态。`stop` 向监督进程发出退出请求，通过已持有的子进程句柄回收 Vite、四服务和 OAP，UI 监听线程随监督进程关闭。已有 MySQL、Nacos 和答辩组配置继续由原环境管理。

2026-12-03 的历史记录显示京沪比较返回 200 和六维，内部路径返回预期 404 后，旧探针调用 JSON 解析器失败，后续前端及代理检查未执行。2026-12-06 的定向夹具覆盖两个内部路径的空正文 404、文本 404 和意外的 200、401、500，共十项通过。

2026-12-06 本机运行 `20261206-122744` 的脱敏结果为 `failed / preflight`。四个 JAR 及其构建输入校验通过，Learning 库为 V003，MySQL 3306 可连接。Nacos 8848 和 9848 均未监听。监督进程已退出，子进程记录为空；执行 `stop` 后 MySQL 仍为原 PID，答辩端口均未监听。六个页面入口、Vite 代理、服务注册、跨进程追踪及在线服务的正常回收仍待 Nacos 就绪后按上方三个命令实测。脱敏状态可在外层资料目录的 `05_临时文件/RentWise-defense/<本次运行时间>/evidence.json` 核对。

**答辩机的 Nacos 启动前提（2026-12-06 补查）**。12 月 3 日的 `logs/nacos.log` 记录了 Nacos 3.0.3、Java 17.0.20.1、单机模式和内嵌存储。在现有 Nacos 安装的 `bin` 目录打开独立 PowerShell，核对 `java -version`，然后执行以下命令。第一行只为当前终端设置已安装的 JDK 路径。保留 Nacos 窗口运行，在另一终端使用上方的答辩启动器。

```powershell
$env:JAVA_HOME = Split-Path (Split-Path (Get-Command java.exe).Source -Parent) -Parent
.\startup.cmd -m standalone
```

12 月 6 日 12:37 的补查在 Nacos 自身启动阶段中止。`ServerMemberManager` 初始化时发生 `Unexpected failure opening I/O selector`，底层异常为 `Unable to establish loopback connection` 和 `Invalid argument: connect`。Java 已退出，已回收本次批处理窗口并确认其控制台宿主退出。配置文件摘要与启动前一致，MySQL 仍由原 PID 监听。8848、9848 均未监听，本次未执行答辩 `start/stop`，未产生新的页面、代理、注册、追踪或正常回收证据。

**Nacos 人工启动后的补验（2026-12-06）**。本轮基线 `6680bba`，运行编号 `20261206-130018`。Nacos 8848、9848 已监听，四服务的实例查询及答辩配置读取均为 HTTP 200，答辩组为空。四包摘要和构建输入、V003 结构等预检通过，随后仅启动了一次答辩监督进程。

- 实际结果为 `failed / OAP startup`。OAP 的 gRPC 端口曾开始监听，REST 就绪检查未通过。原日志 `skywalking-oap-server.log` 记录 Netty `failed to open a new selector`，底层为 `Unable to establish loopback connection` 和 `Invalid argument: connect`。
- 监督进程 PID 12460 和 OAP PID 8740 已退出。随后执行 `stop` 返回 0，`status` 保留失败阶段并显示 `supervisorRunning=false`。18690、11800、12800、18080、8680、8682、8683、8684、5178 均已释放，答辩组无残留实例。MySQL PID 7048 和 Nacos PID 3052 持续运行。
- 页面入口、Vite 代理、四服务健康注册、跨进程追踪及达到 `ready` 后的正常回收尚未验证。本轮仅验证启动失败后的回收。原始脱敏 `evidence.json` 保存在外层资料目录的 `05_临时文件/RentWise-defense/20261206-130018/`，本段保留核心证据。

该次失败后改由本机独立 PowerShell 执行上述 `defense.ps1 start`，完成了以下同次运行验收。当前机器上的日常答辩仍采用独立 PowerShell 启动。

**启动与正常停止验收完成（2026-12-06）**。源码基线 `c9637c6`，运行编号 `20261206-133735`，监督进程 PID 22868。从启动到 `ready / serving` 使用同一次运行和经校验的四包，随后由 `stop` 正常回收。

| 核验项 | 实际结果 |
| --- | --- |
| 前置条件 | MySQL、Nacos 端口及注册/配置接口可用；四包构建输入和摘要匹配；Learning V003 校验通过 |
| 注册与 Agent | `RENTWISE_DEFENSE_V04` 中 Profile 8683、Content 8684、Training 8682、Gateway 8680 健康注册，本次四服务 Agent 注册检查通过 |
| HTTP 边界 | 八城目录通过，京沪比较 200 且六维；未认证用户接口 401；两个内部快照路径均为 404 |
| 前端与代理 | `/`、`/explore`、`/living`、`/compare`、`/login`、`/dashboard` 的入口 HTML 均为 200；Vite 5178 代理取得八城目录，HTTP 200 |
| 真实追踪 | 比较请求包含 Gateway → Content 跨进程父子引用，下游 HTTP 200；trace ID 为 `ba197ba6c90e463ebc2652d7691f102d.87.17965356760460001`，既有追踪隐私检查通过 |
| 正常回收 | stop 返回 0，状态为 `stopped / owned processes closed`，监督进程及 OAP、四服务、Vite 共七个 PID 已退出 |
| 回收边界 | 18690、11800、12800、18080、8680、8682、8683、8684、5178 全部释放；Nacos 组实例收敛为零；组配置仍返回 200；MySQL PID 7048、Nacos PID 3052 持续运行 |

本次验证页面入口 HTML 和代理响应。浏览器人工交互、真机及生产环境沿用原有待办，本轮没有重复学习闭环专项测试。Codex 子进程中的 Java loopback 限制仍存在，独立 PowerShell 的真实成功记录已覆盖答辩启动和正常回收目标。

外层资料目录 `05_临时文件/RentWise-defense/20261206-133735/` 保留以下三份脱敏记录。已按本机环境中的数据库密码、JWT 与内部密钥进行值扫描，通过检查。

| 记录 | SHA-256 |
| --- | --- |
| `ready-evidence.json`，停止前保存 | `1b671d15d9ed3833342673107a38e3d94eecce4d53725d18355d596b112e4524` |
| `evidence.json`，启动器停止后的最终记录 | `34b1d1f5d57e20294cef8dd670e03bb7a4c119604f2c03ebc96cfc1b97dda244` |
| `cleanup-evidence.json`，进程、端口及注册回收 | `a136040684ce1366ef50e5dbaa8329c90c22704ded95e0a7f4ab140d5290e3de` |

| 现场操作 | 观察结果 |
| --- | --- |
| 从 [答辩首页](http://127.0.0.1:5178/) 浏览 Explore、Living、Compare，再用专用账号进入 Learn | Vue 代理到 Gateway 8680。地图代理单独运行且有 Origin 限制，5178 的演示使用目录和故事 |
| 在 [Nacos 控制台](http://127.0.0.1:8848/nacos/) 的 public 命名空间选择 `RENTWISE_DEFENSE_V04` | 四个服务注册名应健康。记录 `city-directory-cache-seconds` 原值，调整后用 `curl.exe -sS -D - -o NUL http://127.0.0.1:8680/api/content/cities` 查看同一 Gateway 进程的缓存响应头，演示后恢复原值 |
| 在 [SkyWalking UI](http://127.0.0.1:18080/) 选择覆盖现场请求的时间窗，查看比较与画像 trace | 分别检查 Gateway → Content 和 Gateway → Learning → Profile 的跨进程父子引用与耗时 |
| 用已留存的限流/熔断证据讲解目录单实例 20 QPS 配置与 429、画像快速拒绝及恢复 | [Sentinel 规格及验收](backend-06-sentinel.md)、[Outbox 与恢复](backend-03-failure-recovery.md) |

<a name="compose-local"></a>

## Docker Compose 本地部署

Linux 新环境从[隔离安装与安全边界](compose-operations.md)开始。维护已有卷前先读[三库备份与恢复](database-recovery.md)和[应用版本回退](#release-rollback)。历史版本执行状态见[周期 E 检查点](delivery-e.md)。

准备支持 Compose、BuildKit 及 Linux 容器的 Docker 环境与 Python 3。首次拉取基础镜像、Maven 和 npm 依赖需要网络，Maven 构建和多 JVM 同时运行需要足够内存。从仓库根目录运行以下命令。首次只在一个**新项目**执行，下列默认项目名为 `rentwise-local`；若已有同名项目，应选择不同的 `-p 项目名` 并在所有后续命令中保持一致。

```powershell
if (!(Test-Path deploy/compose/.env)) { python -B deploy/compose/create-env.py }
docker compose --env-file deploy/compose/.env config -q
docker compose --env-file deploy/compose/.env up -d --build --wait
docker compose --env-file deploy/compose/.env ps -a
```

生成器只在首次创建私密文件，已有文件不会覆盖。将 `deploy/compose/.env` 与其数据卷配套保管，勿提交、打印展开后的 Compose 配置或共享原始容器环境。空 MySQL 卷首次启动时使用与宿主机相同的三库基线及 Compare 增量，应用只获得自己库的运行权限。已有卷不重播初始化脚本。Nacos 使用独立卷、开启鉴权；应用通过容器网桥地址注册。Gateway 保留 JWT、配置订阅及 Sentinel。

从[前端入口](http://127.0.0.1:18081/)进入，Nginx 同源代理 `/api/` 到 Gateway；[Nacos 控制台](http://127.0.0.1:18880/)使用此部署生成的账户凭据。默认仅向回环发布这两个入口。数据库、内部服务、Nacos 客户端口和 Gateway 不单独映射给宿主机。Nginx 将两个地图路径转发给内部 `map-proxy`。如需真实地图，启动前通过进程环境注入授权变量，详见[容器地图与安全边界](compose-operations.md#container-map)。无配置时保留目录。当前 Compose 含报告所需结构，默认不启动 TC。技术演示与归档验证使用[宿主入口](#technical-demo)。

```powershell
# 检查公开目录，再检查匿名访问受保护接口返回 401
curl.exe -fsS http://127.0.0.1:18081/api/content/cities
curl.exe -so NUL -w "%{http_code}" http://127.0.0.1:18081/api/users/me
# 正常停止并移除本项目容器/网络，保留命名数据卷
docker compose --env-file deploy/compose/.env down
```

可选追踪通过[覆盖文件](../../compose.tracing.yaml)启用 OAP、UI 及四个 Agent。若从普通模式切换，先正常停止同一项目，再使用完整文件组合启动和停止。UI 在 [127.0.0.1:18082](http://127.0.0.1:18082/)；OAP 不对宿主机发布接收端口，演示使用内存存储。更多资源和验收边界见[批次 A 记录](delivery-a.md)。

```powershell
docker compose --env-file deploy/compose/.env -f compose.yaml -f compose.tracing.yaml up -d --build --wait
docker compose --env-file deploy/compose/.env -f compose.yaml -f compose.tracing.yaml ps -a
docker compose --env-file deploy/compose/.env -f compose.yaml -f compose.tracing.yaml down
```

**一次完整业务冒烟（会写入测试记录）。** 仅对刚启动的独立 Compose 项目执行。设置 `RW_COMPOSE_PROJECT` 为启动命令实际使用的项目名。需要已有 Playwright 和可启动的 Chromium 浏览器；项目本身无需增加依赖。如果 Playwright 安装在其他位置，用 `PLAYWRIGHT_MODULE` 指向该模块。Windows 默认 Edge，可用 `PLAYWRIGHT_CHANNEL` 指定已安装的浏览器。没有浏览器自动化工具时，可在前端依次点击首页 Compare、学习入口、注册、登录、诊断、训练和阶段测评，在 My RentWise 查看画像。

```powershell
$env:RW_COMPOSE_PROJECT = 'rentwise-local'  # 自定义 -p 时改为实际项目名
node frontend/tests/delivery-compose.cjs
```

[冒烟脚本](../../frontend/tests/delivery-compose.cjs)只在本机项目身份、健康状态、回环映射、三个实际 JDBC 库名以及零业务记录全部符合时注册一个专用账号。它检查首页到 Compare 的真实数据、十题诊断、一次训练、五题测评和五主题画像，并查询数据库。失败后保留记录，不要清表重试。成功时保存终端输出的 SHA-256；使用同一项目正常 `down` 后再 `up -d --wait`，然后运行 `node frontend/tests/delivery-compose.cjs --verify-retained <刚才的SHA256>`。此模式只读对照同一账号的事实 ID、会话、版本和画像，无需再次登录或答题。

若初始化失败，保留原卷和日志检查首个失败服务；不要运行 `down -v`，不要改成 Hibernate update。可以保留故障项目并使用另一个独立项目名复现。构建失败时先区分镜像源不可达、依赖下载失败和编译错误。`config -q` 通过仅表明配置可以解析。

## 端口速查

新入口的默认宿主机端口如下。Compose 各容器之间使用容器名称和内部端口，表中只列向宿主机发布的端口。

| 新入口 | 前端 | Gateway | Learning / Profile / Content | 管理入口 |
|---|---:|---:|---|---|
| 本机启动器 | 5179、代理 5175 | 8780 | 8782 / 8783 / 8784 | demo 使用本机 Nacos（隔离 lab 默认 18848）、SkyWalking UI 18080、OAP 11800 / 12800。TC 默认 18991，business 默认关闭 |
| Compose | 18081 | 经前端同源代理 | 不发布 | Nacos 18880、可选 SkyWalking UI 18082 |

| 监听 / 入口（本机） | 静态预览 | 手动按服务启动 | Foundation | 原机持续答辩 |
| --- | --- | --- | --- | --- |
| Vue | 4173 | 5173 | — | 5178 |
| Gateway | — | 8080 | 8680 | 8680 |
| Learning / Profile / Content | — | 8082 / 8083 / 8084 | 8682 / 8683 / 8684 | 8682 / 8683 / 8684 |
| MySQL / Nacos HTTP、gRPC | — | 3306 / 8848、9848 | 同普通开发 | 同普通开发 |
| OAP 接收 / 查询 | — | — | 11800 / 12800 | 11800 / 12800 |
| SkyWalking UI / 本机监督器锁 | — | — | — | 18080 / 18690 |

Foundation 与答辩复用同一组本机端口和隔离库，需要分时运行。OAP 使用内存存储，重启后需重新产生 trace。宿主启动器自动管理 5175，手动按服务运行需另行启动代理。

## 常见问题

| 现象 | 先检查什么 |
| --- | --- |
| `npm ci` 或 Vite 提示 Node 版本不兼容 | 在当前终端执行 `node -v`，与锁文件的 `^20.19.0 \|\| >=22.12.0` 核对 |
| 普通开发返回 503，或比较页面没有数据 | 先访问 Gateway 的八城目录，核对 Nacos 分组、注册名、Content 数据库及前端代理。若查询成功而某项标记 MISSING，则该项确无入库资料 |
| 登录成功但受保护接口 401 | 核对 Gateway、Learning 的 `JWT_SECRET` 是否一致，是否登录到与当前前端代理相同的环境 |
| 新用户画像 404，或提交后出现 PENDING | 尚无完整画像会返回 404。若返回 PENDING，按契约区分已提交的事实与待同步画像。502/504 查看 Profile 注册、内部密钥、读取超时，启用熔断时 503 可表示快速拒绝。[API 边界](api-v0.4.md) |
| 启动校验缺表、列或数据版本不匹配 | 核对 Learning V005 与 D1 题库、Profile V002 和 Content V001 配套结构，保留 validate |
| 端口被占或 Java 报 `Unable to establish loopback connection` | 核对端口归属。若受执行环境回环限制，改在本机 PowerShell 运行对应模式的命令。已有服务与测试库连接须先协调 |

[项目入口](../../README.md) · [文档导航](../README.md) · [当前架构](../architecture/current/v0.4.md)

<a name="release-rollback"></a>

## 发布提交、镜像与应用回退

适用于已授权的本机或 Linux 隔离主机。以下步骤按 Bash 编写，使用[安装指南](compose-operations.md)设置的固定项目名、私有 `envfile`、`private` 目录与 `dc` 函数。保留同一组命名卷。每个版本使用干净的独立 Git checkout，先确认选定提交和对应 CI，再导出 `RW_IMAGE_TAG` 和 `RW_BUILD_REVISION` 为这个完整 SHA。工作区、项目名、追踪模式或镜像不匹配时停止。归档的代码、镜像包和清单须来自受信任渠道；单个 JSON 清单本身不提供签名认证。

1. **固定构建并留存产物。** 新安装在空项目构建。维护既有环境前，先在当前可用版本记录上一版本的清单，并保留实际镜像。若已有安装早于版本清单机制，不能追认它可自动回退，应先单独验证其来源、数据库兼容性和可恢复镜像。以下命令不发布镜像。

```bash
export RW_BUILD_REVISION="$(git rev-parse HEAD)" RW_IMAGE_TAG="$(git rev-parse HEAD)"
test -z "$(git status --porcelain)"
dc config -q
# 首次准备基础镜像。已有环境先核对当前镜像 ID，禁止无意替换 MySQL/Nacos。
dc pull mysql nacos nacos-login
dc build gateway learning profile content frontend map-proxy
manifest="$private/$RW_BUILD_REVISION.images.json"
python3 -B tools/release_images.py record --project "$COMPOSE_PROJECT_NAME" --env-file "$envfile" --manifest "$manifest"
python3 -B tools/release_images.py verify --project "$COMPOSE_PROJECT_NAME" --env-file "$envfile" --manifest "$manifest"
```

追踪模式全程使用两份 Compose 配置，另准备 `oap`、`skywalking-ui` 镜像，并在清单命令追加 `--tracing`。清单记录每个本地镜像的内容 ID、平台、外部镜像的仓库摘要，并核对六个应用镜像的 Git revision 标签。用受控的镜像仓储或 `docker image save` 保存这些具体镜像，保存完整性摘要和相应提交；不要依赖重新构建同一个标签得到相同字节。外部镜像建议另存可按原始仓库摘要取回的副本。经典 tar 经 save/load 后不保证保留 RepoDigests，异机恢复须实际核对；缺失摘要时从可信仓库按记录的 digest 取回并重新验证，不能跳过检查。启动后给 verify 追加 `--running`，将六个运行容器的实际镜像 ID 与清单逐项比较。环境与 Nacos 配置、数据库备份、密钥和 TLS 材料分开保护和版本管理。

2. **读库版本并判定兼容。** 首次空卷可先执行 `dc up -d --no-build --pull never --wait mysql`。已有卷先[停写并完成备份](database-recovery.md)，验证恢复后再处理升级。下列只读检查核对 Learning V005、个人空间结构、Profile V002、Content V001、D1 批准题库及 D3 覆盖数量。正式切换应用版本前还要验证该版本与目标库的业务读写。

```bash
python3 -B tools/check_release_data.py --project "$COMPOSE_PROJECT_NAME" --env-file "$envfile" --suffix compose
```

若版本不符，不启动新应用、不启用 Hibernate update。既有完整候选 v1/v2 先按 [D1 预检](#d1-content-upgrade) 审核并另行批准升级；只有原十题、部分候选、有未知改动等情况暂停。经确认的 Content 增量按先京沪苏、后 D3 的顺序，各自重新连接并检查冲突。已有卷不得重放建库脚本。升级或切换恢复库需要维护窗口和明确授权。

3. **启动并核对。** 执行 `dc up -d --no-build --pull never --wait`、`dc ps -a`，验证首页、八城目录、匿名受保护 API 的 401、内部入口的 404。使用专用隔离环境才执行会写入测试账号的业务冒烟。出现问题先保留阶段和脱敏证据，停止接收写入。
4. **应用回退。** 使用仍在保留期的上一个 checkout 和该版本的私有配置，保持相同项目名、卷、端口和模式。对照两个版本的 SQL/内容变更和运维记录，并用恢复副本完成兼容检查；若有未知或破坏性迁移，停止回退。设定旧 SHA，对旧清单运行 `release_images.py verify`。若标签漂移或镜像缺失，从已验证的镜像包恢复，不在回退时重新构建。保留当前 MySQL、Nacos 及其数据卷，经确认后仅重建旧版清单里的应用容器，再执行前述只读健康检查。以下示例仅适用于前后均有地图代理、且已证明两库兼容的六应用镜像版本。跨报告迁移回退需另做验证，保留 TC 现场与旧版镜像。

```bash
# 在已核对的旧 checkout 中，dc 使用同一有效项目名、匹配的 env 和原模式。
dc up -d --no-deps --no-build --pull never --wait --force-recreate profile content map-proxy
dc up -d --no-deps --no-build --pull never --wait --force-recreate learning
dc up -d --no-deps --no-build --pull never --wait --force-recreate gateway frontend
dc ps -a
```

同一阶段应以维护窗口隔离流量，避免新旧写者混跑，先停止原入口及写者再切换。数据恢复会改变可见时间点，可能漏掉备份之后的写入；必须另行授权并先恢复到新的隔离目标，经逐表复读后决定切流。回收应用不等于回退数据，本流程不会替换、删除原卷或创建 GitHub Release。
