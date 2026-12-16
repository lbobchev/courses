#!/usr/bin/env bash
set -euo pipefail
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
BIN="$ROOT/bin"

task_1() {
  # TODO(1): run bash -c with set -u and an unset variable in an echo. Show the message "TARGET_DIR: unbound variable" (cut the prefix with sed), then print "nothing was printed as a path".
  echo TODO
}

task_2() {
  # TODO(2): show ${target:?target is empty} with an empty variable: print the message (cut the prefix with sed). Then print "command stopped" when the command fails.
  echo TODO
}

task_3() {
  # TODO(3): make cache/ with two .tmp files and keep.txt. Print the .tmp files with find -print (sorted), delete them with find -delete, then ls cache.
  echo TODO
}

task_4() {
  # TODO(4): in an empty folder, loop over *.nomatch and print "loop: <name>". Then run shopt -s nullglob, loop again, and print done.
  echo TODO
}

task_5() {
  # TODO(5): create a file named -n with touch ./-n, delete it with rm --, and print how many entries named -n remain (0).
  echo TODO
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
  # TODO(17): write plain text and a red ANSI text (\033[31m) to ansi.txt with printf. Show it with cat -v, then print how many lines contain the escape character.
  echo TODO
}

"$@"
