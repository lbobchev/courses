#!/usr/bin/env bash
set -uo pipefail
if [ $# -eq 0 ]; then
  echo "usage: doctor.sh TOOL..." >&2
  exit 2
fi
status=0
for tool in "$@"; do
  if command -v "$tool" >/dev/null 2>&1; then
    version=$("$tool" --version 2>&1 | head -n 1)
    printf 'ok      %s %s\n' "$tool" "${version:-unknown}"
  else
    printf 'missing %s\n' "$tool"
    status=1
  fi
done
exit "$status"
