# Backend 02：业务正确性与并发控制

> Version: 1.4（Backend 02本地阶段交付收尾）
> Status: Implemented（本地持久化与并发正确性验收完成；跨服务遗留移交Backend 03）
> Implementation: Verified（仅Backend 02本地持久化与并发正确性范围；不代表全链路、跨服务恢复或生产通过）
> Baseline: feat/backend-02-business-consistency / 2689a4a（实现基线，继承3a7551b及PR #22；本地验收文档单独提交）
> Owner: 项目负责人（生产迁移操作者待指定）
> Updated: 2026-12-01
> Source: 用户Backend 02任务、V002迁移及真实HTTP验收授权、b1fc3dd审计对应源码风险、Backend 01契约、复现/迁移/专用账号实测证据

## 本地阶段交付结论与Backend 03移交（2026-12-01）

用户已确认结束Backend 02本地阶段：答案唯一性、会话状态与完成幂等、用户级事实revision及迁移完整性的验收完成。依据为2689a4a实现、既有H2/隔离MySQL定向证据、V002真实迁移、userId=16单Learning真实闭环和userId=17双Learning首次完成竞争；各自证据边界保持不变。本次收尾仅检查文档与Git，不重跑测试、不访问业务服务或数据库、不启停服务。

**本地持久化正确，不等于所有完成请求的HTTP成功。** 以下交接项仍未解决，纳入Backend 03后续专项输入；本次不新建平行路线、不实施Backend 03：

| 移交项 | 已知证据 | 未确认或后续验收边界 |
| --- | --- | --- |
| Profile同步502 | 2026-12-01 00:07:12前后，userId=17、测评会话23，8182返回200、8187返回502；本地仅5条答案/1个Outbox，错误消息为Profile InternalServerError | 需取得对应Profile脱敏异常堆栈确定根因；不能把500推定为乐观锁、唯一约束或Worker竞争 |
| 跨服务恢复 | 当时本地事务已提交，后续画像200且checkpoint与revision一致 | 不证明失败请求已自动恢复或所有并发顺序均成功；失败后的可重放行为、补偿与一致性边界须专项验证 |
| Outbox后续可靠性 | 基础机制保留；双实例最后观察为DONE2/PENDING1，总量3 | Worker领取、并发调度、积压与完整故障恢复未专项验收；不宣称这些能力完成 |

原始失败保留在外层`04_版本交付/Backend-02/2026-12-01/dual-learning/acceptance.json`及本规格双实例章节；不改写为通过、不以重试覆盖。生产、真实慢响应、容量与锁等待继续待验；六个历史测评未知输入不回填。临时认证信息按既有记录仅存在于已退出测试进程，未落盘；测试账号/事实均保留。本地交付不表示已合并、已发布或Phase 04整体完成。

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
- [x] V002迁移至本机学习库，保留原150条答案/19个会话及六个历史未知测评。
- [x] 人工启动新版Learning后，通过8180完成专用账号真实HTTP与数据库核对；本次只更新验收记录，不提交。
- [x] 双Learning真实HTTP并发答题及首次完成竞争补验；本地持久化符合预期，保留一次下游500→502失败，不标全部HTTP通过。
- [x] 2026-12-01按用户确认结束Backend 02本地阶段；迁移、单/双实例证据保留。
- [ ] 下游Profile并发同步502、未确认根因及跨服务恢复移交Backend 03待办；生产负载另行验收，移交不等于授权实施。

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
- 本地实现交付时（历史）：新构建真实Gateway/Nacos/Profile HTTP、现有库升级和生产均未测试。后续V002迁移、单Learning真实HTTP分别见下方追加验收；旧结论保留其时点，不能覆盖最新状态。代理未启停服务或删除记录。

H2隔离差异：新增第15项屏障测试在H2 RR出现旧revision=10却包含新插入事实，首次最终打包因此失败（14通过/1失败）。[H2官方文档](https://h2database.com/html/advanced.html#transaction_isolation)说明RR允许幻读，不能代替InnoDB的MVCC保证。该项显式要求BACKEND02_TEST_DB_URL指向隔离MySQL；H2执行时标记跳过，保留其余14项及原失败日志，不放宽MySQL断言、不改变生产代码来迎合H2。最终H2定向执行15项：14通过、1个InnoDB专项明确跳过，0失败/错误。随后原target JAR重命名失败，未启停服务或删除该文件；复制完全相同的POM与Learning源码至外层独立临时目录，使用-DskipTests复用已完成测试，Learning编译/可执行Spring Boot JAR打包成功。原目录重命名原因未进一步断定。

## 数据库迁移与最少人工补验

文件：[只读预检](../../sql/migrations/V002__preflight.sql)、[V002迁移](../../sql/migrations/V002__learning_business_consistency.sql)。这是一份手工版本化增量迁移，`rentwise_schema_history.version=2`记录完成；不新增Flyway依赖，不在启动时自动DDL。Learning默认改为validate；Profile配置不变。Hibernate schema validate本身不证明唯一索引存在，需检查迁移历史与索引。

1. 由操作者安排维护窗口并备份学习库；停止**所有旧Learning写者及其Worker**，不要新旧版本混跑。代理本轮不执行此操作。先核对连接选中`rentwise_training_v04`；执行预检，所有conflicts为0，否则停止并保留记录。跨库checkpoint检查需只读Profile权限，不可访问视为Unverified；必须确认旧checkpoint不超出事实max ID。历史不可验证测评数单列，不推断为坏数据。
2. 在同一目标学习库执行V002（MySQL客户端不使用`--force`忽略错误）。新增`selected_clarify`、`finish_fingerprint`、唯一索引和`learning_fact_revision`；既有用户revision以max ID+1为起点。旧选择和指纹留NULL，不依据当前题库造历史输入。MySQL DDL会隐式提交，脚本不是整笔原子迁移；失败时保留状态，检查错误及已创建对象再续跑。失败可能留下`rentwise_apply_v002`辅助过程，确认后仅删除该辅助过程再重跑文件，不删除业务记录。
3. 核对history版本2、`uk_answer_session_case(session_id,case_id)`唯一性、事实行数不变、既有revision严格大于旧max ID。若库曾被手工清理/修改、Profile checkpoint较大，先人工协调数据，不能直接运行旧二进制回退或删除checkpoint。空库需要先准备既有基线表结构，本脚本不负责全量初始建库。
4. 由人工启动/切换新的Learning，保持Backend 01环境、内部密钥及发现模式，DDL设validate。用一个专用账号走诊断→finish同请求重放→测评同载荷重放/改答案409；核对事实10+5、各完成仅一个Outbox、画像返回五主题。可通过两个Learning实例并发请求同会话，核对诊断重复409、完成重放不增数据。保留注册/登录真实JWT在测试进程，不发聊天或提交Git。
5. 读取内部快照并与Profile同步，确认版本是修订号、重复同步无新写入；验证训练requestId兼容及正常学习闭环。生产网络、故障补偿、Worker竞争和慢响应另行验收，不扩展本轮结论。

迁移前准备阶段只读结果（历史保留）：150条答案、19个会话；冲突计数均0，旧完成测评6个没有可核实原始载荷。预检是时点证据，实际迁移前必须在维护窗口重做。三份隔离测试库均保留：`rentwise_backend02_20261130_2310`、`rentwise_backend02_conflict_20261130`、`rentwise_backend02_seed_20261130`，未清理其测试记录。

可复运行测试：默认`mvn -pl learning-service -Dtest=BusinessConsistencyIntegrationTest test`使用H2（14项执行、1项InnoDB专项明确跳过）。MySQL测试先创建独立、以`rentwise_backend02_`开头的空测试库，仅复制基线DDL并执行V002；在测试进程设置`BACKEND02_TEST_DB_URL=jdbc:mysql://127.0.0.1:3306/<该测试库>?useSSL=false&allowPublicKeyRetrieval=true&serverTimezone=Asia/Shanghai`，复用本机DB_USERNAME/DB_PASSWORD，然后运行同命令。测试校验URL只允许此隔离库前缀，ddl-auto=validate；不得指向现有业务库。测试创建合成会话/事实，应用初始化器只在空案例表中插入演示案例。

## 关键文件与边界

- `TrainingService` / `DiagnosisSessionRepository`：所属会话行锁，数据库唯一答案约束，完成状态及五主题校验；锁只跨本地事务，不跨HTTP。`recordAnswer`的非空session也进入同一状态校验入口，不能绕过已完成状态。
- `AssessmentPersistenceService` / `DiagnosisSession` / `AnswerRecord`：SHA-256规范化完成指纹、原始选择、同载荷重放及历史未知处理。历史已完成测评仍可读取既有画像，但不能证明其请求相同；409不是自动修改历史的授权。
- `LearningFactRevisionService` / `LearningFactRevision` / `TrainingSnapshotService`：原子SQL更新用户级计数，首次行创建与后续递增同样受数据库控制；快照独立RR事务读取。Profile旧字段last_answer_id仅保留名称，API snapshotVersion仍为long。直接手工改删事实不受本协议保护。
- `BusinessConsistencyIntegrationTest`：H2及可切换隔离MySQL测试；两个V002 SQL文件负责预检与迁移。无新服务、中间件、前端、认证、Profile算法或Worker改造。

剩余：V002、单Learning真实闭环及双Learning本地持久化已验证；双实例同载荷首次测评完成出现一次Profile InternalServerError映射502，具体服务端原因待异常堆栈确认。旧测评未知输入不可自动回填；同用户事实写入会短暂串行，负载/锁等待/生产容量未验收；Profile端checkpoint竞争、Outbox积压恢复/领取/重放调度、完整故障恢复仍属于后续专项。完成接口下游出错仍可返回502/504，持久化阶段已幂等，不宣称所有并发HTTP必然同时成功或冻结历史响应。

## V002真实学习库迁移验收（2026-11-30）

本次用户明确授权仅对`127.0.0.1:3306/rentwise_training_v04`执行V002；代码基线为2689a4a。迁移前再次确认Learning进程/8082与8182监听均为0，无未分类Java进程；目标库其他连接/活动语句及其他未完成InnoDB事务均0。备份大小70,775字节及SHA-256重新核验一致，预检所有冲突为0，150条答案/19个会话与备份一致。

**2026-11-30 23:40:24（UTC+8）执行一次V002，mysql退出码0，返回V002 applied；23:40:25完成核验。** 客户端未使用--force，并显式禁用忽略错误；未重试、未恢复备份。只在目标学习库新增字段、唯一索引、修订表及迁移历史，辅助过程成功移除；Profile仅只读核验。

| 检查 | 真实结果 |
| --- | --- |
| schema history | version=2恰好1条，记录执行时间 |
| 新增字段 | answer_record.selected_clarify为可空bit(1)；diagnosis_session.finish_fingerprint为可空varchar(64) |
| 唯一索引 | uk_answer_session_case：session_id→case_id，NON_UNIQUE=0 |
| 修订初始化 | 11位有事实用户对应11条revision；缺失0、不严格大于旧MAX(id)为0；全部revision=旧MAX(id)+1 |
| Profile边界 | revision未高于checkpoint的用户数0；Profile checkpoint原列数据哈希未变化 |
| 旧输入未知 | 六个FINISHED测评指纹均NULL，对应30条答案selected_clarify均NULL；全部150条旧答案保留NULL，未自动回填 |
| 原数据完整性 | 九张原业务表行数不变，逐表按主键排序的原列数据SHA-256前后完全一致 |
| 迁移后写者观察 | 目标库其他连接/活动语句及其他未完成事务仍为0；没有启动服务 |

原九表计数：answer_record=150、diagnosis_session=19、learning_card=5、profile_sync_outbox=29、training_answer_submission=10、training_case=10、training_plan=10、user_mastery=5、users=15。新增learning_fact_revision与rentwise_schema_history后共11张表。既有数据、账号、Outbox记录均完整保留；没有执行学习业务请求或重复隔离测试。

证据保存在外层`04_版本交付/Backend-02/2026-11-30/migration-prep-2331/migration-execution/`：`os-before.json`、`before.json`、`preflight-before.tsv`、`execution.json`、`schema-after.json`、`migration-result.json`、`preflight-after.tsv`及`startup-prerequisites.json`。记录表级摘要与哈希，不保存密码、JWT、内部密钥或原始用户记录。原备份及迁移准备报告保持原样，以保留授权前状态。

### 新版Learning人工启动命令（迁移时未执行；后续由用户启动）

已核对独立JAR与已测试构建SHA-256一致：`811d74a497c5c08ae889e758fe1b74bbfd34a3bbb9a9e27e1aec1834a21b062a`。本次只读Nacos确认public命名空间、RENTWISE_BACKEND01组的Profile8183/8186和Gateway8180均healthy/enabled。下列命令沿用此临时验收组，Learning监听8182，Gateway业务入口为8180；不调整DEFAULT_GROUP或原有808x服务。

在保有原数据库/认证环境变量的本机PowerShell终端执行；只检查存在状态，不显示值。若缺少变量，使用原已配置的终端或在本机安全设置，不能把密钥贴入聊天。使用独立产物，不使用此前重打包失败的仓库target JAR。

```powershell
$ErrorActionPreference = 'Stop'
foreach ($name in @('DB_PASSWORD', 'JWT_SECRET', 'INTERNAL_API_KEY')) {
    if (-not [Environment]::GetEnvironmentVariable($name, 'Process')) {
        throw "缺少进程环境变量：$name，请使用原已配置的终端。"
    }
}
$backend02Jar = 'C:\Users\Administrator\Desktop\projects\RentWise\05_临时文件\backend02-package-20261130\learning-service\target\learning-service-0.4.0-SNAPSHOT.jar'
& 'D:\Javase\OpenJDK17U\bin\java.exe' -jar $backend02Jar `
  '--server.port=8182' `
  '--spring.application.name=training-service' `
  '--spring.datasource.url=jdbc:mysql://127.0.0.1:3306/rentwise_training_v04?useUnicode=true&characterEncoding=UTF-8&serverTimezone=Asia/Shanghai&allowPublicKeyRetrieval=true&useSSL=false' `
  '--spring.jpa.hibernate.ddl-auto=validate' `
  '--spring.cloud.nacos.discovery.enabled=true' `
  '--spring.cloud.nacos.discovery.server-addr=127.0.0.1:8848' `
  '--spring.cloud.nacos.discovery.namespace=' `
  '--spring.cloud.nacos.discovery.group=RENTWISE_BACKEND01' `
  '--spring.cloud.nacos.discovery.ip=127.0.0.1' `
  '--rentwise.profile.remote-enabled=true' `
  '--rentwise.profile.mode=discovery' `
  '--rentwise.profile.service-id=profile-service'
```

DB_USERNAME沿用原环境（未设则按配置默认root），DB_PASSWORD/JWT_SECRET/INTERNAL_API_KEY只通过已有环境注入。迁移阶段代理没有运行该命令，当时服务启动、真实HTTP及生产仍待验；后续用户已启动8182，真实HTTP结果另列如下，不将迁移成功视为业务验证通过。代理未启停服务。

## 单Learning真实HTTP与数据库验收（2026-11-30）

用户人工启动新版Learning后，**23:56:40–23:56:46（UTC+8）**通过Gateway8180完成验收，23:57:38追加只读核对。运行组为Nacos public命名空间`RENTWISE_BACKEND01`：`training-service:8182`、`profile-service:8183/8186`、`gateway-service:8180`均healthy/enabled；只发现一个Learning实例。人工启动所用独立JAR哈希与上述已测试构建一致，源码基线2689a4a。重新检查history version=2、两个nullable字段及`uk_answer_session_case`唯一索引，均符合V002。

所有公开业务请求通过8180，只有内部快照读取直连8182、同版本快照重放直连两个Profile。新建专用账号**userId=16**；未使用历史账号，没有直接SQL写入或清理记录。50次HTTP请求（45次公开业务路径、5次内部路径）及47项脚本断言全部符合预期；这是本机真实HTTP/MySQL验收，不是H2、mock、浏览器人工点击或生产结果。未重复构建与已通过的隔离测试。

| 项目 | 实际响应与数据库证据 |
| --- | --- |
| 认证与未初始化 | 无JWT读取身份401；注册、登录、带JWT身份验证均200；新用户画像404，完成诊断后200 |
| 诊断并发答题 | 同一新会话、同一题6个屏障同时释放的HTTP请求：1个200、5个409；只新增1条事实，revision=1、Outbox=0 |
| 诊断重复/完成 | 顺序同答案与改变答案重交均409；其余9题正常提交；首次finish200、顺序重放及4个并发重放均200；已完成会话继续答题400 |
| 诊断持久化 | 会话20为FINISHED；10条DIAGNOSIS事实、1个Outbox、revision=10；完成重放后均不增加 |
| 训练兼容 | 使用真实推荐题提交；200、syncStatus=SYNCED，反馈/更新画像/下一题均存在；相同requestId返回同一answerId=161，改变答案返回409；保持11条事实、2个Outbox、revision=11、1条requestId记录 |
| 测评完成与重放 | 五题首次完成200；答案列表反序重放200；4个并发同载荷重放均200；改变其中一题返回409；数据库指纹与实际请求按caseId排序后的SHA-256一致 |
| 测评持久化 | 会话21为FINISHED；新增5条ASSESSMENT；所有重放/冲突后保持总事实16、Outbox=3、revision=16；两个学习会话均FINISHED |
| 原始输入与唯一性 | 新用户16条事实selected_clarify均非NULL，与当前题库正确性判定不符数0；会话/题目重复组0 |
| 内部快照 | snapshotVersion=用户revision=16，明确不等于该用户MAX(answer.id)=166；五主题各自最近8条窗口及全用户最近8条与数据库按answered_at DESC/id DESC排序逐项相符 |
| 五主题结果 | 用数据库事实独立计算难度权重、四舍五入、等级、连续错误与最新难度；与公开Profile和Profile库5条记录逐项一致，checkpoint.last_answer_id=16（字段名保留，语义为revision） |
| 重复同步 | 将真实快照依次重放至8183/8186共4次，均200且响应一致；5条画像值/updated_at和checkpoint.row_version=2均未改变；学习事实/Outbox/revision也未增加 |
| 正常后续与Worker观察 | 完成测评后仍可获取真实训练推荐200。23:56:46观察Outbox为DONE=1/PENDING=2；23:57:38只读观察为DONE=3。只证明这3条正常任务完成，不证明故障补偿、竞争领取或积压恢复 |

最终数据库分布：DIAGNOSIS=10、TRAINING=1、ASSESSMENT=5。画像五主题：押金返还40/WEAK，其余提前退租、维修责任、费用承担、违约责任均50/NORMAL；各主题连续错误0、最新难度EASY。重复同步前后Profile原列摘要SHA-256均为`e98b899679e853ce1a0130b1d0a38c98508a58ef1640dae9deeb1a6a7c092f93`。

### 真实证据与验收边界

- 外层`04_版本交付/Backend-02/2026-11-30/live-http-2350/`保留`environment.json`（Nacos/结构）、`acceptance.json`（脱敏HTTP状态/时间、逐阶段计数、专用用户事实与画像、47项断言）、`database-followup.json`（只读SQL、后续Outbox及注册状态）、`README.md`（阅读说明）。测试脚本在外层`05_临时文件/backend02-real-http-acceptance.py`，不纳入Git；重新运行会新增测试账号，不应为阅读报告重复运行。
- 自动生成的用户名、密码、JWT只保留于已退出的测试进程；未写认证文件。内部密钥和数据库密码只从已有进程环境读取，未打印、修改环境或提交；账号与测试业务记录保留。
- 上述单Learning阶段的并发完成测试是**已成功完成后的并发重放**，不是多个首次完成请求同时竞争。当时首次完成竞争、事务回滚、修订乱序/MVCC证据来自此前隔离MySQL测试；后续双实例首次完成另见下节，事务回滚及MVCC隔离测试未重复。
- 上述阶段Nacos只有8182，双Learning尚未执行；2026-12-01人工增加8187后的补验另列。六个旧测评输入未知状态保留，未访问其业务接口或回填。
- 本机正常同步与Outbox完成不代表Backend 03完整一致性/故障恢复通过。真实慢响应、生产网络/容量与部署仍待验；未修改后端实现、Worker或前端，未提交或推送。

### 双Learning补验的最少人工操作（历史步骤；用户已启动8187）

1. 保留当前8180/8182/8183/8186运行。在同样已具备环境变量的另一个PowerShell终端，复用上面的独立JAR启动命令，**仅将`--server.port=8182`改为`--server.port=8187`**（先确认8187未占用）。保持同一学习库、Nacos组/命名空间、`ddl-auto=validate`、Profile discovery模式及原有密钥；不要启动旧JAR。
2. 回复“第二个Learning8187已就绪”，不提供密钥。后续再核验Nacos两个健康实例，以另一个新建专用账号把同会话并发请求分别送至8182/8187，验证跨进程答题/首次完成与重放的数据库结果，再经8180验证公开链路。本轮没有代为启动；当前账号认证上下文已结束，不依赖保存的JWT。

## 双Learning跨进程首次完成竞争补验（2026-12-01）

**结论：本地事务与去重验证通过；下游同步不是全部成功。** 用户启动8187后，00:07:09–00:07:14（UTC+8）使用新专用账号`userId=17`执行定向补验，不复跑原47项断言、训练闭环或隔离MySQL测试。共29次HTTP请求（含必要注册/登录、会话准备和画像观察），28项进程/本地持久化等断言通过；HTTP状态为200×22、401×2（未认证连通性检查）、409×4、502×1，不能把断言通过写成所有业务HTTP成功。

### 两个进程及首次请求证据

- Windows监听记录：8182→Java PID **19252**，8187→Java PID **29140**，为两个不同进程；Nacos同组`RENTWISE_BACKEND01`的两个`training-service`实例均healthy/enabled。用户确认两者使用同一新版JAR、数据库与分组；本轮未读取启动命令中的秘密值或启停进程。
- 竞态请求使用直接TCP连接`127.0.0.1:8182/8187`，记录实际socket对端端口、请求方法/路径/状态及时间，不经Gateway分配。每组预建连接后通过客户端屏障同时释放，两个端口都有实际响应。
- 每组首次完成前，先只读确认目标新会话为`STARTED`；测评还确认无事实、无完成指纹，再发两个竞争请求。不是先完成后才测试重放。客户端请求区间重叠分别为答题28.79ms、诊断首次完成226.67ms、同载荷测评首次完成170.83ms、异载荷首次完成42.72ms；这是客户端重叠证据，不是服务端锁等待时长或生产性能指标。

| 场景 | 两端实际HTTP | 持久化结果（仅userId=17） |
| --- | --- | --- |
| 同会话同题跨进程答题 | 各端2个请求，共1个200、3个409 | 会话22仅1条答案，revision=1、Outbox=0，无重复session/case |
| 诊断首次完成竞争 | 8182=200；8187=200 | 竞争前STARTED/10条答案/Outbox0；竞争后FINISHED，答案仍10、revision仍10、Outbox恰好1；诊断无完成载荷，fingerprint保持NULL符合契约 |
| 同载荷测评首次完成竞争 | 8182=200；8187=502（Profile InternalServerError）；两请求答案顺序相反 | 会话23从STARTED/0答案/NULL指纹变为FINISHED/5答案/唯一规范化指纹；累计事实15、revision15、Outbox2；502没有造成第二次持久化 |
| 异载荷测评首次完成竞争 | 8182=200（胜出）；8187=409 | 新会话24从STARTED变为FINISHED；只保存8182载荷对应的5条事实与指纹，没有混合或追加输家答案；累计事实20、revision20、Outbox3 |

最终三个会话22/23/24均FINISHED；事实为诊断10条、测评10条，本轮没有新增训练。会话23和24胜出的载荷相同，因此两个指纹相同是预期行为：`e21fc0fbabecc33216bce95b86a666954fc9faa1cd8ae741382d1ac4a94c7859`，均与各自实际请求规范化SHA-256一致。`(session_id,case_id)`重复组为0，revision按新事实1→10→15→20推进；完成请求本身未额外增加revision。

### 下游同步与剩余边界

失败响应为`Profile Service request failed: InternalServerError`，来自8187对会话23的首次完成请求。[AssessmentWorkflowService](../../learning-service/src/main/java/com/rentwise/training/service/AssessmentWorkflowService.java)先完成本地`saveAndFinish`事务，再同步Profile；[RemoteProfileFacade](../../learning-service/src/main/java/com/rentwise/profile/service/RemoteProfileFacade.java)将远端RestClient异常映射为502。结合该响应和数据库结果，可以确认本地完成事务已成功、错误发生在之后的Profile同步阶段；请求直接到Learning，不能归因于Gateway转发。

未取得该次Profile服务端异常堆栈；检查时当天已配置accesslog文件尚为0字节，没有触发刷新或更改日志配置。**不能将500直接定性为checkpoint乐观锁竞争、唯一约束冲突或Worker竞争。** 本轮不对这个下游问题做修复、压力复现或故障补偿实验，也没有重试失败请求来替换原失败结果。

同载荷竞争后，通过8180读取画像200，checkpoint=15；后续独立异载荷新会话完成后，最终画像仍200、checkpoint=20、row_version=2，五主题均60/NORMAL、连续错误0、最新难度EASY，公开响应与Profile库逐项一致。这说明观测时已有成功同步，不证明失败请求自动恢复成功，也不保证其他并发顺序均成功。末次数据库观察Outbox为DONE2/PENDING1，总量始终3；没有等待、触发或专项测试Worker，不作Backend 03验收结论。

后续待办：如需关闭“并发完成均能返回成功”的边界，需另行取得Profile在**2026-12-01 00:07:12（UTC+8）前后、userId=17**的脱敏异常堆栈，并基于证据确定修复范围；目前不宣称Backend 02全链路无遗留。生产负载、真实慢响应、完整故障恢复及历史未知输入边界继续保留。事务回滚/快照乱序仍引用原隔离MySQL证据，不扩大为本次HTTP证明。

证据位于外层`04_版本交付/Backend-02/2026-12-01/dual-learning/`：`processes.json`、`acceptance.json`、`evidence-review.json`、`README.md`。脚本为外层`05_临时文件/backend02-dual-learning-acceptance.py`，不纳入Git；重跑会创建新账号，不为阅读报告重复运行。用户名/密码/JWT仅存在于已退出测试进程，未落盘；数据库访问只有限定新账号的SELECT，业务写入均通过真实API，账号/记录保留。未修改业务代码、启停服务、提交或推送。

## 证据位置

外层`04_版本交付/Backend-02/2026-11-30/`保留预检、`mysql-migration.json`、`migration-guard-evidence.json`、`validation-summary.json`和`delivery-file-check.json`。原始定向红灯、测试脚本纠错、H2隔离失败、MySQL成功、原目录打包失败及独立打包日志保留于`05_临时文件/backend02-*.log`，不纳入Git。独立可执行JAR位于`05_临时文件/backend02-package-20261130/learning-service/target/learning-service-0.4.0-SNAPSHOT.jar`；打包及迁移阶段未启动，后由用户启动8182，真实验收另见上节。原target产物不作为本轮可运行交付，人工补验请使用上述独立JAR。

代码及SQL在实现交付时经独立只读审查；已关闭预检污染连接模式问题。当时20个变更文件均限Learning实现/测试/迁移及必要文档，未改Profile/Gateway/Content实现、前端或Worker。当时190个内部文档链接/锚点检查通过，Git差异及已知环境秘密值/JWT扫描未发现泄漏；不等同于生产安全审计。本次验收只更新本规格及仓库外脱敏记录，不修改代码。


首次现有库预检保存外层`04_版本交付/Backend-02/2026-11-30/historical-preflight.txt`，只有聚合计数，当时未执行DDL；本次真实迁移另行记录。H2、隔离MySQL、真实HTTP结果分别记录，未运行的项目不标通过。

设计依据：[MySQL 8.0一致性读](https://dev.mysql.com/doc/refman/8.0/en/innodb-consistent-read.html)、[自增分配与锁](https://dev.mysql.com/doc/refman/8.0/en/innodb-auto-increment-handling.html)。自增分配不是提交顺序；REPEATABLE_READ的普通查询读取同一快照，不能把锁定读与旧快照混作最新业务状态。

[Backend 01](backend-01-service-discovery.md) · [API](api-v0.4.md) · [当前架构](../architecture/current/v0.4.md) · [唯一路线](../product/roadmap.md)
