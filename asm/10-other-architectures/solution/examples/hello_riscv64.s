.globl _start
.text
_start:
    li a0, 1
    lla a1, msg
    li a2, 6
    li a7, 64
    ecall
    li a0, 0
    li a7, 93
    ecall

.section .rodata
msg: .ascii "hello\n"
