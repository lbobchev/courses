# Data and Addressing: Memory, Sizes, and Address Modes
level: Beginner
time: 4-5 hours
versions: GNU as 2.44, gcc 14.2 (C23), x86-64 Linux

## Prerequisites (skills)
- You can read and write simple x86-64 instructions in Intel syntax (`mov`, `add`, registers like `rax`, `eax`, `al`).
- You know what a pointer and an array are in C, and you can call a C function from a test.
- You can use `make` and run a program from the shell.
Recap: x86-64 has 16 general-purpose 64-bit registers. A write to a 32-bit register (`eax`) clears the upper 32 bits. A write to `ax` or `al` keeps the other bits. The assembler needs `.intel_syntax noprefix` at the top of a file for the syntax used here.

## You will build
Five assembly functions that C code calls: sum an array of 64-bit integers, sum an array of 32-bit integers, copy bytes, read a big-endian 32-bit number, and a counter that lives in the `.data` section. A C test driver checks each function.

## Learning outcomes
- Place data in `.data`, `.bss`, and `.rodata`, and name its size with `.byte`, `.word`, `.long`, and `.quad`.
- Choose the right operand size for `mov` and use `byte ptr`, `word ptr`, `dword ptr`, `qword ptr`.
- Use `movzx`, `movsx`, and `movsxd` to widen values.
- Write the memory operand `[base + index*scale + disp]` and explain `lea`.
- Use RIP-relative addressing for globals.
- Explain little-endian byte order and convert to big endian by hand.

## Setup
Needs `gcc`, `as`, `make`.
```
cd project
make test      # builds test_bin from tests/test.c and array.s, runs it
make clean
```
The starter builds but fails the tests. `solution/` has the complete code.

## Theory outline

### 1. Sections
A section groups bytes with the same permissions.
```
.section .rodata        # read only constants
msg:    .asciz "hello"
.data                   # initialized, writable
count:  .quad 5
.bss                    # zero filled, takes no space in the file
buffer: .skip 4096
.text                   # code
```
- `.rodata`: strings, tables. A write crashes with a segmentation fault.
- `.data`: variables with a start value. They take space in the file.
- `.bss`: variables that start at 0. Use `.skip n` or `.zero n` (or `.comm`). The file stores only the size.
- `.text`: the instructions.
Add at the end of each file: `.section .note.GNU-stack,"",@progbits`. It tells the linker that the stack need not be executable. Without it, newer `ld` versions print a warning.

### 2. Data directives and sizes
| Directive | Size | Name |
|-----------|------|------|
| `.byte` | 1 | byte |
| `.word` or `.short` | 2 | word |
| `.long` or `.int` | 4 | dword |
| `.quad` | 8 | qword |
| `.ascii`, `.asciz`, `.string` | n, n+1, n+1 | text |
```
primes: .long 2, 3, 5, 7, 11     # 5 dwords = 20 bytes
len = . - primes                  # assembler computes 20
```
`.` is the current address. `len = . - primes` is a constant, not memory. `.equ` does the same.
Alignment: `.align 8` (or `.balign 8`) pads to a multiple of 8. Use it before data that you read with 8-byte moves when speed matters. x86 allows unaligned access for normal moves, but it can be slower, and SIMD instructions may need alignment.
`.p2align 4` pads to 2^4 = 16 bytes.

### 3. The `mov` family
`mov dst, src` copies. Rules:
- Both operands have the same size. The size comes from a register or from `ptr`.
- Not both operands in memory. Use a register in between.
- `mov` does not change flags.
```
mov rax, rbx          # reg <- reg
mov eax, 7            # reg <- immediate (clears upper half)
mov [rdi], rax        # memory <- reg   (size from rax: 8 bytes)
mov qword ptr [rdi], 0   # memory <- immediate: size is needed
mov al, [rsi]         # reg <- memory (1 byte)
```
Without a register, the assembler cannot know the size. `mov [rdi], 0` is an error. Write `mov dword ptr [rdi], 0` or the byte, word, qword form.
Immediate to memory: the immediate is at most 32 bits, sign-extended to 64 bits when the size is `qword`.

### 4. Widening: `movzx`, `movsx`, `movsxd`
Smaller values do not fit a bigger register by themselves. You must say how to fill the upper bits.
```
movzx eax, byte ptr [rsi]     # zero extend byte -> dword (and rax)
movzx eax, word ptr [rsi]
movsx eax, byte ptr [rsi]     # sign extend byte -> dword
movsx rax, word ptr [rsi]
movsxd rax, dword ptr [rsi]   # sign extend dword -> qword
mov eax, [rsi]               # zero extends dword -> qword automatically
```
`movsxd` is the only sign-extension from 32 bits to 64 bits. A normal `mov eax, ...` zero extends. This difference is important: summing signed `int` values in 64 bits needs `movsxd`.
In AT&T syntax: `movzbl (%rsi), %eax`, `movsbl`, `movslq (%rsi), %rax`.

### 5. Memory operands
The general form is:
```
[ base + index*scale + displacement ]
```
- `base`: any 64-bit register.
- `index`: any 64-bit register except `rsp`.
- `scale`: 1, 2, 4, or 8 (the element size of an array).
- `displacement`: a signed 32-bit constant.
Every part is optional.
```
mov rax, [rdi]                # *p
mov rax, [rdi+8]              # p[1] for qword array
mov rax, [rdi+rcx*8]          # p[i]
mov eax, [rdi+rcx*4+16]       # field at offset 16 of element i
mov rax, [rip+count]          # global, RIP relative
```
AT&T form: `disp(base,index,scale)`, for example `16(%rdi,%rcx,4)`.
Operand size from the register: `rax` = 8 bytes, `eax` = 4, `ax` = 2, `al` = 1.

### 6. `lea`: load effective address
`lea` computes the address expression and stores the result. It does not read memory and it does not change flags.
```
lea rax, [rdi+rcx*8]        # rax = rdi + rcx*8   (pointer to element)
lea eax, [rdi+rdi*2]        # eax = 3 * edi
lea rdx, [rip+msg]          # address of a global
```
Two uses: address of a data item, and a fast add/multiply by 1,2,3,4,5,8,9. `lea` is not a memory access, so `[rax]` in `lea` has no size.

### 7. RIP-relative addressing
In 64-bit code a global is usually addressed relative to `rip`. This keeps code position independent and keeps the instruction short (a 32-bit displacement).
```
mov rax, [rip+counter]      # read global
mov [rip+counter], rax      # write global
lea rdi, [rip+msg]          # pointer to string
```
In GNU `as` Intel syntax, `mov rax, [counter]` may produce an absolute address (needs a non-PIE link). Write `[rip+symbol]`. gcc on Debian builds PIE by default. This course links the tests with `-no-pie`, but RIP-relative code works in both.
`mov rax, OFFSET msg` loads the absolute address as a constant (needs a relocation that PIE rejects). Use `lea` instead.

### 8. Endianness
x86 is little endian: the least significant byte has the lowest address.
```
.long 0x12345678     # bytes in memory: 78 56 34 12
```
- Reading a `dword` from those bytes gives `0x12345678`.
- Reading the first byte gives `0x78`.
- Network protocols use big endian. To read big endian by hand: read each byte with `movzx`, shift the result left by 8, and `or` the next byte.
```
movzx eax, byte ptr [rdi]
shl eax, 8
movzx ecx, byte ptr [rdi+1]
or eax, ecx            # ... continue for bytes 2 and 3
```
The `bswap eax` instruction swaps the 4 bytes in one step. (`movbe` loads and swaps; not on all CPUs, so check before you use it.)

### 9. The System V calling convention, the minimum
Your functions are called from C. For this module you need only:
- Integer or pointer arguments arrive in `rdi`, `rsi`, `rdx`, `rcx`, `r8`, `r9` in this order.
- The return value goes in `rax`.
- You may change `rax`, `rcx`, `rdx`, `rsi`, `rdi`, `r8`-`r11` freely.
- You must keep `rbx`, `rbp`, `r12`-`r15` as they were (if you use them, save and restore them). This module needs only the free registers.
- `ret` returns to the caller.
C prototype and meaning:
```
int64_t sum_i64(const int64_t *a, size_t n);   // rdi = a, rsi = n
```
`size_t` is an unsigned 64-bit number, so compare it with an unsigned jump (`jae`, `jb`).

### 10. A loop over an array
```
sum_i64:
    xor eax, eax          # total = 0
    xor ecx, ecx          # i = 0
1:  cmp rcx, rsi          # i >= n ?
    jae 2f
    add rax, [rdi+rcx*8]
    inc rcx
    jmp 1b
2:  ret
```
Numeric labels `1:` can repeat. `1b` means the nearest label `1` backward, `2f` the nearest `2` forward. They avoid name clashes between functions.
`cmp a, b` computes `a - b` and sets flags without a result. `jae` jumps if `a >= b` unsigned. More about jumps comes in a later module.

### 11. Signed `int` array
```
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
```
If you use `add eax, [rdi+rcx*4]` the sum wraps at 32 bits and the upper half is cleared. The test uses values whose sum needs more than 32 bits.

### 12. Copy bytes
```
copy_bytes:                     # rdi = dst, rsi = src, rdx = n
    xor ecx, ecx
1:  cmp rcx, rdx
    jae 2f
    mov al, [rsi+rcx]
    mov [rdi+rcx], al
    inc rcx
    jmp 1b
2:  ret
```
`mov al, ...` leaves the rest of `rax` unchanged. The return value of a `void` function is not used, so this is fine. There is also `rep movsb` (copies `rcx` bytes from `[rsi]` to `[rdi]`); on modern CPUs it is fast for larger sizes. The explicit loop is easier to debug.
Do not use this function for overlapping areas that need a backward copy (this is the same limit as `memcpy`).

### 13. A global counter
```
counter_next:
    mov rax, [rip+counter]
    inc rax
    mov [rip+counter], rax
    ret
.data
counter: .quad 0
```
`inc [rip+counter]` needs a size (`inc qword ptr [rip+counter]`). A single `add`/`inc` on memory is a read-modify-write and is not atomic across threads unless you add the `lock` prefix.

### 14. Exporting and importing symbols
```
.globl sum_i64        # visible to the linker and to C
```
A symbol without `.globl` is local to the file. C finds `sum_i64` by name (no leading underscore on Linux). To call a C function from assembly, use `call name` (with `@PLT` if you build a shared library; this course uses `-no-pie`).
Use `.type sum_i64, @function` and `.size` only if you want tools like `gdb` and `perf` to show sizes. They are optional here.

### 15. Look at your data
```
objdump -d -M intel array.o         # code
objdump -s -j .data array.o         # bytes of .data
readelf -S array.o                  # sections
nm array.o                          # symbols and their section
```
In `gdb`: `x/4gx &counter` (4 qwords in hex), `x/8xb $rdi` (8 bytes), `x/s msg` (string), `p/x *(int*)$rdi`. The letter after `/` picks the unit: `b` byte, `h` halfword, `w` word (4), `g` giant (8).

### 16. Reading AT&T output
C: `long get(long *a, long i) { return a[i]; }` Compiled with `gcc -O1 -S`:
```
get:
    movq (%rdi,%rsi,8), %rax
    ret
```
Intel: `mov rax, [rdi+rsi*8]`. Remember the order is reversed and the operation has a size suffix (`q` = qword).
For `int` arrays you see `movl (%rdi,%rsi,4), %eax`, or `movslq` when the compiler widens a signed value.

## Coming from another language
In Java, Python, or JavaScript an array knows its length and its element size, and an out-of-range index raises an error. In assembly an array is only an address. You compute `address + index * size` yourself, and a wrong index reads other memory silently. C pointer arithmetic does the same math for you: `a[i]` is `*(a + i)`.

## Tasks
1. `sum_i64(const int64_t *a, size_t n)` returns the sum of n qwords. Hint: `[rdi+rcx*8]`. Test: arrays of length 5, 0, and 1, with a negative number.
2. `sum_i32(const int32_t *a, size_t n)` returns the sum as `int64_t`. Hint: `movsxd`. Test: two values near 2 billion; the sum must not wrap.
3. `copy_bytes(void *dst, const void *src, size_t n)` copies n bytes. Hint: byte loop. Test: copy 9 bytes into the middle of a buffer; the guard bytes before and after must stay `0xEE`; n = 0 copies nothing.
4. `load_be32(const uint8_t *p)` returns the 4 bytes as a big-endian number. Hint: `movzx`, `shl`, `or`; or `mov` and `bswap`. Test: `12 34 56 78` gives `0x12345678`; `FF 00 00 01` gives `0xFF000001`.
5. `counter_next(void)` increments a global qword and returns the new value. Hint: `[rip+counter]`. Test: three calls return 1, 2, 3.

## Run the tests
```
cd solution && make test
```
Expected: `13 passed, 0 failed`. The starter prints `4 passed, 9 failed` and exits with status 1.

## Common mistakes
- Write `mov [rdi], 0` without a size. The assembler stops with "ambiguous operand size".
- Use `mov eax, [rdi]` for a signed 32-bit value that you need in a 64-bit sum. It zero extends. Use `movsxd`.
- Use a signed jump (`jge`) to compare `size_t` values. Use unsigned jumps for sizes and pointers.
- Forget the scale: `[rdi+rcx]` on a qword array reads half-overlapping bytes.
- Use the wrong data size for `.long` versus `.quad`, so a read gets garbage.
- Write to `.rodata` (segmentation fault).

## Going further
- Add `sum_u8(const uint8_t *p, size_t n)`.
- Rewrite `copy_bytes` with `rep movsb` and compare in `gdb`.
- Write `swap_halves(uint32_t)` that swaps the two 16-bit halves with `rol`.
- Print the address of `counter` in a PIE build and in a `-no-pie` build. Why do they differ?

## Verification
Ran with gcc 14.2 and GNU as 2.44 on Debian 13: `make test` in `solution/` printed "13 passed, 0 failed". In `project/` the build succeeded and `make test` printed "4 passed, 9 failed" with exit status 1. Text claims about `movbe` and `rep movsb` speed: not confirmed.

## Sources
Sources listed, not re-read for this module.
- Intel SDM, volume 2 (`MOV`, `MOVZX`, `MOVSX`, `MOVSXD`, `LEA`, `BSWAP`): https://www.intel.com/content/www/us/en/developer/articles/technical/intel-sdm.html
- GNU as manual (sections, data directives, Intel syntax): https://sourceware.org/binutils/docs/as/
- System V AMD64 ABI: https://gitlab.com/x86-psABIs/x86-64-ABI
- gdb `x` command: https://sourceware.org/gdb/current/onlinedocs/gdb.html/Memory.html
- Design of the five exercises: the author's own.
