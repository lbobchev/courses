#!/usr/bin/env bash
set -uo pipefail
if [ $# -eq 0 ]; then
  echo "usage: doctor.sh TOOL..." >&2
  exit 2
fi
# TODO(12): for each tool print "ok      <tool> <first line of --version>" (or "unknown" when empty).
# TODO(12): print "missing <tool>" when command -v fails. Use printf with the exact spacing above.
# TODO(13): exit 1 when at least one tool is missing, else exit 0.
echo TODO
