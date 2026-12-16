#!/bin/sh
set -u
cd "$(dirname "$0")/.." || exit 2

passed=0
failed=0
pids=""

check() {
    if [ "$2" = "yes" ]; then
        passed=$((passed + 1))
    else
        failed=$((failed + 1))
        echo "FAIL: $1"
    fi
}

cleanup() {
    for p in $pids; do
        kill "$p" 2>/dev/null
        wait "$p" 2>/dev/null
    done
    rm -f server4.log server6.log serverd.log
}
trap cleanup EXIT INT TERM

start_server() {
    log=$1
    shift
    ./echo_server "$@" >"$log" 2>&1 &
    pids="$pids $!"
    SERVER_PORT=""
    i=0
    while [ $i -lt 50 ]; do
        if grep -q '^listening on port' "$log" 2>/dev/null; then
            SERVER_PORT=$(sed -n 's/^listening on port \([0-9]*\)$/\1/p' "$log")
            return 0
        fi
        i=$((i + 1))
        sleep 0.1
    done
    return 1
}

unit=$(timeout 90 ./test_net)
unit_rc=$?
echo "$unit"
up=$(echo "$unit" | tail -1 | awk '{print $1}')
uf=$(echo "$unit" | tail -1 | awk '{print $3}')
case "$up$uf" in
    ''|*[!0-9]*) check "unit tests ran to completion" no ;;
    *) passed=$((passed + up)); failed=$((failed + uf)) ;;
esac
check "unit test exit code" "$([ "$unit_rc" = 0 ] && echo yes || echo no)"

start_server server4.log 127.0.0.1 0
port4=$SERVER_PORT
check "server starts on IPv4 loopback" "$([ -n "$port4" ] && echo yes || echo no)"
if [ -n "$port4" ]; then
    out=$(./echo_client 127.0.0.1 "$port4" "hello world")
    check "client gets its message back" "$([ "$out" = "Echo: hello world" ] && echo yes || echo no)"
    out=$(./echo_client 127.0.0.1 "$port4" "second client")
    check "server serves a second client after the first" "$([ "$out" = "Echo: second client" ] && echo yes || echo no)"
    big=$(head -c 100000 /dev/zero | tr '\0' 'x')
    out=$(./echo_client 127.0.0.1 "$port4" "$big")
    check "100000-byte message comes back intact" "$([ "$out" = "Echo: $big" ] && echo yes || echo no)"
    out=$(./echo_client localhost "$port4" "by name" 2>/dev/null)
    check "client connects by name (localhost)" "$([ "$out" = "Echo: by name" ] && echo yes || echo no)"
    check "server logs the peer address" "$(grep -q '^connection from 127.0.0.1:' server4.log && echo yes || echo no)"
    check "server logs the close" "$(grep -q '^closed 127.0.0.1:' server4.log && echo yes || echo no)"
fi

./echo_client 127.0.0.1 1 "x" >/dev/null 2>&1
check "client fails with exit code 1 when nothing listens" "$([ $? = 1 ] && echo yes || echo no)"
./echo_client >/dev/null 2>&1
check "client prints usage and exits with 2" "$([ $? = 2 ] && echo yes || echo no)"
./echo_server >/dev/null 2>&1
check "server prints usage and exits with 2" "$([ $? = 2 ] && echo yes || echo no)"

if python3 -c 'import socket; s=socket.socket(socket.AF_INET6); s.bind(("::1",0))' 2>/dev/null; then
    start_server server6.log ::1 0
    port6=$SERVER_PORT
    check "server starts on IPv6 loopback" "$([ -n "$port6" ] && echo yes || echo no)"
    if [ -n "$port6" ]; then
        out=$(./echo_client ::1 "$port6" "v6 hello")
        check "echo over IPv6" "$([ "$out" = "Echo: v6 hello" ] && echo yes || echo no)"
        check "server logs an IPv6 peer in brackets" "$(grep -q '^connection from \[::1\]:' server6.log && echo yes || echo no)"
    fi
    start_server serverd.log - 0
    portd=$SERVER_PORT
    check "dual-stack server starts" "$([ -n "$portd" ] && echo yes || echo no)"
    if [ -n "$portd" ]; then
        out=$(./echo_client 127.0.0.1 "$portd" "dual v4")
        check "dual-stack server answers IPv4" "$([ "$out" = "Echo: dual v4" ] && echo yes || echo no)"
        out=$(./echo_client ::1 "$portd" "dual v6")
        check "dual-stack server answers IPv6" "$([ "$out" = "Echo: dual v6" ] && echo yes || echo no)"
    fi
else
    echo "SKIP: no IPv6 loopback"
fi

echo "$passed passed, $failed failed"
[ "$failed" = 0 ]
