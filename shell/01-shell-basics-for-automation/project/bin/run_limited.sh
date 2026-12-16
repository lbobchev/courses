#!/usr/bin/env bash
set -uo pipefail
if [ $# -lt 2 ]; then
  echo "usage: run_limited.sh SECONDS COMMAND [ARG...]" >&2
  exit 2
fi
secs=$1
shift
# TODO(9): run "$@" under timeout "$secs", with stdout and stderr joined in a temp file and stdin from /dev/null.
# TODO(9): print "exit: N" (for 124 print "exit: 124 (timeout after Ns)"), then "last 3 lines:" and the last 3 output lines.
# TODO(9): remove the temp file on exit and exit with the command's exit code.
echo TODO
