.intel_syntax noprefix
.globl _start
.text
_start:
    mov rax, 0x1122334455667788
    # TODO(3): exit with the second lowest byte of rax (0x77); use a shift and a zero-extending move
    mov rdi, 0
    mov rax, 60
    syscall
