#!/bin/sh
out=$(./test_bin)
status=$?
echo "$out" | grep FAIL
last=$(echo "$out" | tail -n 1)
pass=$(echo "$last" | awk '{print $1}')
fail=$(echo "$last" | awk '{print $3}')
[ "$status" -ge 2 ] && fail=$((fail + 1))

answer() {
    n=$1
    shift
    line=$(grep -i "^A$n:" QUESTIONS.md | head -n 1 | cut -d: -f2-)
    for word in "$@"; do
        if ! echo "$line" | grep -qi -- "$word"; then
            fail=$((fail + 1))
            echo "FAIL A$n: the answer needs the word '$word'"
            return
        fi
    done
    pass=$((pass + 1))
}

answer 1 cmov
answer 2 lea
answer 3 rbp
answer 4 16 price
answer 5 tail
answer 6 pointer
answer 7 stack
answer 8 saved
answer 9 unsigned

echo "$pass passed, $fail failed"
[ "$fail" -eq 0 ]
