#!/bin/sh
set -u
cd "$(dirname "$0")/.." || exit 2

passed=0
failed=0
pids=""
SERVER_PID=""
SERVER_PORT=""

check() {
    if [ "$2" = "yes" ]; then
        passed=$((passed + 1))
    else
        failed=$((failed + 1))
        echo "FAIL: $1"
    fi
}

stop_server() {
    if [ -n "$SERVER_PID" ]; then
        kill "$SERVER_PID" 2>/dev/null
        wait "$SERVER_PID" 2>/dev/null
        SERVER_PID=""
    fi
}

cleanup() {
    stop_server
    rm -f server.log
}
trap cleanup EXIT INT TERM

start_server() {
    ./"$1" 127.0.0.1 0 >server.log 2>&1 &
    SERVER_PID=$!
    SERVER_PORT=""
    i=0
    while [ $i -lt 50 ]; do
        SERVER_PORT=$(sed -n 's/^listening on port \([0-9]*\)$/\1/p' server.log)
        [ -n "$SERVER_PORT" ] && return 0
        i=$((i + 1))
        sleep 0.1
    done
    return 1
}

run_scenario() {
    name=$1
    out=$(timeout 90 ./chatdrv "$2" 127.0.0.1 "$SERVER_PORT" 2>&1)
    rc=$?
    echo "$out" | grep -v '^[0-9]* passed' | head -20
    p=$(echo "$out" | sed -n 's/^\([0-9]*\) passed, \([0-9]*\) failed$/\1/p' | tail -1)
    f=$(echo "$out" | sed -n 's/^\([0-9]*\) passed, \([0-9]*\) failed$/\2/p' | tail -1)
    case "$p$f" in
        ''|*[!0-9]*) check "$name: scenario $2 ran to completion" no ;;
        *) passed=$((passed + p)); failed=$((failed + f)) ;;
    esac
    check "$name: scenario $2 exit code" "$([ "$rc" = 0 ] && echo yes || echo no)"
}

unit=$(timeout 60 ./test_chat)
unit_rc=$?
echo "$unit"
up=$(echo "$unit" | tail -1 | awk '{print $1}')
uf=$(echo "$unit" | tail -1 | awk '{print $3}')
case "$up$uf" in
    ''|*[!0-9]*) check "unit tests ran to completion" no ;;
    *) passed=$((passed + up)); failed=$((failed + uf)) ;;
esac
check "unit test exit code" "$([ "$unit_rc" = 0 ] && echo yes || echo no)"

for name in chat_select chat_poll chat_epoll; do
    start_server "$name"
    check "$name starts" "$([ -n "$SERVER_PORT" ] && echo yes || echo no)"
    if [ -n "$SERVER_PORT" ]; then
        run_scenario "$name" chat
        run_scenario "$name" many
        run_scenario "$name" slow
        check "$name still runs" "$(kill -0 "$SERVER_PID" 2>/dev/null && echo yes || echo no)"
    fi
    stop_server
done

start_server chat_fork
check "chat_fork starts" "$([ -n "$SERVER_PORT" ] && echo yes || echo no)"
if [ -n "$SERVER_PORT" ]; then
    run_scenario chat_fork echo
    sleep 0.5
    zombies=$(ps -o stat= --ppid "$SERVER_PID" 2>/dev/null | grep -c Z)
    check "chat_fork leaves no zombie children" "$([ "$zombies" = 0 ] && echo yes || echo no)"
    check "chat_fork still runs" "$(kill -0 "$SERVER_PID" 2>/dev/null && echo yes || echo no)"
fi
stop_server

./chat_select >/dev/null 2>&1
check "server prints usage and exits with 2" "$([ $? = 2 ] && echo yes || echo no)"

echo "$passed passed, $failed failed"
[ "$failed" = 0 ]
