#!/usr/bin/env bash
set -euo pipefail
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
BIN="$ROOT/bin"

task_1() {
  bash -c 'set -u; echo "would delete: ${TARGET_DIR}/cache"' 2>&1 | sed 's/^.*TARGET_DIR/TARGET_DIR/' || true
  echo "nothing was printed as a path"

}

task_2() {
  bash -c 'target=""; echo "would delete: ${target:?target is empty}/cache"' 2>&1 | sed 's/^.*target: /target: /' || true
  if bash -c 'target=""; echo "${target:?target is empty}"' >/dev/null 2>&1; then echo "command ran"; else echo "command stopped"; fi
}

task_3() {
  mkdir cache
  touch cache/a.tmp cache/b.tmp cache/keep.txt
  find cache -name '*.tmp' -print | sort
  find cache -name '*.tmp' -delete
  ls cache
}

task_4() {
  mkdir empty
  cd empty
  for f in *.nomatch; do echo "loop: $f"; done
  shopt -s nullglob
  for f in *.nomatch; do echo "loop: $f"; done
  echo done
}

task_5() {
  touch ./-n
  rm -- -n
  ls -A | grep -c '^-n$' || true
}

setup_root() {
  mkdir -p root outside
  echo a > root/a.txt
  echo b > outside/b.txt
  export SAFE_ROOT="$PWD/root"
}

task_6() {
  setup_root
  "$BIN/safe_rm.sh" root/a.txt
  ls root
  ls root/.trash
}

task_7() {
  setup_root
  code=0
  "$BIN/safe_rm.sh" outside/b.txt 2>&1 || code=$?
  echo "exit: $code"
  ls outside
}

task_8() {
  setup_root
  ln -s ../outside root/link
  code=0
  "$BIN/safe_rm.sh" root/../outside/b.txt 2>&1 || code=$?
  echo "exit: $code"
  code=0
  "$BIN/safe_rm.sh" root/link/b.txt 2>&1 || code=$?
  echo "exit: $code"
  "$BIN/safe_rm.sh" root/link
  ls outside
}

task_9() {
  setup_root
  "$BIN/safe_rm.sh" -n root/a.txt
  ls root
}

task_10() {
  setup_root
  for arg in "" root /; do
    code=0
    "$BIN/safe_rm.sh" "$arg" 2>&1 || code=$?
    echo "exit: $code"
  done
}

task_11() {
  setup_root
  code=0
  "$BIN/safe_rm.sh" root/a.txt outside/b.txt 2>&1 || code=$?
  echo "exit: $code"
  ls root
}

show_verdicts() {
  while IFS= read -r line; do
    code=0
    verdict=$("$BIN/classify.sh" "$line") || code=$?
    printf '%s => %s (%s)\n' "$line" "$verdict" "$code"
  done < "$1"
}

task_12() {
  show_verdicts cmds_allow.txt
}

task_13() {
  show_verdicts cmds_ask.txt
}

task_14() {
  show_verdicts cmds_deny.txt
}

task_15() {
  code=0
  "$BIN/classify.sh" "" || code=$?
  echo "exit: $code"
  "$BIN/classify.sh" "ls -la | wc -l" && echo "pipeline of read-only commands passes"
  "$BIN/classify.sh" "FOO=1 ls" && echo "variable prefix is skipped"
}

task_16() {
  code=0
  "$BIN/scan_injection.sh" untrusted.md || code=$?
  echo "exit: $code"
  printf 'plain text\n' > clean.md
  "$BIN/scan_injection.sh" clean.md
}

task_17() {
  printf 'plain\n\033[31mred\033[0m\n' > ansi.txt
  cat -v ansi.txt
  grep -c $'\033' ansi.txt
}

"$@"
