#!/bin/sh
set -eu
bin=$1
fail=0
check() {
    if eval "$2"; then
        echo "ok    $1"
    else
        echo "FAIL  $1"
        fail=1
    fi
}
check "PIE (position independent executable)" "readelf -h '$bin' | grep -q 'Type:.*DYN'"
check "RELRO segment" "readelf -l '$bin' | grep -q GNU_RELRO"
check "BIND_NOW (full RELRO)" "readelf -d '$bin' | grep -q BIND_NOW"
check "non-executable stack" "readelf -l '$bin' | grep GNU_STACK | grep -qv 'RWE'"
check "stack protector" "readelf -s '$bin' | grep -q __stack_chk_fail"
check "fortify (checked functions)" "readelf -s '$bin' | grep -q '_chk'"
check "CET branch targets (endbr64)" "objdump -d '$bin' | grep -q endbr64"
exit "$fail"
