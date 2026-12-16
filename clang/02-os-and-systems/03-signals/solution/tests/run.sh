#!/bin/sh
passed=0
failed=0
out=out.tmp

check() {
    if [ "$2" = "yes" ]; then
        passed=$((passed + 1))
    else
        failed=$((failed + 1))
        echo "FAIL: $1" >&2
    fi
}

yesno() {
    if "$@"; then echo yes; else echo no; fi
}

./signals 40 > "$out" &
pid=$!
( sleep 10; kill -KILL "$pid" 2>/dev/null ) &
watchdog=$!
sleep 0.7
zombies=$(ps -o stat= --ppid "$pid" 2>/dev/null | grep -c '^Z')
kids=$(ps -o stat= --ppid "$pid" 2>/dev/null | grep -c .)
kill -INT "$pid" 2>/dev/null
wait "$pid"
rc=$?
kill "$watchdog" 2>/dev/null

check "exit status is 0 after SIGINT" "$(yesno [ "$rc" -eq 0 ])"
check "output has the shutdown line" "$(yesno grep -q '^Shutting down\.\.\.$' "$out")"
dots=$(tr -cd '.' < "$out" | wc -c)
check "at least 10 dots were printed" "$(yesno [ "$dots" -ge 10 ])"
check "no zombie child while running" "$(yesno [ "$zombies" -eq 0 ])"
check "children existed while running" "$(yesno [ "$kids" -ge 1 ])"
check "no signals process is left" "$(yesno test -z "$(pgrep -x signals)")"

./signals 40 > "$out" &
pid=$!
sleep 0.3
kill -TERM "$pid" 2>/dev/null
wait "$pid"
rc=$?
check "SIGTERM keeps the default action (exit 143)" "$(yesno [ "$rc" -eq 143 ])"
sleep 0.5
check "no orphan after SIGTERM test" "$(yesno test -z "$(pgrep -x signals)")"

./signals 0 > "$out" 2>&1
rc=$?
check "a bad tick value gives status 2" "$(yesno [ "$rc" -eq 2 ])"

rm -f "$out"
echo "$passed passed, $failed failed"
[ "$failed" -eq 0 ]
