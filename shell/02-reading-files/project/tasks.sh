#!/usr/bin/env bash
set -euo pipefail
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

task_1() {
  # TODO(1): Print the first 3 lines of lines.txt.
  echo TODO
}

task_2() {
  # TODO(2): Print the last 2 lines of lines.txt.
  echo TODO
}

task_3() {
  # TODO(3): Print the first 10 bytes of lines.txt, then a newline.
  echo TODO
}

task_4() {
  # TODO(4): Print lines 5 to 7 of lines.txt with their real line numbers, using cat -n and sed.
  echo TODO
}

task_5() {
  # TODO(5): Print lines 5 to 7 of lines.txt with sed, and make sed stop reading after line 7.
  echo TODO
}

task_6() {
  # TODO(6): Print only the number of lines in lines.txt (no file name).
  echo TODO
}

is_binary() {
  # TODO(7): Return success when the first 8192 bytes of the file in $1 hold a NUL byte.
  return 1
}

task_7() {
  local f
  for f in lines.txt empty.txt binary.bin utf8.txt; do
    if is_binary "$f"; then echo "$f: binary"; else echo "$f: text"; fi
  done
}

task_8() {
  # TODO(8): Print "NAME: valid" or "NAME: invalid" for each file, from the result of iconv -f UTF-8 -t UTF-8.
  echo TODO
}

task_9() {
  # TODO(9): Print latin1.txt converted from ISO-8859-1 to UTF-8.
  echo TODO
}

task_10() {
  # TODO(10): Print "CR lines: N" (lines of crlf.txt that hold a carriage return) and "bytes without CR: N".
  echo TODO
}

task_11() {
  # TODO(11): Print "NAME: ends with newline" or "NAME: missing final newline" for each file in the loop.
  echo TODO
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
