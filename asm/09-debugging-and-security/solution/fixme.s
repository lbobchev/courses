.intel_syntax noprefix
.globl copy_name, max_u32, sum_logged, min_i64

.text
# size_t copy_name(char *dst, size_t cap, const char *src)
copy_name:
    xor eax, eax
    test rsi, rsi
    jz .Lcn_done
    dec rsi
.Lcn_loop:
    cmp rax, rsi
    jae .Lcn_end
    movzx ecx, byte ptr [rdx + rax]
    test cl, cl
    jz .Lcn_end
    mov [rdi + rax], cl
    inc rax
    jmp .Lcn_loop
.Lcn_end:
    mov byte ptr [rdi + rax], 0
.Lcn_done:
    ret

# uint32_t max_u32(const uint32_t *a, size_t n)
max_u32:
    xor eax, eax
    xor ecx, ecx
.Lmx_loop:
    cmp rcx, rsi
    jae .Lmx_done
    mov edx, [rdi + rcx*4]
    cmp edx, eax
    jbe .Lmx_skip
    mov eax, edx
.Lmx_skip:
    inc rcx
    jmp .Lmx_loop
.Lmx_done:
    ret

# int64_t sum_logged(const int64_t *a, size_t n)
sum_logged:
    push rbx
    push r12
    sub rsp, 8
    mov rbx, rdi
    mov r12, rsi
    call probe
    xor eax, eax
    xor ecx, ecx
.Lsl_loop:
    cmp rcx, r12
    jae .Lsl_done
    add rax, [rbx + rcx*8]
    inc rcx
    jmp .Lsl_loop
.Lsl_done:
    add rsp, 8
    pop r12
    pop rbx
    ret

# int64_t min_i64(const int64_t *a, size_t n)
min_i64:
    push rbx
    movabs rax, 0x7FFFFFFFFFFFFFFF
    test rsi, rsi
    jz .Lmn_done
    xor ecx, ecx
.Lmn_loop:
    mov rbx, [rdi + rcx*8]
    cmp rbx, rax
    jge .Lmn_skip
    mov rax, rbx
.Lmn_skip:
    inc rcx
    cmp rcx, rsi
    jb .Lmn_loop
.Lmn_done:
    pop rbx
    ret

.section .note.GNU-stack,"",@progbits
