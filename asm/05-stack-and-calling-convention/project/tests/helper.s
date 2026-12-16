.intel_syntax noprefix
.globl clobber_cb, check_preserved

.macro MAGIC reg, n
    movabs \reg, 0x1111111111111111 * \n
.endm

.macro VERIFY reg, n
    movabs r9, 0x1111111111111111 * \n
    cmp \reg, r9
    jne .Lbroken
.endm

.text
clobber_cb:
    test spl, 8
    jz .Lmisaligned
    lea rax, [rdi+rdi+1]
    mov ecx, 0xDEAD
    mov edx, 0xDEAD
    mov esi, 0xDEAD
    mov edi, 0xDEAD
    mov r8d, 0xDEAD
    mov r9d, 0xDEAD
    mov r10d, 0xDEAD
    mov r11d, 0xDEAD
    ret
.Lmisaligned:
    mov rax, -999999
    ret

check_preserved:
    push rbp
    push rbx
    push r12
    push r13
    push r14
    push r15
    push r8
    mov rax, rdi
    mov rdi, rsi
    mov rsi, rdx
    mov rdx, rcx
    MAGIC rbp, 1
    MAGIC rbx, 2
    MAGIC r12, 3
    MAGIC r13, 4
    MAGIC r14, 5
    MAGIC r15, 6
    call rax
    mov rcx, [rsp]
    mov [rcx], rax
    VERIFY rbp, 1
    VERIFY rbx, 2
    VERIFY r12, 3
    VERIFY r13, 4
    VERIFY r14, 5
    VERIFY r15, 6
    mov eax, 1
    jmp .Ldone
.Lbroken:
    xor eax, eax
.Ldone:
    add rsp, 8
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbx
    pop rbp
    ret

.section .note.GNU-stack,"",@progbits
