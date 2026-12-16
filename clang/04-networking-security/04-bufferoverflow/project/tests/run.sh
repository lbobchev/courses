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

addr=$(objdump -d vuln | sed -n 's/^\([0-9a-f]*\) <win>:/\1/p')
check "vuln exports a win symbol" "$([ -n "$addr" ] && echo yes || echo no)"

out=$(timeout 5 python3 exploit.py 2>&1 | timeout 5 ./vuln 2>&1)
check "exploit.py makes vuln print 'You win!'" "$(echo "$out" | grep -q 'You win!' && echo yes || echo no)"

benign=$(printf 'hello\n' | timeout 5 ./vuln 2>&1)
check "vuln with normal input does not win" "$(echo "$benign" | grep -q 'You win!' && echo no || echo yes)"
check "vuln with normal input echoes it" "$(echo "$benign" | grep -q 'hello' && echo yes || echo no)"

out=$(timeout 5 python3 exploit.py 2>&1 | timeout 5 ./vuln_fixed 2>&1)
rc=$?
check "exploit.py against vuln_fixed does not win" "$(echo "$out" | grep -q 'You win!' && echo no || echo yes)"
check "vuln_fixed does not crash on the exploit payload" "$([ "$rc" != 139 ] && [ "$rc" != 134 ] && echo yes || echo no)"

huge=$(python3 -c "import sys; sys.stdout.buffer.write(b'B' * 100000)" 2>/dev/null | timeout 5 ./vuln_fixed 2>&1)
rc=$?
check "vuln_fixed survives a 100000-byte input" "$([ "$rc" = 0 ] && echo yes || echo no)"
check "vuln_fixed does not win on the 100000-byte input" "$(echo "$huge" | grep -q 'You win!' && echo no || echo yes)"

benign=$(printf 'hello\n' | timeout 5 ./vuln_fixed 2>&1)
check "vuln_fixed with normal input echoes it" "$(echo "$benign" | grep -q 'hello' && echo yes || echo no)"

echo "$passed passed, $failed failed"
[ "$failed" = 0 ]
