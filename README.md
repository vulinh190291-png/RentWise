[产品愿景](docs/product/vision.md) · [总体路线](docs/product/roadmap.md) · [文档索引](docs/README.md) · [治理报告](docs/governance-report.md)

# RentWise

> 居住探索、生活灵感、城市比较与租房学习｜当前工程基线 v0.4
> 文档更新于 2026-12-02。Backend Foundation 本地验收完成，下一阶段为 Phase 03 内容与数据体系建设。

## 1. 项目简介

RentWise 面向年轻人及有迁居需求的人群，帮助用户建立独立的居住世界观。Explore认识不同地区的居住世界，Living发现自己喜欢的居住生活，Compare理解不同城市的现实差异，Learn掌握实际租房所需的知识。四业务并列；My RentWise为个人空间，不是第五个核心业务。

坚持内容驱动、真实可信和独立判断，不以房源或电商交易为核心。唯一定位见[Product Vision](docs/product/vision.md)。2026-11-30已确认[后端优先、前端冻结扩展](docs/product/roadmap.md)，[Backend 01本地阶段验收已完成](docs/engineering/backend-01-service-discovery.md)，保留真实慢响应、生产环境待办；[Backend 02本地持久化与并发正确性验收已完成](docs/engineering/backend-02-business-consistency.md)，本机V002迁移及单/双实例证据已保留；Backend 02已随PR #23进入8c47f67；[Backend 03](docs/engineering/backend-03-failure-recovery.md)已随 PR #24 合入，本机 V003 与本地阶段验收已完成，历史 502 精确归因移交 Backend Final。前端人工/真机验收仍待完成。Integration v0.1–v0.3已集成，v0.3经PR #19进入65fe3d2，本次与文档治理成果合并；v0.4-A/B/C视觉动效、移动交互及组件/性能优化已随PR #21合入b1fc3dd并保留定向验证，见[Integration规格](docs/design/integration-v0.1.md)；其余v0.4范围待确认。

Learn形成 **注册/登录 → 十题初始诊断 → 五类能力画像 → 薄弱项训练推荐 → 答题反馈与阶段测评** 的学习闭环。

**Learn使用边界：** 用于租房风险识别教育，不提供法律意见，也不自动判断合同条款是否合法。

## 2. 当前已实现的主要功能

- Explore：八城目录、真实地图本地接入、三城文化故事及授权摄影；保留目录降级。
- Living：三类各一篇编辑专题、分类与独立阅读。
- Compare：独立内容服务、八城标识与六维比较；现有三城定性资料，缺失数值不补造。
- 公共体验：编辑式首页、公共布局、账号返回机制及My RentWise；详见[Integration规格](docs/design/integration-v0.1.md)。
下列为已实现的Learn功能；既有验收证据与未完成事项见[路线状态表](docs/product/roadmap.md)，本次文档更新未重新运行业务验证。

- 用户注册、登录；基于 JWT 的身份认证、BCrypt 密码哈希。
- 基于 MySQL 案例数据的十题初始诊断，保存诊断会话和答题记录。
- 五类风险主题的掌握度（Mastery）画像展示。
- 根据薄弱主题进行训练推荐，记录训练答题并提供反馈。
- 阶段测评与学习结果展示。
- Vue 3 前端界面，以及 Gateway、Learning、Profile、Content 的当前服务结构。

五类知识主题分别为：押金返还（`DEPOSIT_RETURN`）、提前退租（`EARLY_TERMINATION`）、维修责任（`REPAIR_RESPONSIBILITY`）、费用承担（`COST_BEARING`）、违约责任（`BREACH_LIABILITY`）。

## 3. 当前实际架构（请与最终目标架构区分）

```text
Vue 3 前端（默认5173）
  └─ Gateway（8080；Nacos discovery需显式启用）
       ├─ /api/content/**（优先）→ content-service（8084）→ rentwise_content_v04
       └─ /api/** → training-service（learning-service模块，8082）
                      ├─ rentwise_training_v04
                      └─ RestClient fixed/discovery+LoadBalancer → Profile（127.0.0.1:8083）→ rentwise_profile_v04
Nacos：默认127.0.0.1:8848
```

当前父工程有四个Maven模块、三个v0.4业务库；不等于历史User/Training/Profile/Plan四个领域已分别部署。Gateway到Learning/Content使用服务发现；Learning到Profile默认仍由PROFILE_SERVICE_URL指定固定URL，四模块统一Discovery配置且默认关闭；设置PROFILE_CLIENT_MODE=discovery后按profile-service服务名调用，步骤见Backend 01规格。旧单体库rentwise仅作历史背景。

Explore/Living正文仍为前端静态内容；Content服务当前服务Compare，不宣称已统一迁移内容。高德Node代理与Java服务隔离，仅供本机开发；版权、正式授权和生产安全审查仍待完成。完整事实及来源见[当前架构](docs/architecture/current/v0.4.md)。默认配置不代表当前进程已运行。

## 4. 技术栈与开发环境

| 类型 | 技术 |
| --- | --- |
| 后端 | Java 17、Spring Boot 3.5.x（最近测试日志显示 3.5.16）、Spring Web、Spring Security、Spring Data JPA / JdbcTemplate |
| 认证 | JWT、BCrypt |
| 微服务阶段性组件 | Spring Cloud Gateway、Nacos Discovery、Spring Cloud LoadBalancer（按模块实际依赖） |
| 数据库 | MySQL 8 |
| API 文档 | Springdoc OpenAPI / Swagger UI |
| 前端 | Vue 3、TypeScript、Vite、Pinia、Vue Router、Axios、Element Plus |
| 测试 | JUnit 5、MockMvc、H2（测试环境） |
| 构建 | Maven、npm |

具体依赖版本以根目录和各模块 `pom.xml` 及 `frontend/package.json` 为准。

## 5. 目录结构

```text
RentWise/
├── frontend/                  # Vue 前端
├── gateway-service/           # Gateway 统一入口
├── learning-service/          # 训练、诊断、认证等现阶段核心业务
├── profile-service/           # 独立画像服务
├── content-service/           # Compare公共内容查询与独立内容库
├── sql/                       # SQL 与迁移脚本（按版本审查后使用）
├── docs/                      # API、架构、产品及历史版本文档
├── pom.xml                    # Maven 父工程
├── README.md
└── CHANGELOG.md
```

课程七项前置设计材料如单独提交，应以其最新版本为准；当前仓库不要求必须存在 `docs/course-design/` 目录。

## 6. 本地运行

### Backend Foundation 四服务联合启动与冒烟

在仓库根目录的本机 PowerShell 运行：

```powershell
python -B tools/backend_foundation.py
```

同一入口加 `--keep` 可在通过后保留环境，按 Enter 结束。启动器把当前四模块源码和 POM 复制到新的临时目录，一次 Maven reactor 打包并记录四个 JAR 的 SHA-256。已有成功构建时，追加 `--reuse-build <原运行目录>`，启动器校验全部 POM、`src/main` 文件及四个 JAR 的原始哈希，使用新目录保存这次验收证据。Gateway、Learning、Profile、Content 分别监听 8680、8682、8683、8684。

- 准备 Java 17、Maven、Python 3、MySQL 客户端以及本地 MySQL 和 Nacos（8848/9848，支持本地 v1 配置及发现 API）。SkyWalking 使用已有 OAP 10.1.0 和 Java Agent 9.6.0，默认工具目录为 `%TEMP%/rentwise-backend05-kit`，可用 `--kit` 指定位置。OAP 使用独立的内存存储与回环端口 11800、12800。
- 使用 [Backend 06](docs/engineering/backend-06-sentinel.md) 约定的空闲 V003 学习测试库、配对画像库和本机数据库环境变量。Content 只读已初始化的 `rentwise_content_v04`。专用账号和学习记录保留在隔离库。启动器使用 `ddl-auto=validate`、关闭 SQL 初始化，临时生成 JWT 签名及服务间密钥。
- 每次创建独立 Nacos 分组。四服务通过 Discovery 寻址，Gateway 从本组 Config 读取目录缓存秒数，启用入口 JWT 和目录限流。Learning 经服务名调用 Profile，启用熔断与 Outbox Worker。四服务都挂载 Agent。结束时关闭本轮子进程并核验临时配置删除。
- 从 Gateway 验证未登录 401、注册及登录、八城目录、目录 429、京沪六维对比，再完成诊断十题、训练一题、测评五题并读取五主题画像。退出条件包括数据库事实数及三个版本一致，以及 OAP 中可沿同一 trace 跨进程定位的两条请求路径。脱敏结果在脚本打印目录的 `evidence.json`，只有完成全部断言及清理才写入 `passed`。[统一启动器](tools/backend_foundation.py)

> 本分支Backend 03要求先审查[V003维护窗口](docs/engineering/backend-03-failure-recovery.md#v003迁移预检备份与恢复)，再升级全部Profile、启动新Learning。本机验收库已迁移 V003，其他环境仍需独立核验；不要混跑旧Worker。Profile新增snapshotVersion确认字段，缺失或落后确认会被新Learning拒绝。V003没有在本轮自动执行。

京沪比较的跨进程追踪补验已通过。需要复核同一构建时，可在仓库根目录使用以下只读业务探针。

```powershell
python -B tools/backend_foundation.py --reuse-build "$env:TEMP/rentwise-foundation-9kw5501m" --compare-trace-only
```

该模式复用四个已校验的 JAR 和相同的四服务配置，只发起一次公开比较查询。新证据的 `scope=compare-trace`，通过时包含 Content 的 HTTP 状态、trace ID 及跨进程引用两端的 segment/span ID。完整业务结果保留在[当前架构的联合实测记录](docs/architecture/current/v0.4.md#本地分布式追踪)。

### 6.1 准备条件

- JDK 17、Maven、MySQL 8、Node.js 与 npm。
- 已安装并启动 Nacos，服务地址默认 `127.0.0.1:8848`。
- 准备好与当前源码兼容的数据库结构和案例数据：
  - `rentwise_training_v04`
  - `rentwise_profile_v04`
  - `rentwise_content_v04`（使用Compare时，按[独立内容库说明](docs/design/compare-v0.1.md)初始化）
- 在各服务的 **独立终端** 中配置所需环境变量。**不要把真实密码或密钥写入 README、Git 历史或截图。**

> 学习/画像库注意：Backend 02起Learning默认 `ddl-auto=validate`，Profile仍为 `update`，SQL初始化均为 `never`。已有学习库须先按[Backend 02迁移说明](docs/engineering/backend-02-business-consistency.md#数据库迁移与最少人工补验)预检并在人工维护窗口执行V002，再启动新Learning；不得以Hibernate update代替唯一约束和历史修订号迁移。本机rentwise_training_v04已完成V002，证据见规格；其他环境仍需单独维护窗口与验收。空库需先准备既有基线表结构，V002不是完整建库脚本。

### 6.2 启动 Profile Service

在项目根目录打开 PowerShell 终端 A，先设置环境变量：

```powershell
$env:PROFILE_DB_PASSWORD = Read-Host "PROFILE_DB_PASSWORD"
$env:INTERNAL_API_KEY = Read-Host "INTERNAL_API_KEY"

mvn -pl profile-service spring-boot:run
```

默认数据库账号为 `root`；如使用专用账号，可另外设置 `PROFILE_DB_USERNAME`。内部通信密钥必须与 Learning Service 配置的值相同。

### 6.3 启动 Learning Service

在项目根目录打开另一个 PowerShell 终端 B：

```powershell
$env:DB_PASSWORD = Read-Host "DB_PASSWORD"
$env:JWT_SECRET = Read-Host "JWT_SECRET"
$env:INTERNAL_API_KEY = Read-Host "INTERNAL_API_KEY"
$env:NACOS_ENABLED = "true"
$env:PROFILE_REMOTE_ENABLED = "true"
$env:PROFILE_SERVICE_URL = "http://127.0.0.1:8083"

mvn -pl learning-service spring-boot:run
```

JWT 密钥应使用项目认可的足够长度和强度的随机值。这里的 `INTERNAL_API_KEY` 必须与 Profile 终端一致。

默认训练数据库账号为 `root`；可通过 `DB_USERNAME`、`DB_URL` 调整。Learning 的 `spring.application.name` 是 `training-service`，端口默认 `8082`。

### 6.4 启动 Gateway Service

在项目根目录打开 PowerShell 终端 C：

```powershell
$env:NACOS_ENABLED = "true"
mvn -pl gateway-service spring-boot:run
```

默认 Gateway 地址为 `http://localhost:8080`。启动终端须继承与 Learning 相同的 `JWT_SECRET`。内容查询路由到 `content-service`，其余业务 API 路由到 `training-service`。Gateway 默认读取本地配置；允许跨域来源、Nacos Config 开关及刷新步骤见 [Backend 04 规格](docs/engineering/backend-04-security-config.md)。

### 6.5 启动前端

在第四个终端执行：

```powershell
cd frontend
npm install
npm run dev
```

开发环境前端通常位于 `http://localhost:5173`，以 Vite 实际输出地址为准。前端应使用实际已配置的 API 基础地址。

### 6.6 常见问题

- **Gateway 返回 503：** 检查 Nacos 是否运行、Learning 是否以 `training-service` 名称注册，以及 Gateway 和 Learning 终端是否均设置了 `NACOS_ENABLED=true`。
- **画像接口失败：** 检查 Profile 是否监听 `127.0.0.1:8083`，`PROFILE_SERVICE_URL` 是否正确，以及两端 `INTERNAL_API_KEY` 是否一致。
- **数据库连接失败：** 检查 MySQL 是否启动、数据库是否存在、账号和密码环境变量是否正确。
- **前端空白或请求失败：** 检查 Vite 控制台、浏览器 Network/Console 与 Gateway 状态。

## 7. 构建与测试

在项目根目录运行后端测试：

```powershell
mvn -pl learning-service,gateway-service,profile-service -am test
```

构建前端：

```powershell
cd frontend
npm run build
```

以本机测试输出中的 `BUILD SUCCESS`、失败数为 0 和前端成功构建信息为准。

## 8. 初代源码验收说明

本阶段已经进行过的实际验证包括：

- 用户能够登录并进入前端页面。
- 十题诊断会话的状态在数据库中为 `FINISHED`，且存在相应十条诊断答题记录。
- 训练与阶段测评答题记录可在数据库中查询。
- 前端五类 Mastery 值与 Profile 数据库对应账号的实际记录一致。
- 根据薄弱主题的训练推荐可在前端展示。
- Nacos 控制台有服务健康实例的检查记录。
- 后端 Maven 测试、前端构建经本地验收通过（以保存的日志为凭）。

验收截图应保留登录、诊断结果、能力画像、SQL 核对和服务注册状态；对外分享时应隐藏密码、JWT 和内部密钥。

**验收边界：** 页面及数据库验证不自动等于所有内部 HTTP 调用、熔断、限流、分布式事务和链路追踪已经实现。第 11 周初代源码以稳定的真实业务闭环为交付重点。

## 9. 历史初代源码后续构想（不作为当前执行路线）

以下保留当时课程/架构候选，不自动批准。现行五阶段顺序以[Product Roadmap](docs/product/roadmap.md)为准。下一阶段为 Phase 03 内容与数据体系建设。

- 将 User、Training、Profile、Plan 四个业务边界逐步独立部署。
- 将 Learning → Profile 的固定地址调用升级为通过服务发现寻址，并补充跨服务异常与超时验证。
- 根据课程后续评分要求评估并验证 Sentinel、SkyWalking、Seata 等组件。
- 进一步完善独立数据库归属、接口契约、部署复现与自动化测试。

## 10. 初代源码交付版本记录（历史）

以下SHA与交付说明为当时记录，不代表本轮HEAD；当前源码基线为65fe3d2，文档治理原提交为6072e72。

- 本阶段初代源码分支：`feat/v0.4-microservices`
- 验收时已推送的基线提交：`576c3a6`
- GitHub 仓库：<https://github.com/vulinh190291-png/RentWise>

修改本 README 后，应创建新的文档提交。课程正式交付时，请提供包含最终 README 的分支链接和实际最新 Commit，而不只提供默认 `main` 分支。

## Compare内容服务（MVP已实现，生产未验收）

独立MySQL库、8084服务及Gateway接入步骤见[Compare启动/API与验收](docs/design/compare-v0.1.md)。原学习服务启动不变。
