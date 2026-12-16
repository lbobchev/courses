// TODO(5): write "ok\n" to fd 1, then exit with status 7. Use the same layout as examples/hello_aarch64.s.
.globl _start
.text
_start:

.section .rodata
msg: .ascii "ok\n"
