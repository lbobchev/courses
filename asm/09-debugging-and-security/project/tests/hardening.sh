#!/bin/sh
pass=0
fail=0
dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT
src=tests/canary.c

check() {
    if eval "$2"; then
        pass=$((pass + 1))
    else
        fail=$((fail + 1))
        echo "FAIL $1"
    fi
}

gcc -O1 -S -fstack-protector-strong -o "$dir/on.s" $src
gcc -O1 -S -fno-stack-protector -o "$dir/off.s" $src
check "canary is read from fs:40" "grep -q 'fs:40' $dir/on.s"
check "canary check calls __stack_chk_fail" "grep -q '__stack_chk_fail' $dir/on.s"
check "no canary without the flag" "! grep -q '__stack_chk_fail' $dir/off.s"

gcc -O1 -S -fcf-protection=full -o "$dir/cet.s" $src
gcc -O1 -S -fcf-protection=none -o "$dir/nocet.s" $src
check "endbr64 with -fcf-protection=full" "grep -q endbr64 $dir/cet.s"
check "no endbr64 with -fcf-protection=none" "! grep -q endbr64 $dir/nocet.s"

gcc -O1 -fPIE -pie -o "$dir/pie" $src
gcc -O1 -no-pie -o "$dir/nopie" $src
check "PIE file type is DYN" "readelf -h $dir/pie | grep -q 'Type:.*DYN'"
check "non-PIE file type is EXEC" "readelf -h $dir/nopie | grep -q 'Type:.*EXEC'"

check "test binary stack is not executable" "readelf -lW test_bin | grep GNU_STACK | grep -q ' RW '"

echo "$pass passed, $fail failed"
[ "$fail" -eq 0 ]
