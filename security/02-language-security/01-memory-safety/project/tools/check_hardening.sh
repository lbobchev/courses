#!/bin/sh
bin=${1:?usage: check_hardening.sh BINARY}
fail=0

check() {
    if eval "$2"; then
        echo "  ok: $1"
    else
        echo "  MISSING: $1"
        fail=1
    fi
}

check "PIE (position-independent executable)" \
    "readelf -h '$bin' | grep -q 'Type:.*DYN'"
check "full RELRO (GNU_RELRO and BIND_NOW)" \
    "readelf -l '$bin' | grep -q GNU_RELRO && readelf -d '$bin' | grep -Eq 'BIND_NOW|FLAGS_1.*NOW'"
check "non-executable stack" \
    "readelf -lW '$bin' | grep GNU_STACK | grep -vq 'RWE'"
check "stack protector (__stack_chk_fail)" \
    "readelf -sW '$bin' | grep -q __stack_chk_fail"
check "fortified libc calls (_chk symbols)" \
    "readelf -sW '$bin' | grep -Eq '__(snprintf|memcpy|strcpy)_chk'"
if [ "$(uname -m)" = x86_64 ]; then
    check "CET branch targets (endbr64 instructions)" \
        "objdump -d '$bin' | grep -q endbr64"
fi
exit $fail
