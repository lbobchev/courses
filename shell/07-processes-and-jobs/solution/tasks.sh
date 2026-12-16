#!/usr/bin/env bash
set -euo pipefail
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
BIN="$ROOT/bin"

free_port() {
  python3 -c 'import socket; s = socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1])'
}

task_1() {
  sleep 30 &
  pid=$!
  kill -0 "$pid" && echo alive
  kill "$pid"
  code=0
  wait "$pid" || code=$?
  echo "wait status: $code"
  kill -0 "$pid" 2>/dev/null || echo gone
}

task_2() {
  sleep 301 &
  first=$!
  sleep 302 &
  second=$!
  kill "$first"
  wait "$first" 2>/dev/null || true
  kill -0 "$first" 2>/dev/null && echo "first alive" || echo "first gone"
  kill -0 "$second" 2>/dev/null && echo "second alive" || echo "second gone"
  kill "$second"
  wait "$second" 2>/dev/null || true
}

task_3() {
  bash -c 'sleep 0.2; exit 3' &
  pid=$!
  code=0
  wait "$pid" || code=$?
  echo "job exit code: $code"
}

task_4() {
  code=0
  timeout -k 1 1 bash ignore_term.sh || code=$?
  echo "exit: $code"
}

task_5() {
  bash graceful.sh &
  pid=$!
  until [ -f ready.txt ]; do sleep 0.05; done
  kill -TERM "$pid"
  wait "$pid"
  cat cleanup.txt
}

task_6() {
  "$BIN/start_server.sh" site
  pid=$(cat server.pid)
  kill -0 "$pid" && echo "server alive"
  [ -s server.port ] && echo "port file written"
  kill "$pid"
  wait "$pid" 2>/dev/null || true
}

task_7() {
  closed=$(free_port)
  "$BIN/wait_port.sh" "$closed" 1 2>&1 || echo "exit: $?"
  "$BIN/start_server.sh" site >/dev/null
  "$BIN/wait_port.sh" "$(cat server.port)" 5
  "$BIN/stop_pid.sh" server.pid
}

task_8() {
  "$BIN/start_server.sh" site >/dev/null
  port=$(cat server.port)
  "$BIN/wait_port.sh" "$port" 5 >/dev/null
  curl -sS "http://127.0.0.1:$port/hello.txt"
  "$BIN/stop_pid.sh" server.pid
  code=0
  curl -sS -o /dev/null "http://127.0.0.1:$port/hello.txt" 2>/dev/null || code=$?
  echo "curl exit after stop: $code"
}

task_9() {
  bash ignore_term.sh &
  echo "$!" > stubborn.pid
  trap 'kill -KILL "$(cat stubborn.pid)" 2>/dev/null || true' EXIT
  until [ -f ready.txt ]; do sleep 0.05; done
  "$BIN/stop_pid.sh" stubborn.pid
  wait "$(cat stubborn.pid)" 2>/dev/null || true
}

task_10() {
  "$BIN/start_server.sh" site >/dev/null
  port=$(cat server.port)
  if ss -ltn "sport = :$port" | grep -q ":$port"; then echo listening; else echo "not listening"; fi
  "$BIN/stop_pid.sh" server.pid >/dev/null
  sleep 0.3
  if ss -ltn "sport = :$port" | grep -q ":$port"; then echo listening; else echo "not listening"; fi
}

task_11() {
  nohup bash -c 'echo out-line; echo err-line >&2' >job.log 2>&1 &
  wait "$!"
  wc -l < job.log
  sort job.log
}

task_12() {
  setsid bash spawn_child.sh &
  leader=$!
  until [ -s child.pid ]; do sleep 0.05; done
  child=$(cat child.pid)
  [ "$(ps -o pgid= -p "$leader" | tr -d ' ')" = "$leader" ] && echo "leader owns its group"
  [ "$(ps -o pgid= -p "$child" | tr -d ' ')" = "$leader" ] && echo "child is in the group"
  kill -TERM -- "-$leader"
  sleep 0.3
  kill -0 "$leader" 2>/dev/null && echo "leader alive" || echo "leader gone"
  kill -0 "$child" 2>/dev/null && echo "child alive" || echo "child gone"
}

task_13() {
  "$BIN/with_server.sh" site bash -c 'curl -sS "http://127.0.0.1:$PORT/hello.txt"'
  pid=$(cat server.pid)
  kill -0 "$pid" 2>/dev/null && echo "server alive" || echo "server gone"
}

"$@"
