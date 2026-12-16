.intel_syntax noprefix
.globl _start
.text
_start:
    mov rdi, 42
    mov rax, 60
    syscall
