#!/usr/bin/env bash
set -euo pipefail
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

task_1() {
  # TODO(1): Change DEBUG=false to DEBUG=true in app.conf in place and keep a backup with the suffix .bak (form that works with GNU and BSD sed). Print app.conf, then the DEBUG line of the backup.
  echo TODO
}

task_2() {
  # TODO(2): In urls.txt, replace http://old.example.com/api with https://new.example.com/v2 in place. Use a delimiter other than the slash. Print the file.
  echo TODO
}

task_3() {
  # TODO(3): In template.txt, replace every NAME with the literal text R&D in place. Print the file.
  echo TODO
}

task_4() {
  # TODO(4): In names.py, replace old_name with new_name on lines 2 and 3 only (first match on each line). Print the file.
  echo TODO
}

task_5() {
  # TODO(5): Write hello.sh with a quoted here-document (the text of the script keeps $HOME), make it executable, run it with HOME=/demo.
  echo TODO
}

task_6() {
  # TODO(6): Print a unified diff of old.txt and new.txt with the labels a/target.txt and b/target.txt. diff exits with 1 when the files differ; keep the task alive.
  echo TODO
}

task_7() {
  # TODO(7): Apply fix.patch with patch -p1, then print target.txt.
  echo TODO
}

task_8() {
  # TODO(8): Run patch --dry-run -p1 with bad.patch, hide its output, print "exit: N", then print the first 2 lines of target.txt (they stay unchanged).
  echo TODO
}

task_9() {
  # TODO(9): In dots.txt, replace the literal text a.b (not a regex) with X in place, with perl -pi. Pass the text by environment variables OLD and NEW. Print the file.
  echo TODO
}

task_10() {
  # TODO(10): Write {"version": 2} and a newline to config.json atomically: write a temp file from mktemp in the same folder, then mv it. Print config.json, then print how many files have a name that starts with config.json.
  echo TODO
}

match_count() {
  # TODO(11): Print how many times the fixed text $2 occurs in the file $1 (not how many lines).
  echo 0
}

task_11() {
  echo "lines: $(grep -cF old_name names.py)"
  echo "matches: $(match_count names.py old_name)"
  echo "exact: $(match_count one.txt zero)"
}

task_12() {
  "$ROOT/bin/replace_once" app.conf 'DEBUG=false' 'DEBUG=true'
  cat app.conf
}

task_13() {
  "$ROOT/bin/replace_once" app.conf 'DEBUG=maybe' 'DEBUG=true' 2>&1 || echo "exit: $?"
}

task_14() {
  "$ROOT/bin/replace_once" dup.txt 'x=' 'y=' 2>&1 || echo "exit: $?"
  cat dup.txt
}

task_15() {
  "$ROOT/bin/replace_once" special.txt 'a/b&c\d' 'x&y/\1' >/dev/null
  cat special.txt
}

task_16() {
  "$ROOT/bin/replace_once" multi.txt $'start\nmiddle' $'begin\nmid' >/dev/null
  cat multi.txt
}

task_17() {
  "$ROOT/bin/replace_once" nonl.txt last LAST >/dev/null
  tail -c 5 nonl.txt | od -An -c
}

task_18() {
  "$ROOT/bin/replace_once" script.sh v1 v2 >/dev/null
  stat -c %a script.sh
}

task_19() {
  "$ROOT/bin/replace_once" blob.bin data DATA 2>&1 || echo "exit: $?"
}

task_20() {
  "$ROOT/bin/replace_once" app.conf 2>&1 || echo "exit: $?"
  "$ROOT/bin/replace_once" missing.txt a b 2>&1 || echo "exit: $?"
}

task_21() {
  "$ROOT/bin/replace_once" dup.txt 'x=' 'y=' >/dev/null 2>&1 || true
  ls -A | grep -c replace_once || true
}

"$@"
