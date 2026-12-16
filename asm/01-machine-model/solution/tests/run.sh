#!/bin/sh
pass=0
fail=0
check() {
    name=$1
    want=$2
    ./"$name"
    got=$?
    if [ "$got" -eq "$want" ]; then
        pass=$((pass + 1))
    else
        fail=$((fail + 1))
        echo "FAIL $name: want $want, got $got"
    fi
}
check ex1 42
check ex2 42
check ex3 119
echo "$pass passed, $fail failed"
[ "$fail" -eq 0 ]
