#!/bin/sh
set -u
cd "$(dirname "$0")/.." || exit 2

ELF=firmware.elf
MAP=firmware.map
BIN=firmware.bin
FLASH=$((0x08000000))
FLASH_END=$((0x08100000))
RAM=$((0x20000000))
RAM_END=$((0x20020000))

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

in_range() {
    [ -n "$1" ] && [ "$1" -ge "$2" ] && [ "$1" -lt "$3" ] && echo yes || echo no
}

sec_field() {
    objdump -h "$ELF" | awk -v s="$1" -v c="$2" '$2 == s { print $c }'
}

hex() {
    if [ -n "$1" ]; then printf "%d" "0x$1"; else echo ""; fi
}

sym() {
    nm "$ELF" | awk -v s="$1" '$3 == s { print $1 }'
}

symtype() {
    nm "$ELF" | awk -v s="$1" '$3 == s { print $2 }'
}

if ! make -s firmware.bin >/dev/null 2>build.log; then
    cat build.log
    echo "0 passed, 1 failed"
    exit 1
fi

sections=$(objdump -h "$ELF" | awk 'NR > 5 && $1 ~ /^[0-9]+$/ { print $2 }')

for s in .vectors .text .rodata; do
    v=$(hex "$(sec_field $s 4)")
    check "$s is in flash" "$(in_range "$v" $FLASH $FLASH_END)"
done
check ".vectors is at the flash base" "$([ "$(hex "$(sec_field .vectors 4)")" = "$FLASH" ] && echo yes || echo no)"

data_vma=$(hex "$(sec_field .data 4)")
data_lma=$(hex "$(sec_field .data 5)")
check ".data runs in RAM" "$(in_range "$data_vma" $RAM $RAM_END)"
check ".data is stored in flash" "$(in_range "$data_lma" $FLASH $FLASH_END)"

bss_vma=$(hex "$(sec_field .bss 4)")
check ".bss is in RAM" "$(in_range "$bss_vma" $RAM $RAM_END)"
check ".bss has no file contents" "$(objdump -h "$ELF" | grep -A1 ' \.bss ' | grep -q CONTENTS && echo no || echo yes)"

check "no .eh_frame section" "$(echo "$sections" | grep -q '^\.eh_frame' && echo no || echo yes)"
check "no .comment section" "$(echo "$sections" | grep -qx '\.comment' && echo no || echo yes)"

check "_estack is the end of RAM" "$([ "$(hex "$(sym _estack)")" = "$RAM_END" ] && echo yes || echo no)"
check "_sdata is the .data address" "$([ "$(hex "$(sym _sdata)")" = "$data_vma" ] && echo yes || echo no)"
check "_sidata is the .data load address" "$([ "$(hex "$(sym _sidata)")" = "$data_lma" ] && echo yes || echo no)"
data_size=$(hex "$(sec_field .data 3)")
check "_edata - _sdata is the .data size" "$([ -n "$data_size" ] && [ $(( $(hex "$(sym _edata)") - $(hex "$(sym _sdata)") )) -ge "$data_size" ] && echo yes || echo no)"
check "_sbss is the .bss address" "$([ "$(hex "$(sym _sbss)")" = "$bss_vma" ] && echo yes || echo no)"
bss_size=$(hex "$(sec_field .bss 3)")
check "_ebss - _sbss covers .bss" "$([ -n "$bss_size" ] && [ $(( $(hex "$(sym _ebss)") - $(hex "$(sym _sbss)") )) -ge "$bss_size" ] && echo yes || echo no)"

check "g_init is in .data" "$([ "$(symtype g_init)" = D ] && echo yes || echo no)"
check "g_zero is in .bss" "$([ "$(symtype g_zero)" = B ] && echo yes || echo no)"
check "g_const is in .rodata" "$([ "$(symtype g_const)" = R ] && echo yes || echo no)"

word=$(readelf -h "$ELF" | grep -q ELF64 && echo 8 || echo 4)
first=$(od -An -tu"$word" -j0 -N"$word" "$BIN" | tr -d ' ')
second=$(od -An -tu"$word" -j"$word" -N"$word" "$BIN" | tr -d ' ')
check "vector 0 is _estack" "$([ "$first" = "$(hex "$(sym _estack)")" ] && echo yes || echo no)"
start=$(hex "$(sym _start)")
check "vector 1 is _start" "$([ "$second" = "$start" ] || [ "$second" = $((start | 1)) ] && echo yes || echo no)"

check "map file lists the flash region" "$(grep -Eq '^flash +0x0*8000000' "$MAP" && echo yes || echo no)"
check "map file lists the ram region" "$(grep -Eq '^ram +0x0*20000000' "$MAP" && echo yes || echo no)"
image_end=$((data_lma + data_size - FLASH))
check "flash image holds the .data initial values" "$([ "$(wc -c < "$BIN")" -ge "$image_end" ] && echo yes || echo no)"

if [ "$(uname -s)" = Linux ] && [ "$(uname -m)" = x86_64 ]; then
    make -s sim >/dev/null 2>&1
    ./sim "$BIN"
    code=$?
    check "simulated reset: startup code copies .data and clears .bss (exit code $code)" "$([ "$code" = 0 ] && echo yes || echo no)"
else
    echo "SKIP: simulated reset needs Linux on x86_64"
fi

echo "$passed passed, $failed failed"
[ "$failed" = 0 ]
