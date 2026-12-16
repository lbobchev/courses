#!/bin/sh
set -u
cd "$(dirname "$0")/.." || exit 2

passed=0
failed=0
pid=""
work=$(mktemp -d)

check() {
    if [ "$2" = "yes" ]; then
        passed=$((passed + 1))
    else
        failed=$((failed + 1))
        echo "FAIL: $1"
    fi
}

cleanup() {
    [ -n "$pid" ] && kill "$pid" 2>/dev/null && wait "$pid" 2>/dev/null
    rm -rf "$work" server.log
}
trap cleanup EXIT INT TERM

unit=$(timeout 60 ./test_pathutil)
unit_rc=$?
echo "$unit"
up=$(echo "$unit" | tail -1 | awk '{print $1}')
uf=$(echo "$unit" | tail -1 | awk '{print $3}')
case "$up$uf" in
    ''|*[!0-9]*) check "unit tests ran to completion" no ;;
    *) passed=$((passed + up)); failed=$((failed + uf)) ;;
esac
check "unit test exit code" "$([ "$unit_rc" = 0 ] && echo yes || echo no)"

box="$work/box"
mkdir -p "$box/sub"
printf 'hello sandbox\n' > "$box/index.html"
printf 'plain text\n' > "$box/sub/note.txt"
printf 'top secret\n' > "$work/secret.txt"
ln -s ../secret.txt "$box/link_out"
ln -s /etc/passwd "$box/link_abs"
ln -s .. "$box/dir_out"
head -c 300000 /dev/urandom > "$box/big.bin"

status() {
    curl -s --path-as-is --http1.1 --max-time 5 -o /dev/null -w '%{http_code}' "http://127.0.0.1:$port$1"
}

run_suite() {
    mode=$1
    ./secure_server 0 "$box" $mode > server.log 2>&1 &
    pid=$!
    port=""
    i=0
    while [ $i -lt 50 ]; do
        port=$(sed -n 's/^listening on port \([0-9]*\) .*/\1/p' server.log 2>/dev/null)
        [ -n "$port" ] && break
        i=$((i + 1))
        sleep 0.1
    done
    check "[$mode] server starts" "$([ -n "$port" ] && echo yes || echo no)"
    [ -n "$port" ] || return

    check "[$mode] GET / serves index.html" "$([ "$(status /)" = 200 ] && echo yes || echo no)"
    body=$(curl -s --path-as-is --max-time 5 "http://127.0.0.1:$port/index.html")
    check "[$mode] index.html body is exact" "$([ "$body" = "hello sandbox" ] && echo yes || echo no)"
    body=$(curl -s --path-as-is --max-time 5 "http://127.0.0.1:$port/sub/note.txt")
    check "[$mode] nested file body is exact" "$([ "$body" = "plain text" ] && echo yes || echo no)"
    ct=$(curl -s --path-as-is -D - -o /dev/null "http://127.0.0.1:$port/sub/note.txt" | tr -d '\r' | sed -n 's/^Content-Type: //p')
    check "[$mode] content type is text/plain" "$([ "$ct" = "text/plain" ] && echo yes || echo no)"
    curl -s --path-as-is --max-time 5 -o "$work/big.out" "http://127.0.0.1:$port/big.bin"
    check "[$mode] 300000-byte file arrives intact" "$(cmp -s "$work/big.out" "$box/big.bin" && echo yes || echo no)"
    check "[$mode] query string is ignored" "$([ "$(status '/index.html?x=1')" = 200 ] && echo yes || echo no)"

    check "[$mode] missing file gives 404" "$([ "$(status /nope.txt)" = 404 ] && echo yes || echo no)"
    check "[$mode] directory gives 404" "$([ "$(status /sub)" = 404 ] && echo yes || echo no)"

    check "[$mode] ../secret.txt gives 403" "$([ "$(status /../secret.txt)" = 403 ] && echo yes || echo no)"
    check "[$mode] ../../etc/passwd gives 403" "$([ "$(status /../../etc/passwd)" = 403 ] && echo yes || echo no)"
    check "[$mode] sub/../../secret.txt gives 403" "$([ "$(status /sub/../../secret.txt)" = 403 ] && echo yes || echo no)"
    check "[$mode] %2e%2e encoded gives 403" "$([ "$(status /%2e%2e/secret.txt)" = 403 ] && echo yes || echo no)"
    check "[$mode] %2e%2e%2f encoded gives 403" "$([ "$(status /%2e%2e%2fsecret.txt)" = 403 ] && echo yes || echo no)"
    check "[$mode] mixed-case %2E%2e gives 403" "$([ "$(status /%2E%2e/secret.txt)" = 403 ] && echo yes || echo no)"
    check "[$mode] symlink to a file outside gives 403" "$([ "$(status /link_out)" = 403 ] && echo yes || echo no)"
    check "[$mode] symlink to /etc/passwd gives 403" "$([ "$(status /link_abs)" = 403 ] && echo yes || echo no)"
    s=$(status /dir_out/secret.txt)
    check "[$mode] symlinked directory is refused (403 or 404)" "$([ "$s" = 403 ] || [ "$s" = 404 ] && echo yes || echo no)"
    check "[$mode] bad percent escape gives 400" "$([ "$(status /%zz)" = 400 ] && echo yes || echo no)"
    check "[$mode] encoded NUL gives 400" "$([ "$(status /index.html%00.txt)" = 400 ] && echo yes || echo no)"
    check "[$mode] POST gives 501" "$([ "$(curl -s -o /dev/null -w '%{http_code}' -X POST --max-time 5 "http://127.0.0.1:$port/index.html")" = 501 ] && echo yes || echo no)"
    check "[$mode] secret never in a response" "$(curl -s --path-as-is --max-time 5 "http://127.0.0.1:$port/../secret.txt" | grep -q 'top secret' && echo no || echo yes)"
    check "[$mode] server still answers after attacks" "$([ "$(status /index.html)" = 200 ] && echo yes || echo no)"

    kill "$pid" 2>/dev/null
    wait "$pid" 2>/dev/null
    pid=""
}

run_suite ""
run_suite fallback

./secure_server >/dev/null 2>&1
check "server prints usage and exits with 2" "$([ $? = 2 ] && echo yes || echo no)"

echo "$passed passed, $failed failed"
[ "$failed" = 0 ]
