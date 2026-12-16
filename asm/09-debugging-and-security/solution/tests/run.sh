#!/bin/sh
pass=0
fail=0
for t in "./test_bin" "sh tests/hardening.sh"; do
    out=$($t)
    echo "$out" | grep -E '^(FAIL|SKIP)'
    last=$(echo "$out" | tail -n 1)
    p=$(echo "$last" | awk '{print $1}')
    f=$(echo "$last" | awk '{print $3}')
    pass=$((pass + p))
    fail=$((fail + f))
done
echo "$pass passed, $fail failed"
[ "$fail" -eq 0 ]
