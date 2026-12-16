# Data and Addressing: Memory, Sizes, and Address Modes

> **Level:** Beginner · **Time:** 4-5 hours · **Tested with:** GNU as 2.44, gcc 14.2 (C23), x86-64 Linux

## What you will build

You write five assembly functions that C code calls.
The functions sum an array of 64-bit integers, sum an array of 32-bit integers, copy bytes, read a big-endian 32-bit number, and increment a counter that lives in the `.data` section.
A C test driver checks each function.

## What you will learn

- Place data in `.data`, `.bss`, and `.rodata`, and give its size with `.byte`, `.word`, `.long`, and `.quad`.
- Choose the right operand size for `mov`, and use `byte ptr`, `word ptr`, `dword ptr`, and `qword ptr`.
- Widen values with `movzx`, `movsx`, and `movsxd`.
- Write the memory operand `[base + index*scale + disp]` and explain `lea`.
- Use RIP-relative addressing for global data.
- Explain little-endian byte order and convert to big endian by hand.

## Before you start

You need these skills:

- You can read and write simple x86-64 instructions in Intel syntax (`mov`, `add`, and registers such as `rax`, `eax`, and `al`).
- You know what a pointer and an array are in C, and you can call a C function from a test.
- You can use `make` and run a program from the shell.

Recap: x86-64 has 16 general-purpose 64-bit registers.
A write to a 32-bit register such as `eax` clears the upper 32 bits.
A write to `ax` or `al` keeps the other bits.
The assembler needs the line `.intel_syntax noprefix` at the top of a file for the syntax that this module uses.

Set up the module:

1. Install `gcc`, `as` (package `binutils`), and `make`.
2. Open a shell in the `project/` folder.
3. Run `make test`. It builds `test_bin` from `tests/test.c` and `array.s`, and then runs it.
4. Run `make clean` to remove the build output.

The starter code builds, but it fails the tests. The `solution/` folder has the complete code.

## 1. Sections

A section groups bytes that have the same permissions.

```
.section .rodata        # read only constants
msg:    .asciz "hello"
.data                   # initialized, writable
count:  .quad 5
.bss                    # zero filled, takes no space in the file
buffer: .skip 4096
.text                   # code
```

- `.rodata` holds strings and tables. A write to it causes a segmentation fault.
- `.data` holds variables that have a start value. They take space in the file.
- `.bss` holds variables that start at 0. Use `.skip n` or `.zero n`. The file stores only the size.
- `.text` holds the instructions.

Add this line at the end of each file:

```
.section .note.GNU-stack,"",@progbits
```

The line tells the linker that the stack does not need to be executable.
Without it, some linker versions mark the stack as executable or print a warning. On the build machine, `gcc` printed no warning and made the stack `RW` for a file without this line. Add the line anyway, so the result does not depend on the linker version.

## 2. Data directives and sizes

| Directive | Size in bytes | Name |
|-----------|---------------|------|
| `.byte` | 1 | byte |
| `.word` or `.short` | 2 | word |
| `.long` or `.int` | 4 | dword |
| `.quad` | 8 | qword |
| `.ascii`, `.asciz`, `.string` | n, n+1, n+1 | text |

```
primes: .long 2, 3, 5, 7, 11     # 5 dwords = 20 bytes
len = . - primes                  # the assembler computes 20
```

The symbol `.` is the current address.
The line `len = . - primes` defines a constant, not a memory location. The directive `.equ` does the same.

Alignment: `.align 8` (or `.balign 8`) pads to a multiple of 8 bytes.
`.p2align 4` pads to 2 to the power of 4, that is 16 bytes.
x86 allows unaligned access for normal moves. Some SIMD instructions need aligned data.

## 3. The mov family

The instruction `mov dst, src` copies a value. These rules apply:

- Both operands have the same size. The size comes from a register or from `ptr`.
- The two operands cannot both be in memory. Use a register between them.
- `mov` does not change the flags.

```
mov rax, rbx             # register <- register
mov eax, 7               # register <- immediate (clears the upper half)
mov [rdi], rax           # memory <- register (size from rax: 8 bytes)
mov qword ptr [rdi], 0   # memory <- immediate: the size is required
mov al, [rsi]            # register <- memory (1 byte)
```

Without a register operand, the assembler cannot know the size.
The line `mov [rdi], 0` is an error ("ambiguous operand size").
Write `mov dword ptr [rdi], 0`, or use the byte, word, or qword form.
An immediate for a memory operand has at most 32 bits. For size `qword`, the CPU sign-extends it to 64 bits.

## 4. Widening: movzx, movsx, and movsxd

A small value does not fill a bigger register by itself.
You must say how to fill the upper bits.

```
movzx eax, byte ptr [rsi]     # zero-extend byte -> dword (and so rax)
movzx eax, word ptr [rsi]
movsx eax, byte ptr [rsi]     # sign-extend byte -> dword
movsx rax, word ptr [rsi]
movsxd rax, dword ptr [rsi]   # sign-extend dword -> qword
mov eax, [rsi]                # zero-extends dword -> qword automatically
```

The instruction `movsxd` is the only way to sign-extend from 32 bits to 64 bits.
A normal `mov eax, ...` zero-extends. This difference is important.
To sum signed `int` values in 64 bits, you need `movsxd`.

In AT&T syntax these instructions are `movzbl (%rsi), %eax`, `movsbl`, and `movslq (%rsi), %rax`.

## 5. Memory operands

The general form of a memory operand is:

```
[ base + index*scale + displacement ]
```

- `base` is any 64-bit register.
- `index` is any 64-bit register except `rsp`.
- `scale` is 1, 2, 4, or 8. It is the element size of an array.
- `displacement` is a signed 32-bit constant.

Each part is optional.

```
mov rax, [rdi]                # *p
mov rax, [rdi+8]              # p[1] for an array of qwords
mov rax, [rdi+rcx*8]          # p[i]
mov eax, [rdi+rcx*4+16]       # field at offset 16 of element i
mov rax, [rip+count]          # a global, RIP-relative
```

The AT&T form is `disp(base,index,scale)`, for example `16(%rdi,%rcx,4)`.
The operand size comes from the register: `rax` is 8 bytes, `eax` is 4, `ax` is 2, and `al` is 1.

## 6. lea: load effective address

The instruction `lea` computes the address expression and stores the result.
It does not read memory. It does not change the flags.

```
lea rax, [rdi+rcx*8]        # rax = rdi + rcx*8 (pointer to an element)
lea eax, [rdi+rdi*2]        # eax = 3 * edi
lea rdx, [rip+msg]          # address of a global
```

`lea` has two uses:

1. It gets the address of a data item.
2. It does a fast add, or a multiplication by 2, 3, 4, 5, 8, or 9, without changing the flags.

`lea` is not a memory access. The brackets in `lea` have no size.

## 7. RIP-relative addressing

In 64-bit code, you usually address a global relative to `rip`.
The code then does not depend on its load address, and the instruction stays short (a 32-bit displacement).

```
mov rax, [rip+counter]      # read a global
mov [rip+counter], rax      # write a global
lea rdi, [rip+msg]          # pointer to a string
```

In GNU `as` Intel syntax, the line `mov rax, [counter]` produces an absolute 32-bit address.
The line `mov rax, OFFSET msg` also does.
Both lines assemble with a relocation of type `R_X86_64_32S`.
A link with `gcc -pie` rejects this relocation.
Write `[rip+symbol]` and `lea reg, [rip+symbol]`. They work in a PIE link and in a non-PIE link.
Debian builds PIE programs by default. The tests of this module link with `-no-pie`.

## 8. Endianness

x86 is little endian: the least significant byte has the lowest address.

```
.long 0x12345678     # bytes in memory: 78 56 34 12
```

- If you read a dword from these bytes, you get `0x12345678`.
- If you read the first byte, you get `0x78`.
- Network protocols use big endian (the most significant byte first).

To read a big-endian number by hand, read each byte with `movzx`, shift the result left by 8, and `or` in the next byte.

```
movzx eax, byte ptr [rdi]
shl eax, 8
movzx ecx, byte ptr [rdi+1]
or eax, ecx            # continue for bytes 2 and 3
```

The instruction `bswap eax` swaps the 4 bytes in one step.
The instruction `movbe` loads and swaps in one step. Not all CPUs have it, so check for it before you use it.

## 9. The System V calling convention: the minimum

C code calls your functions. For this module you need only these rules:

- Integer and pointer arguments arrive in `rdi`, `rsi`, `rdx`, `rcx`, `r8`, and `r9`, in this order.
- The return value goes in `rax`.
- You can change `rax`, `rcx`, `rdx`, `rsi`, `rdi`, and `r8` to `r11` without saving them.
- You must keep `rbx`, `rbp`, and `r12` to `r15` as they were. If you use them, save and restore them. This module needs only the free registers.
- `ret` returns to the caller.

The C prototype of the first function and its meaning:

```
int64_t sum_i64(const int64_t *a, size_t n);   // rdi = a, rsi = n
```

The type `size_t` is an unsigned 64-bit number.
Compare it with an unsigned jump (`jae` or `jb`).

## 10. A loop over an array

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

A numeric label such as `1:` can occur many times.
The reference `1b` means the nearest label `1` backward. The reference `2f` means the nearest label `2` forward.
These labels avoid name clashes between functions.

The instruction `cmp a, b` computes `a - b` and sets the flags. It stores no result.
The instruction `jae` jumps if `a >= b` as unsigned numbers.

## 11. A signed int array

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

If you write `add eax, [rdi+rcx*4]`, the sum wraps at 32 bits and the CPU clears the upper half.
The test uses values whose sum needs more than 32 bits.

## 12. Copy bytes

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

The instruction `mov al, ...` leaves the rest of `rax` as it was.
The caller does not use the return value of a `void` function, so this is safe.

The instruction `rep movsb` copies `rcx` bytes from `[rsi]` to `[rdi]`.
The explicit loop is easier to debug.
Do not use this function for areas that overlap in a way that needs a backward copy. `memcpy` has the same limit.

## 13. A global counter

```
counter_next:
    mov rax, [rip+counter]
    inc rax
    mov [rip+counter], rax
    ret
.data
counter: .quad 0
```

The form `inc [rip+counter]` needs a size: write `inc qword ptr [rip+counter]`.
An `add` or `inc` on memory reads, changes, and writes the value.
It is not atomic between threads unless you add the `lock` prefix.

## 14. Export and import symbols

```
.globl sum_i64        # visible to the linker and to C
```

A symbol without `.globl` is local to the file.
C finds `sum_i64` by its name. On Linux there is no leading underscore.
To call a C function from assembly, use `call name`.
The directives `.type sum_i64, @function` and `.size` are optional. Tools such as `gdb` and `perf` use them to show sizes.

## 15. Look at your data

```
objdump -d -M intel array.o         # code
objdump -s -j .data array.o         # bytes of .data
readelf -S array.o                  # sections
nm array.o                          # symbols and their sections
```

In `gdb` you can use these commands:

- `x/4gx &counter` shows 4 qwords in hexadecimal.
- `x/8xb $rdi` shows 8 bytes.
- `x/s msg` shows a string.
- `p/x *(int*)$rdi` prints an int in hexadecimal.

The letter after `/` picks the unit: `b` is a byte, `h` is a halfword, `w` is a word (4 bytes), and `g` is a giant word (8 bytes).

## 16. Reading AT&T output

This is the C function:

```
long get(long *a, long i) { return a[i]; }
```

gcc 14.2 compiles it with `gcc -O1 -S` to this code:

```
get:
    movq (%rdi,%rsi,8), %rax
    ret
```

The Intel form is `mov rax, [rdi+rsi*8]`.
The operand order is reversed, and the operation has a size suffix (`q` means qword).
For `int` arrays you see `movl (%rdi,%rsi,4), %eax`.
When the compiler widens a signed value, you see `movslq`.

## Coming from another language

In Java, Python, or JavaScript, an array knows its length and its element size.
An index that is out of range raises an error.
In assembly, an array is only an address.
You compute `address + index * size` yourself, and a wrong index reads other memory without any message.
C pointer arithmetic does the same calculation for you: `a[i]` is `*(a + i)`.

## Project tasks

1. `sum_i64(const int64_t *a, size_t n)` returns the sum of `n` qwords. Hint: use `[rdi+rcx*8]`. The test uses arrays of length 5, 0, and 1, with a negative number.
2. `sum_i32(const int32_t *a, size_t n)` returns the sum as `int64_t`. Hint: use `movsxd`. The test uses two values near 2 billion. The sum must not wrap.
3. `copy_bytes(void *dst, const void *src, size_t n)` copies `n` bytes. Hint: use a byte loop. The test copies 9 bytes into the middle of a buffer. The guard bytes before and after must stay `0xEE`. For `n = 0` the function copies nothing.
4. `load_be32(const uint8_t *p)` returns the 4 bytes as a big-endian number. Hint: use `movzx`, `shl`, and `or`, or use `mov` and `bswap`. The bytes `12 34 56 78` give `0x12345678`. The bytes `FF 00 00 01` give `0xFF000001`.
5. `counter_next(void)` increments a global qword and returns the new value. Hint: use `[rip+counter]`. Three calls return 1, 2, and 3.

In `project/array.s`, each task is a `TODO(n)` comment.

## Run the tests

```
cd solution && make test
```

The expected last line is `13 passed, 0 failed`.
The starter in `project/` prints `4 passed, 9 failed` and `make` exits with a status that is not 0.

## Common mistakes

- You write `mov [rdi], 0` without a size. The assembler stops with "ambiguous operand size".
- You use `mov eax, [rdi]` for a signed 32-bit value that you need in a 64-bit sum. It zero-extends. Use `movsxd`.
- You use a signed jump (`jge`) to compare `size_t` values. Use unsigned jumps for sizes and pointers.
- You forget the scale. The operand `[rdi+rcx]` on a qword array reads bytes that overlap.
- You use `.long` where you need `.quad`, so a read gets wrong data.
- You write to `.rodata`. The program stops with a segmentation fault.

## Going further

- Add the function `sum_u8(const uint8_t *p, size_t n)`.
- Rewrite `copy_bytes` with `rep movsb` and compare the two versions in `gdb`.
- Write `swap_halves(uint32_t)`. It swaps the two 16-bit halves with `rol`.
- Print the address of `counter` in a PIE build and in a `-no-pie` build. Explain why the addresses differ.

## Verification status

Checked on 2026-12-16 with gcc 14.2 and GNU as 2.44 (Debian):

- `make test` in `solution/` printed `13 passed, 0 failed`.
- `make test` in `project/` built the code and printed `4 passed, 9 failed`. The exit status was not 0.
- `diff -r` of the two `tests/` folders showed no difference.
- The error text "ambiguous operand size" and the `R_X86_64_32S` relocation with the PIE link error were run and seen.
- The `gcc -O1 -S` output of the function `get` was checked.
- NOT RUN: needs `gdb`. The `gdb` commands in section 15 come from the gdb manual.
- Not confirmed: the claims about `movbe` support on all CPUs and about the speed of `rep movsb`.

## Sources

"Not confirmed" means that the author did not read the page in this update.

- https://gitlab.com/x86-psABIs/x86-64-ABI : System V AMD64 ABI, Version 1.0. Integer argument registers, return in `rax`, callee-saved registers (`rbx`, `rbp`, `r12` to `r15`). (checked 2026-12-16)
- https://www.intel.com/content/www/us/en/developer/articles/technical/intel-sdm.html : Intel SDM, volume 2 (`MOV`, `MOVZX`, `MOVSX`, `MOVSXD`, `LEA`, `BSWAP`). (not confirmed)
- https://sourceware.org/binutils/docs/as/ : GNU as manual (sections, data directives, Intel syntax). (not confirmed)
- https://sourceware.org/gdb/current/onlinedocs/gdb.html/Memory.html : the gdb `x` command. (not confirmed)

The results of `as` and `gcc` that this module quotes (the error text, the relocation type, and the compiler output) are results of commands that the author ran (checked 2026-12-16).
Content without a source is the author's own design.
