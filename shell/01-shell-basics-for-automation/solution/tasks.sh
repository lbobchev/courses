#!/usr/bin/env bash
set -euo pipefail
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

task_1() {
  ls missing_file 2>&1 || true
}

task_2() {
  code=0
  grep -q nomatch data.txt || code=$?
  echo "$code"
}

task_3() {
  bash noisy.sh 2>&1 >/dev/null
}

task_4() {
  code=0
  timeout 1 sleep 5 || code=$?
  echo "$code"
}

task_5() {
  (cd sub && basename "$PWD")
  [ -f top.txt ] && echo still-in-top
}

task_6() {
  bash -c 'export FOO=bar'
  echo "${FOO-unset}"
  FOO=x bash -c 'echo "$FOO"'
}

count_args() { echo "$#"; }

task_7() {
  f="a b"
  count_args $f
  count_args "$f"
  count_args '$f'
}

task_8() {
  NAME=demo
  cat >config.ini <<'EOT'
home=$HOME
EOT
  cat >>config.ini <<EOT
name=$NAME
EOT
  cat config.ini
}

task_9() {
  "$ROOT/bin/run_limited.sh" 5 seq 1 10
}

task_10() {
  "$ROOT/bin/run_limited.sh" 5 bash ./fail3.sh || echo "wrapper exit: $?"
}

task_11() {
  "$ROOT/bin/run_limited.sh" 1 bash -c 'echo start; sleep 5' || echo "wrapper exit: $?"
}

task_12() {
  "$ROOT/bin/run_limited.sh" 2>&1 || echo "wrapper exit: $?"
}

"$@"
