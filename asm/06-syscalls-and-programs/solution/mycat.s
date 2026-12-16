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
# rdi = zero-terminated string; returns the length in rax
str_len:
    xor eax, eax
.Llen_loop:
    cmp byte ptr [rdi + rax], 0
    je .Llen_done
    inc rax
    jmp .Llen_loop
.Llen_done:
    ret

# rdi = fd, rsi = buffer, rdx = length; returns 0 or -errno in rax
write_all:
.Lw_loop:
    test rdx, rdx
    jz .Lw_ok
    mov eax, SYS_write
    syscall
    cmp rax, -EINTR
    je .Lw_loop
    test rax, rax
    js .Lw_out
    add rsi, rax
    sub rdx, rax
    jmp .Lw_loop
.Lw_ok:
    xor eax, eax
.Lw_out:
    ret

# rdi = fd; copies the file to fd 1; returns 0 or -errno in rax
copy_fd:
    push rbx
    mov ebx, edi
.Lc_loop:
    mov edi, ebx
    lea rsi, [rip + buf]
    mov edx, BUFSZ
    mov eax, SYS_read
    syscall
    cmp rax, -EINTR
    je .Lc_loop
    test rax, rax
    jz .Lc_done
    js .Lc_out
    mov rdx, rax
    mov edi, 1
    lea rsi, [rip + buf]
    call write_all
    test rax, rax
    jz .Lc_loop
    jmp .Lc_out
.Lc_done:
    xor eax, eax
.Lc_out:
    pop rbx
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

# rdi = path; returns 0 on success, 1 on failure
cat_path:
    push rbx
    push r12
    push r13
    mov r12, rdi
    xor esi, esi
    xor edx, edx
    mov eax, SYS_open
    syscall
    test rax, rax
    js .Lopen_failed
    mov ebx, eax
    mov edi, eax
    call copy_fd
    mov r13, rax
    mov edi, ebx
    mov eax, SYS_close
    syscall
    test r13, r13
    jnz .Lread_failed
    xor eax, eax
    jmp .Lcat_out
.Lread_failed:
    mov rdi, r12
    lea rsi, [rip + msg_read]
    call report_error
    mov eax, 1
    jmp .Lcat_out
.Lopen_failed:
    mov rdi, r12
    lea rsi, [rip + msg_open]
    call report_error
    mov eax, 1
.Lcat_out:
    pop r13
    pop r12
    pop rbx
    ret

_start:
    mov rbx, [rsp]
    lea r12, [rsp + 8]
    xor r13d, r13d
    cmp rbx, 1
    jg .Lhave_args
    xor edi, edi
    call copy_fd
    test rax, rax
    setnz r13b
    jmp .Lexit
.Lhave_args:
    add r12, 8
    dec rbx
.Lnext_arg:
    mov rdi, [r12]
    call cat_path
    or r13, rax
    add r12, 8
    dec rbx
    jnz .Lnext_arg
.Lexit:
    mov edi, r13d
    mov eax, SYS_exit
    syscall

.section .rodata
msg_prefix: .asciz "mycat: "
msg_open:   .asciz ": cannot open\n"
msg_read:   .asciz ": cannot read\n"

.bss
.lcomm buf, BUFSZ

.section .note.GNU-stack,"",@progbits
