#!/usr/bin/env bash
set -euo pipefail
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
BIN="$ROOT/bin"

task_1() {
  p="/usr/bin::/opt/tool:/bin"
  printf '%s\n' "${p//:/$'\n'}" | awk '{ printf "%d %s\n", NR, ($0 == "" ? "<cwd>" : $0) }'
}

task_2() {
  have() { command -v "$1" >/dev/null 2>&1; }
  for t in sh nosuchtool_xyz; do
    if have "$t"; then echo "$t: yes"; else echo "$t: no"; fi
  done
}

task_3() {
  ll() { ls -l "$@"; }
  for name in cd ls ll if nosuchtool_xyz; do
    printf '%s: %s\n' "$name" "$(type -t "$name" || true)"
  done
}

task_4() {
  FOO=outer
  bash -c 'echo "child sees: ${FOO-unset}"'
  export FOO
  bash -c 'echo "child sees: ${FOO-unset}"'
  FOO=inline bash -c 'echo "inline: $FOO"'
  echo "parent: $FOO"
  env -i "$BASH" -c 'echo "clean env: ${HOME-unset}"'
}

task_5() {
  bash -c 'echo plain'
  bash --noprofile --rcfile ./.bashrc -i -c 'echo interactive' 2>/dev/null </dev/null
  BASH_ENV=./env.sh bash -c 'echo "from BASH_ENV: ${FROM_ENV-unset}"'
}

task_6() {
  python3 -m venv --without-pip .venv
  .venv/bin/python -c 'import sys; print(sys.prefix != sys.base_prefix)'
  .venv/bin/python -c 'import os, sys; print(os.path.basename(sys.prefix))'
  sed -n 's/^include-system-site-packages = //p' .venv/pyvenv.cfg
}

task_7() {
  export npm_config_cache="$PWD/.npm-cache"
  mkdir app
  cd app
  npm init -y >/dev/null
  npm install ../localpkg --offline --no-audit --no-fund --silent
  node -e "console.log(require('localpkg').hi())"
  ls node_modules
}

task_8() {
  (umask 022; touch a; mkdir d; stat -c '%a %n' a d)
  (umask 077; touch b; mkdir e; stat -c '%a %n' b e)
  chmod 640 a
  stat -c '%a %n' a
}

task_9() {
  chmod -x hello.sh
  code=0
  (./hello.sh) 2>/dev/null || code=$?
  echo "without x bit: $code"
  bash hello.sh
  chmod +x hello.sh
  ./hello.sh
}

task_10() {
  grep -rlw sudo scripts | sort
  grep -rnw sudo scripts | sort
}

task_11() {
  mkdir scratch
  export TMPDIR="$PWD/scratch"
  d=$(mktemp -d)
  [[ $d == "$PWD"/scratch/tmp.* ]] && echo "under scratch"
  echo "mode: $(stat -c %a "$d")"
  (trap 'rm -rf "$d"' EXIT; touch "$d/x"; [ -f "$d/x" ] && echo "file created")
  if [ -d "$d" ]; then echo "still there"; else echo removed; fi
}

task_12() {
  PATH="$PWD/fakebin:$PATH" "$BIN/doctor.sh" tool_a tool_c tool_d
  echo "exit: $?"
}

task_13() {
  code=0
  PATH="$PWD/fakebin:$PATH" "$BIN/doctor.sh" tool_a tool_missing_xyz || code=$?
  echo "exit: $code"
}

task_14() {
  env -i PATH="$PATH" APP_NAME=demo APP_API_KEY=abc APP_DB_PASSWORD=x APP_MODE=test OTHER=1 "$BIN/show_env.sh"
}

"$@"
