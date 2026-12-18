# 三库维护窗口、备份与隔离恢复

版本 1.1 · Status: Implemented · Implementation: MySQL 8.0.46 宿主机隔离演练通过 · 适用 v0.4 / 周期 F · 2026-12-09。依据[全新结构](../../sql/fresh)、[V004](v004-personal-workspace.md)、[初始化器](../../tools/init_databases.py)、[备份恢复工具](../../tools/database_recovery.py)及[运行指南](local-run.md)。

## 适用范围

此工具适用于同一台 MySQL 上由当前安装方式创建的三库，名称为 `rentwise_{training,profile,content}_test_<suffix>`。当前归档格式为 `rentwise-fresh-v2`。Learning 必须有 V002/V003/V004 记录，Profile、Content 各为 V001。需使用与备份匹配的 Git 提交及 MySQL 版本。V003 的 `rentwise-fresh-v1` 归档请用周期 E 对应提交恢复，再按维护窗口升级。历史业务库、其他字符序、跨服务器分布的三库、自定义表、非 InnoDB 表、视图、存储程序、事件和触发器不在此格式内。原有业务库未经审批不可写入。

备份包括三库全部表、用户及密码哈希、答题和请求事实、会话、画像、checkpoint、计划、Outbox（包括待重试作业）、内容与学习种子、版本记录及各表下一自增值。工具从受信任的仓库重建结构，保留逻辑行、主外键和索引。MySQL 账号与授权、Nacos 配置、机密、容器日志、卷其他数据、binlog 及时间点恢复不纳入。运维人员需分别保管配置、授权清单与部署提交。

## 取得一致快照

周期 F 新增的收藏、最近阅读、用户记录开关和双城方案全部包含在 Learning 备份中。这些私人数据和答题事实按相同标准保护。归档不应上传到 Git、CI 公共附件或公共搜索索引。

1. 安排维护窗口。停止本套前端写入口、Gateway、所有 Learning 实例及 Worker、Profile 和 Content，确认没有其他服务实例、运维脚本、迁移或种子导入器仍在写；保留 MySQL。等待在途事务、请求结束。运行中的校验、回放、后台迁移不得与备份交错。Compose 用同一 `-p`、`--env-file` 选中本项目，执行 `stop frontend gateway learning profile content`；不要使用 `down -v`。
2. 指定受信任仓库之外的全新备份目录，其父目录须存在且仅授权操作者可写。工具在**同一个连接**上对三库所有已知表一次性取得 READ 锁并保持至三库导出结束。其他连接仅按主键有序导出。在锁获得或释放未确认、对象不受支持、版本不符或导出失败时不能得到完整的成功清单。表锁不暂停外部队列或系统，所以仍需先停写。
3. 宿主机使用 Python 3、MySQL 8 客户端。外部凭据交由受控运维环境提供。沿用 `MYSQL_BIN`、`MYSQL_HOST`（默认回环）、`MYSQL_TCP_PORT`、`MYSQL_USER`、`MYSQL_PWD`；禁止在命令行、日志、Git 或共享 shell 历史写值。备份连接需对三库有 SELECT、LOCK TABLES 及可见的完整对象清单。只有可信内部网络或本地回环可用于该宿主机入口。

```sh
python3 tools/database_recovery.py backup --suffix demo --directory /secure/rentwise/e-backup-01 --writers-stopped
```

对于容器内 MySQL，宿主机装 Python、Docker Compose 即可。工具通过选定项目内 `mysql` 服务的 Unix socket 使用已有运维凭据，无需宿主机 MySQL 客户端、导出密码或发布 3306。此入口需要对该项目的 Docker 管理权限。

```sh
python3 tools/database_recovery.py backup --project rentwise-local --env-file /secure/rentwise/compose.env --suffix compose --directory /secure/rentwise/e-backup-01 --writers-stopped
```

4. 仅完整备份已有 `manifest.json`。它记录逐表结构摘要、行数、有序内容 SHA-256 和自增值。行文件使用可逆编码，**未加密**。Linux 目录限 0700、文件限 0600；Windows 在写第一条记录前关闭继承并授予执行身份权限。应在加密文件系统或受控加密备份介质保存并实施最小权限与保留期。复制后再检查权限。将清单摘要另存于可信运维记录以防整套备份被替换。目录、行文件、清单以及未完成的备份均不可发布。只向评审提供无个人信息的计数和结果。完成快照后，源服务是否恢复运行由维护窗口决定；需要无新增写入的切换时保持停写。

## 恢复验证与切换

写入前核对归档格式、三库版本声明、23 个成员、列数及表结构签名、编码、行数、行宽、有序摘要和归档中的实际历史版本。当前结构签名来自 MySQL 8.0.46 的 `SHOW CREATE TABLE`，排除随写入变化的自增计数。版本、结构或行宽不相容时不会创建目标库。每张表由当前 checkout 的 DDL 创建，并立即检查目标服务器返回的结构。恢复要求同版本及兼容配置，不支持跨版本数据库移植。

恢复只接受**三个目标数据库均不存在**的合法新后缀。先校验全部成员清单、字段编码与摘要，再用仓库中的 DDL 建表，不执行归档中的 SQL。按 Learning、Profile、Content 的顺序写入，Content 的引用表先于观察表。表约束保持开启。每张表写完后从实际目标库重新查询，比较结构、逐行内容、行数与自增值。恢复使用有权创建专用目标三库和其内部表、读写及调整自增值的运维账号，勿向应用授予这些额外权限。

```sh
python3 tools/database_recovery.py restore --suffix recovery_01 --directory /secure/rentwise/e-backup-01
# 或同一 Compose 项目的独立新后缀
python3 tools/database_recovery.py restore --project rentwise-local --env-file /secure/rentwise/compose.env --suffix recovery_01 --directory /secure/rentwise/e-backup-01
```

失败后保留目标及错误阶段，禁止覆盖半成品或把失败标记为就绪。调查后可在新的后缀重试。源库、源卷和应用地址均不自动修改。逐表读回通过后，在隔离环境用无写入的只读业务检查核对账号数量、事实、用户 revision、Profile checkpoint、plan.profile_revision 和 Outbox 状态。存在待同步任务时应保留原状态与重试语义，不能修改任务或伪造一致。各角色最小权限、应用数据源和健康探针全部指向同一组恢复库后，再做应用冒烟和业务切换。不得令新旧服务同时消费同一恢复任务集。容器的切库与回退另见[Compose 操作](compose-operations.md)。旧镜像可能不兼容当前结构或内容，回退应用前单独验证；回退数据意味着失去备份后写入，必须经人工授权。

## 结构版本与内容版本

- Learning V003 不代表 D1 内容已经启用。新库用 [D1 已批准种子](../../sql/learning-approved-d1.sql)。[D1 升级器](../../tools/upgrade_learning_cases_d1.py)可识别完整的两版停用候选集及最终批准版。仅原十题、候选不全、已改写或待升级题已被引用，都不得强行套用。历史十题库在本轮不自动升级，保留原账，另行评审明确迁移方案。原十题及五卡不被替换。
- Content V001 不说明数据覆盖范围。新库依次应用[京沪苏六条](../../sql/compare-households-2025.sql)与 [D3 八条](../../sql/compare-households-2025-d3.sql)。已有库需按两个增量各自的预检、相同值重放及冲突拒绝规则执行。恢复过程中不重放任何种子或升级工具。
- 每次发布记录应用提交、镜像标识、结构版本、D1 审批版本及 Content 覆盖；工具不按“最新数据量”去补写旧备份。

## 2026-12-08 隔离演练记录

以下为 V003 的历史证据。周期 F 的 V004 记录见下一节。

在宿主机 MySQL 8.0.46 中创建全新源三库，置入合成且禁用登录的账号和非空业务记录，恢复到另一套全新隔离三库。实查共 19 张表、113 行，恢复后的结构签名、逐表有序数据 SHA-256、行数和自增位置完全一致。答题表特别预留自增间隙，下一 ID 10 也被保留。相同恢复后缀再次使用时，在任何 CREATE 之前拒绝。没有读取或更改真实用户和业务数据库。

| 核对对象 | 恢复后读回 |
| --- | --- |
| Learning | 1 个合成账号、1 个完成会话、2 条事实、1 条训练请求、1 条计划、1 条 DONE Outbox、1 条 revision。计划及用户版本均为 2 |
| Profile | 1 条合成主题画像、1 条 checkpoint（版本 2） |
| 题库 | 40 道启用题、10 道有诊断资格、5 张学习卡 |
| Content | 8 城、6 指标、17 来源、23 条观察（14 数值、9 定性） |

定向检查可用 `python3 tools/test_database_recovery.py`。重做真实隔离演练可用 `python3 tools/verify_database_recovery.py --parent /secure/rentwise`；它每次新建独立后缀、保留源库/恢复库/受保护备份，勿对真实数据库使用。该记录只证明宿主机隔离 MySQL 备份与恢复，未证明公网或生产切换、容器运行、真机或异地灾备。

## 2026-12-09 周期 F 隔离演练

独立 MySQL 8.0.46 实例使用新建的数据目录与专用凭据。源库和恢复库使用不同的随机测试后缀。三库共 23 表、118 行。四张个人表均非空，每表 1 行；最近阅读预留下一个自增值 11，答题表下一 ID 为 10。恢复逐表重读，与原库的结构、列数、行数、内容摘要和自增位置全部一致。两条旧答题事实、训练计划、Outbox、Profile 画像与 checkpoint、40 道启用题与 10 道诊断资格、Content 的 23 条观察和 14 条数值均保留。

向校验摘要一致但行宽错误的归档发起恢复，工具在创建数据库前拒绝，原定的三个新后缀随后可直接用于完整归档恢复。恢复完成后再次使用相同后缀时，工具明确拒绝覆盖。另以离线测试确认旧归档格式、错误版本、未知结构签名均在连接目标库前拒绝。此记录来自宿主机隔离 MySQL，不含真实用户数据。周期 F 的浏览器操作与容器停启证据单独记录。
