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
| MySQL | 不发布主机端口。首次空卷初始化完成后 Content 账号须能读取八城。V003、D1 最终题库及两批 Compare 增量只在空库初始化。已有卷不重放 SQL。 |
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
