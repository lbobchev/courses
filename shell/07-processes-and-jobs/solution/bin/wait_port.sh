#!/usr/bin/env bash
set -uo pipefail
port=${1:?usage: wait_port.sh PORT [SECONDS]}
secs=${2:-5}
deadline=$((SECONDS + secs))
while [ "$SECONDS" -lt "$deadline" ]; do
  if (exec 3<>"/dev/tcp/127.0.0.1/$port") 2>/dev/null; then
    echo ready
    exit 0
  fi
  sleep 0.1
done
echo "timeout waiting for the port" >&2
exit 1
