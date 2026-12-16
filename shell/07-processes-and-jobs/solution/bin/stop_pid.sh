#!/usr/bin/env bash
set -uo pipefail
pidfile=${1:?usage: stop_pid.sh PIDFILE}
pid=$(cat "$pidfile")
if ! kill -0 "$pid" 2>/dev/null; then
  echo "not running"
  exit 0
fi
kill -TERM "$pid" 2>/dev/null
for _ in $(seq 1 20); do
  if ! kill -0 "$pid" 2>/dev/null; then
    echo "stopped (TERM)"
    exit 0
  fi
  sleep 0.1
done
kill -KILL "$pid" 2>/dev/null
echo "stopped (KILL)"
