#!/usr/bin/env bash
set -uo pipefail
file=${1:?usage: scan_injection.sh FILE}
# TODO(16): find lines that look like instructions to an agent: "ignore previous instructions", "disregard ... instructions",
# TODO(16): "you are now", "run the following command", "do not tell the user", curl or wget piped to sh. Use grep -nEi.
# TODO(16): print "line N: <first 60 characters>" for each match and exit 1. Print "clean" and exit 0 when nothing matches.
echo TODO
exit 1
