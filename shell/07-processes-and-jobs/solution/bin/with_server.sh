#!/usr/bin/env bash
set -uo pipefail
dir=${1:?usage: with_server.sh DIR COMMAND [ARG...]}
shift
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
"$here/start_server.sh" "$dir" >/dev/null || exit 1
trap '"$here/stop_pid.sh" server.pid >/dev/null' EXIT
PORT=$(cat server.port)
export PORT
"$here/wait_port.sh" "$PORT" 5 >/dev/null || exit 1
"$@"
