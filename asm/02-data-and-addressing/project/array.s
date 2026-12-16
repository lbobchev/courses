.intel_syntax noprefix
.globl sum_i64, sum_i32, copy_bytes, load_be32, counter_next

.text
# TODO(1): sum n qwords. rdi = pointer, rsi = count. Use [rdi+rcx*8].
sum_i64:
    xor eax, eax
    ret

# TODO(2): sum n signed dwords into a 64-bit result. Use movsxd.
sum_i32:
    xor eax, eax
    ret

# TODO(3): copy n bytes. rdi = dst, rsi = src, rdx = n.
copy_bytes:
    ret

# TODO(4): read 4 bytes at rdi as a big-endian 32-bit number.
load_be32:
    xor eax, eax
    ret

# TODO(5): add 1 to the qword `counter` with RIP-relative addressing, return the new value.
counter_next:
    xor eax, eax
    ret

.data
counter: .quad 0

.section .note.GNU-stack,"",@progbits
