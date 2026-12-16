.intel_syntax noprefix
.globl fact, fib, sum7, map_sum, u64_to_dec

.text
# TODO(1): recursive factorial of rdi (unsigned 64-bit). fact(0) = fact(1) = 1.
# Save rdi in rbx across the recursive call, and restore rbx before ret.
fact:
    xor eax, eax
    ret

# TODO(2): recursive Fibonacci. fib(0) = 0, fib(1) = 1. Two recursive calls; keep the first result in a callee-saved register.
# Check that rsp is a multiple of 16 before each call.
fib:
    xor eax, eax
    ret

# TODO(3): return the sum of seven int64 arguments. The first six are in registers; the seventh is at [rsp+8] on entry.
sum7:
    xor eax, eax
    ret

# TODO(4): rdi = fn, rsi = array of int64, rdx = count. Return the sum of fn(a[i]) for all i.
# fn is a C function pointer: int64_t fn(int64_t). It can change every caller-saved register.
map_sum:
    xor eax, eax
    ret

# TODO(5): write the decimal text of rdi (unsigned) plus a 0 byte to the buffer at rsi. Return the number of digits.
# Build the digits backward in a local buffer on the stack (push rbp; mov rbp, rsp; sub rsp, 32), then copy them forward.
u64_to_dec:
    xor eax, eax
    ret

.section .note.GNU-stack,"",@progbits
