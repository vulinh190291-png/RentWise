# 当前 v0.4 API 说明

> Version: 0.4.11（加入 My RentWise 私有 API）
> Status: Draft
> Implementation: Partial
> Baseline: feat/product-business-enhancement，基于 17ad74c；原学习验收基线52212db保留于历史报告
> Owner: TBD
> Updated: 2026-12-09
> Source: 原学习Controller/DTO/SecurityConfig与历史回归；Compare规格、Backend 01契约及Backend 02本地实现、数据库定向与既有单/双实例真实HTTP证据；Backend 03 本地验收规格、Backend 04 Gateway 代码及定向测试

## 我的收藏、最近阅读与城市方案

以下路径均以 `/api/me` 开头，使用 Bearer JWT 和现有 `ApiResponse`。Gateway 与 Learning 各自鉴权，响应禁止缓存。用户身份取自认证上下文。列表返回 `{items,page,size,total}`，默认第 0 页、每页 10 条，页码上限 10000，每页 1–50 条，按时间降序、ID 降序稳定排序。

| 方法与相对路径 | 用途与 data |
| --- | --- |
| GET `/favorites`、GET `/reading-history` | 可按 `type=story` 或 `type=living` 筛选。行包含 `type,contentId,updatedAt`。 |
| GET、PUT、DELETE `/favorites/{type}/{contentId}` | 查询、设为收藏、取消收藏，返回 `{saved}`。重复收藏保留首次时间。 |
| GET、PUT `/reading-preference` | 读取或设置 `{enabled}`。默认 false，关闭后已有记录仍可单删或清空。 |
| PUT `/reading-history/{type}/{contentId}` | 服务端在写入事务中核对偏好；关闭返回 `{recorded:false}`，开启时记录或更新最近打开时间并返回 `{recorded:true}`。 |
| DELETE `/reading-history/{type}/{contentId}`、DELETE `/reading-history` | 删除当前账号的一条或全部最近阅读。页面清空前要求二次确认。 |
| GET、POST `/compare-plans` | 分页读取，或提交 `{left,right}`。每项含 `id,left,right,savedAt`，同一对城市保留首次方向。 |
| DELETE `/compare-plans/{id}` | 仅删除本人方案。重复删除与删除不属于自己的 ID 响应一致。 |

无效内容、相同或未知城市、非法分页与多余身份参数返回 400。缺失或失效令牌返回 401，临时服务故障应保留登录状态。内容失效后仍可删除本人已有记录。新增内容时在 `frontend` 下运行 `node tests/check-content.mjs --write-personal-catalog`，随后以 `python -B tools/check_content.py` 在仓库根目录核对提交中的生成清单。[控制器](../../learning-service/src/main/java/com/rentwise/personal/PersonalController.java) · [使用与验收](../design/personal-workspace.md)

## 我的学习历史

以下三个 GET 使用现有 JWT 和 `ApiResponse`。用户 ID 只取自已认证主体。列表、计数和详情都限定当前用户；查询参数不接受 `userId`。

| 路径 | 返回的 data 与约束 |
|---|---|
| `/api/learning/history` | `{page,size,total,items}`。页码从 0 开始，最大 10000；每页默认 10，可取 1–50。可同时筛选 `source`（DIAGNOSIS、TRAINING、ASSESSMENT）、五主题枚举 `topic`、`correct`（true/false）。按 answeredAt 降序、再按 id 降序。错题复习使用 correct=false。 |
| `/api/learning/history/{id}` | `{record,selectedClarify,currentCase}`。record 与列表单行一致。其他用户记录与不存在的记录均为 404。 |
| `/api/learning/history/stats` | `{total,correct,incorrect}`。全量个人答题事实计数，每条事实一次，不随列表筛选、不计算主题掌握度。无记录时均为 0。 |

每行包含 `id,source,topic,difficulty,correct,answeredAt,caseId,sessionId`。答题时刻来自保存的 Instant；训练可无会话 ID。历史选择优先读取原答题记录。旧训练记录只在同一用户、答案 ID 和案例 ID 找到一致的原始提交时返回选择，其余缺失返回 null。数据库未保存题目快照。`currentCase` 只展示当前启用案例的条款、题干、解析与核对建议（clauseText、question、explanation、followUpQuestion），案例缺失或停用时为 null。阅读错题不写答题事实、画像或计划。

无匹配记录或请求超出数据末页时 items 为空；非法分页、非法枚举、重复或未知参数返回 400，未认证返回 401。HTTP 筛选和归属断言通过 [H2 / MockMvc 测试](../../learning-service/src/test/java/com/rentwise/integration/LearningHistoryTest.java)，无需远程 Profile。实现见 [LearningHistory](../../learning-service/src/main/java/com/rentwise/training/history/LearningHistory.java)。

### 本机真实历史查询验收

2026-12-06 使用当前源码独立构建的 Learning JAR 和 B1 新建的隔离 MySQL 三库。受限执行进程的 Java 回环监听失败，随后在操作者本机 PowerShell 使用[真实 HTTP 脚本](../../tools/verify_history_http.py)通过。该次直连本轮独占的 Learning 随机端口，沿用真实注册、登录、JWT 和 JPA validate；关闭验收实例的后台 Worker 和远程 Profile。未重跑 Gateway、画像写入或 Foundation 验收。

以两个新账号和真实诊断接口生成两条事实（一对一错）。验证本账号分页、组合筛选、详情、错题统计、另一账号空列表，实际收到 400（无效参数）、401（未登录）、404（跨账号详情）。复习前后答题条数未增加。运行结束已回收验收进程。另由只读 SQL 确认库内 2 个账号、2 条事实，归属 1 个作答人，1 对、1 错。原始选择缺失等旧数据分支由 H2 夹具覆盖；浏览器在 390/1440px 下用 API 夹具检查加载、失败重试、筛选、详情与分页。

### 历史查询的 MySQL 测量（批次 B6）

2026-12-06 在 MySQL 8.0.46 的新建隔离库使用 32,000 条合成事实（64 个用户各 500 条）。[复现脚本](../../tools/measure_history.py)只连接回环 MySQL，按当前 answer_record 定义建表。设置与[三库初始化](local-run.md)相同的 MySQL 客户端及环境凭据后运行 `python -B tools/measure_history.py`。每次新建专用测试库；只保留合成记录以供核查，不读取已有用户数据。

同一张表、同一数据、同一 SQL 和绑定条件，以 `(user_id, answered_at DESC, id DESC)` 实验索引的不可见/可见状态做对照，不加索引提示。每组先预热一次，再取五次 EXPLAIN ANALYZE 根节点结束时间的中位数（毫秒，不含 HTTP、连接及 JVM 时间）。八种查询在两种条件下的结果摘要相同。

| 查询（用户 7） | 索引不可见 / 可见，ms | 实际访问 |
|---|---|---|
| 最近十条 / 跳过 200 取十条 | 1.200 / 1.660；0.917 / 1.560 | 两种条件都按旧索引的用户前缀读取 500 条，再按时间及 ID 排序 |
| 最近十条错题 | 0.789 / 1.690 | 读取 500 条，筛出 125 条错题再排序 |
| 仅主题 / 主题、来源和正确性组合 | 0.182 / 0.379；0.342 / 1.030 | 使用原用户、主题、时间索引反向读取；组合查询读该主题 100 条，返回 8 条 |
| 筛选后总数 / 用户答题统计 | 0.849 / 1.050；2.760 / 1.440 | 前者计 125 条错题；后者计 500 条事实，其中 375 条正确 |
| 详情按所有者与主键 | 两组均为 EXPLAIN const | 选择 PRIMARY，估计 1 行，仍带 user_id 限制 |

分页在无主题筛选时仍有排序成本。但在这批数据、这个优化器和实际无提示查询下，新增候选索引没有改变执行路径；计时波动不能归因于索引提速。本轮未给业务库增加索引、未更改 Learning V003 历史，也未引入缓存。合成表的实验索引已回收。更长的个人历史、大偏移和生产并发未验证，出现真实慢查询后再按实际分布重测。

## Backend 06 启用后的响应

公开城市目录 GET 被 Gateway 限流时返回 429，响应含 `Retry-After: 1`、`Cache-Control: no-store` 和 `{ "success": false, "data": null, "message": "City directory request rate exceeded" }`。Learning 的画像 GET 在熔断打开时返回 503、`data=null`；实际下游业务 404 及首次故障 502/504 保留。诊断、测评已提交后因熔断待恢复时返回 503 和既有 PENDING 信封，训练保留 200/PENDING 及答题反馈。开关默认关闭。[规则与证据](backend-06-sentinel.md)

## Backend 04 公共入口

Gateway 公开 POST 注册、登录及下表三个 GET 内容查询。其余业务 API 先验 JWT，Learning 再验签并检查业务归属。入口拒绝缺失或无效令牌时返回 401 和 Bearer challenge，内部路径对外返回 404。CORS 预检由 Gateway 单独处理；公开城市目录可返回私有缓存时长。配置、范围和运行证据见 [Backend 04 规格](backend-04-security-config.md)。

## Backend 03恢复契约

详见[唯一规格](backend-03-failure-recovery.md)。路径/请求/认证/重放规则不变；成功诊断和测评新增syncStatus=SYNCED，ProfileView/UserProfileResponse新增snapshotVersion。全部Profile升级后才能启动新Learning；远程GET必须返回正版本，POST确认版本不得低于发送版本，否则502，不伪造成功。

诊断/测评本地完成事务之后，Profile失败仍502/504、推荐等派生状态异常503，返回success=false，data为 `{factsCommitted:true,syncStatus:"PENDING",recoveryAction:"REPLAY_SAME_REQUEST_OR_RECOVER_OUTBOX"}`，message明确答案已保存及同请求重试。提交前400/404/409仍data=null；不把全部502改成成功。训练保持200+SYNCED/PENDING，未恢复字段为null。

Worker只有画像及推荐计划均恢复才DONE；FAILED保留并需受控重入队，合法完成重放仍可恢复。旧/同版本快照不覆写并返回当前画像200。原 API 保持兼容。诊断与测评已在 c717f36 接入完成结果提示及原请求重放，夹具验收与真实接口的边界见[Backend 03](backend-03-failure-recovery.md#诊断与测评的完成结果提示2026-12-06)。本机 V003 与新版服务验收已记录于 Backend 03 规格。

## Backend 01通信边界（2026-11-30历史；恢复扩展见上节）

API路径、DTO、JWT和X-Internal-Key不变。Learning→Profile支持fixed/discovery；连接/读取超时504，无实例/连接失败及其他上游错误502；GET画像缺失404（仍与部分缺失共用），POST同步404仍为502。不增加HTTP重试，不改变Outbox和事务。配置与验证范围见[Backend 01](backend-01-service-discovery.md)。

<a id="全站api入口与职责2026-11-29"></a>

## 全站 API 入口与职责

该全站入口首次整理基线459cdd2（历史）。产品方向见[愿景](../product/vision.md)，新增能力顺序见[路线](../product/roadmap.md)。本轮未调用接口；以下内容接口已实现及真实本机验证的证据来自[Compare唯一规格](../design/compare-v0.1.md)，请求/响应字段、比较状态与启动方法仍在该处维护，不复制第二份契约。

| 接口范围 | 访问与权限 | 当前说明 |
| --- | --- | --- |
| GET /api/content/cities | 公开；Gateway优先转发Content | 八城标识与名称 |
| GET /api/content/cities/{slug} | 公开；Gateway优先转发Content | 城市六维资料，未知slug404 |
| GET /api/content/compare?left=...&right=... | 公开；Gateway优先转发Content | COMPARABLE / DIFFERENT_PERIOD / INCOMPARABLE / MISSING；缺参数/同城400，未知城市404 |
| /api/auth/*及下列学习接口 | 注册/登录公开，其余按Learning的JWT契约 | 详见下文原有 11 个业务接口 |
| GET /api/learning/history、/{id}、/stats（后两者同前缀） | JWT，仅限本人的答题事实 | [分页、错题、详情与统计](#我的学习历史) |
| /internal/* | 服务间X-Internal-Key，不经公共Gateway路由 | 详见下文3个内部接口 |

当前 Java 业务 Controller 共 20 项映射，包括 Learning 原有 11 项及新增的 3 项私有历史查询、3 项 Content 公共查询、3 项服务内部接口。Content 直接返回结果；学习业务使用下文响应包装。公共知识检索和个人预算均在前端完成，没有新增检索或预算 API。

## 学习与画像状态及访问入口（原验收范围）
下列 14 个接口均有当前源码实现。2026-11-14 的专用测试账户已完成下列 11 个业务接口的正常学习闭环与画像未初始化状态验证；不代表所有异常、并发和故障恢复均通过验收。内部接口直接验证范围和证据见[画像回归报告](profile-502-investigation.md)，其余场景仍为 Unverified。目标 v1.0 四服务 API 不在本说明范围内。

学习业务入口默认 Gateway `http://localhost:8080`，在更高优先级 `/api/content/**` 已分流至Content之后，路由 `/api/**` 到 Learning（默认 8082，注册名 training-service）；手动发现模式需启用 Nacos 并有健康实例；普通宿主机启动器按隔离端口显式注册静态实例地址。内部路径不匹配现有 Gateway 路由，按服务地址调用。Swagger `/swagger-ui.html` 和 `/v3/api-docs` 在 Learning 开放，当前 Gateway 未为其配置路由。

业务请求/响应使用 JSON。在下列Learning业务接口范围内，除 POST 注册、登录外，其余接口需 `Authorization: Bearer <token>`；用户身份来自 JWT，不由客户端传 userId。内部接口使用 `X-Internal-Key`，不使用普通用户 JWT 作为内部凭证。

## 业务接口（11 个，源码已实现 / 正常闭环已验证）
成功响应统一为 `ApiResponse<T>`：`{ "success": true, "data": T, "message": "OK" }`。表中类型指 data，未指定请求体的接口无需 JSON 请求体。

| 方法与路径 | 请求体 | 响应 data |
| --- | --- | --- |
| POST `/api/auth/register` | RegisterRequest | RegisterResponse |
| POST `/api/auth/login` | LoginRequest | LoginResponse |
| GET `/api/users/me` | 无 | CurrentUserResponse |
| POST `/api/diagnosis/start` | 无 | DiagnosisStartResponse |
| POST `/api/diagnosis/{sessionId}/answers` | SubmitAnswerRequest | AnswerResult |
| POST `/api/diagnosis/{sessionId}/finish` | 无 | DiagnosisCompleteResponse |
| GET `/api/profile/me` | 无 | UserProfileResponse |
| GET `/api/training/next` | 无 | NextTrainingResponse |
| POST `/api/training/answers` | TrainingAnswerRequest | TrainingAnswerResponse |
| POST `/api/assessment/start` | 无 | DiagnosisStartResponse（复用类型） |
| POST `/api/assessment/{sessionId}/finish` | AssessmentFinishRequest | AssessmentResultResponse |
| GET `/api/me/assessments/{sessionId}/report` | 无，仅本人 | 已确认的阶段报告或未归档 404 |
| POST `/api/me/assessments/{sessionId}/report` | 无，仅本人 | 同会话保存或复读，包含 sessionId、profileRevision、五项 topics |

### 请求校验与训练同步
RegisterRequest 的 username 非空且长度 3–32，password 非空且长度 8–64；LoginRequest 两项均非空。诊断/训练答题 caseId 不得为 null；训练答题还必须提供 UUID requestId。selectedClarify 为 Java primitive boolean，未标 NotNull，不能文档化成“缺失必然校验失败”。测评 answers 为非空列表，逐项校验 caseId；题目数量/会话状态等业务条件由服务层决定。

训练请求示意（caseId 必须替换为当前实际题目）：
```json
{"caseId":5,"selectedClarify":true,"requestId":"d8bfe87e-56d0-4c9e-9423-60a8147fd361"}
```
TrainingAnswerResponse 新增 syncStatus：`SYNCED` 表示同步及推荐流程正常返回；提交后的画像/计划运行异常时返回 `PENDING`，updatedMastery 和 nextTraining 为 null，答案与反馈仍返回。不能把 HTTP 成功等同于画像同步完成。请求去重实现见 TrainingAnswerPersistenceService；requestId同载荷重放/异载荷409已在Backend 02单实例真实HTTP验证，Backend 03恢复实现及隔离验证见上节，真实新版多服务补验仍待完成。

### Backend 02完成与重放契约

本分支保持路由、请求字段和成功响应结构。本机迁移、单/双实例并发及本地持久化验收已完成，证据和未验证范围见[唯一Backend 02规格](backend-02-business-consistency.md)，不代表生产发布。双实例同载荷测评首次完成曾返回200/502（Profile InternalServerError），但只保存一份答案/指纹/Outbox；下游500根因及跨服务恢复移交Backend 03，不能承诺所有幂等请求都返回200。

- 诊断单题重试（T05）沿用 `POST /api/diagnosis/{sessionId}/answers`。响应丢失时，在本人仍处于 `STARTED` 的诊断会话中重发原 `caseId` 和原 `selectedClarify`，返回 200 和原 `AnswerResult`（含同一个 `answerId`）。读取答题时已保存的主题、难度和对错，不重新判题，不新增答题事实、正确数、revision 或 Outbox 任务。
- 同题改选或历史选择为 NULL、无法核实原选择时返回 409，客户端不得据此跳到下一题。其他用户的会话返回 404，已完成会话或会话类型错误返回 400。诊断 finish 无请求体，重复完成不再写事实或重复 Outbox。Backend 02 历史报告中同选重试也返回 409 的记录只适用于当时版本。
- 测评finish要求五个不同case、五主题各一；同session规范化后的相同答案（列表顺序不影响）可重放，改变case或selectedClarify返回409。非法数量/重复case/主题不全400；他人会话404。状态、答案、完成指纹及Outbox同事务，失败回滚。
- 迁移前已完成测评没有可信原始选择/指纹，重放明确409 `Historical assessment payload cannot be verified`；不按当前题库反推历史输入，不影响已有画像读取。迁移前部分答题且原始选择未知的测评也不能伪造重放证明。
- [阶段报告](report-archive.md)在完成后独立保存。Learning V005 在完成事务内绑定用户 revision，Profile V002 独立存储五主题快照。报告端点未授权 401、非本人 404、历史版本不明或冲突 409、同步落后 425、待确认 202（无报告数据）、远程错误 502、普通模式未开放 503。内部 GET / POST `/internal/profiles/{userId}/assessments/{sessionId}/snapshot?revision=…` 仅允许受信内部调用，写操作需服务端全局事务。外部提供的事务头在网关清除。
- 完成重放返回现有结构下的当前画像/推荐，不冻结历史HTTP响应；远程画像同步/计划生成仍发生在本地提交之后，Backend 01的502/504边界保留。下游失败可以重试相同完成请求，不再追加本地事实。Backend 03新增明确恢复状态，隔离验证与真实服务待验范围见上节。
- TRAINING原requestId与异载荷冲突机制不变；训练答案也推进事实修订号，回滚与幂等重放不推进。

## 内部接口（3 个，源码已实现 / 部分运行验证）
内部成功响应直接返回对象，**不包装 ApiResponse**。缺失或错误的 X-Internal-Key 在 Controller 抛出 401；内部错误体不可假定为业务统一包装。

| 服务、方法与路径 | 请求体 | 直接响应 |
| --- | --- | --- |
| Learning GET `/internal/training/users/{userId}/snapshot` | 无 | ProfileSnapshot |
| Profile POST `/internal/profiles/{userId}/sync` | ProfileSnapshot | ProfileView |
| Profile GET `/internal/profiles/{userId}` | 无 | ProfileView |

ProfileSnapshot = `{snapshotVersion: long, topics: TopicFacts[], recentUserAnswers: AnswerFact[]}`；TopicFacts = `{topic: String, answers: AnswerFact[]}`；AnswerFact = `{topic: String, difficulty: String, correct: boolean}`。ProfileView = `{userId: Long, topics: TopicView[], snapshotVersion: long}`；TopicView 字段为 topic、topicName、masteryScore、level、consecutiveWrong、lastDifficulty（类型见源码）。Learning snapshot 对 userId ≤ 0 返回 400，无答题事实/修订号可能为 409。Backend 02的snapshotVersion为用户级已提交事实修订号，在与事实相同的独立REPEATABLE_READ快照读取；不再是answer ID。既有Profile字段名last_answer_id保留，但语义为最后接受的快照版本。升级前须完成V002维护窗口迁移，不允许旧新Learning写者混跑。

## 错误与验证边界
Learning 的 GlobalExceptionHandler 将 DTO 校验失败映射到 400，将 DomainException 映射到其 status，通常响应为 `{success:false,data:null,message:...}`；CommittedSyncException提交后恢复状态例外见本页上节。SecurityConfig 配置认证/授权处理器；未认证和权限不足分别由其处理，不能推断所有框架异常、Gateway 错误和内部错误都有相同结构。

### 尚无学习画像

GET `/api/profile/me` 在当前 Profile 服务返回未初始化 404 时，Learning 保留 404 并返回：

```json
{"success":false,"data":null,"message":"Profile not initialized for user 9"}
```

userId 来自认证身份，示例 9 为专用测试账户；这不是带有默认分数的成功画像。前端以该读取接口的 404 显示“尚无学习画像”并引导诊断。真实完成诊断后，该接口恢复 200 和 UserProfileResponse。上游连接失败、401/403/409/500/503 及同步 POST 的 404 仍按既有逻辑返回 502，不被此规则掩盖。当前 Profile 的 404 也包含不足五条主题记录的情况；本轮没有细分部分数据缺失。

现有 test 配置关闭 remote-enabled，所以本地模式集成测试本身不证明远程联调；新增 RemoteProfileFacadeTest 用模拟上游检查远程错误转换及 Controller HTTP 响应。独立的真实回归通过运行中的 Gateway、Learning 和 Profile 完成画像 404→200 与学习闭环，见[报告与测试方式](profile-502-investigation.md)。

## DTO 字段与源码依据
以下为当前 Java record 声明摘录，保留字段类型及校验注解；不是目标接口设计。

### LoginRequest

[源码](../../learning-service/src/main/java/com/rentwise/auth/dto/LoginRequest.java)

```java
public record LoginRequest(
        @NotBlank String username,
        @NotBlank String password
) {}
```

### LoginResponse

[源码](../../learning-service/src/main/java/com/rentwise/auth/dto/LoginResponse.java)

```java
public record LoginResponse(String accessToken, String tokenType, long expiresIn) {}
```

### RegisterRequest

[源码](../../learning-service/src/main/java/com/rentwise/auth/dto/RegisterRequest.java)

```java
public record RegisterRequest(
        @NotBlank @Size(min = 3, max = 32) String username,
        @NotBlank @Size(min = 8, max = 64) String password
) {}
```

### RegisterResponse

[源码](../../learning-service/src/main/java/com/rentwise/auth/dto/RegisterResponse.java)

```java
public record RegisterResponse(Long id, String username, UserRole role) {}
```

### NextTrainingResponse

[源码](../../learning-service/src/main/java/com/rentwise/plan/dto/NextTrainingResponse.java)

```java
public record NextTrainingResponse(Long userId, RiskTopic topic, Difficulty difficulty,
                                   CaseView trainingCase, LearningCardView learningCard, String reason) {}
```

### PlanSummary

[源码](../../learning-service/src/main/java/com/rentwise/plan/dto/PlanSummary.java)

```java
public record PlanSummary(Long userId, RiskTopic focusTopic, Difficulty preferredDifficulty) {}
```

### TopicMasteryView

[源码](../../learning-service/src/main/java/com/rentwise/profile/dto/TopicMasteryView.java)

```java
public record TopicMasteryView(RiskTopic topic, String topicName, int masteryScore,
                               String level, int consecutiveWrong, Difficulty lastDifficulty) {}
```

### UserProfileResponse

[源码](../../learning-service/src/main/java/com/rentwise/profile/dto/UserProfileResponse.java)

```java
public record UserProfileResponse(Long userId, List<TopicMasteryView> topics, long snapshotVersion) {}
```

### AnswerFactDto

[源码](../../learning-service/src/main/java/com/rentwise/training/dto/AnswerFactDto.java)

```java
public record AnswerFactDto(Long answerId, Long caseId, RiskTopic topic, Difficulty difficulty,
                            boolean correct, Instant answeredAt) {}
```

### AnswerResult

[源码](../../learning-service/src/main/java/com/rentwise/training/dto/AnswerResult.java)

```java
public record AnswerResult(Long answerId, Long caseId, RiskTopic topic, Difficulty difficulty, boolean correct) {}
```

### AssessmentAnswerInput

[源码](../../learning-service/src/main/java/com/rentwise/training/dto/AssessmentAnswerInput.java)

```java
public record AssessmentAnswerInput(@NotNull Long caseId, boolean selectedClarify) {}
```

### AssessmentFinishRequest

[源码](../../learning-service/src/main/java/com/rentwise/training/dto/AssessmentFinishRequest.java)

```java
public record AssessmentFinishRequest(@NotEmpty List<@Valid AssessmentAnswerInput> answers) {}
```

### AssessmentResultResponse

[源码](../../learning-service/src/main/java/com/rentwise/training/dto/AssessmentResultResponse.java)

```java
public record AssessmentResultResponse(Long sessionId, Long userId, UserProfileResponse profile,
                                       NextTrainingResponse nextTraining, String syncStatus) {}
```

### CaseView

[源码](../../learning-service/src/main/java/com/rentwise/training/dto/CaseView.java)

```java
public record CaseView(Long caseId, RiskTopic topic, Difficulty difficulty, String clauseText, String question) {}
```

### DiagnosisCompleteResponse

[源码](../../learning-service/src/main/java/com/rentwise/training/dto/DiagnosisCompleteResponse.java)

```java
public record DiagnosisCompleteResponse(Long sessionId, Long userId, UserProfileResponse profile,
                                        PlanSummary plan, NextTrainingResponse nextTraining, String syncStatus) {}
```

### DiagnosisFinishResult

[源码](../../learning-service/src/main/java/com/rentwise/training/dto/DiagnosisFinishResult.java)

```java
public record DiagnosisFinishResult(Long sessionId, Long userId, boolean alreadyFinished) {}
```

### DiagnosisStartResponse

[源码](../../learning-service/src/main/java/com/rentwise/training/dto/DiagnosisStartResponse.java)

```java
public record DiagnosisStartResponse(Long sessionId, Long userId, List<CaseView> cases) {}
```

### FeedbackView

[源码](../../learning-service/src/main/java/com/rentwise/training/dto/FeedbackView.java)

```java
public record FeedbackView(boolean correct, String explanation, String suggestedQuestion) {}
```

### LearningCardView

[源码](../../learning-service/src/main/java/com/rentwise/training/dto/LearningCardView.java)

```java
public record LearningCardView(RiskTopic topic, String title, String content) {}
```

### SubmitAnswerRequest

[源码](../../learning-service/src/main/java/com/rentwise/training/dto/SubmitAnswerRequest.java)

```java
public record SubmitAnswerRequest(@NotNull Long caseId, boolean selectedClarify) {}
```

### TrainingAnswerRequest

[源码](../../learning-service/src/main/java/com/rentwise/training/dto/TrainingAnswerRequest.java)

```java
public record TrainingAnswerRequest(
        @NotNull Long caseId,
        boolean selectedClarify,
        @NotNull UUID requestId
) {
}
```

### TrainingAnswerResponse

[源码](../../learning-service/src/main/java/com/rentwise/training/dto/TrainingAnswerResponse.java)

```java
public record TrainingAnswerResponse(
        AnswerResult answer,
        FeedbackView feedback,
        TopicMasteryView updatedMastery,
        NextTrainingResponse nextTraining,
        String syncStatus
) {
}
```

### CurrentUserResponse

[源码](../../learning-service/src/main/java/com/rentwise/user/dto/CurrentUserResponse.java)

```java
public record CurrentUserResponse(Long id, String username, UserRole role) {}
```

## Controller 与基础设施来源

- [HistoryController](../../learning-service/src/main/java/com/rentwise/training/history/HistoryController.java)
- [ContentController](../../content-service/src/main/java/com/rentwise/content/ContentController.java)
- [UserController](../../learning-service/src/main/java/com/rentwise/user/controller/UserController.java)
- [AssessmentController](../../learning-service/src/main/java/com/rentwise/training/controller/AssessmentController.java)
- [DiagnosisController](../../learning-service/src/main/java/com/rentwise/training/controller/DiagnosisController.java)
- [TrainingController](../../learning-service/src/main/java/com/rentwise/training/controller/TrainingController.java)
- [TrainingInternalController](../../learning-service/src/main/java/com/rentwise/training/controller/TrainingInternalController.java)
- [ProfileController](../../learning-service/src/main/java/com/rentwise/profile/controller/ProfileController.java)
- [PlanController](../../learning-service/src/main/java/com/rentwise/plan/controller/PlanController.java)
- [AuthController](../../learning-service/src/main/java/com/rentwise/auth/controller/AuthController.java)
- [ProfileInternalController](../../profile-service/src/main/java/com/rentwise/profilesvc/ProfileInternalController.java)
- [SecurityConfig](../../learning-service/src/main/java/com/rentwise/security/SecurityConfig.java)
- [ApiResponse](../../learning-service/src/main/java/com/rentwise/common/response/ApiResponse.java)
- [GlobalExceptionHandler](../../learning-service/src/main/java/com/rentwise/common/exception/GlobalExceptionHandler.java)
- [TrainingWorkflowService](../../learning-service/src/main/java/com/rentwise/training/service/TrainingWorkflowService.java)
- [TrainingAnswerPersistenceService](../../learning-service/src/main/java/com/rentwise/training/service/TrainingAnswerPersistenceService.java)
- [TrainingSnapshotService](../../learning-service/src/main/java/com/rentwise/training/service/TrainingSnapshotService.java)
- [ProfileSnapshot](../../profile-service/src/main/java/com/rentwise/profilesvc/ProfileSnapshot.java)
- [ProfileSnapshotService](../../profile-service/src/main/java/com/rentwise/profilesvc/ProfileSnapshotService.java)
- [application-test](../../learning-service/src/test/resources/application-test.yml)

[当前架构](../architecture/current/v0.4.md) · [历史 v0.3 API](../api.md) · [导航](../README.md)
