.intel_syntax noprefix
.globl sum_array, max_i64, fib_iter, my_strlen

.text
sum_array:
    xor eax, eax
    xor ecx, ecx
.Lsum_loop:
    cmp rcx, rsi
    jae .Lsum_done
    add rax, [rdi + rcx*8]
    inc rcx
    jmp .Lsum_loop
.Lsum_done:
    ret

max_i64:
    movabs rax, 0x8000000000000000
    xor ecx, ecx
.Lmax_loop:
    cmp rcx, rsi
    jae .Lmax_done
    mov rdx, [rdi + rcx*8]
    cmp rdx, rax
    cmovg rax, rdx
    inc rcx
    jmp .Lmax_loop
.Lmax_done:
    ret

fib_iter:
    xor eax, eax
    mov edx, 1
.Lfib_loop:
    test rdi, rdi
    jz .Lfib_done
    lea rcx, [rax + rdx]
    mov rax, rdx
    mov rdx, rcx
    dec rdi
    jmp .Lfib_loop
.Lfib_done:
    ret

my_strlen:
    xor eax, eax
.Llen_loop:
    cmp byte ptr [rdi + rax], 0
    je .Llen_done
    inc rax
    jmp .Llen_loop
.Llen_done:
    ret

.section .note.GNU-stack,"",@progbits
