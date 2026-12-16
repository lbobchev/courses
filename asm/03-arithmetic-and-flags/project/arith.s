.intel_syntax noprefix
.globl checked_add, checked_mul, add_carry, popcount64, divmod

.text
# TODO(1): *rdx = rdi + rsi (signed). Return 1 if the signed add overflowed, else 0. Use seto.
checked_add:
    xor eax, eax
    ret

# TODO(2): *rdx = rdi * rsi (signed). Return 1 on signed overflow, else 0. Use two-operand imul.
checked_mul:
    xor eax, eax
    ret

# TODO(3): *rdx = rdi + rsi (unsigned). Return 1 if there was a carry out, else 0. Use setc.
add_carry:
    xor eax, eax
    ret

# TODO(4): return the number of 1 bits in rdi. Do not use the popcnt instruction.
popcount64:
    xor eax, eax
    ret

# TODO(5): return rdi / rsi (signed, truncated toward zero) and store the remainder in *rdx. Use cqo and idiv.
divmod:
    xor eax, eax
    ret

.section .note.GNU-stack,"",@progbits
