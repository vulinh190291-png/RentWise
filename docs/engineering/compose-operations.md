# Linux Compose 安装与运行边界

文档版本 1.1 · 最终答辩候选 · 容器复验待完成 · 对应 RentWise v0.4 · 更新于 2026-12-22。来源为 [Compose](../../compose.yaml)、[追踪覆盖](../../compose.tracing.yaml)、[初始化脚本](../../deploy/compose/init-mysql.sh)及[周期 E 历史验收](delivery-e.md)。总体运行入口见[本地运行指南](local-run.md#compose-local)。

## 准备新的隔离项目

需要本机 Linux 容器引擎、Docker Compose v2 或兼容版本、BuildKit、Python 3.10+ 和 curl。选定获授权的本地 Unix 套接字，不连接远程 context。预留足够的磁盘和内存供 Maven、前端构建及多个 JVM 使用，确认回环端口空闲。命令采用 Bash，无需宿主机 Java、Windows 盘符或旧 JAR。

使用源码 ZIP 时先在包外核对摘要和文件清单，再到解压出的工程根目录。普通安装可不含 Git 元数据。使用干净 Git checkout 时另核对 HEAD 和工作树，按提交设置镜像标签。两种安装都使用全新项目名。需要锁定真实镜像与提交关系时，按[发布检查](local-run.md#release-rollback)执行，不能仅凭标签证明应用来源。需要项目授权的地图演示时，请在启动之前先读[地图设置](#container-map)。

```bash
set -eu
[ -z "${DOCKER_HOST:-}" ] || { echo 'Use a local context without DOCKER_HOST overrides' >&2; exit 1; }
context="$(docker context show)"
case "$(docker context inspect "$context" --format '{{.Endpoints.docker.Host}}')" in
  unix:///*) ;;
  *) echo 'Require a local Unix socket' >&2; exit 1 ;;
esac
test "$(docker info --format '{{.OSType}}')" = linux
docker version
docker compose version
python3 -B deploy/compose/check-model.py

# 选择专用、尚未使用的 Compose 项目。保留此名称、私密文件和数据卷之间的对应关系。
nonce="$(python3 -c 'import secrets;print(secrets.token_hex(6))')"
export COMPOSE_PROJECT_NAME="rw-review-$nonce"
echo "Project $COMPOSE_PROJECT_NAME"
if [ -e .git ]; then
  test -z "$(git status --porcelain)"
  RW_BUILD_REVISION="$(git rev-parse --verify HEAD)"
else
  # 仅 ZIP 的普通试装。不能当作正式镜像清单或托管 CI 证明。
  RW_BUILD_REVISION=zip-local
fi
export RW_BUILD_REVISION
export RW_IMAGE_TAG="$RW_BUILD_REVISION"
private="${XDG_CONFIG_HOME:-$HOME/.config}/rentwise/$COMPOSE_PROJECT_NAME"
umask 077
mkdir -p "$(dirname "$private")"
mkdir "$private"
envfile="$private/compose.env"
python3 -B deploy/compose/create-env.py --output "$envfile"
dc() { docker compose -p "$COMPOSE_PROJECT_NAME" --env-file "$envfile" -f compose.yaml "$@"; }
dc config -q
dc up -d --build --wait
dc ps -a
curl -fsS http://127.0.0.1:18081/api/content/cities >/dev/null
test "$(curl -sS -o /dev/null -w '%{http_code}' http://127.0.0.1:18081/api/users/me)" = 401
test "$(curl -sS -o /dev/null -w '%{http_code}' http://127.0.0.1:18081/api/internal/profiles/0)" = 404
```

已有项目应先确认运行版本、现有凭据与卷，并使用已验证的发布流程。**若卷已存在而凭据文件丢失，停止操作。** 创建一个同名的新文件不能恢复原密码。部署机上的 shell 环境变量可覆盖 env 文件，勿混入其他项目的 `RW_*`。命令中的文件权限是 Linux 所有者读写（0600），备份至受控加密介质。Docker 管理员仍能读取容器环境，不应向不受信任用户分配 daemon 权限。不要打印完整的 `docker inspect`、展开的 `docker compose config` 或日志归档。

独立 ZIP 试装时核对项目名、入口和服务状态。通过 18081 测试注册、学习、个人空间及停启复读，地图另验。此 Compose 文件组合未启动 Seata，报告归档应提示未开放。需完整演示时按[宿主技术模式](local-run.md#technical-demo)另建隔离库并从相同源码构建。`python3 -B tools/verify_deployment.py` 单独要求干净 Git checkout、外置 Playwright 与 Chromium，使用新的测试项目和端口，清除传给子进程的地图配置，验证无配置的同源降级、业务流程和备份恢复。不得用它代替配置了地图的浏览器实测。

## 网络、健康与停启

| 组件 | 主机入口与健康条件 |
| --- | --- |
| Vue / Nginx | 仅 `127.0.0.1:18081`。静态页面和同源 `/api/` 共用入口，代理到 Gateway。健康探针要求经实际代理读取城市目录成功。 |
| map-proxy | 仅容器网络的 5175。`/map-local/health` 返回 200 表明代理能响应，是否配置另看 `configured`。 |
| Gateway / Learning / Profile / Content | 仅项目网络。Gateway 和 Content 读城市目录，Learning 匿名读用户接口期望 401，Profile 未带内部密钥期望 401。Java 进程以 UID 10001 启动。 |
| MySQL | 无主机端口。新卷首次初始化为 Learning V005（40 道启用题、其中 10 道诊断题，个人空间及报告主表）、Profile V002（含归档快照）与 Content V001（八城、六维、14 条数值及 9 条定性观察）。旧卷停写并按[前置版本](local-run.md#learning-v004)和[双库升级](database-recovery.md#assessment-upgrade)核对。 |
| Nacos | API 和 gRPC 仅桥接网络。管理控制台仅 `127.0.0.1:18880`。一次性 `nacos-login` 成功退出后才启动依赖服务。状态为 Exited (0) 符合预期。 |
| 可选 SkyWalking | 只在同时选择 `compose.tracing.yaml` 时启动。四服务加载 Agent，OAP 的 GraphQL 就绪后运行依赖服务；UI 仅 `127.0.0.1:18082`。追踪数据为本地 H2 演示用途。 |

服务依赖关系为 MySQL/Nacos → 建立 Nacos 登录并核对库就绪 → Profile/Content → Learning → Gateway 。前端等待 Gateway 和地图代理健康。发现异常先看 `dc ps -a` 和 `dc logs --tail 60 服务名`，保留第一个失败阶段。所有服务使用 Docker local 日志轮转，每份上限 10 MB、最多三份。Nginx 访问日志排除地图路径和 `/api/me`，其他路径只记方法、规范路径、状态及耗时。错误日志、应用日志仍需逐项脱敏后再分享。参见 [Docker 日志说明](https://docs.docker.com/engine/logging/drivers/local/)。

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
- 经另行授权后，可在同机已有的受管 TLS 入口终止 HTTPS，只将批准域名的站点流量转给 `http://127.0.0.1:18081`。使用准确的域名设置 `RW_WEB_ORIGIN=https://批准的域名`（不附末尾斜杠或通配符），再重建 Gateway 与 map-proxy 并核对外部来源。对外只路由前端及同源 API，域名、证书、续期、转发头和边界访问规则须独立验收。本轮未申请证书、改防火墙或开放公网。
- Nginx 在入口拒绝内部与管理路径。回环代理不验证访问者身份，不应作为公开地图代理部署。容器网络只供可信成员使用。

<a id="container-map"></a>

## 容器同源地图

在项目合法授权和允许来源已确认后，从受控进程环境提供 `AMAP_WEB_KEY` 和 `AMAP_SECURITY_JS_CODE`。宿主机启动器的根目录 `.env` 不等同于 `dc` 指定的私密 Compose 配置。不要把地图安全码写入镜像、构建参数、前端变量或交付文件。运行时这两个变量只交给地图代理，Docker 管理员仍可查看其环境。

默认从 `http://127.0.0.1:18081/` 打开网页。若修改 `RW_WEB_PORT`，相应替换访问地址。默认允许此端口的本机回环与 localhost 来源，设置 `RW_WEB_ORIGIN` 后以指定来源为准。Nginx 将同源 `/map-local/` 与 `/_AMapService/` 交给容器内部代理，不向主机映射 5175。变更地图配置后重新执行同一项目和模式的 `dc up -d --no-build --wait`，确认代理容器已按新配置重建。

```bash
web="http://127.0.0.1:${RW_WEB_PORT:-18081}"
curl -fsS "$web/map-local/health"
# 只显示状态与媒体类型，禁止打印 config 正文
curl -sS -H "Origin: $web" -o /dev/null -w '%{http_code} %{content_type}\n' "$web/map-local/config"
curl -sS -H 'Origin: https://untrusted.invalid' -o /dev/null -w '%{http_code}\n' "$web/map-local/config"
```

配置成对存在时，健康响应为 `{"configured":true}`，同源配置返回 JSON 200，包含 Web Key 和同源 `/_AMapService` 路径。未配置时健康响应为 false 标记，配置为 JSON 503，用户仍能浏览城市目录与故事。示例中的外部来源应被拒绝（403）。最后从首页进入 Explore 验证实际底图、八城、故事返回、重试与原生署名。320px 竖屏按目录退路检查，另测横屏。地图授权与公开展示条件另行复核。

**本次本机边界**　Windows 环境中 Docker CLI 已读到 Linux 29.10.1，候选工作树的两张网页相关镜像已构建。隔离网页试跑与独立零挂载、无网络的最小进程均停在 Created，PID 为 0。未从 18081 完成真图验收。此时应先修复引擎或改用授权的本地 Linux 环境。配置检查、历史 Linux 结果与新候选完整容器运行分别记录。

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
