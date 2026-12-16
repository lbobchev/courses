#!/bin/bash
set -u
cd "$(dirname "$0")/.." || exit 2

passed=0
failed=0
pids=""
root=.testroot
outside=.testoutside

check() {
    if [ "$2" = "yes" ]; then
        passed=$((passed + 1))
    else
        failed=$((failed + 1))
        echo "FAIL: $1"
    fi
}

yn() {
    if "$@"; then echo yes; else echo no; fi
}

cleanup() {
    for p in $pids; do
        kill "$p" 2>/dev/null
        wait "$p" 2>/dev/null
    done
    rm -rf "$root" "$outside" server.log
}
trap cleanup EXIT INT TERM

unit=$(timeout 60 ./test_http)
unit_rc=$?
echo "$unit"
up=$(echo "$unit" | tail -1 | awk '{print $1}')
uf=$(echo "$unit" | tail -1 | awk '{print $3}')
case "$up$uf" in
    ''|*[!0-9]*) check "unit tests ran to completion" no ;;
    *) passed=$((passed + up)); failed=$((failed + uf)) ;;
esac
check "unit test exit code" "$(yn [ "$unit_rc" = 0 ])"

rm -rf "$root" "$outside"
mkdir -p "$root/sub" "$outside"
printf '<html>home</html>\n' >"$root/index.html"
printf 'hello text\n' >"$root/hello.txt"
printf 'in sub\n' >"$root/sub/page.html"
printf 'with space\n' >"$root/space name.txt"
printf 'subindex\n' >"$root/sub/index.html"
head -c 200000 /dev/urandom >"$root/big.bin"
printf 'TOP SECRET\n' >"$outside/secret.txt"
ln -s "../$outside/secret.txt" "$root/link.txt"
ln -s "../$outside" "$root/linkdir"
chmod 000 "$outside/secret.txt"
printf 'locked\n' >"$root/locked.txt"
chmod 000 "$root/locked.txt"

./http_server "$root" 127.0.0.1 0 >server.log 2>&1 &
pids="$pids $!"
port=""
i=0
while [ $i -lt 50 ]; do
    port=$(sed -n 's/^listening on port \([0-9]*\),.*/\1/p' server.log)
    [ -n "$port" ] && break
    i=$((i + 1))
    sleep 0.1
done
check "server starts on 127.0.0.1" "$([ -n "$port" ] && echo yes || echo no)"
[ -n "$port" ] || { echo "$passed passed, $failed failed"; exit 1; }

req() {
    printf '%b' "$1" | timeout 10 ./rawclient "${@:2}" 127.0.0.1 "$port" 2>/dev/null
}

status_of() {
    printf '%b' "$1" | timeout 10 ./rawclient 127.0.0.1 "$port" 2>/dev/null | head -1 | tr -d '\r'
}

resp=$(status_of 'GET / HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n')
check "GET / returns 200" "$([ "$resp" = "HTTP/1.1 200 OK" ] && echo yes || echo no)"
body=$(req 'GET / HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n' -b)
check "GET / serves index.html" "$([ "$body" = "<html>home</html>" ] && echo yes || echo no)"
full=$(req 'GET /hello.txt HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n')
check "Content-Type for .txt" "$(echo "$full" | grep -q '^Content-Type: text/plain; charset=utf-8' && echo yes || echo no)"
check "Content-Length for hello.txt" "$(echo "$full" | grep -q '^Content-Length: 11' && echo yes || echo no)"
check "Connection: close echoed" "$(echo "$full" | grep -q '^Connection: close' && echo yes || echo no)"
body=$(req 'GET /sub/ HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n' -b)
check "directory URL serves its index.html" "$([ "$body" = "subindex" ] && echo yes || echo no)"
body=$(req 'GET /sub/page.html?x=1#f HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n' -b)
check "query string and fragment are ignored" "$([ "$body" = "in sub" ] && echo yes || echo no)"
body=$(req 'GET /space%20name.txt HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n' -b)
check "percent-encoded space in the path" "$([ "$body" = "with space" ] && echo yes || echo no)"

req 'GET /big.bin HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n' -b >big.out
check "200000-byte file comes back intact" "$(yn cmp -s big.out "$root/big.bin")"
rm -f big.out

head_out=$(req 'HEAD /hello.txt HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n')
check "HEAD returns 200" "$(echo "$head_out" | head -1 | grep -q '200 OK' && echo yes || echo no)"
check "HEAD has Content-Length" "$(echo "$head_out" | grep -q '^Content-Length: 11' && echo yes || echo no)"
check "HEAD has no body" "$(echo "$head_out" | grep -q 'hello text' && echo no || echo yes)"

check "missing file returns 404" "$([ "$(status_of 'GET /nope.txt HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n')" = "HTTP/1.1 404 Not Found" ] && echo yes || echo no)"
check "POST returns 405" "$([ "$(status_of 'POST /hello.txt HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n')" = "HTTP/1.1 405 Method Not Allowed" ] && echo yes || echo no)"
check "405 has an Allow header" "$(req 'POST / HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n' | grep -q '^Allow: GET, HEAD' && echo yes || echo no)"
check "unknown method returns 501" "$([ "$(status_of 'BREW /pot HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n')" = "HTTP/1.1 501 Not Implemented" ] && echo yes || echo no)"
check "request with a body returns 400" "$([ "$(status_of 'POST /x HTTP/1.1\r\nHost: x\r\nContent-Length: 3\r\n\r\nabc')" = "HTTP/1.1 400 Bad Request" ] && echo yes || echo no)"
check "garbage returns 400" "$([ "$(status_of 'GARBAGE\r\n\r\n')" = "HTTP/1.1 400 Bad Request" ] && echo yes || echo no)"
check "HTTP/1.1 without Host returns 400" "$([ "$(status_of 'GET / HTTP/1.1\r\n\r\n')" = "HTTP/1.1 400 Bad Request" ] && echo yes || echo no)"
check "HTTP/2.0 returns 505" "$([ "$(status_of 'GET / HTTP/2.0\r\nHost: x\r\n\r\n')" = "HTTP/1.1 505 HTTP Version Not Supported" ] && echo yes || echo no)"

long=$(head -c 2000 /dev/zero | tr '\0' 'a')
check "long URI returns 414" "$([ "$(status_of "GET /$long HTTP/1.1\r\nHost: x\r\n\r\n")" = "HTTP/1.1 414 URI Too Long" ] && echo yes || echo no)"
bighdr=$(head -c 9000 /dev/zero | tr '\0' 'b')
check "huge header returns 431" "$([ "$(status_of "GET / HTTP/1.1\r\nHost: x\r\nX-Big: $bighdr\r\n\r\n")" = "HTTP/1.1 431 Request Header Fields Too Large" ] && echo yes || echo no)"

check "../ traversal is rejected" "$([ "$(status_of 'GET /../.testoutside/secret.txt HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n')" = "HTTP/1.1 400 Bad Request" ] && echo yes || echo no)"
check "encoded %2e%2e traversal is rejected" "$([ "$(status_of 'GET /%2e%2e/.testoutside/secret.txt HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n')" = "HTTP/1.1 400 Bad Request" ] && echo yes || echo no)"
check "encoded slash traversal is rejected" "$([ "$(status_of 'GET /sub/..%2f..%2f.testoutside/secret.txt HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n')" = "HTTP/1.1 400 Bad Request" ] && echo yes || echo no)"
check "encoded NUL is rejected" "$([ "$(status_of 'GET /hello.txt%00.png HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n')" = "HTTP/1.1 400 Bad Request" ] && echo yes || echo no)"
out=$(req 'GET /link.txt HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n')
check "symlink to a file outside the root returns 404" "$(echo "$out" | head -1 | grep -q ' 404 ' && echo yes || echo no)"
out=$(req 'GET /linkdir/secret.txt HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n')
check "symlink to a directory outside the root returns 404" "$(echo "$out" | head -1 | grep -q ' 404 ' && echo yes || echo no)"
check "the secret never appears in any response" "$(echo "$out" | grep -q 'TOP SECRET' && echo no || echo yes)"
if [ "$(id -u)" != 0 ]; then
    check "unreadable file returns 403" "$([ "$(status_of 'GET /locked.txt HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n')" = "HTTP/1.1 403 Forbidden" ] && echo yes || echo no)"
else
    echo "SKIP: running as root, 403 test"
fi

two=$(req 'GET /hello.txt HTTP/1.1\r\nHost: x\r\n\r\nGET /sub/page.html HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n')
check "keep-alive: two responses on one connection" "$([ "$(echo "$two" | grep -c '^HTTP/1.1 200 OK')" = 2 ] && echo yes || echo no)"
check "keep-alive: both bodies arrive" "$(echo "$two" | grep -q 'hello text' && echo "$two" | grep -q 'in sub' && echo yes || echo no)"
out=$(req 'GET /hello.txt HTTP/1.0\r\n\r\n')
check "HTTP/1.0 closes by default" "$(echo "$out" | grep -q '^Connection: close' && echo yes || echo no)"
out=$(req 'GET / HTTP/1.1\r\nHost: x\r\n\r\n' -s 5)
check "request split in 5-byte pieces is parsed" "$(echo "$out" | head -1 | grep -q ' 200 ' && echo yes || echo no)"
check "the server still runs after the bad requests" "$(yn kill -0 "${pids##* }")"
check "the server logs requests" "$(grep -q '^GET /hello.txt -> 200' server.log && echo yes || echo no)"

echo "$passed passed, $failed failed"
[ "$failed" = 0 ]
