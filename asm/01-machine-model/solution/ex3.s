.intel_syntax noprefix
.globl _start
.text
_start:
    mov rax, 0x1122334455667788
    shr rax, 8
    movzx edi, al
    mov eax, 60
    syscall
