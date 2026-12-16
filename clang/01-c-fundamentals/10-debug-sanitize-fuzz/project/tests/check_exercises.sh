#!/bin/sh
passed=0
failed=0
tmp=${TMPDIR:-/tmp}/exercises.$$
mkdir -p "$tmp"

check() {
    name=$1
    flags=$2
    pattern=$3
    gcc -std=c23 -g -O0 $flags -o "$tmp/$name" "exercises/$name.c" 2>"$tmp/$name.cc"
    "$tmp/$name" >"$tmp/$name.out" 2>&1
    status=$?
    if [ "$status" -ne 0 ] && grep -q "$pattern" "$tmp/$name.out"; then
        passed=$((passed + 1))
    else
        failed=$((failed + 1))
        echo "FAIL $name: expected a report with '$pattern' (exit status $status)" >&2
    fi
}

UB="-fsanitize=undefined -fno-sanitize-recover=undefined"
check heap_overflow "-fsanitize=address" "heap-buffer-overflow"
check use_after_free "-fsanitize=address" "heap-use-after-free"
check leak "-fsanitize=address" "detected memory leaks"
check signed_overflow "$UB" "signed integer overflow"

if command -v valgrind >/dev/null 2>&1; then
    gcc -std=c23 -g -O0 -o "$tmp/uninitialized" exercises/uninitialized.c
    valgrind -q --error-exitcode=9 "$tmp/uninitialized" >"$tmp/uninit.out" 2>&1
    status=$?
    if [ "$status" -eq 9 ] && grep -q "uninitialised value" "$tmp/uninit.out"; then
        passed=$((passed + 1))
    else
        failed=$((failed + 1))
        echo "FAIL uninitialized: valgrind did not report an uninitialised value" >&2
    fi
else
    echo "SKIP valgrind exercise: valgrind is not installed" >&2
fi

rm -rf "$tmp"
echo "$passed passed, $failed failed"
[ "$failed" -eq 0 ]
