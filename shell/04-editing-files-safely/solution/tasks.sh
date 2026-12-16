#!/usr/bin/env bash
set -euo pipefail
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

task_1() {
  sed -i.bak 's/DEBUG=false/DEBUG=true/' app.conf
  cat app.conf
  grep DEBUG app.conf.bak
}

task_2() {
  sed -i 's|http://old.example.com/api|https://new.example.com/v2|' urls.txt
  cat urls.txt
}

task_3() {
  sed -i 's/NAME/R\&D/g' template.txt
  cat template.txt
}

task_4() {
  sed -i '2,3s/old_name/new_name/' names.py
  cat names.py
}

task_5() {
  cat >hello.sh <<'EOT'
#!/bin/sh
echo "home is $HOME"
EOT
  chmod +x hello.sh
  HOME=/demo ./hello.sh
}

task_6() {
  diff -u --label a/target.txt --label b/target.txt old.txt new.txt || true
}

task_7() {
  patch -p1 <fix.patch
  cat target.txt
}

task_8() {
  local code=0
  patch --dry-run -p1 <bad.patch >/dev/null 2>&1 || code=$?
  echo "exit: $code"
  head -n 2 target.txt
}

task_9() {
  OLD='a.b' NEW='X' perl -pi -e 's/\Q$ENV{OLD}\E/$ENV{NEW}/g' dots.txt
  cat dots.txt
}

task_10() {
  local tmp
  tmp=$(mktemp ./config.json.XXXXXX)
  printf '{"version": 2}\n' >"$tmp"
  mv "$tmp" config.json
  cat config.json
  ls | grep -c '^config.json'
}

match_count() {
  grep -oF -- "$2" "$1" | wc -l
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
