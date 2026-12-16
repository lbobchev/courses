.intel_syntax noprefix
.globl has_avx2, find_byte_sse2, add_i32_sse2, add_i32_avx2, add_i32_scalar, add_i32, simd_force_off

.text
# TODO(1): return 1 when the CPU and the OS support AVX2, else 0.
# Steps: cpuid leaf 1 (ecx bits 27 and 28), xgetbv (xcr0 bits 1 and 2), cpuid leaf 7 (ebx bit 5).
has_avx2:
    xor eax, eax
    ret

# TODO(2): rdi = p, rsi = n, edx = byte. Return the first index of the byte, or n when absent.
# Use pcmpeqb and pmovmskb on 16 bytes at a time (movdqu), then a byte loop for the tail.
find_byte_sse2:
    xor eax, eax
    ret

# TODO(3): rdi = dst, rsi = a, rdx = b, rcx = n elements. dst[i] = a[i] + b[i] with paddd.
# Do 4 elements at a time (movdqu), then a scalar loop for the tail.
add_i32_sse2:
    ret

# TODO(4): same job as add_i32_sse2 with 8 elements at a time (vmovdqu, vpaddd, ymm0).
# End with vzeroupper.
add_i32_avx2:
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

# TODO(5): if simd_force_off is not 0, or has_avx2 returns 0, jump to add_i32_scalar.
# Otherwise jump to add_i32_avx2. Save the argument registers around the call to has_avx2.
add_i32:
    ret

.data
simd_force_off: .long 0

.section .note.GNU-stack,"",@progbits
