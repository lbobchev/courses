#!/usr/bin/env bash
set -euo pipefail
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

task_1() {
  head -n 3 lines.txt
}

task_2() {
  tail -n 2 lines.txt
}

task_3() {
  head -c 10 lines.txt
  echo
}

task_4() {
  cat -n lines.txt | sed -n '5,7p'
}

task_5() {
  sed -n '5,7p;7q' lines.txt
}

task_6() {
  wc -l <lines.txt
}

is_binary() {
  local total clean
  total=$(head -c 8192 -- "$1" | wc -c)
  clean=$(head -c 8192 -- "$1" | tr -d '\000' | wc -c)
  [ "$total" -ne "$clean" ]
}

task_7() {
  local f
  for f in lines.txt empty.txt binary.bin utf8.txt; do
    if is_binary "$f"; then echo "$f: binary"; else echo "$f: text"; fi
  done
}

task_8() {
  local f
  for f in lines.txt utf8.txt latin1.txt; do
    if iconv -f UTF-8 -t UTF-8 "$f" >/dev/null 2>&1; then echo "$f: valid"; else echo "$f: invalid"; fi
  done
}

task_9() {
  iconv -f ISO-8859-1 -t UTF-8 latin1.txt
}

task_10() {
  echo "CR lines: $(grep -c $'\r' crlf.txt)"
  echo "bytes without CR: $(tr -d '\r' <crlf.txt | wc -c)"
}

task_11() {
  local f
  for f in lines.txt no_newline.txt; do
    if [ -z "$(tail -c 1 "$f")" ]; then echo "$f: ends with newline"; else echo "$f: missing final newline"; fi
  done
}

task_12() {
  "$ROOT/bin/peek" lines.txt 5 7
}

task_13() {
  "$ROOT/bin/peek" lines.txt 19
}

task_14() {
  "$ROOT/bin/peek" lines.txt 18 30
}

task_15() {
  "$ROOT/bin/peek" lines.txt 30 31 2>&1 || echo "exit: $?"
}

task_16() {
  "$ROOT/bin/peek" binary.bin 1 2 2>&1 || echo "exit: $?"
}

task_17() {
  "$ROOT/bin/peek" nofile.txt 1 2 2>&1 || echo "exit: $?"
}

task_18() {
  "$ROOT/bin/peek" lines.txt 0 3 2>&1 || echo "exit: $?"
}

task_19() {
  "$ROOT/bin/peek" long.txt 1 1
}

task_20() {
  "$ROOT/bin/peek" empty.txt 1 3 2>&1 || echo "exit: $?"
}

"$@"
