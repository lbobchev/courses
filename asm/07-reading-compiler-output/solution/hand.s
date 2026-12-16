.intel_syntax noprefix
.globl abs_diff, clamp_u, sum_pos, find_byte, total_price

.text
abs_diff:
    mov rax, rdi
    sub rax, rsi
    mov rdx, rsi
    sub rdx, rdi
    cmp rdi, rsi
    cmovle rax, rdx
    ret

clamp_u:
    mov eax, edi
    cmp eax, esi
    cmovb eax, esi
    cmp eax, edx
    cmova eax, edx
    ret

sum_pos:
    xor eax, eax
    xor ecx, ecx
.Lsp_loop:
    cmp rcx, rsi
    jge .Lsp_done
    movsxd rdx, dword ptr [rdi + rcx*4]
    test edx, edx
    jle .Lsp_skip
    add rax, rdx
.Lsp_skip:
    inc rcx
    jmp .Lsp_loop
.Lsp_done:
    ret

find_byte:
    xor eax, eax
.Lfb_loop:
    cmp rax, rdx
    jge .Lfb_none
    cmp byte ptr [rdi + rax], sil
    je .Lfb_done
    inc rax
    jmp .Lfb_loop
.Lfb_none:
    mov rax, -1
.Lfb_done:
    ret

total_price:
    xor eax, eax
.Ltp_loop:
    test rsi, rsi
    jle .Ltp_done
    movsxd rdx, dword ptr [rdi + 4]
    imul rdx, qword ptr [rdi + 8]
    add rax, rdx
    add rdi, 16
    dec rsi
    jmp .Ltp_loop
.Ltp_done:
    ret

.section .note.GNU-stack,"",@progbits
