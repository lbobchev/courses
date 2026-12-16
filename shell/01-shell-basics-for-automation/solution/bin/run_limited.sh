#!/usr/bin/env bash
set -uo pipefail
if [ $# -lt 2 ]; then
  echo "usage: run_limited.sh SECONDS COMMAND [ARG...]" >&2
  exit 2
fi
secs=$1
shift
out=$(mktemp)
trap 'rm -f "$out"' EXIT
timeout "$secs" "$@" >"$out" 2>&1 </dev/null
code=$?
if [ "$code" -eq 124 ]; then
  echo "exit: 124 (timeout after ${secs}s)"
else
  echo "exit: $code"
fi
echo "last 3 lines:"
tail -n 3 "$out"
exit "$code"
