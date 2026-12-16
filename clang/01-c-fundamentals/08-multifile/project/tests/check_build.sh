#!/bin/sh
passed=0
failed=0

check() {
    if [ "$2" = "yes" ]; then
        passed=$((passed + 1))
    else
        failed=$((failed + 1))
        echo "FAIL $1" >&2
    fi
}

yes_if() {
    if "$@" >/dev/null 2>&1; then echo yes; else echo no; fi
}

make -s clean >/dev/null 2>&1
make -s build/libwc.a >/dev/null 2>&1

check "library file exists" "$(yes_if test -f build/libwc.a)"
members=$(ar t build/libwc.a 2>/dev/null | sort | tr '\n' ' ')
check "library holds counter.o and report.o" "$([ "$members" = "counter.o report.o " ] && echo yes || echo no)"
check "dependency file for counter" "$(yes_if test -f build/counter.d)"
check "dependency file lists the public header" "$(yes_if grep -q include/counter.h build/counter.d)"

touch include/counter.h
plan=$(make -n build/libwc.a 2>/dev/null)
check "header change rebuilds counter.c" "$(echo "$plan" | grep -q 'src/counter.c' && echo yes || echo no)"
check "header change rebuilds report.c" "$(echo "$plan" | grep -q 'src/report.c' && echo yes || echo no)"

make -s build/libwc.a >/dev/null 2>&1
touch src/report.c
plan=$(make -n build/libwc.a 2>/dev/null)
check "report.c change rebuilds report.c" "$(echo "$plan" | grep -q 'src/report.c' && echo yes || echo no)"
check "report.c change does not rebuild counter.c" "$(echo "$plan" | grep -q 'src/counter.c' && echo no || echo yes)"

make -s build/libwc.a >/dev/null 2>&1
plan=$(make -n build/libwc.a 2>/dev/null)
check "nothing to do after a build" "$(echo "$plan" | grep -q 'gcc' && echo no || echo yes)"

echo "$passed passed, $failed failed"
[ "$failed" -eq 0 ]
