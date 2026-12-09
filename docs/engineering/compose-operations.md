# Linux Compose 安装与运行边界

文档版本 1.0 · Status: Approved（隔离部署说明） · Implementation: Partial · 对应 RentWise v0.4 · 更新于 2026-12-08。来源为 [Compose](../../compose.yaml)、[追踪覆盖](../../compose.tracing.yaml)、[初始化脚本](../../deploy/compose/init-mysql.sh)及[周期 E 实际验收](delivery-e.md)。总体运行入口见[本地运行指南](local-run.md#compose-local)。

## 准备新的隔离项目

需要本机 Linux 容器引擎、Docker Compose v2 或兼容版本、BuildKit、Python 3、Git 和 curl。确认当前 context 指向**获授权的本机**，有足够的磁盘和内存供 Maven、前端构建及多个 JVM 使用，所选回环端口均空闲。从干净且已经核验的提交根目录运行。命令采用 Bash，无需宿主机 Java、Windows 盘符或旧 JAR。

```bash
set -eu
docker context show
docker version
docker compose version
python3 -B deploy/compose/check-model.py

# 选择专用、尚未使用的 Compose 项目。保留此名称、私密文件和数据卷之间的对应关系。
export COMPOSE_PROJECT_NAME=rw-review
export RW_BUILD_REVISION="$(git rev-parse --verify HEAD)"
export RW_IMAGE_TAG="$RW_BUILD_REVISION"
private="${XDG_CONFIG_HOME:-$HOME/.config}/rentwise/$COMPOSE_PROJECT_NAME"
umask 077
mkdir -p "$private"
envfile="$private/compose.env"
if [ ! -e "$envfile" ]; then
  python3 -B deploy/compose/create-env.py --output "$envfile"
fi
dc() { docker compose -p "$COMPOSE_PROJECT_NAME" --env-file "$envfile" -f compose.yaml "$@"; }
dc config -q
dc up -d --build --wait
dc ps -a
curl -fsS http://127.0.0.1:18081/api/content/cities >/dev/null
test "$(curl -sS -o /dev/null -w '%{http_code}' http://127.0.0.1:18081/api/users/me)" = 401
test "$(curl -sS -o /dev/null -w '%{http_code}' http://127.0.0.1:18081/api/internal/profiles/0)" = 404
```

已有项目应先确认运行版本、现有凭据与卷，并使用已验证的发布流程。**若卷已存在而凭据文件丢失，停止操作。** 创建一个同名的新文件不能恢复原密码。部署机上的 shell 环境变量可覆盖 env 文件，勿混入其他项目的 `RW_*`。命令中的文件权限是 Linux 所有者读写（0600），备份至受控加密介质。Docker 管理员仍能读取容器环境，不应向不受信任用户分配 daemon 权限。不要打印完整的 `docker inspect`、展开的 `docker compose config` 或日志归档。

## 网络、健康与停启

| 组件 | 主机入口与健康条件 |
| --- | --- |
| Vue / Nginx | 仅 `127.0.0.1:18081`。静态页面和同源 `/api/` 共用入口，代理到 Gateway。健康探针要求经实际代理读取城市目录成功。 |
| Gateway / Learning / Profile / Content | 仅项目网络。Gateway 和 Content 读城市目录，Learning 匿名读用户接口期望 401，Profile 未带内部密钥期望 401。Java 进程以 UID 10001 启动。 |
| MySQL | 无主机端口。首次空卷初始化完成后 Content 账号须能读取八城，Learning 应为 V004，含 D1 批准题库和四张空的个人资料表。已有卷按[旧库维护窗口](local-run.md#learning-v004)升级。 |
| Nacos | API 和 gRPC 仅桥接网络。管理控制台仅 `127.0.0.1:18880`。一次性 `nacos-login` 成功退出后才启动依赖服务。状态为 Exited (0) 符合预期。 |
| 可选 SkyWalking | 只在同时选择 `compose.tracing.yaml` 时启动。四服务加载 Agent，OAP 的 GraphQL 就绪后运行依赖服务；UI 仅 `127.0.0.1:18082`。追踪数据为本地 H2 演示用途。 |

首次启动顺序为 MySQL/Nacos → 建立 Nacos 登录并核对库就绪 → Profile/Content → Learning → Gateway → 前端。发现异常先看 `dc ps -a` 和 `dc logs --tail 60 服务名`，保留第一个失败阶段。所有服务使用 Docker local 日志轮转，每份上限 10 MB、最多三份。Nginx 访问日志只记方法、路径、状态及耗时。错误日志、应用日志仍需逐项脱敏后再分享。参见 [Docker 日志说明](https://docs.docker.com/engine/logging/drivers/local/)。

```bash
# 只操作同一个项目。down 后保留 mysql-data、nacos-data。
dc down
dc up -d --no-build --wait
dc ps -a
```

停启必须复用同一项目、模式、版本和对应的 env 文件。不要使用 `down -v`，不要把清卷当成诊断手段。切换追踪模式时先用旧文件组合正常停止，再将 `dc` 函数中的 `-f compose.yaml` 改为 `-f compose.yaml -f compose.tracing.yaml` 并重新执行构建启动；同 SHA 的四个观测镜像使用 `-tracing` 标签。发布后可用 `docker image inspect --format '{{.Id}} {{index .Config.Labels "org.opencontainers.image.revision"}}' 项目名-服务名:标签` 核对本地镜像，旧镜像在可回退期间保留。自建标签和 OCI 源码标签不能替代镜像内容标识。基础镜像有版本标签（例如 MySQL 8.0.46、Nacos 3.0.3、OAP/UI 10.1.0、Agent 9.6.0），部分工具链标签随补丁更新；重新构建可能产生不同镜像。

## 安全与对外使用前置条件

- 各应用没有 MySQL DDL 权限。Learning、Profile 仅能在各自库进行日常读写；Content 对自身库仅有 SELECT。初始化 root 限本容器 localhost。JWT 仅交给 Gateway 和 Learning，内部服务密钥仅交给 Learning 和 Profile。
- Nacos 使用生成的随机管理员密码、服务身份值和签名密钥。目前 discovery/config 客户端复用该独立实例的管理身份，服务间通信依赖受信的本地桥接网络。公开部署前应评估应用级 Nacos 最小权限、内部通信保护和凭据轮换，并以实际注册、配置订阅复验。不得把此配置直接用于共享控制平面。服务名解析与端口发布边界参见 [Docker Compose 网络说明](https://docs.docker.com/compose/how-tos/networking/)。
- 没有把数据库、业务服务或 OAP 端口映射到主机。管理控制台也不应经外部反向代理暴露。回环绑定不能防止本机 Docker 管理员或加入同一网络的容器访问内部服务。
- 经另行授权后，可在同机已有的受管 TLS 入口终止 HTTPS，只将批准域名的站点流量转给 `http://127.0.0.1:18081`。使用准确的域名设置 `RW_WEB_ORIGIN=https://批准的域名`（不附末尾斜杠或通配符），再重建 Gateway 容器。对外只路由前端及同源 API，域名、证书、续期、转发头和边界访问规则须独立验收。本轮未申请证书、改防火墙或开放公网。
- Nginx 在入口拒绝内部与管理路径。地图本地代理未部署，保留城市目录与故事；`/map-local/` 和 `/_AMapService/` 不提供地图代理。公开展示地图前仍需确认授权与窄屏版权。

## 恢复后切到独立三库

默认配置继续使用 `*_test_compose`。这条可选操作只用于已核验的恢复演练。先关闭外部写入，停止同一项目的前端、Gateway、Learning（含 Worker）、Profile、Content 及其他写者，保留 MySQL。确保停止或保留故障现场满足备份工具的要求。按[三库备份与恢复](database-recovery.md)恢复到**同一 MySQL 实例上原来不存在**的三库，并核对完整恢复清单。不得仅凭三个库名存在继续。

以下 Linux 命令使用上文的 `dc`、`private` 和 `envfile`，示例 `suffix` 必须与成功恢复的后缀一致。先核对项目名称、MySQL 容器 ID 和持久化卷标识。切换期间 Compose 会因健康检查变更重建 MySQL 容器，两套三库所在的原数据卷必须保留。

```bash
suffix=restore_20261208
overlay="$private/recovered-$suffix.json"
python3 -B tools/check_release_data.py --project "$COMPOSE_PROJECT_NAME" --env-file "$envfile" --suffix "$suffix"
python3 -B deploy/compose/restored-model.py --suffix "$suffix" --output "$overlay"
rc() { dc -f "$overlay" "$@"; }
rc config -q

# 明确授权的隔离项目中执行。先确认已经通过恢复内容比对、目标正确、写者已停。
dc exec -T mysql bash -s -- "$suffix" < deploy/compose/authorize-restored.sh
rc up -d --no-build --wait
rc ps -a
curl -fsS http://127.0.0.1:18081/api/content/cities >/dev/null
```

脚本仅接受与三库初始化器一致的命名规则，并拒绝默认后缀 `compose`。它检查三个历史版本，在同一项目内为恢复副本建立三个新账号，使用已有的各服务专属密码。每个账号只获恢复副本中**一个库**的原有运行权限。账号名根据后缀生成，执行时会用每个账号实际读取本库并报告授权；不会更改旧账号或扩大其授权范围。账号已存在、版本不符或授权失败时停止。MySQL 账号 DDL 会逐条提交，若部分失败应人工核对三组已建账号的 `SHOW GRANTS`，勿盲目重跑或删除账号。脚本要求此部署 MySQL 的 `partial_revokes=OFF`。无 MySQL 权限时到此停止。

覆盖文件不含凭据。保留原项目名、环境和追踪模式，再用 `rc` 代替 `dc` 做每次停启；三服务连向恢复库，MySQL 健康探针也通过恢复后的 Content 限权账号查询。恢复的是同一卷上的**独立数据库**，原库、旧账号、环境和卷均保留。放开流量前应由获授权人员在恢复副本复核画像、历史、题库、Compare 及 Outbox 等业务数据，监测 Worker 是否产生恢复后的进展。

若尚未接受新写入且已核对前后状态，回切可用 `rc down` 后运行 `dc up -d --no-build --wait`。再次确认旧三库的健康及业务读数。若已接受写入或 Worker 已推进，须先停止写者、保留恢复副本并对账，由维护者决定数据取舍或迁移。直接撤除覆盖文件可能丢失用户对新写入的可见性。备份文件、现用卷、恢复副本均不可随回切删除。
