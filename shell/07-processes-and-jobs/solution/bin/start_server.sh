#!/usr/bin/env bash
set -euo pipefail
dir=${1:?usage: start_server.sh DIR}
setsid nohup python3 -u -m http.server 0 --bind 127.0.0.1 --directory "$dir" >server.log 2>&1 </dev/null &
echo "$!" > server.pid
for _ in $(seq 1 50); do
  if grep -q 'Serving HTTP' server.log 2>/dev/null; then
    sed -n 's/.* port \([0-9][0-9]*\).*/\1/p' server.log | head -n 1 > server.port
    echo started
    exit 0
  fi
  sleep 0.1
done
echo "server did not start" >&2
exit 1
