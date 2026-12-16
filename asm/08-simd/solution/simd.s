.intel_syntax noprefix
.globl has_avx2, find_byte_sse2, add_i32_sse2, add_i32_avx2, add_i32_scalar, add_i32, simd_force_off

.text
has_avx2:
    push rbx
    mov eax, 1
    xor ecx, ecx
    cpuid
    mov eax, ecx
    and eax, 0x18000000
    cmp eax, 0x18000000
    jne .Lno_avx2
    xor ecx, ecx
    xgetbv
    and eax, 6
    cmp eax, 6
    jne .Lno_avx2
    mov eax, 7
    xor ecx, ecx
    cpuid
    shr ebx, 5
    and ebx, 1
    mov eax, ebx
    pop rbx
    ret
.Lno_avx2:
    xor eax, eax
    pop rbx
    ret

# rdi = p, rsi = n, edx = byte; returns the first index, or n when absent
find_byte_sse2:
    movzx eax, dl
    movd xmm0, eax
    punpcklbw xmm0, xmm0
    punpcklwd xmm0, xmm0
    pshufd xmm0, xmm0, 0
    xor eax, eax
.Lfb_block:
    lea rcx, [rax + 16]
    cmp rcx, rsi
    ja .Lfb_tail
    movdqu xmm1, [rdi + rax]
    pcmpeqb xmm1, xmm0
    pmovmskb ecx, xmm1
    test ecx, ecx
    jnz .Lfb_hit
    add rax, 16
    jmp .Lfb_block
.Lfb_hit:
    bsf ecx, ecx
    add rax, rcx
    ret
.Lfb_tail:
    cmp rax, rsi
    jae .Lfb_end
    cmp byte ptr [rdi + rax], dl
    je .Lfb_end
    inc rax
    jmp .Lfb_tail
.Lfb_end:
    ret

# rdi = dst, rsi = a, rdx = b, rcx = n (elements)
add_i32_sse2:
    xor eax, eax
.Ls_block:
    lea r8, [rax + 4]
    cmp r8, rcx
    ja .Ls_tail
    movdqu xmm0, [rsi + rax*4]
    movdqu xmm1, [rdx + rax*4]
    paddd xmm0, xmm1
    movdqu [rdi + rax*4], xmm0
    mov rax, r8
    jmp .Ls_block
.Ls_tail:
    cmp rax, rcx
    jae .Ls_done
    mov r8d, [rsi + rax*4]
    add r8d, [rdx + rax*4]
    mov [rdi + rax*4], r8d
    inc rax
    jmp .Ls_tail
.Ls_done:
    ret

add_i32_avx2:
    xor eax, eax
.La_block:
    lea r8, [rax + 8]
    cmp r8, rcx
    ja .La_tail
    vmovdqu ymm0, [rsi + rax*4]
    vpaddd ymm0, ymm0, [rdx + rax*4]
    vmovdqu [rdi + rax*4], ymm0
    mov rax, r8
    jmp .La_block
.La_tail:
    cmp rax, rcx
    jae .La_done
    mov r8d, [rsi + rax*4]
    add r8d, [rdx + rax*4]
    mov [rdi + rax*4], r8d
    inc rax
    jmp .La_tail
.La_done:
    vzeroupper
    ret

add_i32_scalar:
    xor eax, eax
.Lc_loop:
    cmp rax, rcx
    jae .Lc_done
    mov r8d, [rsi + rax*4]
    add r8d, [rdx + rax*4]
    mov [rdi + rax*4], r8d
    inc rax
    jmp .Lc_loop
.Lc_done:
    ret

add_i32:
    cmp dword ptr [rip + simd_force_off], 0
    jne add_i32_scalar
    push rdi
    push rsi
    push rdx
    push rcx
    sub rsp, 8
    call has_avx2
    add rsp, 8
    pop rcx
    pop rdx
    pop rsi
    pop rdi
    test eax, eax
    jnz add_i32_avx2
    jmp add_i32_scalar

.data
simd_force_off: .long 0

.section .note.GNU-stack,"",@progbits
