#!/usr/bin/env bash
set -u
here=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
work=$(mktemp -d)
SERVER_PID=""
cleanup() {
  if [ -n "$SERVER_PID" ]; then kill "$SERVER_PID" 2>/dev/null; wait "$SERVER_PID" 2>/dev/null; fi
  rm -rf "$work"
}
trap cleanup EXIT
export WORK="$work" LC_ALL=C
if [ -f "$here/tests/start.sh" ]; then
  source "$here/tests/start.sh"
fi
pass=0
fail=0
if [ -n "${REGEN:-}" ]; then names="$REGEN"; else names=$(cd "$here/tests/expected" && ls ./*.out | sed "s|^./||; s|\.out$||"); fi
for n in $names; do
  exp="$here/tests/expected/$n.out"
  if [ -f "$here/tests/expected/$n.needs" ] && ! command -v "$(cat "$here/tests/expected/$n.needs")" >/dev/null 2>&1; then
    echo "skip task_$n (needs $(cat "$here/tests/expected/$n.needs"))"
    continue
  fi
  dir="$work/case_$n"
  mkdir -p "$dir"
  cp -r "$here/fixtures/." "$dir/"
  if [ -f "$here/tests/setup.sh" ]; then
    (cd "$dir" && bash "$here/tests/setup.sh" "$n") >/dev/null 2>&1
  fi
  want_code=0
  if [ -f "$here/tests/expected/$n.code" ]; then want_code=$(cat "$here/tests/expected/$n.code"); fi
  (cd "$dir" && HOME="$dir" timeout 30 bash "$here/tasks.sh" "task_$n" >"$work/$n.got" 2>/dev/null </dev/null)
  got_code=$?
  if [ -n "${REGEN:-}" ]; then
    mkdir -p "$here/tests/expected"
    cp "$work/$n.got" "$exp"
    if [ "$got_code" != 0 ]; then echo "$got_code" >"$here/tests/expected/$n.code"; fi
    echo "regen task_$n exit $got_code"
    continue
  fi
  if cmp -s "$work/$n.got" "$exp" && [ "$got_code" = "$want_code" ]; then
    pass=$((pass + 1))
    echo "ok   task_$n"
  else
    fail=$((fail + 1))
    echo "FAIL task_$n (exit $got_code, want $want_code)"
    diff <(head -n 8 "$exp") <(head -n 8 "$work/$n.got") | head -n 8
  fi
done
echo "$pass passed, $fail failed"
[ "$fail" -eq 0 ]
