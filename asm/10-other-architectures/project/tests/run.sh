#!/bin/sh
out=$(./test_bin)
echo "$out" | grep FAIL
last=$(echo "$out" | tail -n 1)
pass=$(echo "$last" | awk '{print $1}')
fail=$(echo "$last" | awk '{print $3}')

text_check() {
    file=$1
    shift
    for pattern in "$@"; do
        if ! grep -Eq -- "$pattern" "$file"; then
            fail=$((fail + 1))
            echo "FAIL $file: no line matches '$pattern'"
            return
        fi
    done
    pass=$((pass + 1))
}

text_check arm/ok.s '^[[:space:]]*svc[[:space:]]+#0' 'mov[[:space:]]+x8,[[:space:]]*#64' 'mov[[:space:]]+x8,[[:space:]]*#93' 'mov[[:space:]]+x0,[[:space:]]*#7'
text_check riscv/ok.s '^[[:space:]]*ecall' 'li[[:space:]]+a7,[[:space:]]*64' 'li[[:space:]]+a7,[[:space:]]*93' 'li[[:space:]]+a0,[[:space:]]*7'

for pair in "aarch64-linux-gnu-as arm/ok.s" "riscv64-linux-gnu-as riscv/ok.s"; do
    set -- $pair
    if command -v "$1" > /dev/null 2>&1; then
        if "$1" -o /dev/null "$2"; then pass=$((pass + 1)); else fail=$((fail + 1)); echo "FAIL $1 $2"; fi
    else
        echo "SKIP $1 is not installed"
    fi
done

echo "$pass passed, $fail failed"
[ "$fail" -eq 0 ]
