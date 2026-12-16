#!/bin/sh
passed=0
failed=0
name="/clang-course-script-$$"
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

seq 1 200 > "$out.in"
timeout 20 ./producer "$name" < "$out.in" 2>/dev/null &
producer=$!
timeout 20 ./consumer "$name" > "$out"
consumer_rc=$?
wait "$producer"
producer_rc=$?
check "consumer exit status is 0" "$(yesno [ "$consumer_rc" -eq 0 ])"
check "producer exit status is 0" "$(yesno [ "$producer_rc" -eq 0 ])"
check "consumer printed the 200 lines in order" "$(yesno cmp -s "$out" "$out.in")"
check "the segment is gone" "$(yesno test ! -e "/dev/shm$name")"
rm -f "/dev/shm$name"

( sleep 1 ) | timeout 20 ./producer "$name" 2>/dev/null &
first=$!
sleep 0.3
timeout 20 ./producer "$name" < /dev/null 2>/dev/null
second_rc=$?
check "a second producer on the same name fails with 1" "$(yesno [ "$second_rc" -eq 1 ])"
wait "$first"
first_rc=$?
check "the first producer exits 0" "$(yesno [ "$first_rc" -eq 0 ])"
check "the segment is gone after both" "$(yesno test ! -e "/dev/shm$name")"
rm -f "/dev/shm$name"

printf 'alpha\n\nlast line without newline' | timeout 20 ./producer "$name" 2>/dev/null &
producer=$!
timeout 20 ./consumer "$name" > "$out"
wait "$producer"
printf 'alpha\n\nlast line without newline\n' > "$out.in"
check "empty lines and a missing final newline are kept" "$(yesno cmp -s "$out" "$out.in")"
rm -f "/dev/shm$name"

rm -f "$out" "$out.in"
echo "$passed passed, $failed failed"
[ "$failed" -eq 0 ]
