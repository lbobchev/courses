.intel_syntax noprefix
.globl my_strlen, my_strchr, compare_i64, compare_u64, clamp_i64, calc

.text
# TODO(1): return the length of the C string at rdi (bytes before the 0 byte).
my_strlen:
    xor eax, eax
    ret

# TODO(2): return a pointer to the first byte equal to (char)esi, or 0. The 0 byte counts as part of the string.
my_strchr:
    xor eax, eax
    ret

# TODO(3): signed compare of rdi and rsi. Return -1, 0, or 1. Use setg and setl.
compare_i64:
    xor eax, eax
    ret

# TODO(4): unsigned compare of rdi and rsi. Return -1, 0, or 1. Use seta and setb.
compare_u64:
    xor eax, eax
    ret

# TODO(5): return rdi limited to the range rsi..rdx (signed). Use cmovl and cmovg, no jumps.
clamp_i64:
    xor eax, eax
    ret

# TODO(6): edi = op, rsi = a, rdx = b, rcx = out. op 0..4 = add, sub, mul, div, mod.
# Use a jump table. Return 0 and store the result; return 1 for a division by 0; return 2 for an op outside 0..4.
# Do not write *out when the return value is not 0.
calc:
    mov eax, 2
    ret

.section .note.GNU-stack,"",@progbits
