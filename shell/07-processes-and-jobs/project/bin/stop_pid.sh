#!/usr/bin/env bash
set -uo pipefail
# TODO(8): read the PID. If the process is not alive print "not running". Otherwise send TERM and wait up to 2 s.
# TODO(9): print "stopped (TERM)". If the process is still alive, send KILL and print "stopped (KILL)".
echo "usage: stop_pid.sh PIDFILE" >&2
echo TODO
exit 1
