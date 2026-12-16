.intel_syntax noprefix
.globl _start
.text
_start:
    # TODO(2): compute 6 * 7 with imul, then exit with the result as status
    mov rdi, 0
    mov rax, 60
    syscall
