#!/usr/bin/env bash
set -euo pipefail
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
BIN="$ROOT/bin"
BASE="http://127.0.0.1:${PORT:-0}"

task_1() {
  # TODO(1): fetch $BASE/users.json quietly and print the names with jq -r.
  echo TODO
}

task_2() {
  # TODO(2): print only the HTTP status code of $BASE/missing (-s -o /dev/null -w).
  echo TODO
}

task_3() {
  # TODO(3): fetch $BASE/missing with -f, hide stderr, print "curl exit: N".
  echo TODO
}

task_4() {
  # TODO(4): save $BASE/users.json to users_copy.json with -o, print its byte count and the number of users.
  echo TODO
}

task_5() {
  # TODO(5): print the status code of $BASE/auth without a header. Then send "Authorization: Bearer $API_TOKEN" and print the body.
  echo TODO
}

task_6() {
  # TODO(6): POST {"a":1} as JSON to $BASE/echo. Print .method, .content_type, .body with jq.
  echo TODO
}

task_7() {
  # TODO(7): POST the field note=@secret.txt to $BASE/upload two times: with -F and with --form-string. Print both replies.
  echo TODO
}

task_8() {
  # TODO(8): fetch $BASE/flaky?key=task8 with up to 3 retries and a 1 s delay. The server returns 503 two times. Print the final body.
  echo TODO
}

task_9() {
  # TODO(9): fetch $BASE/slow with --max-time 1, hide stderr, print "curl exit: N".
  echo TODO
}

task_10() {
  # TODO(10): print "<code> <redirect_url>" for $BASE/redirect without -L, then "<code> <url_effective>" with -L. Remove $BASE with sed.
  echo TODO
}

task_11() {
  # TODO(11): print the names of the users with role dev with jq --arg. Then print the count as compact JSON.
  echo TODO
}

task_12() {
  # TODO(12): run bin/call_api.sh /auth with the curl shim in shim/ on PATH. Print the body, the number of calls in argv.log, and how often the token occurs in it.
  echo TODO
}

task_13() {
  # TODO(13): run bin/redact.sh on trace.txt.
  echo TODO
}

task_14() {
  # TODO(14): print the body of $BASE/hello.txt with wget. Then request $BASE/missing and print "wget exit: N".
  echo TODO
}

task_15() {
  # TODO(15): fetch $BASE/auth with --fail-with-body. Print the body and "curl exit: N".
  echo TODO
}

"$@"
