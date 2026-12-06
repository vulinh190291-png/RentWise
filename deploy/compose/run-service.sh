#!/usr/bin/env bash
set -euo pipefail
case "${1:-}" in gateway|learning|profile|content) ;; *) echo 'Unknown service' >&2; exit 2;; esac
# Each container has a single private bridge. Never advertise container loopback.
read -r ip _ <<< "$(hostname -i)"
[[ "$ip" =~ ^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$ && "$ip" != 127.* ]]
export NACOS_DISCOVERY_IP="$ip"
export HOME=/tmp/rentwise-home
umask 077
mkdir -p "$HOME"
args=(-XX:ActiveProcessorCount=2 -Xms32m -Xmx192m "-Duser.home=$HOME")
if [[ ${RENTWISE_AGENT:-false} == true ]]; then
  export SW_AGENT_NAME="$1-service"
  if [[ $1 == learning ]]; then export SW_AGENT_NAME=training-service; args+=(--add-exports=java.base/sun.net.www=ALL-UNNAMED); fi
  args+=("-javaagent:/opt/apm/$1/skywalking-agent.jar")
fi
exec java "${args[@]}" -jar "/app/$1.jar"
