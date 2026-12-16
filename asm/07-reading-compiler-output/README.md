# Reading Compiler Output: What gcc Does With Your C Code

> **Level:** Intermediate · **Time:** 4-5 hours · **Tested with:** gcc 14.2 (C23), GNU as 2.44, GNU objdump 2.44, x86-64 Linux

## What you will build

You get five C functions and the assembly that gcc made from them at two optimization levels.
You read the assembly, write the five functions by hand in assembly, and answer nine questions in a text file.
A C test driver checks your functions against the C originals.
A script checks that each answer has the key word.

## What you will learn

- Make assembly from C with `gcc -S` and read it in Intel syntax and in AT&T syntax.
- Tell the difference between `-O0` and `-O2` code.
- Recognize a loop, a conditional move, a function call, a tail call, and a struct field access.
- Explain why the compiler uses `lea` for arithmetic.
- Use `objdump -d -M intel` on a compiled file.
- Write a hand version of a compiled function and prove that it behaves the same.

## Before you start

You need these skills:

- You can read simple x86-64 instructions (`mov`, `add`, `cmp`, `jcc`, `call`, `ret`).
- You know the System V AMD64 calling convention: arguments in `rdi`, `rsi`, `rdx`, `rcx`, `r8`, `r9`, result in `rax`.
- You can write a C function and run `make`.

Recap: the registers `rbx`, `rbp`, and `r12` to `r15` are callee-saved.
A function that uses them must restore the old values.
The registers `rax`, `rcx`, `rdx`, `rsi`, `rdi`, and `r8` to `r11` can change in any call.

Setup:

1. Make sure that `gcc`, `as`, `objdump`, and `make` are installed.
2. Go to the folder `project/`.
3. Run `make test` to build the test program and run the checks. The starter builds, but the checks fail.
4. Run `make clean` to remove the build output.

The folder `compiled/` has the compiler output that you read.
The command `make asm` makes the two files again with your gcc.
Your output can differ from the files in the folder, because each gcc version makes slightly different code.
Work with the files in the folder.

## 1. Why you read compiler output

A compiler turns C into machine code.
You see what the CPU runs only in the assembly.
Four common reasons to read it:

1. Performance. You see if the loop uses a branch, a vector instruction, or a call.
2. Correctness. A bug can come from undefined behavior, and the assembly shows what the compiler did with it.
3. Security. You see the stack protector, the bounds of a copy, and the code that the compiler removed.
4. Debugging. A crash gives only an address and an instruction.

You do not need to write assembly for this skill.
You need to read it fast.

## 2. Make assembly with gcc -S

The flag `-S` stops after the compiler stage and writes a `.s` file.

```
gcc -S -O2 funcs.c -o funcs.s
```

The default syntax is AT&T.
The flag `-masm=intel` gives Intel syntax.

```
gcc -S -O2 -masm=intel funcs.c -o funcs.s
```

The files in `compiled/` use these flags:

```
-S -masm=intel -fno-asynchronous-unwind-tables -fno-pic -fcf-protection=none -fno-ident
```

- `-fno-asynchronous-unwind-tables` removes the `.cfi_*` lines. These lines are for debuggers and exceptions.
- `-fno-pic` makes plain code for a fixed address.
- `-fcf-protection=none` removes the `endbr64` instructions at function starts.
- `-fno-ident` removes the compiler version comment.

Without these flags, the output is correct but has more noise.

## 3. AT&T and Intel syntax side by side

The two syntaxes describe the same machine code.

| Item | Intel | AT&T |
|---|---|---|
| Operand order | `mov rax, rdi` (destination first) | `movq %rdi, %rax` (source first) |
| Registers | `rax` | `%rax` |
| Constants | `5` | `$5` |
| Memory | `[rdi+rsi*4+8]` | `8(%rdi,%rsi,4)` |
| Operand size | `dword ptr [rdi]` | suffix: `movl (%rdi), %eax` |

The comparison `cmp rdi, rsi` followed by `jg` jumps when `rdi > rsi` in both syntaxes.
The order of the operands of `cmp` is the part that makes errors.
In Intel syntax, read `cmp a, b` as "compare a with b".
The conditional jump then tests `a` against `b`.

You can ask objdump for either syntax:

```
objdump -d -M intel funcs.o
objdump -d funcs.o
```

## 4. The directives in the file

A compiler output file has many lines that start with a dot.
They are not instructions.
These are the common ones.

| Directive | Meaning |
|---|---|
| `.text` | The following code goes to the code section. |
| `.globl name` | The symbol `name` is visible to the linker. |
| `.p2align 4` | Pad to a multiple of 16 bytes so the next label is aligned. |
| `.L12:` | A local label. The assembler does not put it in the symbol table. |
| `.section .note.GNU-stack,"",@progbits` | Mark that the stack does not need to be executable. |

Ignore `.p2align` lines while you read.

## 5. The function abs_diff

The C function:

```c
long abs_diff(long a, long b)
{
    return a > b ? a - b : b - a;
}
```

The `-O2` result:

```
abs_diff:
	mov	rdx, rdi
	mov	rax, rsi
	sub	rdx, rsi
	sub	rax, rdi
	cmp	rdi, rsi
	cmovg	rax, rdx
	ret
```

The compiler computes both results: `a - b` in `rdx` and `b - a` in `rax`.
The instruction `cmovg` (conditional move if greater) copies `rdx` to `rax` when `a > b`.
There is no jump.
A branch that the CPU predicts wrongly costs about 15 to 20 cycles, so a conditional move is a good choice when the two results are cheap.

## 6. What -O0 and -O2 look like

At `-O0` the compiler does not optimize.
It translates each C statement on its own.
You see these patterns:

- The function starts with `push rbp` and `mov rbp, rsp`. This is the frame pointer setup.
- Every argument is stored to the stack, at a negative offset from `rbp`, at the start.
- Every use of a variable loads it from the stack.
- The function ends with `pop rbp` and `ret`.

The code is slow, but it is easy to debug.
A debugger can show every variable at every line.
This is the reason for `-O0` in debug builds.

At `-O2` the compiler keeps values in registers and drops the frame pointer.
It uses `lea` for arithmetic, conditional moves for simple branches, and pointer loops for index loops.
It inlines small functions and changes a call at the end of a function into a jump (a tail call).
The level `-Os` favors a small size, and `-Og` favors a good debug experience.

## 7. The instruction lea as an arithmetic tool

The instruction `lea` computes an address and does not read memory.
The compiler uses it as a fast add and multiply by 2, 4, or 8 with a constant.

```c
long mul10p3(long x)
{
    return x * 10 + 3;
}
```

```
mul10p3:
	lea	rax, [rdi+rdi*4]
	lea	rax, [rax+3+rax]
	ret
```

The first `lea` computes `x + x*4`, which is `x*5`.
The second computes `x*5 + 3 + x*5`, which is `x*10 + 3`.
There is no `imul` and no flag change.
This is a common sight in compiler output.

## 8. Unsigned and signed conditions

The condition code in a `jcc` or `cmovcc` shows the type of the compared values.

| Signed | Unsigned | Test |
|---|---|---|
| `jl` / `cmovl` | `jb` / `cmovb` | less / below |
| `jle` | `jbe` | less or equal / below or equal |
| `jg` | `ja` | greater / above |
| `jge` | `jae` (`jnb`) | greater or equal / above or equal |

The function `clamp_u` has `unsigned` arguments.

```
clamp_u:
	cmp	edi, edx
	mov	eax, esi
	cmovbe	edx, edi
	cmp	edi, esi
	cmovnb	eax, edx
	ret
```

The conditions `cmovbe` and `cmovnb` are unsigned conditions.
You know the types of the C arguments from the conditions.
This is a useful trick when you read code without the source.

## 9. Loops

A loop in compiler output has a label at the top, a body, and a conditional jump back.
The function `sum_pos` is a good example.

```c
long sum_pos(const int *a, long n)
{
    long s = 0;
    for (long i = 0; i < n; i++)
        if (a[i] > 0)
            s += a[i];
    return s;
}
```

The `-O2` loop:

```
sum_pos:
	test	rsi, rsi
	jle	.L12
	lea	rsi, [rdi+rsi*4]
	xor	edx, edx
.L11:
	movsx	rax, DWORD PTR [rdi]
	mov	rcx, rax
	add	rax, rdx
	test	ecx, ecx
	cmovg	rdx, rax
	add	rdi, 4
	cmp	rsi, rdi
	jne	.L11
	mov	rax, rdx
	ret
.L12:
	xor	edx, edx
	mov	rax, rdx
	ret
```

Read it in this order:

1. `test rsi, rsi` and `jle .L12`: if `n <= 0`, return 0.
2. `lea rsi, [rdi+rsi*4]`: compute the end pointer `a + n`.
3. The loop uses `rdi` as a moving pointer. The index `i` is gone.
4. `movsx rax, DWORD PTR [rdi]` loads one `int` and widens it to 64 bits.
5. `cmovg rdx, rax` keeps the new sum only if the value is positive. The `if` became a conditional move.
6. `jne .L11` closes the loop when the pointer is not at the end.

The `-O0` version has the index in memory and a `jmp` to the test at the bottom.
You see the shape: init, jump to the test, body, increment, test, jump back to the body.

## 10. Structs and offsets

The struct in `funcs.c` has three fields:

```c
struct item {
    int id;
    int qty;
    long price;
};
```

The field `id` is at offset 0, `qty` at 4, and `price` at 8.
The size is 16 bytes.
The alignment rule of the ABI puts the 8-byte field at a multiple of 8.

The function `total_price` multiplies `qty` and `price`:

```
total_price:
	test	rsi, rsi
	jle	.L23
	sal	rsi, 4
	xor	edx, edx
	lea	rcx, [rdi+rsi]
.L22:
	movsx	rax, DWORD PTR [rdi+4]
	imul	rax, QWORD PTR [rdi+8]
	add	rdi, 16
	add	rdx, rax
	cmp	rcx, rdi
	jne	.L22
	mov	rax, rdx
	ret
```

The constants `4` and `8` in the memory operands are the field offsets.
The constant `16` is the struct size.
The shift `sal rsi, 4` multiplies `n` by 16 to compute the end pointer.
When you see `[rdi+4]` and `[rdi+8]` in a loop with `add rdi, 16`, you know that the array has 16-byte elements.

## 11. Calls, callee-saved registers, and tail calls

```c
long call_twice(long (*f)(long), long x)
{
    return f(f(x));
}
```

```
call_twice:
	push	rbx
	mov	rbx, rdi
	mov	rdi, rsi
	call	rbx
	mov	rdi, rax
	mov	rax, rbx
	pop	rbx
	jmp	rax
```

The steps:

1. `push rbx` saves the register of the caller. `rbx` is callee-saved.
2. `mov rbx, rdi` keeps the function pointer `f` in `rbx`. The value must live across the first call.
3. `mov rdi, rsi` and `call rbx` run `f(x)`.
4. `mov rdi, rax` makes the result of the first call the argument of the second call.
5. `pop rbx` restores the register, and `jmp rax` runs the second call as a tail call.

A tail call is a call at the end of a function.
The compiler replaces `call` and `ret` with `jmp`.
The called function returns to the caller of `call_twice`, and the stack does not grow.
The pointer was copied to `rax` before the `pop`, because `pop` changes `rbx`.

## 12. Tools: objdump and Compiler Explorer

`objdump` shows the code in a compiled file:

```
gcc -O2 -c funcs.c -o funcs.o
objdump -d -M intel -r funcs.o
```

The flag `-r` shows the relocations.
A call to another file shows as a relocation until the linker fills the address.
Add `-S` to mix the source lines in, when you compile with `-g`.

The flag `-fverbose-asm` adds a comment to each line that names the C variable.
The comments help at `-O0`, and they have less value at `-O2`.

The web site Compiler Explorer (godbolt.org) runs many compilers and shows the assembly next to the source.
It is a good tool to compare gcc, clang, and different optimization levels.
Do not paste code with secrets in a public site.

## Project tasks

All tasks are in `project/hand.s`.
The C originals are in `project/funcs.c`, and the compiler output is in `project/compiled/`.
Do not copy the compiler output.
Write the functions in your own way.
The tests only check the behavior.

1. **TODO(1) `abs_diff`.** Return the absolute difference of two signed 64-bit values.
2. **TODO(2) `clamp_u`.** Clamp an unsigned 32-bit value into the range `lo` to `hi`. Use unsigned conditions.
3. **TODO(3) `sum_pos`.** Sum the positive `int` values of an array as a 64-bit number.
4. **TODO(4) `find_byte`.** Return the index of the first equal byte, or `-1`. The tests use a count of 0 and the byte 255.
5. **TODO(5) `total_price`.** Sum `qty * price` over an array of 16-byte structs.

After the code, answer the nine questions in `project/QUESTIONS.md`.
Write each answer on the line that starts with its label (`A1:` to `A9:`).
Keep each answer on one line.
The script checks that the line has one or two key words.
The key words are the technical terms that the question names or asks for.

## Run the tests

```
cd solution
make test
```

Expected result for `solution/`: `32 passed, 0 failed`.

The result has 23 checks for the functions and 9 checks for the answers.
The program `test_bin` prints the checks for the functions.
The script `tests/run.sh` adds the checks for the answers.
The last line has the form `N passed, M failed`.
The exit status is not 0 when a check fails.

## Common mistakes

- You use a signed jump for unsigned values. The test `clamp_u(0xF0000000, ...)` finds this.
- You load an `int` with `mov eax, [rdi]` and add it as a 64-bit value. The sign is lost. Use `movsxd`.
- You use `[rdi+rcx*16]` for a struct array. The scale can only be 1, 2, 4, or 8. Advance the pointer by 16 instead.
- You read a byte with `mov rax, [rdi]`. This reads 8 bytes and can touch memory after the array.
- You compare the byte with `dl` and not with the argument register `sil`. The second argument is in `rsi`.
- You trust one compiler version. Another gcc version makes other code with the same meaning.

## Going further

- Compile `funcs.c` with `-O3` and find the vector instructions. Say which function changed most.
- Make `abs_diff` `static` and call it from another function. Find out whether it is inlined.
- Add `-fstack-protector-strong` and compare the code of a function with a local array.
- Compile `funcs.c` with `-Os` and compare the size of each function with `-O2`.

## Verification status

Checked on 2026-12-16 with gcc 14.2 (Debian 14.2.0-19) and GNU as 2.44:

- `make test` in `solution/` printed `32 passed, 0 failed`.
- `make test` in `project/` built the code and printed `4 passed, 28 failed`. The exit status was not 0.
- `diff -r` of the two `tests/` folders showed no difference. The `compiled/` folders are also the same.
- The files in `compiled/` are the real output of the flags in section 2.
- Not confirmed: the cost of a wrong branch prediction (15 to 20 cycles) is a general figure for modern x86 CPUs.
- NOT RUN: Compiler Explorer was not used. clang was not available.

## Sources

"Not confirmed" means that the author did not read the page in this update.

- https://gcc.gnu.org/onlinedocs/gcc/Instrumentation-Options.html : the options `-fstack-protector-strong` and `-fcf-protection` (Going further and the flags in section 2). (checked 2026-12-16)
- https://gcc.gnu.org/onlinedocs/gcc/Optimize-Options.html : the levels `-O0` to `-O3`, `-Os`, `-Og`, and `-fno-inline`. (not confirmed)
- https://gcc.gnu.org/onlinedocs/gcc/Overall-Options.html : the flag `-S`. (not confirmed)
- https://gcc.gnu.org/onlinedocs/gcc/Code-Gen-Options.html : `-fno-asynchronous-unwind-tables` and `-fno-pic`. (not confirmed)
- https://gitlab.com/x86-psABIs/x86-64-ABI : System V AMD64 ABI: argument registers, callee-saved registers, struct layout and alignment. (not confirmed as text)
- https://sourceware.org/binutils/docs/binutils/objdump.html : `objdump -d -M intel -r -S`. (not confirmed)
- https://godbolt.org : Compiler Explorer, the tool in section 12. (not confirmed)
- https://www.intel.com/content/www/us/en/developer/articles/technical/intel-sdm.html : Intel SDM, `CMOVcc`, `LEA`, and the condition codes. (not confirmed)

The assembly listings in this module are the real output of gcc 14.2 (checked 2026-12-16).
Content without a source is the author's own design.
