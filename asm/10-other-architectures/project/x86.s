.intel_syntax noprefix
.globl sum_array, max_i64, fib_iter, my_strlen

.text
# TODO(1): translate sum_array from examples/funcs_aarch64.s. rdi = array, rsi = count.
sum_array:
    xor eax, eax
    ret

# TODO(2): translate max_i64. Return INT64_MIN when the count is 0. Use a signed condition.
max_i64:
    xor eax, eax
    ret

# TODO(3): translate fib_iter from examples/funcs_riscv64.s. rdi = n.
fib_iter:
    xor eax, eax
    ret

# TODO(4): translate my_strlen. rdi = zero-terminated string.
my_strlen:
    xor eax, eax
    ret

.section .note.GNU-stack,"",@progbits
