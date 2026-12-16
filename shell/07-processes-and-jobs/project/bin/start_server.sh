#!/usr/bin/env bash
set -uo pipefail
# TODO(6): start "python3 -u -m http.server 0 --bind 127.0.0.1 --directory DIR" with setsid and nohup, log to server.log, stdin from /dev/null.
# TODO(6): write the PID to server.pid. Wait for "Serving HTTP" in the log, write the port to server.port, print "started".
echo "usage: start_server.sh DIR" >&2
echo TODO
exit 1
