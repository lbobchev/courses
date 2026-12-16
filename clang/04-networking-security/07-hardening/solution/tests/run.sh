#!/bin/sh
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

yn() { if "$@" >/dev/null 2>&1; then echo yes; else echo no; fi; }

unit=$(timeout 60 ./test_input)
unit_rc=$?
echo "$unit"
up=$(echo "$unit" | tail -1 | awk '{print $1}')
uf=$(echo "$unit" | tail -1 | awk '{print $3}')
case "$up$uf" in
    ''|*[!0-9]*) check "unit tests ran to completion" no ;;
    *) passed=$((passed + up)); failed=$((failed + uf)) ;;
esac
check "unit test exit code" "$([ "$unit_rc" = 0 ] && echo yes || echo no)"

long=$(head -c 200 /dev/zero | tr '\0' 'A')

check "lab build is EXEC (no PIE)" "$(readelf -h vuln_lab | grep -q 'Type:.*EXEC' && echo yes || echo no)"
check "lab build has an executable stack" "$(readelf -lW vuln_lab | grep GNU_STACK | grep -q RWE && echo yes || echo no)"
check "lab build has no canary" "$(readelf -sW vuln_lab | grep -q __stack_chk_fail && echo no || echo yes)"

check "hard build is PIE (DYN)" "$(readelf -h vuln_hard | grep -q 'Type:.*DYN' && echo yes || echo no)"
check "hard build has a non-executable stack" "$(readelf -lW vuln_hard | grep GNU_STACK | grep -q RWE && echo no || echo yes)"
check "hard build has a GNU_RELRO segment" "$(readelf -lW vuln_hard | grep -q GNU_RELRO && echo yes || echo no)"
check "hard build has BIND_NOW (full RELRO)" "$(readelf -d vuln_hard | grep -q BIND_NOW && echo yes || echo no)"
check "hard build has the canary check" "$(readelf -sW vuln_hard | grep -q __stack_chk_fail && echo yes || echo no)"
check "hard build has FORTIFY (_chk) calls" "$(readelf -sW vuln_hard | grep -q '_chk' && echo yes || echo no)"
check "hard object has IBT and SHSTK marks" "$(readelf -n vuln_hard.o | grep -q IBT && readelf -n vuln_hard.o | grep -q SHSTK && echo yes || echo no)"
check "hard build has endbr64 landing pads" "$(objdump -d vuln_hard | grep -q endbr64 && echo yes || echo no)"

out=$(echo ok | sh -c "./vuln_hard read" 2>&1)
check "hard build accepts short input" "$([ "$out" = "you typed: ok" ] && echo yes || echo no)"
out=$(echo "$long" | sh -c "./vuln_hard read" 2>&1)
check "hard build stops long stdin with the canary" "$(echo "$out" | grep -q 'stack smashing detected' && echo yes || echo no)"
out=$(sh -c './vuln_hard fmt "$1"' sh "$long" 2>&1)
check "hard build stops long argument with FORTIFY" "$(echo "$out" | grep -q 'buffer overflow detected' && echo yes || echo no)"
out=$(./vuln_hard fmt short 2>&1)
check "hard build prints short argument" "$([ "$out" = "Input: short" ] && echo yes || echo no)"

out=$(echo "$long" | sh -c "./vuln_canary read" 2>&1)
check "canary build reports stack smashing" "$(echo "$out" | grep -q 'stack smashing detected' && echo yes || echo no)"

echo "$long" | sh -c "./vuln_lab read" >/dev/null 2>&1
rc=$?
check "lab build crashes on long input (signal, exit > 128)" "$([ "$rc" -gt 128 ] && echo yes || echo no)"

out=$(echo "$long" | ./safe_demo 2>&1)
check "safe program truncates long input" "$([ "$out" = "read 63 bytes" ] && echo yes || echo no)"

echo "$passed passed, $failed failed"
[ "$failed" = 0 ]
