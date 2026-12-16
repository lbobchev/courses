# Control Flow: Compare, Jump, Loop, and Switch in Assembly

> **Level:** Beginner to Intermediate · **Time:** 4-5 hours · **Tested with:** GNU as 2.44, gcc 14.2 (C23), x86-64 Linux

## What you will build

You write six assembly functions that C code calls.
Two functions work on C strings (`my_strlen` and `my_strchr`).
Two functions compare numbers and return -1, 0, or 1, one for signed and one for unsigned numbers.
One function limits a number to a range without a jump.
One function is a small calculator that uses a jump table, like the code that a compiler writes for a `switch`.
A C test driver checks each function.

## What you will learn

- Use `cmp` and `test` to set the flags, and read the flags with the conditional jumps.
- Choose between the signed jumps (`jl`, `jg`) and the unsigned jumps (`jb`, `ja`).
- Write `while`, `do-while`, `for`, and `if-else` structures with labels and jumps.
- Remove a branch with `cmovcc` and `setcc`.
- Build a jump table for a `switch` with a table of offsets in `.rodata`.
- Read the control flow that gcc writes for `if`, loops, and `switch`.

## Before you start

You need these skills:

- You can write a function in Intel syntax that reads its arguments from `rdi`, `rsi`, `rdx`, and `rcx` and returns a value in `rax`.
- You know that `cmp` and arithmetic instructions set flags. A recap follows.
- You can use `make` and run a C test program.

Recap of the flags.
The register `rflags` holds ZF (the result is zero), SF (the top bit of the result is 1), CF (unsigned carry or borrow), and OF (signed overflow).
The instruction `cmp a, b` computes `a - b`, sets the flags, and throws the result away.
The instruction `mov` does not change flags.

Recap of the calling rules.
C code passes the first integer and pointer arguments in `rdi`, `rsi`, `rdx`, `rcx`, `r8`, and `r9`.
The function returns its result in `rax`.
You can change `rax`, `rcx`, `rdx`, `rsi`, `rdi`, and `r8` to `r11` freely.

Set up the module:

1. Install `gcc`, `as` (package `binutils`), and `make`.
2. Open a shell in the `project/` folder.
3. Run `make test`. It builds `test_bin` from `tests/test.c` and `control.s`, and then runs it.
4. Run `make clean` to remove the build output.

The starter builds, but the tests fail. The `solution/` folder has the complete code.

## 1. The program counter and jumps

Normal code runs from one instruction to the next.
A jump writes a new address into `rip`.
A label is a name for an address.

```
    jmp done          # always jump
    ...
done:
    ret
```

- A short jump has an 8-bit offset. A near jump has a 32-bit offset. The assembler picks the form for you.
- The offset is relative to the next instruction. So the code does not depend on the load address.
- An indirect jump takes its target from a register or from memory: `jmp rax` or `jmp [rax]`. Jump tables use this form (section 9).

## 2. cmp and test

```
cmp rdi, rsi       # flags from rdi - rsi
test rdi, rdi      # flags from rdi & rdi
test al, 1         # is bit 0 set? (ZF = 1 if the bit is 0)
cmp byte ptr [rdi], 0     # size is required when one operand is memory
```

- Use `cmp` to compare two values.
- Use `test reg, reg` to check for 0 or for a negative value. It is shorter than `cmp reg, 0`.
- Use `test reg, mask` to check bits.

## 3. Conditional jumps

A conditional jump reads the flags that the last instruction set.
If the condition is true, the CPU jumps. If not, it continues with the next instruction.

| Instruction | Jump if | Flags | Use after |
|-------------|---------|-------|-----------|
| `je` / `jz` | equal / zero | ZF = 1 | any |
| `jne` / `jnz` | not equal / not zero | ZF = 0 | any |
| `js` / `jns` | negative / not negative | SF = 1 / 0 | any |
| `jl` / `jnge` | less (signed) | SF != OF | signed `cmp` |
| `jle` / `jng` | less or equal (signed) | ZF = 1 or SF != OF | signed `cmp` |
| `jg` / `jnle` | greater (signed) | ZF = 0 and SF = OF | signed `cmp` |
| `jge` / `jnl` | greater or equal (signed) | SF = OF | signed `cmp` |
| `jb` / `jc` / `jnae` | below (unsigned) | CF = 1 | unsigned `cmp` |
| `jbe` / `jna` | below or equal (unsigned) | CF = 1 or ZF = 1 | unsigned `cmp` |
| `ja` / `jnbe` | above (unsigned) | CF = 0 and ZF = 0 | unsigned `cmp` |
| `jae` / `jnb` / `jnc` | above or equal (unsigned) | CF = 0 | unsigned `cmp` |
| `jo` / `jno` | overflow / no overflow | OF = 1 / 0 | signed arithmetic |

The words "less" and "greater" are for signed numbers.
The words "below" and "above" are for unsigned numbers.

## 4. Signed or unsigned: the most common bug

The bit pattern `0xFFFFFFFFFFFFFFFF` is -1 as a signed number and 18446744073709551615 as an unsigned number.
The `cmp` instruction does the same work in both cases. The jump gives the meaning.

```
mov rax, -1
mov rcx, 1
cmp rax, rcx
jl  less         # taken: -1 < 1 as signed numbers
jb  below        # not taken: 0xFFFF... is not below 1 as unsigned numbers
```

Use the unsigned jumps (`jb`, `ja`, `jae`, `jbe`) for sizes, array indexes, and pointers.
Use the signed jumps (`jl`, `jg`, `jge`, `jle`) for values that can be negative.
C chooses the jump from the type of the variables. In assembly you choose.

## 5. if and if-else

C:

```
if (a > b) x = 1; else x = 2;
```

Assembly (signed `a` in `rdi` and `b` in `rsi`):

```
    cmp rdi, rsi
    jle .Lelse          # jump on the opposite condition
    mov eax, 1
    jmp .Lend
.Lelse:
    mov eax, 2
.Lend:
```

The compiler jumps on the opposite condition and lets the "then" part follow the jump.
Labels that start with `.L` are local to the file. They do not show in the symbol table.
Numeric labels (`1:` with `1b` and `1f`) are an alternative.

## 6. Loops

Count a loop with a register and a jump back:

```
my_strlen:
    xor eax, eax                    # i = 0
1:  cmp byte ptr [rdi+rax], 0       # s[i] == 0 ?
    je 2f
    inc rax
    jmp 1b
2:  ret
```

The forms of a loop:

- A `while` loop checks the condition at the top, as in the code above.
- A `do-while` loop checks the condition at the bottom. It needs one jump less on each pass.
- A `for` loop is a `while` loop with an initial step and a step at the end.

Do not use the `loop` instruction in new code. It is slow on many CPUs. Use `dec rcx` and `jnz`.

## 7. Find a byte: strchr

`my_strchr(s, c)` returns a pointer to the first byte that equals `(char)c`, or a null pointer.
The 0 byte at the end of the string counts as part of the string.
So `my_strchr(s, 0)` returns a pointer to the 0 byte.

```
my_strchr:
    movzx esi, sil              # c as unsigned char
1:  movzx eax, byte ptr [rdi]
    cmp eax, esi
    je 3f                       # found
    test eax, eax
    jz 2f                       # end of string
    inc rdi
    jmp 1b
2:  xor edi, edi                # not found: null pointer
3:  mov rax, rdi
    ret
```

- C passes `c` as an `int`. The code keeps only the low 8 bits (`movzx esi, sil`). So `'a' + 256` also finds `'a'`.
- The check for a match comes before the check for the end. In this way the search for the 0 byte works.

## 8. Branch-free code: cmovcc and setcc

A conditional move copies a value only if the condition is true:

```
clamp_i64:                 # rdi = x, rsi = lo, rdx = hi
    cmp rdi, rsi
    cmovl rdi, rsi         # if x < lo then x = lo
    cmp rdi, rdx
    cmovg rdi, rdx         # if x > hi then x = hi
    mov rax, rdi
    ret
```

- `cmovcc` uses the same conditions as `jcc`. The source can be a register or a memory operand. The destination must be a register.
- The CPU does not guess a direction. This helps when the data is random. A mispredicted branch costs many cycles.
- `cmovcc` always reads its source. Do not use it when the read can fail, for example with a null pointer.
- A jump is better when one side is much more likely than the other, and when one side is expensive.

The instruction `setcc` writes 0 or 1 to an 8-bit register:

```
compare_i64:               # returns -1, 0, or 1
    cmp rdi, rsi
    setg al
    setl cl
    movzx eax, al
    movzx ecx, cl
    sub eax, ecx
    ret
```

For the unsigned version, use `seta` and `setb`.
The pattern `(a > b) - (a < b)` gives the sign of the difference without an overflow.
The expression `a - b` can overflow, so do not use it for the result.

## 9. switch and jump tables

A `switch` with many dense cases becomes a table of addresses.
The code checks the range, then jumps through the table.

```
calc:                       # edi = op, rsi = a, rdx = b, rcx = out
    cmp edi, 4
    ja .Lbad_op             # unsigned: also rejects negative values
    mov r8d, edi
    lea r9, [rip+.Ltable]
    movsxd rax, dword ptr [r9+r8*4]
    add rax, r9
    notrack jmp rax
...
.section .rodata
.balign 4
.Ltable:
    .long .Ladd - .Ltable
    .long .Lsub - .Ltable
    .long .Lmul - .Ltable
    .long .Ldiv - .Ltable
    .long .Lmod - .Ltable
```

- The table holds 32-bit offsets from the table start. It does not hold full addresses. So the table needs no relocation at load time, and it works in a PIE program.
- One unsigned compare (`ja`) checks `op > 4` and also `op < 0`. A negative number is a very large unsigned number.
- The line `mov r8d, edi` clears the upper half of `r8`. A write to a 32-bit register does this. Then `r8` is safe to use as an index.
- The prefix `notrack` is for CET (Control-flow Enforcement Technology). Section 12 explains it.

With `-O2`, gcc 14.2 writes this form for a `switch` with five dense cases: a range check with `ja`, a `movsx` from the table, an `add` of the table address, and `jmp rdx`.
The table entries are `.long .L8-.L4`, as in the code above.
For a `switch` with few cases or with widely spaced values, the compiler writes a chain of compares instead.

## 10. Division by zero in the calculator

The calculator returns a status code.
It does not write the result when the status is not 0.

| Return value | Meaning |
|--------------|---------|
| 0 | OK, `*out` has the result |
| 1 | division by zero |
| 2 | the operation code is not 0 to 4 |

Check for the zero divisor before `idiv`.
A division by zero raises a divide error, and Linux stops the program with `SIGFPE`.
The code `idiv` needs `rdx:rax` as the dividend (`cqo` sets `rdx`), so move the divisor out of `rdx` first:

```
.Ldiv:
    test rdx, rdx
    jz .Ldiv_zero
    mov r8, rdx
    mov rax, rsi
    cqo
    idiv r8
    mov rsi, rax
    jmp .Lstore
```

## 11. Read the compiler output

```
long mx(long a, long b) { return a > b ? a : b; }
```

With `gcc -O2 -S -masm=intel`, gcc 14.2 writes:

```
mx:
    cmp rsi, rdi
    mov rax, rdi
    cmovge rax, rsi
    ret
```

In AT&T syntax, the operand order is reversed: `cmpq %rdi, %rsi` and `cmovge %rsi, %rax`.
At `-O0` the same function has jumps and memory accesses.
Compare the two forms with `objdump -d -M intel`.

## 12. CET and indirect jumps

CET (Control-flow Enforcement Technology) is an Intel feature.
It has two parts: a shadow stack for returns, and indirect branch tracking (IBT) for indirect jumps and calls.
With IBT, an indirect `jmp` or `call` must land on an `endbr64` instruction.
The prefix `notrack` marks an indirect jump that need not land on `endbr64`. Compilers use it for jump tables.
The prefix is ignored on a CPU without CET. You can leave it out in this module, but gcc writes it when you compile with `-fcf-protection`.
The default of gcc 14.2 on the build machine did not write it for the `switch` example above.

## Coming from another language

In Python, Java, and JavaScript, you write `if`, `while`, and `switch`, and the language does the jumps.
Here you write the labels, the compares, and the jumps.
A `switch` is not a special structure. It is a range check and an indirect jump.
A `for` loop has no special form either. It is a label, a compare, and a jump back.

## Project tasks

1. `size_t my_strlen(const char *s)`: return the number of bytes before the 0 byte.
2. `char *my_strchr(const char *s, int c)`: return a pointer to the first byte that equals `(char)c`, or a null pointer. The 0 byte is part of the string. Hint: use `movzx esi, sil`.
3. `int compare_i64(int64_t a, int64_t b)`: return -1, 0, or 1 for signed numbers. Hint: use `setg` and `setl`.
4. `int compare_u64(uint64_t a, uint64_t b)`: return -1, 0, or 1 for unsigned numbers. Hint: use `seta` and `setb`.
5. `int64_t clamp_i64(int64_t x, int64_t lo, int64_t hi)`: return `x` limited to the range `lo` to `hi`. Use `cmovl` and `cmovg`, and no jumps.
6. `int calc(int op, int64_t a, int64_t b, int64_t *out)`: operation 0 to 4 is add, subtract, multiply, divide, and remainder. Use a jump table. Return 0 and store the result, return 1 for a division by zero, and return 2 for an unknown operation. Do not write `*out` when the return value is not 0.

In `project/control.s`, each task is a `TODO(n)` comment.

## Run the tests

```
cd solution && make test
```

The expected last line is `39 passed, 0 failed`.
The starter in `project/` prints `9 passed, 30 failed`, and `make` exits with a status that is not 0.

## Common mistakes

- You use `jl` or `jg` for sizes and pointers. A large unsigned value then looks negative. Use `jb` and `ja`.
- You compare with `cmp rdi, rsi` and then put another arithmetic instruction before the jump. That instruction changes the flags.
- You forget the 0 byte in `my_strchr`. The search for `'\0'` must find the end of the string.
- You use `a - b` as the result of a compare. It can overflow.
- You use `cmov` with a memory source that can be invalid.
- You jump through a table without a range check. A bad index reads random memory and jumps to a random address.
- You use `rdx` as the divisor, and then `cqo` overwrites it.

## Going further

- Add the operation 5 (shift left) to the calculator and extend the table.
- Write `my_memchr(const void *p, int c, size_t n)`.
- Write `max_u64` with `cmova`, and compare it with the C code from `gcc -O2 -S`.
- Compile a C function with a `switch` of three widely spaced cases. Check that the compiler writes a chain of compares.

## Verification status

Checked on 2026-12-16 with gcc 14.2 and GNU as 2.44 (Debian):

- `make test` in `solution/` printed `39 passed, 0 failed`.
- `make test` in `project/` built the code and printed `9 passed, 30 failed`. The exit status was not 0.
- `diff -r` of the two `tests/` folders showed no difference.
- The `gcc -O2 -S` output for the `switch` function and for `mx` was run and matches sections 9 and 11. gcc 14.2 wrote no `notrack` prefix by default on the build machine.
- Not confirmed: the speed statements about `loop` and about mispredicted branches. They are general statements from the Intel optimization manual and were not measured here.
- NOT RUN: a test of `SIGFPE` for a division by zero. The solution avoids the fault by design.
- NOT RUN: a test on a CPU with CET enabled for user space.

## Sources

"Not confirmed" means that the author did not read the page in this update.

- https://www.intel.com/content/www/us/en/developer/articles/technical/intel-sdm.html : Intel SDM, volume 1 (condition codes) and volume 2 (`Jcc`, `CMOVcc`, `SETcc`, `CMP`, `TEST`, `ENDBR64`, the `notrack` prefix). (not confirmed)
- https://gitlab.com/x86-psABIs/x86-64-ABI : System V AMD64 ABI, Version 1.0. Argument registers and the registers that a function can change. (checked 2026-12-16)
- https://sourceware.org/binutils/docs/as/ : GNU as manual. Local labels, numeric labels, and Intel syntax. (not confirmed)
- https://gcc.gnu.org/onlinedocs/gcc/Instrumentation-Options.html : the gcc option `-fcf-protection`. (not confirmed)

The compiler output in sections 9 and 11 comes from commands that the author ran (checked 2026-12-16).
Content without a source is the author's own design.
