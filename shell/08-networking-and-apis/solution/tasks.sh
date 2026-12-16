#!/usr/bin/env bash
set -euo pipefail
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
BIN="$ROOT/bin"
BASE="http://127.0.0.1:${PORT:-0}"

task_1() {
  curl -sS "$BASE/users.json" | jq -r '.[].name'
}

task_2() {
  curl -s -o /dev/null -w '%{http_code}\n' "$BASE/missing"
}

task_3() {
  code=0
  curl -sSf -o /dev/null "$BASE/missing" 2>/dev/null || code=$?
  echo "curl exit: $code"
}

task_4() {
  curl -sS -o users_copy.json "$BASE/users.json"
  wc -c < users_copy.json
  jq length users_copy.json
}

task_5() {
  curl -s -o /dev/null -w '%{http_code}\n' "$BASE/auth"
  curl -sS -H "Authorization: Bearer $API_TOKEN" "$BASE/auth"
  echo
}

task_6() {
  curl -sS --data '{"a":1}' -H 'Content-Type: application/json' "$BASE/echo" |
    jq -r '.method, .content_type, .body'
}

task_7() {
  curl -sS -F 'note=@secret.txt' "$BASE/upload"
  echo
  curl -sS --form-string 'note=@secret.txt' "$BASE/upload"
  echo
}

task_8() {
  curl -sSf --retry 3 --retry-delay 1 "$BASE/flaky?key=task8"
  echo
}

task_9() {
  code=0
  curl -sS --max-time 1 "$BASE/slow" 2>/dev/null || code=$?
  echo "curl exit: $code"
}

task_10() {
  curl -s -o /dev/null -w '%{http_code} %{redirect_url}\n' "$BASE/redirect" | sed "s|$BASE||"
  curl -sL -o /dev/null -w '%{http_code} %{url_effective}\n' "$BASE/redirect" | sed "s|$BASE||"
}

task_11() {
  curl -sS "$BASE/users.json" | jq -r --arg role dev '.[] | select(.role == $role) | .name'
  curl -sS "$BASE/users.json" | jq -c --arg role dev '[.[] | select(.role == $role)] | length'
}

task_12() {
  SHIM_DIR="$PWD/shim" PATH="$PWD/shim:$PATH" "$BIN/call_api.sh" /auth
  echo
  echo "calls logged: $(wc -l < argv.log)"
  echo "token in argv: $(grep -c -- "$API_TOKEN" argv.log || true)"
  code=0
  env -u API_TOKEN "$BIN/call_api.sh" /auth 2>&1 || code=$?
  echo "exit: $code"
}

task_13() {
  "$BIN/redact.sh" < trace.txt
}

task_14() {
  wget -q -O - "$BASE/hello.txt"
  code=0
  wget -q -O /dev/null "$BASE/missing" || code=$?
  echo "wget exit: $code"
}

task_15() {
  code=0
  curl -s --fail-with-body "$BASE/auth" || code=$?
  echo
  echo "curl exit: $code"
}

"$@"
