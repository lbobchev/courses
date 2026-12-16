#!/bin/sh
bin=${1:-./hello}
passed=0
failed=0

check() {
    name=$1
    expected=$2
    actual=$3
    if [ "$expected" = "$actual" ]; then
        passed=$((passed + 1))
    else
        failed=$((failed + 1))
        echo "FAIL $name: expected '$expected', got '$actual'" >&2
    fi
}

check default "Hello, world!" "$($bin)"
check name "Hello, Ada!" "$($bin Ada)"
check shout "HELLO, ADA!" "$($bin -s Ada)"
check repeat "Hello, Ada!
Hello, Ada!" "$($bin -n 2 Ada)"
check usage "Usage: $bin [-s] [-n COUNT] [NAME]" "$($bin -h)"

$bin -x >/dev/null 2>&1
check bad_option_status 2 "$?"
$bin -n 0 >/dev/null 2>&1
check bad_count_status 2 "$?"

echo "$passed passed, $failed failed"
[ "$failed" -eq 0 ]
