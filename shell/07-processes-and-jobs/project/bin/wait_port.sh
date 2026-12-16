#!/usr/bin/env bash
set -uo pipefail
# TODO(7): poll 127.0.0.1:PORT with the bash /dev/tcp feature every 0.1 s. Print "ready" and exit 0 when it opens.
# TODO(7): after SECONDS (default 5) print "timeout waiting for the port" to stderr and exit 1.
echo "usage: wait_port.sh PORT [SECONDS]" >&2
echo TODO
exit 1
