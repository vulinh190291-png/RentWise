# 本机答辩用 Seata AT 协调器

仅用于隔离演示。工程 `Spring Cloud Alibaba 2025.0.0.0` 的 BOM 管理 `org.apache.seata:seata-spring-boot-starter:2.5.0`。客户端和协调器保持同版。需要 JDK 17（`java`、`javac` 都在 PATH）、Python 3.10+、Windows 或带 `/proc` 的 Linux。普通业务模式不需要 TC。

## 依赖准备

在工程根目录运行下列命令。目标必须是项目外尚不存在的路径。准备程序只下载并校验官方包，运行时按原文件校验，不会自动升级。无需本机数据库凭据。Linux 使用 `python3`，环境变量改用 `export`。

```powershell
$env:RW_SEATA_HOME = Join-Path $HOME 'rentwise-demo-seata-2.5.0'
python -B tools/seata/prepare.py --home "$env:RW_SEATA_HOME"
python -B -m unittest discover -s tools -p test_coordinator.py
```

也可先准备官方 `apache-seata-2.5.0-incubating-bin.tar.gz` 与 `seata-all-2.5.0-sources.jar`，在以上准备命令中追加 `--archive <本地发行包> --sources <本地源码包>`。仅接收已固定摘要的两个文件。准备失败后保留现场，换新目录重试。请不要把运行包、日志或运行目录并入 Git。

- [Apache Seata 2.5.0 官方存档](https://archive.apache.org/dist/incubator/seata/2.5.0/) 与 [Maven Central 源码包](https://repo.maven.apache.org/maven2/org/apache/seata/seata-all/2.5.0/)。发行包按官方 SHA-512 校验，源码包及准备后的类路径按固定 SHA-256 校验。摘要在 [prepare.py](prepare.py)。
- Apache Seata (Incubating), Copyright 2023–2025 The Apache Software Foundation。采用 [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0)。准备目录包含发行版 LICENSE、NOTICE、DISCLAIMER 和源码版 SOURCE-LICENSE、SOURCE-NOTICE。保留这些文件和上游代码中的版权注释。不得重新分发脱离许可资料的运行包。
- `-h 127.0.0.1` 设置公告地址。2.5.0 的 `NettyServerBootstrap` 仍调用 Netty 的 `bind(port)`。每次启动都从校验过的原始源码生成一次性本地副本，在文件头标记修改，仅将 `localAddress` 与 `bind` 两处改为显式 IPv4 回环地址。服务器、事务协议、存储实现和原始 JAR 均未改写。[LocalServer.java](LocalServer.java) 在运行 TC 前验证受限类确实优先加载。关闭 Web 控制台和指标，并在准备时排除 Prometheus 导出器，避免默认 9898 对外监听。启动器核对所启动 PID 的实际 TCP 监听地址，发现额外端口或通配地址立即拒绝并回收。
- `-Djdk.net.unixdomain.tmpdir=.` 仅作用于本次 JVM，让 Windows JDK 17 的 Selector 可在工作目录建立唤醒管道。未改系统代理、JDK 或防火墙。

## 启停与证据

[本机启动器](../local_run.py) 在技术演示中管理 TC，先启动它再启动业务进程，逆序回收。技术入口与依赖顺序见[运行指南](../../docs/engineering/local-run.md)。使用空闲的非特权 TCP 端口，例如 18991。只允许显式配置的学习与画像服务参与同组事务。不要并发使用同一个演示运行目录。

独立脚本从 `tools` 导入 `coordinator`，调用 `with coordinator(port, root, home) as tc`。传入独立的本次运行目录、上述私有包目录及选定端口。返回的对象提供 `pid`、`poll()`、`port` 和 `events`。事件以白名单写入 `<root>/seata/events.jsonl`，交易和分支仅保留 SHA-256 前 16 位。启动器丢弃其余原始日志，不记录连接串或事务载荷。判定一次归档须结合两个分支的证据、TC 终态和数据库复读，服务启动不代表事务通过。

当前采用独立文件模式，TC 会话文件保存在本次私有运行目录，仅限受控演示。**停止前应确认全局事务已终结**。遗留会话须保留原目录并先核对 TC 和两库分支，不能用全新空目录认定此前事务已恢复。此入口不提供 TC 集群、高可用、生产恢复或公网接入。
