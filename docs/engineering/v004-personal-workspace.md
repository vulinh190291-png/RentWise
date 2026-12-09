# Learning V004 个人空间迁移

版本 1.0 · Status: Implemented · 适用 v0.4 / 周期 F · 更新于 2026-12-09。依据[迁移 SQL](../../sql/migrations/V004__personal_workspace.sql)、[维护入口](../../tools/migrate_personal_workspace.py)和[隔离验收脚本](../../tools/verify_v004.py)。

## 版本与数据

Learning 的版本记录由 `2,3` 增至 `2,3,4`。个人内容与学习账号使用同库的外键。Profile、Content 继续使用 V001。已有学习表、学习算法、种子及历史事实保持原样。

| 新表 | 持久化内容与约束 | 分页或查找 |
| --- | --- | --- |
| `personal_favorite` | 每个用户对同一 `content_type,content_id` 仅一条收藏。类型为 `story` 或 `living` | 用户、时间、ID，以及带类型的时间排序 |
| `personal_reading` | 同样的内容键唯一。重复访问保留最近一次时间 | 同上 |
| `personal_preference` | 用户主键，每人一条开关。未建记录表示关闭，合法值为 0 和 1 | 用户主键 |
| `personal_compare` | 保留首次保存的左右城市。用户和规范化 `pair_key` 联合唯一，库内检查其等于按字节序排序的两城 slug 用冒号连接，并排除同一城市 | 用户、保存时间、ID |

四表以 `users.id` 关联所有者；账号删除时级联其私人记录。新安装运行[通用初始化器](../../tools/init_databases.py)或使用空卷启动 Compose。二者均依次执行 [Learning 基础结构](../../sql/fresh/learning.sql)、[D1 正式种子](../../sql/learning-approved-d1.sql)和同一份 V004 SQL。恢复现有备份不补种子。

## 已有 V003 的维护窗口

1. 明确本次 Learning 库名。关停该组前端写入口、Gateway、Learning 及 Worker 等写者，等待事务完成。使用 V003 对应 checkout 的工具完成三库备份，并在独立新后缀验证其可恢复。历史库名和自定义结构须另作人工审查。
2. 要求有效的原十题、五卡和经批准的 D1 三十题，学习库共 40 道启用题、10 道具有诊断资格。D1 旧候选只可在 V003 使用[受保护的升级器](../../tools/upgrade_learning_cases_d1.py)。只有原十题、版本未知、已有非预期修改都须停下复核。
3. 在当前 checkout 用专用维护身份运行下列只读预检。它仅使用连接内临时表。支持 `rentwise_training_v04` 和明确命名的 `rentwise_training_test_<suffix>`。维护真实库需获得该库操作者授权。若使用 Compose，可给同一条命令加上 `--project <项目名> --env-file <受保护的配置文件>`。
4. 核对目标和备份后运行第二条命令，使用同一份完整 SQL 再次检查。MySQL 客户端在错误时立即退出。查到已完成 V004 时会明确拒绝重复执行。

```sh
python3 tools/migrate_personal_workspace.py --database rentwise_training_test_demo
python3 tools/migrate_personal_workspace.py --database rentwise_training_test_demo --writers-stopped --apply
python3 tools/check_release_data.py --suffix demo
```

预检在持久化 DDL 前检查目标名、精确版本集、部分创建的个人表、V003 表/列/索引签名、InnoDB 与字符序、额外对象、启用资格和 D1 正文指纹。结构基准取自 MySQL 8.0.46 上的仓库 V003 全新安装。未证明兼容的其他结构或版本会被拒绝。错误中的 `ck_v004_history`、`ck_v004_partial`、`ck_v004_structure`、`ck_v004_objects`、`ck_v004_catalogue`、`ck_v004_d1` 分别定位版本、半成品、结构、对象、数量/资格和内容指纹。

## 中断与回退

MySQL 对每张表单独提交 DDL，第 4 号版本记录最后写入。在失败或中断后保持停写，查询版本记录和四个表的 `SHOW CREATE TABLE`、行数，与该次备份对照。不要手工写版本号、用 `IF NOT EXISTS` 跳过已有表、自动删表或反复执行迁移。优先用匹配版本的 checkout 将维护前的备份恢复到另一组新库，以旧应用只读核对；人工决定切换目标、修复部分结构及处理切换点后的写入。V004 应用依赖新增表，旧应用对 V004 的全面兼容性仍需专门验证。参见[三库恢复](database-recovery.md)。

## 隔离验收

Windows 宿主机使用全新 MySQL 8.0.46 数据目录、随机本地监听端口与新生成的隔离凭据。全新三库到达 V004/V001/V001。另建 V003+D1 学习库和独立 Profile 库，填入合成账号、旧事实、计划、Outbox、画像与 checkpoint 后升级。旧 Learning 表逐字段摘要及 Profile 记录保持一致。拒绝项包括仅十题、已改写的 D1、错误历史版本、旧表增加未知列、已创建一张个人表和完整升级后的重复执行。每次拒绝均复查库存表清单及版本。数据库实测拒绝重复收藏、未知用户外键、反向双城重复及错误 `pair_key`。

可在有专用新凭据的隔离 MySQL 上运行 `python3 tools/verify_v004.py`。使用 Compose 时指定该项目的 `--project` 与 `--env-file`。该脚本只往随机新建的测试库写入合成数据。真实业务库、正式部署和跨版本生产回退未在此演练中执行。
