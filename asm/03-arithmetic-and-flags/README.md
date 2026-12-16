# Arithmetic and Flags: Integer Math, Overflow, and Bit Operations

> **Level:** Beginner to Intermediate · **Time:** 4-5 hours · **Tested with:** GNU as 2.44, gcc 14.2 (C23), x86-64 Linux

## What you will build

You write five assembly functions that C code calls.
Two functions add and multiply signed 64-bit numbers and report an overflow.
One function adds unsigned numbers and reports a carry.
One function counts the 1 bits in a number without the `popcnt` instruction.
One function divides signed numbers and returns the quotient and the remainder.
A C test driver checks each function.

## What you will learn

- Use `add`, `sub`, `neg`, `inc`, `dec`, `imul`, `mul`, `idiv`, and `div`.
- Explain how the flags CF, ZF, SF, and OF record the result of an operation.
- Explain why the CPU has no signed type and no unsigned type, and how the jump or set instruction gives the meaning.
- Detect a signed overflow and an unsigned carry with `seto` and `setc`.
- Use the bit instructions `and`, `or`, `xor`, `not`, `shl`, `shr`, `sar`, `rol`, and `ror`.
- Write a loop that counts bits with the rule `x & (x - 1)`.

## Before you start

You need these skills:

- You can write a function in Intel syntax that reads its arguments from `rdi`, `rsi`, and `rdx` and returns a value in `rax`.
- You know two's complement: a signed 64-bit number has a range from -2^63 to 2^63 - 1.
- You can use `make` and run a C test program.

Recap of the calling rules that this module uses.
C code passes the first integer and pointer arguments in `rdi`, `rsi`, `rdx`, `rcx`, `r8`, and `r9`.
The function returns its result in `rax`.
You can change `rax`, `rcx`, `rdx`, `rsi`, `rdi`, and `r8` to `r11` freely.
A write to a 32-bit register (`eax`) clears the upper 32 bits of the 64-bit register.

Set up the module:

1. Install `gcc`, `as` (package `binutils`), and `make`.
2. Open a shell in the `project/` folder.
3. Run `make test`. It builds `test_bin` from `tests/test.c` and `arith.s`, and then runs it.
4. Run `make clean` to remove the build output.

The starter builds, but the tests fail. The `solution/` folder has the complete code.

## 1. One set of bits, two meanings

The CPU adds bit patterns. It does not know if a pattern is signed or unsigned.
The instruction `add rax, rbx` gives the correct result for both meanings, and it sets flags for both meanings.
You decide which flag to read after the instruction:

| Meaning | Flag that tells you the result is wrong | Compare with |
|---------|------------------------------------------|--------------|
| Unsigned | CF (carry flag) | `ja`, `jae`, `jb`, `jbe` |
| Signed | OF (overflow flag) | `jg`, `jge`, `jl`, `jle` |

Example with 8 bits: `0xFF + 0x01 = 0x00` with a carry out of the top bit.
As unsigned numbers, 255 + 1 does not fit in 8 bits, so CF is 1.
As signed numbers, -1 + 1 = 0 is correct, so OF is 0.

## 2. The status flags

The register `rflags` holds these status flags:

- CF (carry flag): an unsigned carry out of the top bit, or an unsigned borrow.
- ZF (zero flag): the result is 0.
- SF (sign flag): the top bit of the result is 1.
- OF (overflow flag): the signed result does not fit in the size of the operand.
- PF (parity flag): the low byte of the result has an even number of 1 bits. This module does not use PF.
- AF (auxiliary carry flag): a carry out of bit 3. This module does not use AF.

The instructions `add`, `sub`, `cmp`, `and`, `or`, `xor`, `test`, `neg`, and the shifts change flags.
The instruction `mov` and the instruction `lea` do not change flags.
The instructions `not`, `bswap`, and `xchg` do not change flags either.

## 3. add, sub, and neg

```
add rax, rbx       # rax = rax + rbx
sub rax, rbx       # rax = rax - rbx
neg rax            # rax = 0 - rax
add rax, 5         # immediate, up to 32 bits (sign-extended)
add [rdi], rax     # memory destination is allowed
```

- `sub` sets CF to 1 when the unsigned subtraction needs a borrow. That is, when the first operand is below the second operand as an unsigned number.
- `cmp a, b` does the subtraction `a - b`, sets the flags, and throws the result away.
- `neg` sets CF to 1 unless the operand is 0. `neg` of the smallest signed number (-2^63) gives the same number and sets OF to 1.

## 4. inc and dec

```
inc rcx            # rcx = rcx + 1
dec rcx            # rcx = rcx - 1
```

- `inc` and `dec` change ZF, SF, OF, PF, and AF.
- `inc` and `dec` do **not** change CF. Use `add rcx, 1` if you need CF.

## 5. Read the flags: setcc and jcc

The instruction `seto al` writes 1 to `al` if OF is 1, and 0 if OF is 0.
The family `setcc` has one instruction for each condition:

| Instruction | Condition | Use after |
|-------------|-----------|-----------|
| `sete` / `setz` | ZF = 1 | any |
| `setne` / `setnz` | ZF = 0 | any |
| `setc` / `setb` | CF = 1 | unsigned |
| `seto` | OF = 1 | signed |
| `setl` / `setg` | signed less / greater | signed compare |
| `setb` / `seta` | unsigned below / above | unsigned compare |

`setcc` writes only 8 bits. Clear the register first, or use `movzx` after the instruction:

```
add rdi, rsi
seto al
movzx eax, al         # eax = 0 or 1, rax upper half is 0
```

Be careful about the order. `xor eax, eax` changes the flags. Put it before the `add` or `cmp`, not between the `add` and the `seto`.

## 6. Checked addition (signed overflow)

A signed addition overflows if both operands have the same sign and the result has the other sign.
The CPU computes this for you and sets OF.

```
checked_add:             # rdi = a, rsi = b, rdx = int64_t *out
    add rdi, rsi
    seto al
    mov [rdx], rdi
    movzx eax, al
    ret
```

- `mov` does not change the flags, so `seto` can come before or after it. In this code `seto` is first, to keep the idea clear.
- The function stores the wrapped result in `*out` in all cases.

## 7. Unsigned carry

For unsigned numbers, a carry out of the top bit means that the result does not fit.

```
add_carry:               # rdi = a, rsi = b, rdx = uint64_t *out
    add rdi, rsi
    setc al
    mov [rdx], rdi
    movzx eax, al
    ret
```

The same `add` instruction sets CF for unsigned numbers and OF for signed numbers.
`adc` (add with carry) adds the carry flag too. You can use it to add numbers that are longer than 64 bits:

```
add rax, rcx      # low qwords
adc rdx, rbx      # high qwords, plus the carry from the low part
```

The instruction `sbb` (subtract with borrow) is the same for subtraction.

## 8. Multiplication

Three forms exist:

```
imul rax, rbx          # rax = rax * rbx (signed, low 64 bits)
imul rax, rbx, 10      # rax = rbx * 10
imul rbx               # rdx:rax = rax * rbx (signed, full 128 bits)
mul rbx                # rdx:rax = rax * rbx (unsigned, full 128 bits)
```

- The one-operand forms use `rax` and `rdx` as fixed registers.
- The two-operand and three-operand forms of `imul` keep only the low half of the result. They set CF and OF to 1 when the signed result does not fit in the destination. They set both flags to the same value.
- The flags ZF and SF are undefined after `imul`. Do not read them.

```
checked_mul:             # rdi = a, rsi = b, rdx = int64_t *out
    imul rdi, rsi
    seto al
    mov [rdx], rdi
    movzx eax, al
    ret
```

The test uses these cases: `INT64_MAX * 2`, `INT64_MIN * -1`, and `2^31 * 2^31` (fits) against `2^32 * 2^31` (does not fit).

## 9. Division

Division uses fixed registers:

```
mov rax, rdi          # dividend, low part
cqo                   # sign-extend rax into rdx (rdx:rax = 128-bit dividend)
idiv rsi              # rax = quotient, rdx = remainder
```

- `idiv src` divides the 128-bit value `rdx:rax` by `src`. It is a signed division.
- `div src` is the unsigned form. Set `rdx` to 0 first (`xor edx, edx`), not with `cqo`.
- The quotient is truncated toward zero. The remainder has the sign of the dividend. This is the same as the C operators `/` and `%`.
- The CPU raises a divide error exception if `src` is 0, or if the quotient does not fit in 64 bits. The most common case is `INT64_MIN / -1`. Linux sends the signal `SIGFPE` to the program.
- The flags are undefined after a division.

`rdx` holds the third argument (`int64_t *rem`) when C calls your function. `cqo` overwrites `rdx`.
Save the pointer in another register before `cqo`:

```
divmod:                  # rdi = a, rsi = b, rdx = int64_t *rem
    mov r8, rdx
    mov rax, rdi
    cqo
    idiv rsi
    mov [r8], rdx
    ret
```

Examples: `-17 / 5` gives the quotient -3 and the remainder -2. `17 / -5` gives the quotient -3 and the remainder 2.

## 10. Bit operations

```
and rax, rbx        # 1 where both bits are 1
or  rax, rbx        # 1 where one of the bits is 1
xor rax, rbx        # 1 where the bits differ
not rax             # flip all bits (no flags change)
test rax, rbx       # like and, but only sets flags
```

- `and`, `or`, `xor`, and `test` set CF and OF to 0, and set ZF, SF, and PF from the result.
- A mask clears or keeps bits: `and eax, 0xFF` keeps the low byte.
- `xor eax, eax` sets the register to 0.
- `test rdi, rdi` followed by `jz` is the usual check for 0.
- `bt rax, 5` copies bit 5 into CF. `bts`, `btr`, and `btc` also set, clear, or flip the bit.

## 11. Shifts and rotates

```
shl rax, 3          # shift left, zeros enter on the right (x * 8)
shr rax, 3          # logical shift right, zeros enter on the left (unsigned x / 8)
sar rax, 3          # arithmetic shift right, the sign bit is copied (signed, rounds toward minus infinity)
rol rax, 8          # rotate left
ror rax, 8          # rotate right
shl rax, cl         # the count can be in cl
```

- CF receives the last bit that left the register.
- If the count is 0, the flags do not change.
- The CPU uses only the low 6 bits of the count for a 64-bit shift (and the low 5 bits for a 32-bit shift).
- `sar` of -7 by 1 gives -4, but `idiv` of -7 by 2 gives -3. The two operations round in different ways.
- A variable shift count must be in `cl`. No other register is possible.

## 12. Count the 1 bits

The expression `x & (x - 1)` clears the lowest 1 bit of `x`.
The loop counts how many times this works before `x` is 0:

```
popcount64:
    xor eax, eax
1:  test rdi, rdi
    jz 2f
    mov rcx, rdi
    dec rcx
    and rdi, rcx
    inc eax
    jmp 1b
2:  ret
```

- The loop runs once for each 1 bit, not once for each bit.
- The instruction `popcnt rax, rdi` does the same in one step. It is part of a feature that the CPU reports with `cpuid`. Check the feature before you use the instruction in a program that runs on unknown machines.

## 13. Sign extension and mixed sizes

```
movsx rax, al          # sign-extend 8 -> 64
movsxd rax, edi        # sign-extend 32 -> 64
movzx eax, al          # zero-extend 8 -> 32 (and 64)
cdqe                   # sign-extend eax into rax
cqo                    # sign-extend rax into rdx:rax
```

If you do 32-bit math (`add eax, ecx`), the flags describe the 32-bit result, not the 64-bit result.

## 14. Detect overflow in C and in assembly

The C compiler offers `__builtin_add_overflow` and, since C23, the header `<stdckdint.h>` with `ckd_add` and `ckd_mul`.
With `gcc -O1 -S`, gcc 14.2 compiles `__builtin_add_overflow(a, b, &r)` for `int64_t` to an `addq`, a store, and a `seto`.
Your `checked_add` function must give the same result as the builtin function for all inputs.

## 15. Reading AT&T output

```
checked_add:
    addq %rsi, %rdi
    seto %al
    movq %rdi, (%rdx)
    movzbl %al, %eax
    ret
```

- The operand order is reversed: `addq %rsi, %rdi` means `rdi = rdi + rsi`.
- `movzbl` is the AT&T name of `movzx` from a byte to a dword.
- `(%rdx)` is `[rdx]`.

## Coming from another language

In Java, C#, and Python, an integer overflow either wraps without a message (Java `int`, C# unchecked) or does not happen (Python big integers).
In C, a signed overflow is undefined behavior, but an unsigned overflow wraps.
In assembly, every addition wraps, and the CPU sets a flag. You read the flag, or you do not know.

## Project tasks

1. `checked_add(int64_t a, int64_t b, int64_t *out)`: store `a + b` in `*out`. Return 1 if the signed addition overflowed, else 0. Hint: use `seto`.
2. `checked_mul(int64_t a, int64_t b, int64_t *out)`: store `a * b` in `*out`. Return 1 on signed overflow, else 0. Hint: use the two-operand `imul`.
3. `add_carry(uint64_t a, uint64_t b, uint64_t *out)`: store `a + b` in `*out`. Return 1 if there was a carry out, else 0. Hint: use `setc`.
4. `popcount64(uint64_t x)`: return the number of 1 bits. Do not use the `popcnt` instruction. Hint: use `x & (x - 1)`.
5. `divmod(int64_t a, int64_t b, int64_t *rem)`: return `a / b` (truncated toward zero) and store the remainder in `*rem`. Hint: use `cqo` and `idiv`, and save `rdx` first.

In `project/arith.s`, each task is a `TODO(n)` comment.

## Run the tests

```
cd solution && make test
```

The expected last line is `24 passed, 0 failed`.
The starter in `project/` prints `1 passed, 23 failed`, and `make` exits with a status that is not 0.

## Common mistakes

- You put `xor eax, eax` between the `add` and the `seto`. The `xor` changes the flags.
- You read OF after an unsigned add, or CF after a signed add. Choose the flag that fits the meaning.
- You forget that `rdx` is the third argument and also the register that `cqo` and `idiv` change.
- You use `cqo` before an unsigned `div`. Use `xor edx, edx`.
- You do not handle the dividend `INT64_MIN` with the divisor -1. The CPU raises a divide error. Check for it in production code.
- You use `inc` to set a carry. `inc` does not change CF.
- You read ZF or SF after `imul`. Their values are undefined.

## Going further

- Add `checked_sub` and compare its flags with those of `checked_add`.
- Write `popcount_table` with a 256-byte lookup table in `.rodata`. Compare its speed with the loop.
- Write a 128-bit addition with `add` and `adc`. Test it with a carry from the low half.
- Write `isqrt(uint64_t)` with shifts and compares, and test it against a C function.

## Verification status

Checked on 2026-12-16 with gcc 14.2 and GNU as 2.44 (Debian):

- `make test` in `solution/` printed `24 passed, 0 failed`.
- `make test` in `project/` built the code and printed `1 passed, 23 failed`. The exit status was not 0.
- `diff -r` of the two `tests/` folders showed no difference.
- The `gcc -O1 -S` output for `__builtin_add_overflow` on `int64_t` was run and showed `addq` and `seto`.
- Not confirmed: the exact flag behavior of each instruction in sections 3, 4, 8, 10, and 11 comes from the Intel manual and was not tested one by one.
- NOT RUN: a test for the divide error of `INT64_MIN / -1`. The test would stop the program with `SIGFPE`.

## Sources

"Not confirmed" means that the author did not read the page in this update.

- https://www.intel.com/content/www/us/en/developer/articles/technical/intel-sdm.html : Intel SDM, volume 2. Flags and exceptions of `ADD`, `SUB`, `NEG`, `INC`, `DEC`, `IMUL`, `MUL`, `IDIV`, `DIV`, `CQO`, the shifts, and `SETcc`. (not confirmed)
- https://gitlab.com/x86-psABIs/x86-64-ABI : System V AMD64 ABI, Version 1.0. Argument registers and the registers that a function can change. (checked 2026-12-16)
- https://sourceware.org/binutils/docs/as/ : GNU as manual. Intel syntax and directives. (not confirmed)
- https://gcc.gnu.org/onlinedocs/gcc/Integer-Overflow-Builtins.html : `__builtin_add_overflow` and related functions. (not confirmed)

Content without a source is the author's own design.
