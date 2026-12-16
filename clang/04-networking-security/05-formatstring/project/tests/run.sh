#!/bin/bash
set -u
cd "$(dirname "$0")/.." || exit 2

passed=0
failed=0

check() {
    if [ "$2" = "yes" ]; then
        passed=$((passed + 1))
    else
        failed=$((failed + 1))
        echo "FAIL: $1"
    fi
}

addr=$(objdump -t vuln_fmt | sed -n 's/.*\scan_win$/&/p')
check "vuln_fmt has a can_win symbol" "$([ -n "$addr" ] && echo yes || echo no)"

out=$(timeout 5 python3 exploit_fmt.py 2>&1 | timeout 5 ./vuln_fmt 2>&1)
check "exploit_fmt.py makes vuln_fmt print 'You Win!'" "$(echo "$out" | grep -q 'You Win!' && echo yes || echo no)"

out=$(printf 'hello\n' | timeout 5 ./vuln_fmt 2>&1)
check "vuln_fmt with normal input does not win" "$(echo "$out" | grep -q 'You Win!' && echo no || echo yes)"
check "vuln_fmt with normal input echoes it" "$(echo "$out" | grep -q 'hello' && echo yes || echo no)"

out=$(printf '%%x.%%x.%%x\n' | timeout 5 ./vuln_fmt 2>&1)
rc=$?
check "vuln_fmt leaks stack words for %x.%x.%x without crashing" "$([ "$rc" = 0 ] && echo "$out" | grep -qE '[0-9a-f]+\.[0-9a-f]+\.[0-9a-f]+' && echo yes || echo no)"

out=$(timeout 5 python3 exploit_fmt.py 2>&1 | timeout 5 ./vuln_fmt_fixed 2>&1)
rc=$?
check "exploit_fmt.py against vuln_fmt_fixed does not win" "$(echo "$out" | grep -q 'You Win!' && echo no || echo yes)"
check "vuln_fmt_fixed does not crash on the exploit payload" "$([ "$rc" != 139 ] && [ "$rc" != 134 ] && echo yes || echo no)"

out=$(printf '%%x.%%x.%%s.%%n\n' | timeout 5 ./vuln_fmt_fixed 2>&1)
rc=$?
check "vuln_fmt_fixed prints format specifiers as plain text" "$(echo "$out" | grep -q '%x.%x.%s.%n' && echo yes || echo no)"
check "vuln_fmt_fixed does not crash on format specifiers as data" "$([ "$rc" = 0 ] && echo yes || echo no)"

out=$(printf 'hello\n' | timeout 5 ./vuln_fmt_fixed 2>&1)
check "vuln_fmt_fixed with normal input echoes it" "$(echo "$out" | grep -q 'hello' && echo yes || echo no)"

echo "$passed passed, $failed failed"
[ "$failed" = 0 ]
