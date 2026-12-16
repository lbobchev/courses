.intel_syntax noprefix
.globl _start
.text
_start:
    # TODO(1): put 42 in rdi (the exit status) and call syscall number 60 (exit)
    mov rdi, 0
    mov rax, 60
    syscall
