# Backend 02：业务正确性与并发控制

> Version: 1.0
> Status: Implemented（本地实现；未部署到现有业务环境）
> Implementation: Partial（H2及隔离MySQL定向验证通过；现有库迁移、真实HTTP和生产待验）
> Baseline: feat/backend-02-business-consistency（基于3a7551b，PR #22已合入Backend 01；本规格随实现提交）
> Owner: 项目负责人（生产迁移操作者待指定）
> Updated: 2026-11-30
> Source: 用户本轮任务、b1fc3dd审计在当前源码中的对应风险、Backend 01规格及本轮复现证据

## 范围与设计

保持公开API、训练requestId机制、Backend 01固定地址/发现/超时契约与Outbox本地事务基础。只处理答案唯一性、会话完成重放及学习事实版本；不实施Backend 03 Worker领取、补偿调度或完整故障恢复，不修改前端或新增依赖。

选择数据库约束加行锁，避免JVM锁在多实例失效，也不靠先查后写保证唯一性。`answer_record(session_id,case_id)`唯一；TRAINING的session_id仍为NULL，保持多次合法训练。会话写入/完成先按所有者锁定会话，STARTED→FINISHED只发生一次。诊断重复答题保留409；诊断finish无载荷，重复完成不追加事实/Outbox。测评finish规范化五道答案（按caseId排序），同载荷重放不追加事实/Outbox，异载荷409；仍返回现有响应结构、当前画像和推荐，不承诺冻结原始HTTP响应。

旧答案未保存用户原始选择，不能靠当前案例答案反推历史请求。新增nullable原始选择列及完成指纹，历史完成测评无可证明载荷时明确409，不伪造指纹；历史读取保留。数据库迁移先检查重复、归属、会话类型和完成数量，冲突时停止，不删记录。

快照已复现最大ID乱序提交风险；采用用户级事实修订号，同用户写事务串行推进，修订与事实同事务提交。快照在独立REPEATABLE_READ只读事务内读取修订及事实，避免版本与数据不一致。迁移从既有最大ID之上建立修订号，兼容Profile的单调版本比较；不重构Profile并发checkpoint或Outbox Worker。

## 执行计划与检查点

- [x] 检查干净分支、契约、实体、事务和现有测试；复用已确认审计风险。
- [x] 现有学习库只读预检：150条答案、19个会话；重复会话题目、归属/来源错误、无效session/source组合、已完成数量异常均0。只说明检查时点，不代替维护窗口再检查。
- [x] 添加并运行失败测试：重复/并发答案、完成重放与冲突、关闭会话、回滚、最大ID乱序。
- [x] 修复TrainingService、会话Repository/Entity、AssessmentPersistenceService；补唯一约束与版本化迁移。
- [x] 修复经复现确认的TrainingSnapshotService版本边界；保持训练幂等与通信契约。
- [x] 定向H2及隔离MySQL验证，记录真实数据库与夹具区别；不启停现有服务。
- [x] 更新API、架构、唯一路线与导航；检查链接/秘密值/Git差异，本地提交。

## 修复前后证据

| 风险 | 修复前实测 | 实现及修复后证据 |
| --- | --- | --- |
| 诊断答案竞争 | 8个并发调用中6个成功写入同session/case；直接Repository写入重复也成功 | 唯一约束兜底，所属会话PESSIMISTIC_WRITE；8调用仅1成功，其余7个409，数据库重复插入被拒绝 |
| 完成状态竞争 | 6个诊断/测评完成调用均返回alreadyFinished=false | 同会话状态、事实、指纹及Outbox在本地事务内；仅1次首次完成、1个Outbox，其余可重放 |
| 测评重放 | 顺序重放也抛Session is not open | 规范化指纹：反转列表仍重放成功；不同输入及并发异载荷409；只保留赢家5条事实 |
| 回滚 | 既有部分非法输入回滚已通过，保留基础机制 | 非法case、错误主题分布、外层回滚均不残留事实/FINISHED/Outbox；修订号也回滚 |
| 最大ID版本 | 双连接先分配低ID并暂不提交，高ID先提交；低ID随后提交，事实数1→2而MAX(id)完全不变 | 新修订号原子递增与事实同事务提交，后一个同用户写者不能越过先持修订锁的事务；回滚不增版本。旧逻辑复现故意绕过新写入口，仅在隔离库执行 |
| 版本与事实视图 | 新增定向屏障覆盖此前未测的读取中提交 | 读完revision暂停，另一事务提交后继续读事实；即使外层READ_COMMITTED，独立RR快照仍完整等于旧版本，下一次读取才同时看到新版本及新事实 |
| 训练兼容 | 保留已有requestId唯一性与冲突机制 | 同requestId重放返回同答案，不重复Outbox/修订；异载荷409；原业务回归通过 |

第一次测试中Outbox表名误写导致2个测试SQL错误，修正测试后再取有效红灯：8项中5失败、1个业务异常（测评重放）、2通过。错误脚本记录保留，不算服务缺陷。上述并发测试用多个独立事务及屏障/有界等待，不靠无限延长超时；阻塞检查的300ms只用于确认后一个事务尚未提交。

### 验证环境与结果

- Learning回归：**70项通过**（原56项含Backend 01通信夹具 + 当时14项Backend 02），0失败/错误/跳过。H2 2.3.232 MySQL兼容模式，不是MySQL或真实远程画像运行。
- 隔离MySQL **8.0.46**：最终**15项一致性测试通过**，包括唯一约束、并发完成/答题、异载荷、回滚、训练兼容、最大ID乱序及快照读取中提交。测试使用真实MySQL连接和Spring事务，Profile远程调用/Worker关闭；Outbox是真实测试库持久化，不是mock。快照屏障仅用spy暂停一个查询，真实查询仍执行。
- V002迁移：现有基线9张表仅复制DDL到独立测试库，无真实用户数据；首次成功、重复执行不变。另用合成重复记录验证SQLSTATE 45000且2条记录仍在、目标列/历史表尚未建立；合成历史max ID=500迁移后revision=501，原始选择仍NULL、原记录保留。
- 审查修正：原预检COMMIT后@@session.transaction_read_only=1；改为START TRANSACTION READ ONLY后为0，避免污染同连接后续迁移。
- 新构建真实Gateway/Nacos/Profile HTTP、现有库升级和生产均**未测试**；不以数据库集成测试替代端到端验收。未启停任何现有服务、未删除测试账号或数据库记录。

H2隔离差异：新增第15项屏障测试在H2 RR出现旧revision=10却包含新插入事实，首次最终打包因此失败（14通过/1失败）。[H2官方文档](https://h2database.com/html/advanced.html#transaction_isolation)说明RR允许幻读，不能代替InnoDB的MVCC保证。该项显式要求BACKEND02_TEST_DB_URL指向隔离MySQL；H2执行时标记跳过，保留其余14项及原失败日志，不放宽MySQL断言、不改变生产代码来迎合H2。最终H2定向执行15项：14通过、1个InnoDB专项明确跳过，0失败/错误。随后原target JAR重命名失败，未启停服务或删除该文件；复制完全相同的POM与Learning源码至外层独立临时目录，使用-DskipTests复用已完成测试，Learning编译/可执行Spring Boot JAR打包成功。原目录重命名原因未进一步断定。

## 数据库迁移与最少人工补验

文件：[只读预检](../../sql/migrations/V002__preflight.sql)、[V002迁移](../../sql/migrations/V002__learning_business_consistency.sql)。这是一份手工版本化增量迁移，`rentwise_schema_history.version=2`记录完成；不新增Flyway依赖，不在启动时自动DDL。Learning默认改为validate；Profile配置不变。Hibernate schema validate本身不证明唯一索引存在，需检查迁移历史与索引。

1. 由操作者安排维护窗口并备份学习库；停止**所有旧Learning写者及其Worker**，不要新旧版本混跑。代理本轮不执行此操作。先核对连接选中`rentwise_training_v04`；执行预检，所有conflicts为0，否则停止并保留记录。跨库checkpoint检查需只读Profile权限，不可访问视为Unverified；必须确认旧checkpoint不超出事实max ID。历史不可验证测评数单列，不推断为坏数据。
2. 在同一目标学习库执行V002（MySQL客户端不使用`--force`忽略错误）。新增`selected_clarify`、`finish_fingerprint`、唯一索引和`learning_fact_revision`；既有用户revision以max ID+1为起点。旧选择和指纹留NULL，不依据当前题库造历史输入。MySQL DDL会隐式提交，脚本不是整笔原子迁移；失败时保留状态，检查错误及已创建对象再续跑。失败可能留下`rentwise_apply_v002`辅助过程，确认后仅删除该辅助过程再重跑文件，不删除业务记录。
3. 核对history版本2、`uk_answer_session_case(session_id,case_id)`唯一性、事实行数不变、既有revision严格大于旧max ID。若库曾被手工清理/修改、Profile checkpoint较大，先人工协调数据，不能直接运行旧二进制回退或删除checkpoint。空库需要先准备既有基线表结构，本脚本不负责全量初始建库。
4. 由人工启动/切换新的Learning，保持Backend 01环境、内部密钥及发现模式，DDL设validate。用一个专用账号走诊断→finish同请求重放→测评同载荷重放/改答案409；核对事实10+5、各完成仅一个Outbox、画像返回五主题。可通过两个Learning实例并发请求同会话，核对诊断重复409、完成重放不增数据。保留注册/登录真实JWT在测试进程，不发聊天或提交Git。
5. 读取内部快照并与Profile同步，确认版本是修订号、重复同步无新写入；验证训练requestId兼容及正常学习闭环。生产网络、故障补偿、Worker竞争和慢响应另行验收，不扩展本轮结论。

本轮只读现有库结果：150条答案、19个会话；冲突计数均0，旧完成测评6个没有可核实原始载荷。预检是时点证据，实际迁移前必须在维护窗口重做。三份隔离测试库均保留：`rentwise_backend02_20261130_2310`、`rentwise_backend02_conflict_20261130`、`rentwise_backend02_seed_20261130`，未清理其测试记录。

可复运行测试：默认`mvn -pl learning-service -Dtest=BusinessConsistencyIntegrationTest test`使用H2（14项执行、1项InnoDB专项明确跳过）。MySQL测试先创建独立、以`rentwise_backend02_`开头的空测试库，仅复制基线DDL并执行V002；在测试进程设置`BACKEND02_TEST_DB_URL=jdbc:mysql://127.0.0.1:3306/<该测试库>?useSSL=false&allowPublicKeyRetrieval=true&serverTimezone=Asia/Shanghai`，复用本机DB_USERNAME/DB_PASSWORD，然后运行同命令。测试校验URL只允许此隔离库前缀，ddl-auto=validate；不得指向现有业务库。测试创建合成会话/事实，应用初始化器只在空案例表中插入演示案例。

## 关键文件与边界

- `TrainingService` / `DiagnosisSessionRepository`：所属会话行锁，数据库唯一答案约束，完成状态及五主题校验；锁只跨本地事务，不跨HTTP。`recordAnswer`的非空session也进入同一状态校验入口，不能绕过已完成状态。
- `AssessmentPersistenceService` / `DiagnosisSession` / `AnswerRecord`：SHA-256规范化完成指纹、原始选择、同载荷重放及历史未知处理。历史已完成测评仍可读取既有画像，但不能证明其请求相同；409不是自动修改历史的授权。
- `LearningFactRevisionService` / `LearningFactRevision` / `TrainingSnapshotService`：原子SQL更新用户级计数，首次行创建与后续递增同样受数据库控制；快照独立RR事务读取。Profile旧字段last_answer_id仅保留名称，API snapshotVersion仍为long。直接手工改删事实不受本协议保护。
- `BusinessConsistencyIntegrationTest`：H2及可切换隔离MySQL测试；两个V002 SQL文件负责预检与迁移。无新服务、中间件、前端、认证、Profile算法或Worker改造。

剩余：既有库尚未迁移、新Learning真实HTTP闭环待验；旧测评未知输入不可自动回填；同用户事实写入会短暂串行，负载/锁等待/生产容量未验收；Profile端checkpoint竞争、Outbox积压恢复/领取/重放调度、完整故障恢复仍属于后续专项。完成接口下游出错仍可返回502/504，持久化阶段已幂等，不宣称所有并发HTTP必然同时成功或冻结历史响应。

## 证据位置

外层`04_版本交付/Backend-02/2026-11-30/`保留预检、`mysql-migration.json`、`migration-guard-evidence.json`、`validation-summary.json`和`delivery-file-check.json`。原始定向红灯、测试脚本纠错、H2隔离失败、MySQL成功、原目录打包失败及独立打包日志保留于`05_临时文件/backend02-*.log`，不纳入Git。独立可执行JAR位于`05_临时文件/backend02-package-20261130/learning-service/target/learning-service-0.4.0-SNAPSHOT.jar`；此构建未启动，不能当作部署通过。原target产物不作为本轮可运行交付，人工补验请使用上述独立JAR。

代码及SQL经独立只读审查；已关闭预检污染连接模式问题。当前20个变更文件均限Learning实现/测试/迁移及必要文档，未改Profile/Gateway/Content实现、前端或Worker。190个内部文档链接/锚点检查通过，Git差异及已知环境秘密值/JWT扫描未发现泄漏；不等同于生产安全审计。


现有库预检保存外层`04_版本交付/Backend-02/2026-11-30/historical-preflight.txt`，只有聚合计数。现有库尚未执行DDL。H2、隔离MySQL、真实HTTP结果分别记录，未运行的项目不标通过。

设计依据：[MySQL 8.0一致性读](https://dev.mysql.com/doc/refman/8.0/en/innodb-consistent-read.html)、[自增分配与锁](https://dev.mysql.com/doc/refman/8.0/en/innodb-auto-increment-handling.html)。自增分配不是提交顺序；REPEATABLE_READ的普通查询读取同一快照，不能把锁定读与旧快照混作最新业务状态。

[Backend 01](backend-01-service-discovery.md) · [API](api-v0.4.md) · [当前架构](../architecture/current/v0.4.md) · [唯一路线](../product/roadmap.md)
