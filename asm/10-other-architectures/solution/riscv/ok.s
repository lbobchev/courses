.globl _start
.text
_start:
    li a0, 1
    lla a1, msg
    li a2, 3
    li a7, 64
    ecall
    li a0, 7
    li a7, 93
    ecall

.section .rodata
msg: .ascii "ok\n"
