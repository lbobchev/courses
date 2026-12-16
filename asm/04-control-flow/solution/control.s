.intel_syntax noprefix
.globl my_strlen, my_strchr, compare_i64, compare_u64, clamp_i64, calc

.text
my_strlen:
    xor eax, eax
1:  cmp byte ptr [rdi+rax], 0
    je 2f
    inc rax
    jmp 1b
2:  ret

my_strchr:
    movzx esi, sil
1:  movzx eax, byte ptr [rdi]
    cmp eax, esi
    je 3f
    test eax, eax
    jz 2f
    inc rdi
    jmp 1b
2:  xor edi, edi
3:  mov rax, rdi
    ret

compare_i64:
    cmp rdi, rsi
    setg al
    setl cl
    movzx eax, al
    movzx ecx, cl
    sub eax, ecx
    ret

compare_u64:
    cmp rdi, rsi
    seta al
    setb cl
    movzx eax, al
    movzx ecx, cl
    sub eax, ecx
    ret

clamp_i64:
    cmp rdi, rsi
    cmovl rdi, rsi
    cmp rdi, rdx
    cmovg rdi, rdx
    mov rax, rdi
    ret

calc:
    cmp edi, 4
    ja .Lbad_op
    mov r8d, edi
    lea r9, [rip+.Ltable]
    movsxd rax, dword ptr [r9+r8*4]
    add rax, r9
    notrack jmp rax
.Ladd:
    add rsi, rdx
    jmp .Lstore
.Lsub:
    sub rsi, rdx
    jmp .Lstore
.Lmul:
    imul rsi, rdx
    jmp .Lstore
.Ldiv:
    test rdx, rdx
    jz .Ldiv_zero
    mov r8, rdx
    mov rax, rsi
    cqo
    idiv r8
    mov rsi, rax
    jmp .Lstore
.Lmod:
    test rdx, rdx
    jz .Ldiv_zero
    mov r8, rdx
    mov rax, rsi
    cqo
    idiv r8
    mov rsi, rdx
.Lstore:
    mov [rcx], rsi
    xor eax, eax
    ret
.Ldiv_zero:
    mov eax, 1
    ret
.Lbad_op:
    mov eax, 2
    ret

.section .rodata
.balign 4
.Ltable:
    .long .Ladd - .Ltable
    .long .Lsub - .Ltable
    .long .Lmul - .Ltable
    .long .Ldiv - .Ltable
    .long .Lmod - .Ltable

.section .note.GNU-stack,"",@progbits
