#!/bin/sh
RACE=""
if [ "$(go env CGO_ENABLED)" = "1" ] && command -v gcc >/dev/null 2>&1; then
  RACE="-race"
else
  echo "NOT RUN: the race detector needs cgo and a C compiler"
fi
out=$(go test $RACE -count=1 -v ./... 2>&1)
code=$?
printf '%s\n' "$out"
pass=$(printf '%s\n' "$out" | grep -c '^--- PASS:')
fail=$(printf '%s\n' "$out" | grep -c '^--- FAIL:')
echo "$pass passed, $fail failed"
if [ "$code" -ne 0 ] || [ "$fail" -ne 0 ]; then
  exit 1
fi
