.intel_syntax noprefix
.globl sum_i64, sum_i32, copy_bytes, load_be32, counter_next

.text
sum_i64:
    xor eax, eax
    xor ecx, ecx
1:  cmp rcx, rsi
    jae 2f
    add rax, [rdi+rcx*8]
    inc rcx
    jmp 1b
2:  ret

sum_i32:
    xor eax, eax
    xor ecx, ecx
1:  cmp rcx, rsi
    jae 2f
    movsxd rdx, dword ptr [rdi+rcx*4]
    add rax, rdx
    inc rcx
    jmp 1b
2:  ret

copy_bytes:
    xor ecx, ecx
1:  cmp rcx, rdx
    jae 2f
    mov al, [rsi+rcx]
    mov [rdi+rcx], al
    inc rcx
    jmp 1b
2:  ret

load_be32:
    movzx eax, byte ptr [rdi]
    shl eax, 8
    movzx ecx, byte ptr [rdi+1]
    or eax, ecx
    shl eax, 8
    movzx ecx, byte ptr [rdi+2]
    or eax, ecx
    shl eax, 8
    movzx ecx, byte ptr [rdi+3]
    or eax, ecx
    ret

counter_next:
    mov rax, [rip+counter]
    inc rax
    mov [rip+counter], rax
    ret

.data
counter: .quad 0

.section .note.GNU-stack,"",@progbits
