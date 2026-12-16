.intel_syntax noprefix
.globl fact, fib, sum7, map_sum, u64_to_dec

.text
fact:
    push rbx
    mov rbx, rdi
    cmp rdi, 1
    jbe 1f
    lea rdi, [rdi-1]
    call fact
    imul rax, rbx
    pop rbx
    ret
1:  mov eax, 1
    pop rbx
    ret

fib:
    push rbp
    mov rbp, rsp
    push rbx
    push r12
    cmp rdi, 2
    jb 1f
    mov rbx, rdi
    lea rdi, [rbx-1]
    call fib
    mov r12, rax
    lea rdi, [rbx-2]
    call fib
    add rax, r12
    jmp 2f
1:  mov rax, rdi
2:  lea rsp, [rbp-16]
    pop r12
    pop rbx
    pop rbp
    ret

sum7:
    lea rax, [rdi+rsi]
    add rax, rdx
    add rax, rcx
    add rax, r8
    add rax, r9
    add rax, [rsp+8]
    ret

map_sum:
    push rbx
    push r12
    push r13
    push r14
    sub rsp, 8
    mov rbx, rdi
    mov r12, rsi
    mov r13, rdx
    xor r14d, r14d
1:  test r13, r13
    jz 2f
    mov rdi, [r12]
    call rbx
    add r14, rax
    add r12, 8
    dec r13
    jmp 1b
2:  mov rax, r14
    add rsp, 8
    pop r14
    pop r13
    pop r12
    pop rbx
    ret

u64_to_dec:
    push rbp
    mov rbp, rsp
    sub rsp, 32
    mov rax, rdi
    mov r9d, 10
    mov r8, rbp
1:  xor edx, edx
    div r9
    add dl, '0'
    dec r8
    mov [r8], dl
    test rax, rax
    jnz 1b
    mov rcx, rbp
    sub rcx, r8
    mov rax, rcx
2:  mov dl, [r8]
    mov [rsi], dl
    inc r8
    inc rsi
    dec rcx
    jnz 2b
    mov byte ptr [rsi], 0
    leave
    ret

.section .note.GNU-stack,"",@progbits
