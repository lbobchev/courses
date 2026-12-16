.intel_syntax noprefix
.globl copy_name, max_u32, sum_logged, min_i64

.text
# TODO(1): the function writes past cap bytes. Copy at most cap-1 bytes and end with a zero byte.
# Return the number of bytes copied. When cap is 0, write nothing.
# size_t copy_name(char *dst, size_t cap, const char *src)
copy_name:
    xor eax, eax
.Lcn_loop:
    movzx ecx, byte ptr [rdx + rax]
    mov [rdi + rax], cl
    test cl, cl
    jz .Lcn_end
    inc rax
    jmp .Lcn_loop
.Lcn_end:
    ret

# TODO(2): the result is wrong for values of 2^31 and above. Find the wrong jump with gdb.
# uint32_t max_u32(const uint32_t *a, size_t n)
max_u32:
    xor eax, eax
    xor ecx, ecx
.Lmx_loop:
    cmp rcx, rsi
    jae .Lmx_done
    mov edx, [rdi + rcx*4]
    cmp edx, eax
    jle .Lmx_skip
    mov eax, edx
.Lmx_skip:
    inc rcx
    jmp .Lmx_loop
.Lmx_done:
    ret

# TODO(3): probe sees a misaligned stack. Fix the stack before the call.
# int64_t sum_logged(const int64_t *a, size_t n)
sum_logged:
    push rbx
    push r12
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
    pop r12
    pop rbx
    ret

# TODO(4): the function crashes when n is 0. Look at the stack at the ret instruction.
# int64_t min_i64(const int64_t *a, size_t n)
min_i64:
    push rbx
    movabs rax, 0x7FFFFFFFFFFFFFFF
    test rsi, rsi
    jz .Lmn_empty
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
    pop rbx
    ret
.Lmn_empty:
    ret

.section .note.GNU-stack,"",@progbits
