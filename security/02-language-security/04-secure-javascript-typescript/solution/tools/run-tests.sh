#!/bin/sh
out=$(node --test test/*.test.js 2>&1)
code=$?
printf '%s\n' "$out"
pass=$(printf '%s\n' "$out" | LC_ALL=C sed -n 's/^[^0-9a-z]*pass \([0-9][0-9]*\)$/\1/p' | tail -n 1)
fail=$(printf '%s\n' "$out" | LC_ALL=C sed -n 's/^[^0-9a-z]*fail \([0-9][0-9]*\)$/\1/p' | tail -n 1)
echo "${pass:-0} passed, ${fail:-0} failed"
if [ "$code" -ne 0 ] || [ "${fail:-1}" -ne 0 ]; then
  exit 1
fi
