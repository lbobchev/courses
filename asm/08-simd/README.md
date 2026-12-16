# SIMD: Process Many Values With One Instruction

> **Level:** Advanced · **Time:** 5-6 hours · **Tested with:** GNU as 2.44, gcc 14.2 (C23), x86-64 Linux with AVX2

## What you will build

You write SIMD (single instruction, multiple data) code for x86-64.
You write a CPU feature check with `cpuid`, a byte search with SSE2, an array add with SSE2, and the same array add with AVX2.
A dispatcher then picks the AVX2 code when the CPU has AVX2, and a scalar loop when it does not.
A C test driver compares each function with a C reference.

## What you will learn

- Explain the SSE and AVX registers `xmm` and `ymm`.
- Load and store vectors with `movdqu` and `vmovdqu`, and explain the alignment rule.
- Use packed instructions: `paddd`, `pcmpeqb`, and `pmovmskb`.
- Check for AVX2 with `cpuid` and `xgetbv`.
- Handle the tail of an array that is not a multiple of the vector size.
- Pick a code path at run time and test each path.
- Compare hand-written SIMD with compiler intrinsics.

## Before you start

You need these skills:

- You can write loops, `cmp`, and conditional jumps in x86-64 assembly (Intel syntax).
- You can address an array with `[base + index*scale]`.
- You know the System V calling convention: arguments in `rdi`, `rsi`, `rdx`, `rcx`, result in `rax`.

Recap: the register `eax` is the low half of `rax`.
A write to `eax` clears the high half of `rax`.
The instruction `bsf` finds the index of the lowest set bit.

Setup:

1. Make sure that `gcc`, `as`, and `make` are installed.
2. Go to the folder `project/`.
3. Run `make test` to build `test_bin` and run it. The starter builds, but the tests fail.
4. Run `make clean` to remove the build output.

The CPU in your machine decides which tests run.
If the CPU has no AVX2, the test for `add_i32_avx2` prints `SKIP` and does not count.
Run `grep -o -w avx2 /proc/cpuinfo | head -n 1` to see if your CPU has it.

## 1. The idea of SIMD

A normal instruction `add` works on one pair of numbers.
A SIMD instruction works on a vector, a row of numbers in one wide register.
The instruction `paddd` adds four pairs of 32-bit integers in one step.
The CPU does the four additions at the same time.

SIMD helps with data that has the same shape: pixels, audio samples, bytes in a text, numbers in an array.
It does not help with a loop where each step needs the result of the step before.

## 2. The registers

The x86-64 CPU has these vector register sets.

| Name | Width | Instruction set |
|---|---|---|
| `xmm0` to `xmm15` | 128 bits | SSE, SSE2 |
| `ymm0` to `ymm15` | 256 bits | AVX, AVX2 |
| `zmm0` to `zmm31` | 512 bits | AVX-512 |

The `xmm` register is the low half of the `ymm` register with the same number.
The `ymm` register is the low half of `zmm`.
SSE2 is part of the x86-64 base.
Every x86-64 CPU has it, so you can use it without a check.
AVX2 needs a check.

A 128-bit register holds 16 bytes, 8 words, 4 doublewords, or 2 quadwords.
The instruction name tells you the element size.

| Suffix | Element |
|---|---|
| `b` | byte (8 bits) |
| `w` | word (16 bits) |
| `d` | doubleword (32 bits) |
| `q` | quadword (64 bits) |

So `paddb`, `paddw`, `paddd`, and `paddq` add bytes, words, doublewords, and quadwords.
The `p` at the start means "packed".

## 3. Load and store

To use a vector, you first load 16 or 32 bytes from memory.

```
movdqu xmm0, [rsi + rax*4]      # load 16 bytes, any address
movdqu [rdi + rax*4], xmm0      # store 16 bytes
vmovdqu ymm0, [rsi + rax*4]     # load 32 bytes, any address
```

The `u` in the name means "unaligned".
The instruction works with any address.

The instructions `movdqa` and `vmovdqa` need an aligned address.
`movdqa` needs a multiple of 16, and `vmovdqa` with a `ymm` register needs a multiple of 32.
An unaligned address causes a general protection fault, and the program crashes.

On a modern CPU, `movdqu` on an aligned address is as fast as `movdqa`.
Use the `u` form unless you control the alignment of the data.
The tests in this module use addresses that are not aligned, on purpose.

The same rule applies to a memory operand of an SSE instruction.
In the legacy SSE encoding, `paddd xmm0, [rdx]` needs a 16-byte aligned address.
The VEX encoding of AVX (`vpaddd ymm0, ymm0, [rdx]`) has no alignment rule for most instructions.
This is why the AVX2 function in this module can add straight from memory, and the SSE2 function loads to a register first.

## 4. Packed arithmetic

The instruction `paddd xmm0, xmm1` has two operands, and the result goes to the first.
The AVX form has three operands: `vpaddd ymm0, ymm1, ymm2`.
The result goes to the first register, and both sources stay.

```
movdqu xmm0, [rsi + rax*4]
movdqu xmm1, [rdx + rax*4]
paddd  xmm0, xmm1
movdqu [rdi + rax*4], xmm0
```

The addition wraps around, like `add` on one number.
An overflow in one lane does not affect another lane.
There is no carry between the elements.

The flags are not set.
A SIMD add has no `ZF` or `CF`.
To test a result, you move a mask to a normal register (see section 6).

## 5. The tail of an array

A vector loop takes a fixed number of elements in each step.
A count that is not a multiple of the vector size leaves a few elements at the end.
Process them with a scalar loop.

```
.Ls_block:
    lea r8, [rax + 4]       # index after this block
    cmp r8, rcx
    ja .Ls_tail             # fewer than 4 elements remain
    ...vector work...
    mov rax, r8
    jmp .Ls_block
.Ls_tail:
    cmp rax, rcx
    jae .Ls_done
    ...one element...
    inc rax
    jmp .Ls_tail
```

Never read or write past the end of the array, even if the read result is not used.
The page after the array can be unmapped, and the read then crashes.
The tests use a guard value after the output array.
They check that the guard did not change.

## 6. Search for a byte

The goal: find the first index of a byte in a buffer.
A scalar loop looks at one byte in each step.
With SSE2 you compare 16 bytes in each step.

1. Copy the byte to all 16 lanes of an `xmm` register.
2. Load 16 bytes of the buffer.
3. Compare each lane with `pcmpeqb`. A lane with an equal byte becomes `0xFF`, and the other lanes become `0x00`.
4. Collect the top bit of each lane with `pmovmskb`. The result is a 16-bit number in a normal register.
5. If the number is not 0, the lowest set bit is the index in the block. Find it with `bsf`.

The broadcast of a byte in SSE2:

```
movzx eax, dl
movd xmm0, eax              # byte in lane 0
punpcklbw xmm0, xmm0        # 2 copies
punpcklwd xmm0, xmm0        # 4 copies
pshufd xmm0, xmm0, 0        # copy the lowest dword to all 4 dwords
```

The compare and the mask:

```
movdqu xmm1, [rdi + rax]
pcmpeqb xmm1, xmm0
pmovmskb ecx, xmm1
test ecx, ecx
jnz .Lfb_hit
add rax, 16
```

When the mask is not 0:

```
bsf ecx, ecx                # index of the lowest set bit
add rax, rcx
ret
```

The function returns `n` when the byte is absent.
The tail (less than 16 bytes) is a scalar loop.
The C library `memchr` does this job with AVX2 or AVX-512 code.

## 7. Check for a CPU feature with cpuid

The instruction `cpuid` returns information about the CPU.
You put a leaf number in `eax` (and a sub-leaf in `ecx`).
The CPU writes the result to `eax`, `ebx`, `ecx`, and `edx`.

| Leaf | Register and bit | Meaning |
|---|---|---|
| 1 | `ecx` bit 27 | OSXSAVE: the OS uses `xsave` and enables `xgetbv` |
| 1 | `ecx` bit 28 | AVX |
| 7, sub-leaf 0 | `ebx` bit 5 | AVX2 |

`cpuid` writes `ebx`, which is a callee-saved register.
A function must save `rbx` with `push` and restore it with `pop`.

The CPU can have AVX2, but the operating system must also save the `ymm` registers at a task switch.
The instruction `xgetbv` with `ecx = 0` reads the register XCR0.
Bit 1 (SSE state) and bit 2 (AVX state) must both be set.
If you skip this check, the program can crash with an illegal instruction on a virtual machine or an old OS.

```
has_avx2:
    push rbx
    mov eax, 1
    xor ecx, ecx
    cpuid
    mov eax, ecx
    and eax, 0x18000000     # bits 27 and 28
    cmp eax, 0x18000000
    jne .Lno_avx2
    xor ecx, ecx
    xgetbv                  # result in edx:eax
    and eax, 6              # bits 1 and 2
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
```

The C library and the compiler have the same check.
In gcc, `__builtin_cpu_supports("avx2")` returns the answer.
The test program uses it as the reference for your `has_avx2`.

## 8. AVX and AVX2

AVX gives 256-bit registers and the three-operand form.
AVX works on floating-point data.
AVX2 adds the integer instructions for 256 bits: `vpaddd`, `vpcmpeqb`, and others.

The function `add_i32_avx2` is the same as the SSE2 version with `ymm` registers and 8 elements for each step.

```
vmovdqu ymm0, [rsi + rax*4]
vpaddd  ymm0, ymm0, [rdx + rax*4]
vmovdqu [rdi + rax*4], ymm0
```

Before you leave a function that used `ymm` registers, run `vzeroupper`.
The instruction clears the upper halves of all `ymm` registers.
If you skip it, later SSE code in the program can be slow on some CPUs.
The reason is a state change between the VEX and the non-VEX code.
The compilers add `vzeroupper` at the end of each function that uses `ymm`.

The ABI says that all vector registers are caller-saved.
You can use `xmm0` to `xmm15` in a function without a save.

## 9. Dispatch at run time

A program that must run on old and new CPUs has more than one code path.
It picks one at run time.
This is runtime dispatch.

```
add_i32:
    cmp dword ptr [rip + simd_force_off], 0
    jne add_i32_scalar
    push rdi
    push rsi
    push rdx
    push rcx
    sub rsp, 8              # 4 pushes and the return address: 40 bytes, so 8 more
    call has_avx2
    add rsp, 8
    pop rcx
    pop rdx
    pop rsi
    pop rdi
    test eax, eax
    jnz add_i32_avx2
    jmp add_i32_scalar
```

The function saves the four argument registers, because `has_avx2` changes `rcx`, `rdx`, and others.
It then jumps (not calls) to the chosen function, so the chosen function returns to the caller directly.
A production library does the check once and stores the result.
The GNU C library does this with the `ifunc` mechanism, which links a symbol to a function that the dynamic loader chooses at load time.

The variable `simd_force_off` is a hook for tests.
When it is not 0, the function always takes the scalar path.
Without a hook, you cannot test the scalar path on a CPU that has AVX2.
A path that you never run has bugs.

## 10. Intrinsics

You can write the same loop in C with intrinsics.
An intrinsic is a C function that the compiler changes to one instruction.
The header is `<immintrin.h>`.

```c
#include <immintrin.h>

__attribute__((target("avx2")))
void add_i32_intrin(int *dst, const int *a, const int *b, size_t n)
{
    size_t i = 0;
    for (; i + 8 <= n; i += 8) {
        __m256i x = _mm256_loadu_si256((const __m256i *)(a + i));
        __m256i y = _mm256_loadu_si256((const __m256i *)(b + i));
        _mm256_storeu_si256((__m256i *)(dst + i), _mm256_add_epi32(x, y));
    }
    for (; i < n; i++)
        dst[i] = a[i] + b[i];
}
```

The names follow a pattern: `_mm256` for 256 bits, the operation, then the element type (`epi32` is a signed 32-bit integer).
Intrinsics have these good points:

- The compiler picks the registers and orders the instructions.
- The compiler adds `vzeroupper`.
- The code works on other targets with the same compiler, after changes.

Hand-written assembly has a use when you need an exact instruction sequence, or when the compiler does a poor job.
Most new code uses intrinsics, or lets the compiler vectorize a plain C loop.
The flag `-O3` or `-O2` in gcc 14 can do this for the simple loop `dst[i] = a[i] + b[i]`.
Look at the `-S` output to see if it did.

## 11. Pitfalls

- AVX-512 can lower the clock of some CPUs. Measure on your target CPU.
- A VM can hide a CPU feature that the host has. Always use `cpuid`, and do not assume from the model name.
- `pmovmskb` gives 16 bits for `xmm` and 32 bits for `ymm`. Use the right register size.
- Aliasing: if `dst` overlaps `a`, a vector load can read data that the loop already wrote. The tests do not overlap the arrays. In C, use `restrict` to say so.
- A signed overflow in SIMD wraps. SSE2 has saturating instructions such as `paddsw` for audio and image data.

## Coming from another language

- Python with NumPy: `a + b` on two arrays runs SIMD loops in compiled code. You write the inner loop here.
- Java: the Vector API and the JIT auto-vectorizer do this work. The JIT picks the code path when the program starts.
- C#: `System.Numerics.Vector<T>` and `System.Runtime.Intrinsics` give the same instructions.

## Project tasks

All tasks are in `project/simd.s`.
The scalar function `add_i32_scalar` and the variable `simd_force_off` are given.

1. **TODO(1) `has_avx2`.** Return 1 when the CPU and the OS support AVX2. The test compares the result with `__builtin_cpu_supports`.
2. **TODO(2) `find_byte_sse2`.** Find the first index of a byte with `pcmpeqb` and `pmovmskb`. Return `n` when the byte is absent. The tests use unaligned starts and all sizes from 0 to 80.
3. **TODO(3) `add_i32_sse2`.** Add two arrays of 32-bit integers, four at a time, with a scalar tail. The tests use sizes from 0 to 70, offsets from 0 to 3, and a guard around the output.
4. **TODO(4) `add_i32_avx2`.** The same with `ymm` registers and `vzeroupper`. The test runs only when the CPU has AVX2.
5. **TODO(5) `add_i32`.** Pick the AVX2 path or the scalar path. The test runs it twice: with `simd_force_off` set to 1, and with 0.

## Run the tests

```
cd solution
make test
```

Expected result for `solution/` on a CPU with AVX2: `12 passed, 0 failed`.

On a CPU without AVX2, the test `add_i32_avx2` prints a `SKIP` line and does not count.
The expected result there is `11 passed, 0 failed`.
The dispatcher test then takes the scalar path in both runs.

The last line has the form `N passed, M failed`.
The exit status is not 0 when a test fails.

## Common mistakes

- You use `movdqa` on an address that is not a multiple of 16. The program crashes.
- You read 16 bytes when fewer than 16 remain. The read can pass the end of the buffer.
- You forget `vzeroupper` before `ret`.
- You use `ebx` after `cpuid` without a save. The register `rbx` is callee-saved.
- You skip the `xgetbv` check. The CPU says AVX2, but the OS does not save `ymm`.
- You count bits of the mask with the wrong width. `pmovmskb` with `xmm` has 16 meaningful bits.

## Going further

- Write `find_byte_avx2` with `vpcmpeqb` and `vpmovmskb`, and add it to the dispatcher.
- Write the sum of an array of 32-bit integers with `paddd` and a horizontal add at the end.
- Measure the scalar, SSE2, and AVX2 add with `clock_gettime` on 100 MB of data.
- Compile the intrinsics function in section 10 and compare its `-S` output with your code.

## Verification status

Checked on 2026-12-16 with gcc 14.2 (Debian) and GNU as 2.44 on a CPU with AVX2:

- `make test` in `solution/` printed `12 passed, 0 failed`.
- `make test` in `project/` built the code and printed `2 passed, 10 failed`. The exit status was not 0.
- `diff -r` of the two `tests/` folders showed no difference.
- The scalar dispatch path ran on this CPU through `simd_force_off`.
- NOT RUN: a CPU without AVX2. The `SKIP` path of the test and the real no-AVX2 dispatch were not run. The scalar path was run with the hook only.
- NOT RUN: the intrinsics function of section 10 was not compiled in this module.
- Not confirmed: the effect of AVX-512 on the clock, and the effect of a missing `vzeroupper`.

## Sources

"Not confirmed" means that the author did not read the page in this update.

- https://www.intel.com/content/www/us/en/developer/articles/technical/intel-sdm.html : Intel SDM, volume 2: `CPUID` leaves 1 and 7, `XGETBV`, `PADDD`, `PCMPEQB`, `PMOVMSKB`, `VZEROUPPER`, `BSF`. (not confirmed)
- https://www.intel.com/content/www/us/en/docs/intrinsics-guide/index.html : Intel Intrinsics Guide, names of the `_mm256` functions. (not confirmed)
- https://gcc.gnu.org/onlinedocs/gcc/x86-Built-in-Functions.html : `__builtin_cpu_supports`. (not confirmed)
- https://gitlab.com/x86-psABIs/x86-64-ABI : System V AMD64 ABI: vector registers are caller-saved. (not confirmed as text)
- https://sourceware.org/binutils/docs/as/ : GNU as. (not confirmed)

The test results are results of commands that the author ran (checked 2026-12-16).
Content without a source is the author's own design.
