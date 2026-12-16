.intel_syntax noprefix
.globl checked_add, checked_mul, add_carry, popcount64, divmod

.text
checked_add:
    add rdi, rsi
    seto al
    mov [rdx], rdi
    movzx eax, al
    ret

checked_mul:
    imul rdi, rsi
    seto al
    mov [rdx], rdi
    movzx eax, al
    ret

add_carry:
    add rdi, rsi
    setc al
    mov [rdx], rdi
    movzx eax, al
    ret

popcount64:
    xor eax, eax
1:  test rdi, rdi
    jz 2f
    mov rcx, rdi
    dec rcx
    and rdi, rcx
    inc eax
    jmp 1b
2:  ret

divmod:
    mov r8, rdx
    mov rax, rdi
    cqo
    idiv rsi
    mov [r8], rdx
    ret

.section .note.GNU-stack,"",@progbits
