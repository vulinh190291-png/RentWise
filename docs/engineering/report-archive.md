# 阶段测评报告归档

仅在启用协调器的隔离演示中提供归档。用户在测评结果或学习历史中展开报告，先查询，确认未保存才可主动保存。一次归档只涉及一个已完成的测评会话。HTTP 及页面验收结果记录在同版交付材料中。

## 事务边界

1. Learning 在原测评完成事务内写入五道答案、完成指纹、会话终态、`assessment_revision` 与 Outbox。写答案持有用户 revision 行锁，完成重放不重新绑定。旧测评没有可信版本时留空。
2. 归档在上述事务结束后单独发起。Learning 在 JWT 本人范围核对会话及版本，开启全新的 Seata AT 全局事务。第一个本地分支锁定该会话，写入未确认的报告主记录，提交并释放本地锁。
3. Learning 通过内部 RestClient 传递内部服务认证和本次 XID。Profile 校验后限于请求线程绑定，结束必清理。第二分支锁住用户 checkpoint，只允许精确版本的完整五主题，写入快照。未追平需等待，超前且缺少历史快照不能保存。读已归档的快照不再查实时画像。
4. 分支失败请求全局回滚。全局提交返回明确的成功终态后，Learning 在独立本地事务内确认可见性，复读两端。提交回包不明、未确认或无法核实二阶段结果时不展示成功，不反向补写、不擅自删除。若提交与确认之间进程中断，需保留 TC 目录并人工核对全局终态、两库匹配版本、分支及撤销记录，前端仅允许复查。单端记录存在不能证明成功。
5. 失败不撤销已经提交的答案、学习版本或 Outbox。原同步仍按用户版本最终收敛。TC 不负责日常答题，普通模式停用归档也能进行学习。

## 接口

| 方法及路径 | 语义 |
|---|---|
| GET / POST `/api/me/assessments/{sessionId}/report` | 仅 JWT 本人。无需请求体。GET 读取封存结果，POST 按会话唯一保存。成功为原有 ApiResponse，data 包含 sessionId、profileRevision 和五项 topics。 |
| GET / POST `/internal/profiles/{userId}/assessments/{sessionId}/snapshot?revision=…` | 内部密钥验证。GET 读取同一版本封存结果，POST 需要受信全局事务。网关不转发内部路径，外部事务头不能参与。 |

未登录 401，越权或会话不存在 404，已查明未归档的 GET 404。未完成、非测评、历史版本不明或画像超前 409，画像未追平 425，无协调器的普通模式 503。下游不可用或已回滚的远程异常 502，未确认 202 且无结果正文。客户端遇到未知结果先 GET。学习历史不会以最新画像代替归档数据。

## 依赖与证据

采用 Spring Cloud Alibaba 2025.0.0.0 BOM 解析的 Apache Seata 2.5.0，JDK 17、Spring Boot 3.5.16、JPA 与 MySQL 8。两个业务服务禁用 HTTP 自动绑定，各自校验本地连接确由 AT 代理管理。使用本机文件模式 TC，不在业务库间建立外键。参考 [AT 两阶段机制](https://seata.apache.org/docs/dev/mode/at-mode/)、[2.5.0 发行记录](https://github.com/apache/incubator-seata/releases/tag/v2.5.0) 和[本地协调器说明](../../tools/seata/README.md)。兼容性以实际双分支与数据复读为准。

先按[运行指南](local-run.md)配置独立新库和当前构建，使用[升级与恢复说明](database-recovery.md#assessment-upgrade)核对 Learning V005 与 Profile V002。停止同一运行目录的本轮进程后执行 `python -B tools/verify_report_archive.py`。只在新建隔离库运行。验证器自管专用 HTTP 转发器，正常启动不带故障开关。它校验两次提交、首分支后失败、第二分支写后失败、响应丢失、过时版本、本人隔离与原答案不变。仅凭进程已启动或 HTTP 异常不能判定全局终态。

## 2026-12-22 隔离初验

真实 MySQL 8、两个业务 JVM、Gateway、Seata 2.5.0 和 Edge 通过同一次受管运行。第一轮在 G1 的浏览器启动阶段中断，补齐 Edge 系统安装路径白名单后重新执行四例，以下为运行 `a98505c0` 的完整结果。

| 场景 | 事务中可观察到的分支 | TC 与两库复读 | 本人历史页面 |
|---|---|---|---|
| G1 正常保存 | Learning、Profile | COMMITTED，两个库各 1 条 | 200，原五主题 |
| G2 丢弃响应体 | Learning、Profile | COMMITTED，GET 确认后 POST 重放仍各 1 条 | 200，原五主题 |
| G3 写画像前中断 | Learning | ROLLED_BACK，两端 0 条 | 404，未归档 |
| G4 画像已写、提交前中断 | Learning、Profile | ROLLED_BACK，两端 0 条 | 404，未归档 |

四例校验分支事件与相应的 undo 记录，保留正常答题数据。账号 A 在失败后继续训练到版本 22，再保存版本 21 得到 409，旧档案版本 16 仍可复读。未模拟 TC 集群故障，G2 丢弃的是业务响应体，未断开 TC 的提交连接。
