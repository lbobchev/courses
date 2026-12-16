.intel_syntax noprefix
.globl _start

.set SYS_read, 0
.set SYS_write, 1
.set SYS_open, 2
.set SYS_close, 3
.set SYS_exit, 60
.set EINTR, 4
.set BUFSZ, 65536

.text
# TODO(1): return the length of the zero-terminated string at rdi in rax.
str_len:
    xor eax, eax
    ret

# TODO(2): write all rdx bytes at rsi to fd rdi. Repeat after a short write.
# Retry when the result is -EINTR. Return 0 or -errno in rax.
write_all:
    xor eax, eax
    ret

# TODO(3): read from fd rdi in a loop (buffer `buf`, size BUFSZ) and write each
# chunk to fd 1 with write_all. Stop when read returns 0. Return 0 or -errno in rax.
copy_fd:
    xor eax, eax
    ret

# rdi = path, rsi = reason (zero-terminated); prints "mycat: path: reason" to fd 2
report_error:
    push rbx
    push r12
    mov rbx, rdi
    mov r12, rsi
    lea rdi, [rip + msg_prefix]
    call str_len
    mov edi, 2
    lea rsi, [rip + msg_prefix]
    mov rdx, rax
    call write_all
    mov rdi, rbx
    call str_len
    mov edi, 2
    mov rsi, rbx
    mov rdx, rax
    call write_all
    mov rdi, r12
    call str_len
    mov edi, 2
    mov rsi, r12
    mov rdx, rax
    call write_all
    pop r12
    pop rbx
    ret

# TODO(4): open the path in rdi read-only, call copy_fd, then close the fd.
# On a failed open call report_error with msg_open. On a failed copy use msg_read.
# Return 0 on success and 1 on failure.
cat_path:
    xor eax, eax
    ret

# TODO(5): argc is at [rsp], argv starts at [rsp+8]. With no arguments copy fd 0.
# Otherwise call cat_path for each argument. Exit with 1 if any step failed, else 0.
_start:
    xor edi, edi
    mov eax, SYS_exit
    syscall

.section .rodata
msg_prefix: .asciz "mycat: "
msg_open:   .asciz ": cannot open\n"
msg_read:   .asciz ": cannot read\n"

.bss
.lcomm buf, BUFSZ

.section .note.GNU-stack,"",@progbits
