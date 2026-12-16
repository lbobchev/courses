#!/usr/bin/env bash
set -euo pipefail
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
BIN="$ROOT/bin"

free_port() {
  python3 -c 'import socket; s = socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1])'
}

task_1() {
  # TODO(1): start "sleep 30" in the background, save its PID from $!, print "alive" if kill -0 works, kill it, print "wait status: N" from wait, print "gone".
  echo TODO
}

task_2() {
  # TODO(2): start "sleep 301" and "sleep 302" in the background. Kill only the first by PID. Print "first gone" or "first alive", then the same for the second. Stop the second.
  echo TODO
}

task_3() {
  # TODO(3): run bash -c "sleep 0.2; exit 3" in the background, wait for its PID, print "job exit code: N".
  echo TODO
}

task_4() {
  # TODO(4): run "bash ignore_term.sh" under timeout -k 1 1 and print "exit: N" with the exit code.
  echo TODO
}

task_5() {
  # TODO(5): start "bash graceful.sh" in the background, wait for ready.txt, send TERM to its PID, wait, print the content of cleanup.txt.
  echo TODO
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
  # TODO(10): print "listening" or "not listening" with ss -ltn "sport = :$port", before and after the stop.
  "$BIN/stop_pid.sh" server.pid >/dev/null
  sleep 0.3
  echo TODO
}

task_11() {
  # TODO(11): start nohup bash -c "echo out-line; echo err-line >&2" in the background with both streams in job.log, wait for its PID, print the line count and the sorted lines.
  echo TODO
}

task_12() {
  # TODO(12): start "setsid bash spawn_child.sh" in the background, wait for child.pid, print "leader owns its group" and "child is in the group" (compare ps -o pgid=), kill the group with kill -TERM -- -PID, print "leader gone|alive" and "child gone|alive".
  echo TODO
}

task_13() {
  "$BIN/with_server.sh" site bash -c 'curl -sS "http://127.0.0.1:$PORT/hello.txt"'
  pid=$(cat server.pid)
  kill -0 "$pid" 2>/dev/null && echo "server alive" || echo "server gone"
}

"$@"
