# Backend 03：最终一致性与故障恢复

> Version: 1.0（本地实现与隔离验证交付）
> Status: Implemented
> Implementation: Partial（隔离验证通过；现有库迁移、新版完整服务联调及生产待验）
> Baseline: feat/backend-03-failure-recovery，继承8c47f67（PR #23 / Backend 02）
> Owner: 项目负责人（维护窗口和人工补验负责人待确认）
> Updated: 2026-12-01
> Source: 用户本轮授权、Backend 01/02规格、历史访问日志、当前源码与隔离MySQL/HTTP夹具证据

## 范围和交付边界

保留四模块、JWT/内部密钥、Backend 01 fixed/discovery超时契约及Backend 02用户级revision和本地事务。只使用现有MySQL与HTTP，不新增服务、中间件、前端功能，不实施Backend 04。产品优先级只在[Roadmap](../product/roadmap.md)维护。

已实现有领取隔离的Outbox恢复、Profile并发同步、推荐计划恢复和明确的提交后失败状态。**未执行现有业务库V003，未启停用户服务，未把HTTP夹具写成新版完整服务联调。** 隔离测试记录保留，不清理历史账号或数据。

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
- 前端可忽略新增字段，非2xx仍走现有错误提示，不会把空画像当成功。本轮无专用“同步中”UI，不重构前端；新提示的人工体验待验。
- 未诊断/部分画像缺失仍共用404。GET成功不表示历史任务全部DONE。

## V003迁移、预检、备份与恢复

脚本：[预检](../../sql/migrations/V003__preflight.sql)、[DDL](../../sql/migrations/V003__failure_recovery.sql)、[人工重入队](../../sql/migrations/V003__requeue_failed.sql)。MySQL 8手工维护窗口，无启动自动迁移。仅允许rentwise_training_v04或rentwise_backend03_*隔离库，要求history V002。Profile无DDL。

新增Outbox lease_token VARCHAR(36) NULL、lease_until DATETIME(6) NULL及(status,lease_until)索引；training_plan.profile_revision BIGINT NOT NULL DEFAULT 0；history version=3。旧计划0表示尚未按新版本刷新，不回填虚构画像版本。原事实、会话、revision及未知输入状态不变。

**现有库未执行V003，未为V003重新备份，不具备自动切换许可。** 操作步骤：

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

## 最少人工补验与未关闭事项

1. 先准备独立数据库/服务环境，再安排现有库V003维护窗口；未经新授权不执行现有库DDL。本轮未启停原服务。Java NIO loopback在执行环境失败；以blocking Socket夹具验证HTTP边界，新版完整Tomcat/Nacos/Gateway链路仍待人工启动。
2. 升级全部Profile后再启动两台新Learning，同Backend 01组注册规则/内部密钥/JWT；凭据由本机环境提供，不发聊天或日志。设置SPRING_JPA_HIBERNATE_DDL_AUTO=validate，fixed/discovery沿用已验证配置。独立产物命令（相对外层目录；新端口须先确认未占用）：

```powershell
# 各实例独立终端；DB_URL/PROFILE_DB_URL须指向已确认的库；不在命令中写秘密值。
java -jar '05_临时文件/backend03-package-20261201/profile-service/target/profile-service-0.4.0-SNAPSHOT.jar' --server.port=8283 --spring.jpa.hibernate.ddl-auto=validate
java -jar '05_临时文件/backend03-package-20261201/learning-service/target/learning-service-0.4.0-SNAPSHOT.jar' --server.port=8282 --spring.jpa.hibernate.ddl-auto=validate
# 第二个Learning8287、另一Profile8286；同Nacos隔离组，Gateway用单独端口/组。
```

3. 新专用账号诊断后记录revision/画像/计划，直连两Learning首次完成，核对事实、指纹、Outbox/checkpoint；不能只验FINISHED重放，保留失败响应和脱敏异常类型。
4. 人工断开/恢复隔离组Profile并注入受控慢响应，确认事实先提交、502/504/PENDING不假成功；恢复后五主题/计划跟上revision，同会话/requestId重放不增事实。没有真实慢响应环境则继续列未验。
5. 人工在PROCESSING时中止一个隔离测试Learning，等租约到期确认另一实例恢复；检查FAILED/受控重入队及旧领取者迟到更新，逐项比对答案、会话、revision、checkpoint、plan.profile_revision、Outbox，不删测试行。

剩余：历史502原始堆栈；新版多服务真实部署/慢响应/进程故障；现有库V003预检备份恢复迁移；生产容量、告警及长期故障运维；部分画像缺失共用404；前端同步提示人工验收。未关闭这些事项，不宣称Backend 03全链路/生产验收完成，不提前Backend 04。

[Backend 01](backend-01-service-discovery.md) · [Backend 02](backend-02-business-consistency.md) · [架构](../architecture/current/v0.4.md) · [导航](../README.md)
