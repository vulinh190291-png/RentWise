# Backend 03：最终一致性与故障恢复

> Version: 1.4（Backend 03 本地阶段验收完成）
> Status: Implemented
> Implementation: Verified（本地阶段范围。业务库验收与隔离整服务故障实验分别记录，生产待验）
> Baseline: feat/backend-03-failure-recovery / e21a5dd 实现，继承 8c47f67（PR #23 / Backend 02）
> Owner: 项目负责人（维护窗口和人工补验负责人待确认）
> Updated: 2026-12-01
> Source: 用户本轮授权、Backend 01/02规格、历史访问日志、当前源码与隔离MySQL/HTTP夹具证据

## 范围和交付边界

保留四模块、JWT/内部密钥、Backend 01 fixed/discovery超时契约及Backend 02用户级revision和本地事务。只使用现有MySQL与HTTP，不新增服务、中间件、前端功能，不实施Backend 04。产品优先级只在[Roadmap](../product/roadmap.md)维护。

已实现有领取隔离的Outbox恢复、Profile并发同步、推荐计划恢复和明确的提交后失败状态。实现阶段的隔离验证见下文。2026-12-01 已单独完成本机学习库 V003 迁移；随后完成五实例真实联调、受控重入队和隔离整服务自动补偿，最终结果见本地阶段验收记录。 隔离测试记录保留，不清理历史账号或数据。

## 502调查与修复前证据

历史输入见[Backend 02双Learning记录](backend-02-business-consistency.md)：userId=17、测评会话23首次完成，8182=200、8187=502（Profile InternalServerError），只保存一份事实、指纹及Outbox。请求直接到Learning，Gateway不在该失败请求路径中。

本轮只读取得两个Profile的21条相关accesslog，其中8183有 `POST /internal/profiles/17/sync 500`。日志行没有时间戳，原始异常堆栈仍未取得；只能确认Profile确有500，**不能证明该历史500唯一由checkpoint竞争引起**。保留原失败，不用后来200覆盖历史结论。

| 修复前证据 | 实际结果 | 结论边界 |
| --- | --- | --- |
| 原Profile源码、隔离MySQL、已有checkpoint并发 | ObjectOptimisticLockingFailureException | 原先读后乐观更新存在可复现窗口 |
| 原Profile源码、隔离MySQL、首次checkpoint并发 | user_mastery写入InnoDB deadlock / CannotAcquireLockException | 首次创建也须在画像写入前串行化 |
| 原Worker并行夹具 | 同一PENDING执行2次，期望1次，红灯 | 先查询再执行/保存不是原子领取；不是跨进程实测 |
| ack版本校验红灯 | 缺失/落后的版本原先仍被接受，2项失败 | HTTP 200不足以证明最新画像已同步 |

修复上述已复现机制，历史502精确归因仍待原始堆栈。首次Mockito spy调用错误、H2不支持MySQL IF、HTTP服务器NIO loopback失败、夹具未读取chunked body、测试配置扫描污染和打包重命名失败均保留为测试/环境纠错，不算产品红灯，不删除失败记录。

## 实际调用与一致性边界

```text
诊断/训练/测评 → 本地事务：事实 + 会话/指纹 + 用户revision + Outbox
                 → 提交后同步Profile → 生成/刷新推荐计划 → SYNCED
                 → 同步/计划失败：保留事实及任务，明确PENDING
各Learning Worker → 短事务领取并提交租约 → 最新一致快照
                  → Profile用户checkpoint锁 → 五主题与版本同事务
                  → 版本约束的计划upsert → 令牌/租约条件核销或退避
```

### Outbox：至少一次执行与领取隔离

[ProfileSyncLeaseStore](../../learning-service/src/main/java/com/rentwise/profile/sync/ProfileSyncLeaseStore.java)用MySQL 8 FOR UPDATE SKIP LOCKED，在REQUIRES_NEW短事务选取一个到期PENDING或过期PROCESSING任务，写随机lease_token、数据库时间lease_until并增加attempts。HTTP不占用领取事务。

完成/失败须同时匹配id、PROCESSING、令牌、未过期租约；旧领取者迟到的成功/异常不能覆盖新领取者状态。没有续租，过期后不能自行延长。租约过期可能重复远程调用，依靠Profile/Plan版本幂等控制副作用，**不是exactly-once**。

| 状态 | 含义 |
| --- | --- |
| PENDING | 到期可领取；也可能同步请求已成功但尚未核销，不能据此认定画像缺失 |
| PROCESSING | 持有租约；过期可接管；最终一次领取崩溃到期后FAILED |
| DONE | 画像及推荐计划恢复成功；训练同步路径仅在二者成功后核销仍PENDING的自身任务 |
| FAILED | 最大领取次数已到，保留attempts/error/finished_at，不无限重试 |
| REQUEUED | 人工确认后旧FAILED任务留档；新建一条PENDING，原错误和次数不删除 |

默认每10秒轮询，每轮最多20项；租约30秒、最多5次领取、基础退避5秒、上限300秒。第1–4次失败至少等待5/10/20/40秒（还受轮询影响），第5次FAILED。变量为PROFILE_SYNC_WORKER_ENABLED、PROFILE_SYNC_LEASE_SECONDS、PROFILE_SYNC_MAX_ATTEMPTS、PROFILE_SYNC_RETRY_BASE_SECONDS、PROFILE_SYNC_RETRY_MAX_SECONDS、PROFILE_SYNC_POLL_MS。租约须大于同步POST和计划GET等总耗时预算，不能用无限租约掩盖慢响应。

[LearningRecoveryService](../../learning-service/src/main/java/com/rentwise/profile/sync/LearningRecoveryService.java)每次重读Backend 02一致快照，先同步画像再生成计划；任一失败都不能DONE。数据库不可用导致状态不能写回时，调度框架记录异常、后续轮询重试，原租约过期可接管；长期数据库故障运维未验收。

日志仅记录任务/事实标识、次数、HTTP状态或异常类型；last_error仅存HTTP_502/异常类名/ATTEMPTS_EXHAUSTED，不写远端正文、密码、JWT或内部密钥。诊断线索不能替代生产监控与原始堆栈。

### Profile与推荐计划

[ProfileSnapshotService](../../profile-service/src/main/java/com/rentwise/profilesvc/ProfileSnapshotService.java)在画像写入前用checkpoint行upsert及PESSIMISTIC_WRITE锁定用户，覆盖首次创建；五主题、last_answer_id（字段名保留，语义为revision）及row_version同事务更新。旧/相同revision拒绝覆写，返回当前画像200；不返回409，也不重新解释同版本不同内容。revision来自可信内部事实快照，算法不变。

ProfileView与公开UserProfileResponse新增snapshotVersion。独立GET以REPEATABLE_READ读取五主题和checkpoint；Learning远程模式验证用户、五主题及版本，GET要求正版本，POST要求ack不小于所发版本，缺失/陈旧ack返回502。**升级全部Profile实例后再启动新Learning**；旧Profile缺字段会被拒绝，不允许混合版本池。本地非远程模式构造器仍兼容，但不证明远程契约。

[TrainingPlanRepository](../../learning-service/src/main/java/com/rentwise/plan/repository/TrainingPlanRepository.java)以现有user_id唯一键做原子upsert，新增profile_revision，只接受不低于已保存版本的计划，防止首次创建竞争和旧版本覆写。难度/薄弱主题规则不变。并发期间响应的画像和后续计划可能前进，不承诺跨服务线性一致的瞬时响应；持久化版本不回退。

## API兼容与前端影响

路径、请求字段、JWT、内部密钥、答案判定和Backend 02重放约束不变，见[API入口](api-v0.4.md)。

- 诊断/测评成功保留原字段，新增syncStatus=SYNCED。
- 提交前400/404/409沿用原错误体，不标事实已提交。完成后Profile异常保留502/504；计划等派生状态异常503，仍是非2xx：

```json
{"success":false,"data":{"factsCommitted":true,"syncStatus":"PENDING","recoveryAction":"REPLAY_SAME_REQUEST_OR_RECOVER_OUTBOX"},"message":"Answers are saved; profile or recommendation recovery is pending. Retry the same completion request."}
```

- 训练保留200及SYNCED/PENDING、feedback、requestId；提交后画像/计划失败PENDING，不返回虚构mastery或nextTraining。
- 同一合法finish/requestId可重放恢复，不追加事实、revision或第二份完成Outbox；异载荷和历史输入未知仍409。Worker耗尽后合法请求仍可恢复派生状态，但原FAILED记录保留供人工处理。
- Backend 03 交付时诊断、测评页面沿用通用错误提示。后续前端专项已接入下述恢复提示，人工体验待验。
- 未诊断/部分画像缺失仍共用404。GET成功不表示历史任务全部DONE。

### 诊断与测评的完成结果提示（2026-12-06）

实现基于 `6147a83`。两页在成功响应的会话 ID 与本次一致且 `syncStatus=SYNCED` 时展示原有完成结果并写入个人空间回执。502、503、504 的错误信封须同时包含 `success=false`、`factsCommitted=true`、`syncStatus=PENDING` 和上述 `recoveryAction`，页面才显示“答案已保存，结果正在同步。”

断网、超时或缺少提交确认的服务错误显示“暂时无法确认提交结果”。若前次响应已确认保存，本次网络中断时仍保留已保存提示。冲突和校验错误显示 HTTP 状态及服务端原因，401 沿用登录返回流程。

“再次确认结果”复用原完成请求。诊断只重放同会话的无请求体 POST；测评保留首次提交的会话、五个答案及顺序，并锁定选项和上一题。同一时间只允许一次完成请求。页面仅在用户点击时确认，成功后进入原结果页。恢复上下文位于当前组件内存，刷新、离开页面或退出登录后结束。

定向浏览器夹具覆盖诊断和测评的首次成功、明确待同步、连接中断、无确认信封的 5xx、同载荷重放、连续点击及 409，并检查 400 和 401。测试比对实际发出的 POST 路径和原始请求体。Edge 桌面 1440×900、手机模拟视口 390×844 通过，既有训练 PENDING 夹具、TypeScript 和生产构建通过。本次未对真实账户执行新提交或故障注入，真实后端依据见本规格既有验收记录。复跑时将 `FRONTEND_URL` 指向本地前端，可设置 `PLAYWRIGHT_MODULE` 及 `UI_SCREENSHOT_DIR`，执行 [完成提示回归](../../frontend/tests/completion-feedback.mjs) 和[学习体验回归](../../frontend/tests/learning-experience.mjs)。

## V003迁移、预检、备份与恢复

脚本：[预检](../../sql/migrations/V003__preflight.sql)、[DDL](../../sql/migrations/V003__failure_recovery.sql)、[人工重入队](../../sql/migrations/V003__requeue_failed.sql)。MySQL 8手工维护窗口，无启动自动迁移。仅允许rentwise_training_v04或rentwise_backend03_*隔离库，要求history V002。Profile无DDL。

新增Outbox lease_token VARCHAR(36) NULL、lease_until DATETIME(6) NULL及(status,lease_until)索引；training_plan.profile_revision BIGINT NOT NULL DEFAULT 0；history version=3。旧计划0表示尚未按新版本刷新，不回填虚构画像版本。原事实、会话、revision及未知输入状态不变。

以下为维护窗口操作规程。本机 2026-12-01 的实际执行记录见下文。

1. 人工确认停止全部旧Learning写者/Worker，检查Nacos/端口、数据库进程及information_schema.innodb_trx；不能只凭空事务瞬时观察判安全。停止测试写入后备份。
2. 用本机已有凭据（login-path或进程环境，非明文命令参数）分别mysqldump Learning/Profile，使用--single-transaction --routines --triggers --hex-blob --no-tablespaces --set-gtid-purged=OFF --result-file=<新文件>。单库备份不要加--databases，便于隔离恢复。两库备份期间无写者；记录表结构、逐表计数、revision/checkpoint。
3. 检查退出码、非空文件、完成标记、SHA-256，恢复到新建隔离空库并对照结构/计数/revision/checkpoint；文件存在或有hash不等于恢复成功。保留旧V002备份。
4. 目标连接执行预检：database正确、history含2、invalid_outbox=0、duplicate_plan_users=0，记录所有原业务表精确行数与关键字段摘要。首次V003前出现PROCESSING/FAILED/REQUEUED或新字段须先查部分迁移/新版写者；Profile checkpoint高于Learning revision须先停。
5. 独立授权后mysql批处理执行DDL，不加--force，错误立即停。核验history3唯一、三列/索引定义、原业务列/计数不变、旧计划revision0、原任务租约为空。DDL不具备整体事务性；失败记录已执行DDL/辅助过程，不盲目重跑。
6. 回退先停新写者并保留迁移后证据，优先前向修复。不直接运行旧Worker处理PROCESSING/FAILED，不自动删新列或覆盖新事实。若必须恢复，人工确认两库一致时点及新增事实处置，在隔离恢复成功后安排维护窗口；Profile checkpoint不能高于恢复后Learning revision。

FAILED恢复：排除服务/权限/数据/部署原因，备份审查一个任务；同连接显式SET @failed_job_id=<核实ID>后执行重入队脚本。同事务锁旧FAILED、新建PENDING、旧行置REQUEUED；SQL异常ROLLBACK/RESIGNAL，重复调用不重复入队。失败后辅助过程可能残留，检查后处理，不用--force继续。没有公共重试管理接口或批量清空失败记录。

## 本轮验证结果

测试URL有rentwise_backend03_*白名单，MySQL测试以ddl-auto=validate运行，隔离库只复制结构及案例夹具，不复制账号/真实答题。测试用户为合成标识，不是HTTP注册账号。

| 层次 | 结果 | 不得扩大为 |
| --- | --- | --- |
| Profile红灯→修复 | 3项隔离MySQL通过：已有/首次checkpoint并发、同/旧版本不回退 | 历史500已精确归因或新多Profile HTTP实测 |
| Learning受影响回归 | 87项：86通过、1跳过、0失败/错误，含11项隔离MySQL恢复 | 87项均真实MySQL；跳过为原Backend02仅InnoDB用例在H2下跳过 |
| 新增TCP中断定向补验 | 1项通过：夹具主动断连→502；10条事实保留，恢复后计划1条、Outbox DONE | 实际Profile进程停机/恢复 |
| HTTP慢响应/500 | 真RestClient连blocking Socket夹具；150ms对400ms延迟→504，恢复/重放通过 | 真实Profile性能或生产超时预算 |
| 双Worker/租约 | 两Worker对象/独立DB事务只领取投递一次；旧令牌完成/失败拒绝；退避/5次上限/末次崩溃FAILED通过 | 两个完整Learning服务已部署验收 |
| 进程重启 | 子JVM提交领取后Runtime.halt(23)，新JVM在1秒租约后接管，DB attempts2/DONE | 完整Spring Boot/Nacos重启恢复 |
| 计划恢复 | 注入计划失败不DONE，下次恢复计划；版本不回退/并发首次唯一通过 | 推荐算法发生变化 |
| API/ack | MockMvc提交前/后状态、远端缺失/旧ack拒绝、训练requestId兼容通过 | 前端已人工验收PENDING提示 |
| V003/重入队 | 隔离MySQL首次/重复保留原列hash；缺V002拒绝；注入INSERT失败回滚保留旧FAILED；恢复只新建一任务 | 业务库迁移/备份恢复已通过 |

主要测试：[FailureRecoveryIntegrationTest](../../learning-service/src/test/java/com/rentwise/integration/FailureRecoveryIntegrationTest.java)、[RecoveryProcessProbe](../../learning-service/src/test/java/com/rentwise/integration/RecoveryProcessProbe.java)、[RecoveryResponseContractTest](../../learning-service/src/test/java/com/rentwise/integration/RecoveryResponseContractTest.java)、[ProfileConcurrencyIntegrationTest](../../profile-service/src/test/java/com/rentwise/profilesvc/ProfileConcurrencyIntegrationTest.java)。未设置隔离URL时MySQL专项跳过，不能计通过。

重复验证用新隔离库：导入V002结构（含history及案例夹具），记录真实来源后执行V003；Profile导入结构，不复制用户数据。设置BACKEND03_LEARNING_DB_URL、BACKEND03_PROFILE_DB_URL（jdbc:mysql://127.0.0.1:3306/rentwise_backend03_<独立名称>）和当前进程DB_USERNAME/DB_PASSWORD，运行 `mvn -o -pl learning-service,profile-service test`。不可替换为业务库URL；阅读报告不需要清库或重跑。

## 证据与产物

外层 `04_版本交付/Backend-03/2026-12-01/`（不纳入Git）：historical-accesslog.json、原Worker红灯源码、migration-validation.json、test-evidence-summary.json、最终交付校验摘要。隔离库rentwise_backend03_profile_20261201_run1、rentwise_backend03_learning_20261201_run1/run2、rentwise_backend03_migration_20261201均保留。

红灯/纠错/绿灯/打包日志在外层 `05_临时文件/backend03-*.log`。完整回归Learning87/Profile3无测试失败；原目录Profile打包在JAR→JAR.original重命名失败，classifier参数尝试未生效。未为此停进程/删产物，改用只复制POM/src的独立目录打包（跳过已通过测试）。可执行JAR在外层 `05_临时文件/backend03-package-20261201/{learning-service,profile-service}/target/`，版本0.4.0-SNAPSHOT；使用前核对最终交付摘要hash/构建结果。原target不作为本轮部署产物。

本轮交付检查：39个文件均为Learning/Profile实现、定向测试、V003脚本及必要文档；无前端/Gateway/Content/认证逻辑变更。211个内部链接及锚点有效，Git差异检查无空白错误/冲突标记；对变更文件扫描当前环境已知秘密值、JWT及私钥模式未发现泄漏，测试假密钥均明确仅供夹具。独立审查指出的重入队INSERT失败回滚及缺失/旧ack接受问题均已修复并补验；这不等于生产安全审计。

## 本机 V003 业务库迁移记录

2026-12-01 11:13（UTC+8），在 e21a5dd 的 SQL 基线上仅向 rentwise_training_v04 执行一次 V003，mysql 批处理成功退出。执行前检查 JVM、监听、Nacos 默认组及 Backend 01/03 组，未见旧 Learning 或 Profile 实例。两库没有其他应用连接或活动事务。两份备份的 SHA-256、长度和完成标记与准备报告相符。复核两库及隔离恢复副本的结构、表数据校验值和逐表行数后执行迁移。预检仅有 history 2，35 条 Outbox 全部 DONE，非法任务及重复计划用户均为 0。

| 核验 | 实际结果 |
| --- | --- |
| 迁移历史 | 原 version 2 记录保留，新增唯一 version 3，迁移辅助过程已移除 |
| Outbox | lease_token VARCHAR(36) NULL、lease_until DATETIME(6) NULL；非唯一索引 idx_profile_sync_lease 按 status、lease_until 排列；35 条 DONE 的两个租约字段均为 NULL |
| 计划 | profile_revision BIGINT NOT NULL DEFAULT 0，12 条旧计划全部为 0 |
| 旧列和索引 | 与迁移前恢复库相比，72 个原列定义及 26 条原索引字段记录一致 |
| 原数据 | Learning 10 张业务表逐表行数和原列数据 SHA-256 均一致。186 条答案、24 个会话、13 条 revision 保留。历史表单独核对 version 2 的原列记录 |
| Profile | 两张表的结构、逐表 checksum 和原列摘要一致。12 条 checkpoint、65 条 mastery 保留。checkpoint 无孤立、无超前，2 条等于 revision、10 条落后 |

添加列后，整表物理 checksum 不适于直接比较新旧表。此次以原列的二进制值编码（保留 NULL）计算逐行 SHA-256，再对排序后的全部行摘要计算逐表 SHA-256。完整前后摘要、备份哈希、迁移 SQL 哈希及核验结果见外层 `04_版本交付/Backend-03/2026-12-01/V003-business-migration.json`。该窗口未执行 FAILED 重入队或启动服务。

## 五实例第一轮真实验收（2026-12-01）

人工启动后，逐端口读取监听 PID 与 java -jar 路径，对照 V003 迁移记录中的 SHA-256。Gateway 8280（PID 10644）、Learning 8282/8287（40168/15060）、Profile 8283/8286（39212/10396）的产物全部匹配，Nacos 的 RENTWISE_BACKEND03 组内这五个端点均 healthy/enabled。业务库 history 为 2、3，三列类型、默认值、可空性及 (status, lease_until) 非唯一索引均与 V003 一致。

17:18:13–17:18:33（UTC+8），仅使用本轮新注册的专用账号 userId=18。35 次业务及内部 HTTP 请求中，34 次返回 200，1 次为未诊断画像的预期 404。41 项记录的断言通过。第一次准备认证上下文时 PowerShell 安全模块加载失败，发生在任何 HTTP 业务请求和注册之前；改用 Windows 原生 CurrentUser DPAPI 后继续。脱敏证据保留在外层 04_版本交付/Backend-03/2026-12-01/live-round1/ 的 instances.json、acceptance.json 与 pre-http-context-attempt.json。

| 真实场景 | HTTP 与数据库证据 |
| --- | --- |
| Gateway 正常闭环 | 注册、登录、身份确认后诊断 10 题，训练提交 1 题并返回反馈及下一题，再提交五题测评。会话 25、26 均 FINISHED。各阶段事实数、Learning revision、Profile checkpoint 和计划版本依次为 10、11、16。三个阶段的公开画像均逐主题匹配 Profile 库。 |
| 双 Learning 测评首次完成 | 会话 27 发起前为 STARTED，答案 0 条、指纹 NULL。两条 TCP 连接直达 8282、8287，屏障同时释放，五个答案相同、列表顺序相反。客户端请求时间重叠 331.96 ms，两端均为 200/SYNCED，响应画像版本 21。会话 FINISHED，指纹匹配规范化请求，只新增 5 条答案及 1 条 Outbox。无重复题目组。 |
| 双 Profile 同版本重送 | 从真实 Learning 取得版本 21，在 8283、8286 同时 POST，客户端时间重叠 18.30 ms，均返回当前五主题及版本 21。 |
| 双 Profile 旧版本与当前版本并发 | 使用竞争前实际取得的版本 16 和竞争后版本 21，分别直达 8283、8286，重叠 12.13 ms。两端均返回 200 及当前画像。两轮重送前后，五主题整行摘要、checkpoint=21 和 row_version=4 均相同。客户端时间区间不能量化数据库锁等待。 |

**故障恢复基准**：诊断 10、训练 1、测评 10，共 21 条事实；三个会话均 FINISHED。revision、checkpoint、plan.profile_revision 均为 21。计划为 REPAIR_RESPONSIBILITY / EASY；新任务前观察到的下一题 caseId=5。Outbox 36–39 全部 DONE，租约字段均为空，领取次数为 1/0/1/1。数据库原始行摘要与公开五主题已写入 acceptance.json。专用账号登录凭据临时由当前 Windows 用户的 DPAPI 保护，仅用于下一轮复用，未保存 JWT；补验结束后清理临时认证上下文，保留数据库记录。

历史 Backend 02 的单次 502 仍缺少当时的异常堆栈。本轮同场景未出现 502。真实断连、慢响应、租约接管、FAILED 重入队及恢复后核对仍待验。下一轮人工仅需先在 **8283、8286 对应的 Profile 终端**按 Ctrl+C，保留 Gateway、两台 Learning、MySQL 和 Nacos。收到停机确认后对同账号执行受控提交，待保存故障状态后再按原命令恢复两个 Profile。

## 双 Profile 停止期间的真实受控提交（2026-12-01）

2026-12-01 17:21:55（UTC+8），人工停止 8283/8286 后，RENTWISE_BACKEND03 中 Profile 注册数为 0，Gateway 8280 和两台 Learning 均健康。通过 Gateway 重新登录并核对专用账号 18，写入前其事实、画像及计划与首轮基准一致。

| 观测 | 结果 |
| --- | --- |
| 读取画像 | GET /api/profile/me 返回 502 |
| 训练提交 | POST /api/training/answers 返回 200，syncStatus=PENDING，有答案 208（caseId=5）与反馈，updatedMastery、nextTraining 均为 null |
| 本地事实和派生结果 | 训练事实从 1 增至 2，共 22 条；Learning revision 从 21 增至 22。Profile checkpoint 仍为 21（row_version=4），五主题整行摘要及推荐计划保持基准值，plan.profile_revision=21 |
| Worker | 原任务 36–39 仍为 DONE。新增任务 40，观察到第 1 次领取后返回 PENDING，last_error=HTTP_502，并已设置下次执行时间 |

证据为外层同目录 live-round1/profile-down.json，含原始测试 requestId、HTTP 状态和按用户限定的数据库摘要，可用于恢复后同请求重放。本次仅验证服务缺失期间的持久化和重试。人工恢复两个 Profile 后，先观察任务 40 的实际状态，再核对五主题和计划是否追至 revision 22；若次数耗尽进入 FAILED，须保留该状态并单独核验受控恢复。

### 重试耗尽与恢复启动受阻

2026-12-01 17:24:59（UTC+8）恢复前只读查询显示，账号 18 的任务 40 已在 17:23:13 进入 FAILED，attempts=5，last_error=HTTP_502。答案数与 Learning revision 均为 22，Profile checkpoint 与计划版本仍为 21。自动重试已耗尽，后续需分别记录受控重入队、派生结果追平及原 requestId 重放。此时尚未重入队或重放。

同组 Gateway 8280、Learning 8282/8287 均健康。按原配置用授权的本机 PowerShell 启动 Profile 8283（PID 39068），数据库连接池初始化后 Tomcat 报 Unable to establish loopback connection / Invalid argument: connect，进程以 1 退出。按验收约定停止启动尝试，8286 待人工恢复。结构化脱敏证据位于外层 live-round1/profile-restore-1724/status.json。临时认证上下文仍用于同账号后续补验。隔离服务上的双 Worker 进程中断、租约接管及受控慢响应尚未在本轮执行。

### Profile 恢复后的真实核验与隔离环境交接

17:29，人工恢复 8283、8286 后，先检查五个健康端点与账号 18 的数据库状态。任务 40 仍为 FAILED（5 次，HTTP_502），Learning revision 为 22，checkpoint 和计划版本均为 21。此时尚未重放训练请求。审查并保存任务 40 的失败行后，在学习库按维护脚本只重入队该任务。原行变为 REQUEUED，保留次数和错误。新任务 41 由 Worker 领取 1 次后 DONE。

重放前读到 checkpoint=22、row_version=5、plan.profile_revision=22，五主题公开画像逐项匹配 Profile 库。通过 Gateway 重放先前完全相同的训练正文和 requestId，返回 200/SYNCED、原答案 208 及下一题。前后均为 22 条事实、revision 22，checkpoint、画像、计划内容及 Outbox 记录一致。任务 40 自动恢复未发生；这些结果分别验证了有界失败、显式重入队后的 Worker 恢复和请求重放。live-round1/profile-restored.json 保存相关时序与逐项断言。五个原实例最终均 healthy/enabled，匿名保护路由及 Profile 探测均可达；临时 DPAPI 文件已删除，见 live-round1/restored-final-health.json。

隔离整服务补验使用单独的 rentwise_backend03_fault_learning_20261201_1730 和 rentwise_backend03_fault_profile_20261201_1730。仅复制结构及 V002/V003 元数据；不复制业务账号。外层 fault-lab-1730/schema-ready.json 记录准备结果。独立 Profile 8383 首次启动时连接池已初始化，随后出现 Tomcat loopback IOException / Invalid argument: connect，PID 42872 以 1 退出，详见该目录 exit-8383-*.json。两个隔离 Learning 尚未启动。整服务双 Worker 竞争、在领取期间中断进程、过期接管及真实受控慢响应仍待实测；之前的隔离 MySQL 或子 JVM 测试保留其原证据范围。

本机人工接续只需从外层项目目录执行 `& '.\05_临时文件\Start-Backend03FaultLab.ps1'`。该脚本核对独立 JAR 哈希、绑定 8383/8382/8387 的回环地址、显式指定隔离库和 validate，关闭 Nacos 注册，按顺序验证端口并记录 PID。原验收组继续运行。

## 历史人工启动与补验步骤

1. 本机业务库 V003 维护窗口已完成。Java NIO loopback在执行环境失败；以blocking Socket夹具验证HTTP边界，2026-12-01 下午由人工启动五实例，正常链路已实测。
2. 本机补验使用 Nacos 本地 public 命名空间和独立组 RENTWISE_BACKEND03。以下命令面向 Windows PowerShell。五个前台实例各用一个终端，在每个终端先执行公共部分，并继承原测试环境已有的数据库、JWT 和内部密钥凭据。

```powershell
# 从 RentWise 仓库根目录执行，切到当时存放独立构建的外层资料目录。
Set-Location -LiteralPath (Resolve-Path ../..)
$java = (Get-Command java -CommandType Application -ErrorAction Stop).Source  # JDK 17
$build = '05_临时文件/backend03-package-20261201'
$profileJar = "$build/profile-service/target/profile-service-0.4.0-SNAPSHOT.jar"
$learningJar = "$build/learning-service/target/learning-service-0.4.0-SNAPSHOT.jar"
$gatewayJar = '项目实施/RentWise/gateway-service/target/gateway-service-0.4.0-SNAPSHOT.jar'
$discovery = @('--server.address=127.0.0.1', '--spring.cloud.nacos.discovery.enabled=true', '--spring.cloud.nacos.discovery.server-addr=127.0.0.1:8848', '--spring.cloud.nacos.discovery.namespace=', '--spring.cloud.nacos.discovery.group=RENTWISE_BACKEND03', '--spring.cloud.nacos.discovery.ip=127.0.0.1')
$dbOptions = '?useUnicode=true&characterEncoding=UTF-8&serverTimezone=Asia/Shanghai&allowPublicKeyRetrieval=true&useSSL=false'
$env:PROFILE_DB_URL = 'jdbc:mysql://127.0.0.1:3306/rentwise_profile_v04' + $dbOptions
$env:DB_URL = 'jdbc:mysql://127.0.0.1:3306/rentwise_training_v04' + $dbOptions
$learnOptions = @('--rentwise.profile.remote-enabled=true', '--rentwise.profile.mode=discovery', '--rentwise.profile.service-id=profile-service', '--rentwise.profile.worker-enabled=true', '--spring.jpa.hibernate.ddl-auto=validate')
```

每个终端仅执行对应实例的一行。先启动两个 Profile，待 Nacos 同组 profile-service 的 8283/8286 均 healthy 后启动两个 Learning，待 training-service 的 8282/8287 均 healthy 后启动 Gateway。Gateway 使用已核对启动清单与路由配置的现有 JAR。业务联调入口为本机 8280。

```powershell
& $java -jar $profileJar @discovery --server.port=8283 --spring.jpa.hibernate.ddl-auto=validate
& $java -jar $profileJar @discovery --server.port=8286 --spring.jpa.hibernate.ddl-auto=validate
& $java -jar $learningJar @discovery @learnOptions --server.port=8282
& $java -jar $learningJar @discovery @learnOptions --server.port=8287
& $java -jar $gatewayJar @discovery --server.port=8280
```

3. 新专用账号诊断后记录revision/画像/计划，直连两Learning首次完成，核对事实、指纹、Outbox/checkpoint；不能只验FINISHED重放，保留失败响应和脱敏异常类型。
4. 人工断开/恢复隔离组Profile并注入受控慢响应，确认事实先提交、502/504/PENDING不假成功；恢复后五主题/计划跟上revision，同会话/requestId重放不增事实。没有真实慢响应环境则继续列未验。
5. 人工在PROCESSING时中止一个隔离测试Learning，等租约到期确认另一实例恢复；检查FAILED/受控重入队及旧领取者迟到更新，逐项比对答案、会话、revision、checkpoint、plan.profile_revision、Outbox，不删测试行。

当时待验的整服务慢响应、进程中断及接管结果见下节。

## 本地阶段验收完成（2026-12-01）

**核心退出条件已满足。** 在独立 MySQL、两台完整 Learning JVM（8382/8387）和一台完整 Profile JVM（8383）上，一次诊断完成请求产生一条 Outbox。解除故障后，存活的 Worker 在原任务上完成恢复，全程未人工重入队、修改租约或重放完成请求。独立服务采用 fixed 模式，轮询 1 秒、租约 30 秒、读取超时 5 秒。正常五实例组的 discovery 运行证据见前文。

| 同一任务的时间线 | 观测 |
| --- | --- |
| 受控慢响应 | 对隔离 Profile 的 checkpoint 表持锁，真实服务同步受阻。诊断完成请求在 5225 ms 后返回 HTTP 504，data 中 factsCommitted=true、syncStatus=PENDING。隔离会话 42 对应 10 条答案。 |
| 两个 Worker 下的领取与中断 | 任务 75 第一次领取失败后退避为 PENDING，错误 HTTP_504。第二次领取时状态为 PROCESSING、租约有效。两个 JVM 的线程栈中仅 8382 的调度线程正在执行该同步。17:43:11 中断已核实的持有者 PID 11432，此时租约剩余约 29.7 秒。进程退出并释放隔离库阻塞后，仍观测到同一次有效领取。 |
| 过期接管与完成 | 8387（PID 10296）的 Worker 日志记录同一任务 attempt=3、completed=true。DONE 的数据库时间在第二次领取的租约到期后约 1.36 秒。这个间隔是完成时间差，未单独测量接管耗时。 |
| 最终一致 | 仍只有一条 Outbox，状态 DONE，令牌和到期时间均为空。仍为 10 条事实，Learning revision、Profile checkpoint、plan.profile_revision 及公开画像版本均为 10。通过存活实例读取的五主题逐项匹配 Profile 库。 |

外层 `04_版本交付/Backend-03/2026-12-01/fault-lab-1730/` 的 `automatic-recovery.json` 保存 HTTP 状态、任务状态、租约时序和最终数据库读数，`cleanup.json` 保存两台 Worker 的脱敏事件与健康复核。隔离账号的自增 ID 恰为 18，与业务库账号 18 属于不同数据库。业务库任务 40 曾耗尽重试，须通过受控重入队产生任务 41 才追平至版本 22；这次自动恢复的证据对应隔离库任务 75。

8382 在实验中退出，8383 和 8387 已在身份核验后停止，三个隔离端口均无监听。隔离账号凭据只在已退出的验收进程内使用；业务账号 18 的临时 DPAPI 文件已复核不存在。保留数据与脱敏证据。RENTWISE_BACKEND03 中的 Gateway 8280、Learning 8282/8287、Profile 8283/8286 全部 healthy/enabled，并通过匿名 HTTP 基础探测。

Backend Final 接收历史单次 502 缺少原始堆栈、生产容量及告警、长期故障运维、部分画像与未初始化共用 404、前端同步提示人工验收等非阻塞项。生产发布继续按既有 Roadmap 独立验收。

[Backend 01](backend-01-service-discovery.md) · [Backend 02](backend-02-business-consistency.md) · [架构](../architecture/current/v0.4.md) · [导航](../README.md)
