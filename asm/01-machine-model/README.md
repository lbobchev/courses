# The Machine Model: CPU, Registers, Memory, and Your First Program

> **Level:** Beginner · **Time:** 3-4 hours · **Tested with:** GNU as/ld (binutils) 2.44, gcc 14.2, x86-64 Linux (kernel 6.x)

## What you will build

You write three small programs in x86-64 assembly language. The programs use no C library.
Each program computes a number and returns it to the shell as the exit status.
You assemble each program with `as`, link it with `ld`, and look at the result with `objdump`.

## What you will learn

- Describe the parts of the machine model: CPU, registers, memory, flags, and the instruction pointer.
- Name the 16 general-purpose registers and their 64-bit, 32-bit, 16-bit, and 8-bit parts.
- Explain which writes to a sub-register clear the upper bits.
- Assemble, link, and disassemble a program with `as`, `ld`, and `objdump`.
- Read a short program in Intel syntax and in AT&T syntax.
- Use the Linux `exit` system call to return a status code without a C library.

## Before you start

You need these skills:

- You can write and run a small program in any language (variables, functions, integers).
- You can use a Linux shell: `cd`, `ls`, run a program, and read an exit code with `echo $?`.
- You know that a number can be written in binary and in hexadecimal. Section 2 has a short recap.

Set up the module:

1. Install the tools: `as`, `ld`, `objdump`, `readelf`, `make`. On Debian or Ubuntu, run `sudo apt install binutils make gcc`.
2. Install `gdb` if you want to do the optional step-by-step exercises: `sudo apt install gdb`.
3. Open a shell in the `project/` folder of this module.
4. Run `make` to assemble and link the programs `ex1`, `ex2`, and `ex3`.
5. Run `make test` to run `tests/run.sh`. The last line has the form `N passed, M failed`.
6. Run `make clean` to remove the build output.

The `solution/` folder has the finished code. The two folders hold the same `tests/run.sh`.

## 1. The machine model

A CPU (central processing unit) runs instructions one after another.
Each instruction reads and writes a small set of places: registers, memory, and flags.
The CPU has no variables, no types, and no functions. It has only bytes and instructions that work on bytes.

- Registers are a few very fast storage cells inside the CPU. Each one holds 64 bits on x86-64.
- Memory is a long array of bytes. Each byte has a number, its address. A pointer is an address that is stored in a register or in memory.
- Flags are single bits in the `rflags` register. Arithmetic and compare instructions set them. Jump instructions read them.
- The instruction pointer (`rip`) holds the address of the next instruction.

After each instruction, the CPU adds the length of that instruction to `rip`.
A jump or a call changes `rip` to a new value instead.

The CPU repeats the fetch-decode-execute cycle:

1. Fetch: read the bytes at the address in `rip`.
2. Decode: find the one instruction that these bytes describe.
3. Execute: do the work of the instruction.
4. Update `rip`.

## 2. Numbers: a short recap

- A bit is 0 or 1.
- A byte is 8 bits. It holds the values 0 to 255 (`0x00` to `0xFF`).
- One hexadecimal digit is 4 bits. So `0x7F` is `0111 1111`. Two digits are one byte.
- The size names come from the 16-bit era: byte = 8 bits, word = 16 bits, dword (double word) = 32 bits, qword (quad word) = 64 bits.
- Signed integers use two's complement. The top bit is the sign bit.

For 8 bits, `0xFF` is 255 as an unsigned number and -1 as a signed number.
The CPU does not store which meaning you want. The instructions that you choose decide it.

```
-1  as 8 bits  = 0xFF
-1  as 64 bits = 0xFFFFFFFFFFFFFFFF
```

## 3. General-purpose registers

x86-64 has 16 general-purpose registers. Each one is 64 bits wide:

`rax rbx rcx rdx rsi rdi rbp rsp r8 r9 r10 r11 r12 r13 r14 r15`

Some names are historical. `rax` is the accumulator. `rcx` is the counter. `rdx` is the data register.
`rsi` and `rdi` are the source index and the destination index.
Today you can use almost any register for any purpose. These are the exceptions:

- `rsp` is the stack pointer. Do not use it for data.
- Some instructions use fixed registers. Examples are `syscall`, `mul`, `div`, and a shift by `cl`.

## 4. Sub-registers

Each register has smaller views:

| 64-bit | 32-bit | 16-bit | 8-bit low | 8-bit high |
|--------|--------|--------|-----------|------------|
| rax | eax | ax | al | ah |
| rbx | ebx | bx | bl | bh |
| rcx | ecx | cx | cl | ch |
| rdx | edx | dx | dl | dh |
| rsi | esi | si | sil | - |
| rdi | edi | di | dil | - |
| rbp | ebp | bp | bpl | - |
| rsp | esp | sp | spl | - |
| r8-r15 | r8d-r15d | r8w-r15w | r8b-r15b | - |

The rules for writes cause many bugs. Learn them now:

1. A write to a 32-bit register clears bits 32 to 63. The instruction `mov eax, 1` sets all of `rax` to 1.
2. A write to a 16-bit or 8-bit register keeps the other bits. The instruction `mov al, 1` changes only bits 0 to 7.
3. You cannot use `ah`, `bh`, `ch`, or `dh` in an instruction that needs a REX prefix. This includes any instruction that uses `r8` to `r15`, `sil`, or `dil`.

```
mov rax, 0x1122334455667788
mov al, 0xFF          # rax = 0x11223344556677FF
mov eax, 5            # rax = 0x0000000000000005
```

Because of rule 1, `xor eax, eax` is the usual way to set `rax` to 0. It is shorter than `mov rax, 0`.

## 5. Intel syntax and AT&T syntax

Two text formats describe the same machine instructions.

- Intel syntax: `mov rax, rbx` means "rax = rbx". The destination is first. Register names and constants have no prefix.
- AT&T syntax: `movq %rbx, %rax` means the same. The source is first. Registers start with `%`. Constants start with `$`. The mnemonic has a size suffix (`b`, `w`, `l`, `q`).

The tools `gcc -S` and `objdump -d` print AT&T syntax by default.
The command `objdump -d -M intel` prints Intel syntax.
This module writes Intel syntax. Each file starts with this line:

```
.intel_syntax noprefix
```

The word `noprefix` means that register names need no `%`.

| Intel | AT&T |
|-------|------|
| `mov rax, 42` | `movq $42, %rax` |
| `mov eax, [rbx]` | `movl (%rbx), %eax` |
| `add rax, rcx` | `addq %rcx, %rax` |
| `mov rax, [rbx+rcx*4+8]` | `movq 8(%rbx,%rcx,4), %rax` |

**NASM box.** NASM (the Netwide Assembler) uses an Intel-like syntax, but it is not the same as GNU `as` in Intel mode.
The directives differ: NASM writes `section .text`, `global _start`, and `db` or `dd`. GNU `as` writes `.text`, `.globl _start`, `.byte`, and `.long`.
The rules for memory operands also differ. This module does not use NASM.

## 6. Memory and the process layout

A Linux process sees a virtual address space. The kernel maps parts of it:

- `.text` holds your code. It is readable and executable, not writable.
- `.rodata` holds constants. It is read only.
- `.data` holds initialized variables. It is readable and writable.
- `.bss` holds variables that start at zero. It is readable and writable.
- The heap grows when the program asks for memory.
- The stack holds return addresses and local data. It grows toward lower addresses.

Memory is addressed by bytes. A value of more than one byte uses several consecutive bytes.
x86 is little endian: the lowest byte comes first.

```
value 0x11223344 stored at address A:
A+0: 44   A+1: 33   A+2: 22   A+3: 11
```

The programs in this module do not read memory. They use only registers.

## 7. Flags

The register `rflags` holds status bits. You meet these bits first:

- ZF (zero flag): the last result was 0.
- SF (sign flag): the top bit of the last result is 1.
- CF (carry flag): an unsigned carry or borrow came out of the top bit.
- OF (overflow flag): a signed result did not fit.

The instructions `add`, `sub`, `cmp`, `and`, `test`, and others set the flags.
The instruction `mov` does not change any flag.
In `gdb` you can see the flags with `info registers eflags`.

## 8. Instruction encoding basics

An x86-64 instruction is 1 to 15 bytes long. These parts follow in this order. Only the opcode is required.

1. Legacy prefixes, for example the operand-size prefix `66`, `lock`, and `rep`.
2. The REX prefix (`0x40` to `0x4F`). Its `W` bit selects 64-bit size. Its `R`, `X`, and `B` bits select the registers `r8` to `r15`.
3. The opcode (1 to 3 bytes).
4. The ModRM byte, and sometimes a SIB byte. They select the registers or the memory operand.
5. A displacement and an immediate. These are constants inside the instruction.

The instruction `mov rdi, 42` assembles to `48 c7 c7 2a 00 00 00`.
The byte `48` is REX.W. The byte `c7` is the opcode. The next `c7` is the ModRM byte. The last four bytes are the 32-bit immediate 42 in little-endian order.

```
objdump -d -M intel ex1
  401000: 48 c7 c7 2a 00 00 00   mov rdi,0x2a
```

The assembler picks an encoding for the form that you write.
The instruction `mov edi, 42` is `bf 2a 00 00 00` (5 bytes). It gives the same result in `rdi` because a 32-bit write clears the upper half.
A load of a 64-bit constant uses another form. The instruction `mov rax, 0x1122334455667788` assembles to `48 b8` and eight bytes. The disassembler prints it as `movabs`.

## 9. The toolchain

The path from source to a running program has three steps:

```
source (.s)  ->  as  ->  object file (.o)  ->  ld  ->  executable (ELF file)
```

```
as -o ex1.o ex1.s       # assemble
ld -o ex1 ex1.o         # link
./ex1; echo $?          # run and print the exit status
```

These tools help you to look at the result:

- `objdump -d -M intel ex1` disassembles the code in Intel syntax.
- `objdump -s -j .data ex1` dumps a section as bytes.
- `readelf -h ex1` shows the ELF header, including the entry point address.
- `readelf -S ex1` lists the sections.
- `nm ex1` lists the symbols.
- `as -g` adds debug information, so `gdb` can show source lines.

The linker needs one symbol that marks the entry point. The name is `_start`.
Export it with `.globl _start`.
If the symbol is not exported, `ld` prints a warning ("cannot find entry symbol _start") and uses the start of `.text` as the entry point.
Without a C library, nobody calls `main` for you.

## 10. Your first program

```
.intel_syntax noprefix
.globl _start
.text
_start:
    mov rdi, 42      # exit status
    mov rax, 60      # syscall number: exit
    syscall
```

The `syscall` instruction asks the kernel to do work.
On Linux x86-64, `rax` holds the syscall number.
The registers `rdi`, `rsi`, `rdx`, `r10`, `r8`, and `r9` hold up to six arguments, in this order.
The call `exit` has the number 60 and takes one argument, the status.
The shell shows only the low 8 bits of the status (0 to 255).

If your program does not call `exit`, the CPU runs on into the bytes that follow the code.
The program then stops with a segmentation fault (the shell shows status 139).
Always end `_start` with the `exit` call.

## 11. Directives

A line that starts with a dot is a directive. It is for the assembler, not for the CPU.

- `.text`, `.data`, `.bss`, and `.section .rodata` choose the section.
- `.globl name` exports a symbol to the linker.
- `.byte`, `.word`, `.long`, and `.quad` reserve and fill data of 1, 2, 4, and 8 bytes.
- `.ascii "text"` and `.asciz "text"` write the bytes of a text, without or with a final 0 byte.
- `.equ NAME, value` defines a named constant.

A label ends with `:`. It gives a name to an address.

## 12. The arithmetic and moves that you need now

```
mov rax, 6            # rax = 6
mov rbx, 7
imul rax, rbx         # rax = rax * rbx
add rax, 1            # rax = rax + 1
sub rax, 2
shr rax, 8            # logical shift right by 8 bits
movzx edi, al         # edi = al, upper bits zero
```

- `movzx` zero-extends a smaller value into a bigger register.
- `movsx` sign-extends a smaller value.
- `shr` shifts in zeros from the left.
- Most instructions accept a 32-bit signed immediate. Only `mov reg, imm64` takes a full 64-bit constant.

## 13. Debugging with gdb

This section is optional. It needs the `gdb` debugger.

```
as -g -o ex2.o ex2.s && ld -o ex2 ex2.o
gdb ./ex2
(gdb) set disassembly-flavor intel
(gdb) break _start
(gdb) run
(gdb) stepi              # run one instruction
(gdb) info registers rax rbx rdi
(gdb) p/x $rax           # print in hex
(gdb) x/4i $rip          # show the next 4 instructions
(gdb) layout regs        # optional text user interface
```

- `stepi` (short `si`) runs exactly one machine instruction.
- `nexti` (short `ni`) is the same, but it does not enter a call.
- After each step, compare the registers with what you expect. This is the fastest way to learn the machine.

## 14. Reading AT&T output

Compile this C function and look at the output:

```
int f(int a, int b) { return a * 2 + b; }
```

```
gcc -O1 -S -o - f.c                 # AT&T syntax, with extra directives
gcc -O1 -S -masm=intel -o - f.c     # Intel syntax
```

With gcc 14.2, the AT&T result for the function is `leal (%rsi,%rdi,2), %eax` and then `ret`.
Read it from right to left: the destination is last.
The part `(%rsi,%rdi,2)` means `rsi + rdi*2`.
The Intel form is `lea eax, [rsi+rdi*2]`.
The C argument `a` is in `edi` and the argument `b` is in `esi`. The rules for this come from the calling convention.

## 15. Habits to keep

- Start each file with `.intel_syntax noprefix`.
- Prefer 32-bit moves for small constants. They are shorter and they clear the upper half.
- Always end `_start` with the `exit` call.
- Check each step with `objdump` or `gdb` before you guess.

## Coming from another language

In Python, Java, JavaScript, or C#, a variable has a name and a type.
In assembly, a register has only a size. The same 64 bits can be an integer, a pointer, or a boolean.
Nothing checks it. Your choice of instruction (`add`, `imul`, `movzx`) is the type system.

## Project tasks

1. File `ex1.s`. Exit with status 42. Hint: put 42 in `rdi` and 60 in `rax`, then run `syscall`. The test runs `./ex1` and expects status 42.
2. File `ex2.s`. Compute 6 * 7 in registers and exit with the result. Hint: use `imul rax, rbx`, then move the result to `rdi`. The test expects status 42.
3. File `ex3.s`. The register `rax` holds `0x1122334455667788`. Exit with the second lowest byte (`0x77`, which is 119). Hint: shift right by 8, then use `movzx edi, al`. The test expects status 119.

In `project/`, each task is a `TODO(n)` comment in the file `ex<n>.s`.

## Run the tests

```
cd solution
make test
```

The expected last line is `3 passed, 0 failed`.
In `project/`, before you do the tasks, the last line is `0 passed, 3 failed`. The exit status of `make` is not 0.

## Common mistakes

- You forget `.globl _start`. `ld` prints a warning and uses the start of `.text` as the entry point.
- You forget the `exit` call. The program runs into other bytes and stops with a segmentation fault.
- You mix up the operand order. In Intel syntax the destination is first. In AT&T syntax it is last.
- You write `mov al, 5` and expect the upper bits to become 0. They stay as they were.
- You use a status above 255. The shell shows `status & 0xFF`.

## Going further

- Change `ex2.s` to exit with 100 + 5. Use `objdump -d` to see how the encoding changes.
- Write a program that exits with `ah` after you load `0x1234` into `ax`.
- Use `gdb` to find the value of `rflags` before and after `sub rax, rax`. Which flags change?
- Compare `mov rax, 0` and `xor eax, eax` with `objdump -d`. How many bytes does each use?

## Verification status

Checked on 2026-12-16 with GNU as/ld 2.44 (Debian), gcc 14.2:

- `make test` in `solution/` printed `3 passed, 0 failed`.
- `make test` in `project/` built the programs and printed `0 passed, 3 failed`. The exit status was not 0.
- `diff -r` of the two `tests/` folders showed no difference.
- The encodings `48 c7 c7 2a 00 00 00`, `bf 2a 00 00 00`, and `movabs` were checked with `objdump`.
- The `gcc -O1 -S` output of the function `f` was checked with gcc 14.2.
- The `ld` warning for a missing `_start` and the segmentation fault (status 139) for a missing `exit` call were run.
- NOT RUN: needs `gdb`. The `gdb` commands in section 13 come from the gdb manual. `gdb` is not installed on the build machine.

## Sources

All pages are checked 2026-12-16 only where the line says so. "Not confirmed" means that the author did not read the page in this update.

- https://gitlab.com/x86-psABIs/x86-64-ABI : the System V AMD64 ABI, Version 1.0. The syscall register order (`rdi`, `rsi`, `rdx`, `r10`, `r8`, `r9`) and the result in `rax` come from Appendix A.2 of this document. (checked 2026-12-16)
- https://www.intel.com/content/www/us/en/developer/articles/technical/intel-sdm.html : Intel 64 and IA-32 Architectures Software Developer's Manual. Registers, flags, and instruction encoding. (not confirmed: page not read in this update)
- https://sourceware.org/binutils/docs/as/ : GNU as manual. Directives. (not confirmed: page not read in this update)
- https://sourceware.org/binutils/docs/as/i386_002dSyntax.html : Intel syntax in GNU as. (not confirmed: page not read in this update)
- https://man7.org/linux/man-pages/man2/syscall.2.html and https://man7.org/linux/man-pages/man2/exit.2.html : syscall conventions and `exit`. (not confirmed: page not read in this update)
- https://sourceware.org/binutils/docs/binutils/objdump.html : `objdump` options. (not confirmed: page not read in this update)
- https://sourceware.org/gdb/current/onlinedocs/gdb.html/ : gdb commands. (not confirmed: page not read in this update)

The encoding examples, the `gcc -S` output, the `ld` warning, and the exit status 139 are results of commands that the author ran (checked 2026-12-16).
Content without a source is the author's own design.
