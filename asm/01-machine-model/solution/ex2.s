.intel_syntax noprefix
.globl _start
.text
_start:
    mov rax, 6
    mov rbx, 7
    imul rax, rbx
    mov rdi, rax
    mov rax, 60
    syscall
