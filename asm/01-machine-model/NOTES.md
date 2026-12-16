# The Machine Model: CPU, Registers, Memory, and Your First Program
level: Beginner
time: 3-4 hours
versions: GNU as/ld (binutils) 2.44, gcc 14.2, gdb, x86-64 Linux (kernel 6.x)

## Prerequisites (skills)
- You can write and run a small program in any language (variables, functions, integers).
- You can use a Linux shell: `cd`, `ls`, run a program, read an exit code with `echo $?`.
- You know that numbers can be written in binary and hexadecimal. A 3-line recap is in the theory.

## You will build
Three small programs that use no C library. Each program exits with a status code that the program computes. You write them in x86-64 assembly (Intel syntax), assemble them with `as`, link them with `ld`, and inspect them with `objdump` and `gdb`.

## Learning outcomes
- Describe the parts of the machine model: CPU, registers, memory, flags, and instruction pointer.
- Name the 16 general-purpose registers and their 64, 32, 16, and 8-bit parts.
- Explain which writes to a sub-register clear the upper bits.
- Assemble, link, disassemble, and step through a program with `as`, `ld`, `objdump`, and `gdb`.
- Read a short program in both Intel syntax and AT&T syntax.
- Use the Linux `exit` system call to return a status code without libc.

## Setup
Tools: `as`, `ld`, `objdump`, `readelf`, `gdb`, `make` (Debian or Ubuntu: `sudo apt install binutils gdb make gcc`).
```
cd project
make          # assemble and link ex1, ex2, ex3
make test     # run tests/run.sh; prints "N passed, M failed"
make clean
```
Compare with the finished code in `solution/`. Both folders hold the same `tests/run.sh`.

## Theory outline

### 1. The machine model
A CPU runs instructions one after another. Each instruction reads and writes a small set of places: registers, memory, and flags. The CPU has no variables, no types, and no functions. It has only bytes and instructions that operate on bytes.
- Registers: a few very fast storage cells inside the CPU. Each one holds 64 bits on x86-64.
- Memory: a long array of bytes. Each byte has a number (its address). A pointer is an address stored in a register or in memory.
- Flags: single bits in the `rflags` register. Arithmetic and compare instructions set them. Jump instructions read them.
- Instruction pointer (`rip`): the address of the next instruction. The CPU adds the length of the instruction to `rip` after each step. A jump or a call changes `rip` instead.

The fetch-decode-execute cycle: read the bytes at `rip`, decode them into one instruction, run it, update `rip`.

### 2. Numbers: a short recap
- A bit is 0 or 1. A byte is 8 bits (values 0 to 255, or 0x00 to 0xFF).
- One hexadecimal digit is 4 bits. So `0x7F` is `0111 1111`. Two digits are one byte.
- Sizes: byte = 8 bits, word = 16 bits, dword (double word) = 32 bits, qword (quad word) = 64 bits. These names come from the 16-bit era and stay in the x86 names.
- Signed integers use two's complement. The top bit is the sign. For 8 bits: `0xFF` is 255 (unsigned) or -1 (signed). The CPU does not store which one you mean. The instructions you choose decide that.
```
-1  as 8 bits  = 0xFF
-1  as 64 bits = 0xFFFFFFFFFFFFFFFF
```

### 3. General-purpose registers
There are 16 general-purpose 64-bit registers:
`rax rbx rcx rdx rsi rdi rbp rsp r8 r9 r10 r11 r12 r13 r14 r15`
Historical names remain: `rax` is the accumulator, `rcx` the counter, `rdx` the data register, `rsi`/`rdi` the source and destination index. Today you can use any of them for any purpose, with these exceptions:
- `rsp` is the stack pointer. Do not use it for data.
- Some instructions use fixed registers (for example `syscall`, `mul`, `div`, shifts by `cl`). Later modules cover these.

### 4. Sub-registers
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

Rules for writes. These rules cause many bugs:
1. A write to a 32-bit register clears bits 32-63. `mov eax, 1` sets all of `rax` to 1.
2. A write to a 16-bit or 8-bit register keeps the other bits. `mov al, 1` changes only bits 0-7.
3. The high-byte registers `ah`, `bh`, `ch`, `dh` cannot be used in an instruction that has a REX prefix (anything that uses `r8`-`r15`, `sil`, `dil`, and so on).
```
mov rax, 0x1122334455667788
mov al, 0xFF          # rax = 0x11223344556677FF
mov eax, 5            # rax = 0x0000000000000005
```
Because of rule 1, `xor eax, eax` is the usual way to set `rax` to 0. It is shorter than `mov rax, 0`.

### 5. Intel syntax and AT&T syntax
Two text formats describe the same machine instructions.
- Intel syntax: `mov rax, rbx` means "rax = rbx". The destination is first. Register names have no prefix. Constants have no prefix.
- AT&T syntax: `movq %rbx, %rax` means the same. The source is first. Registers start with `%`, constants with `$`. The mnemonic has a size suffix (`b w l q`).
`gcc -S` and `objdump -d` print AT&T by default. `objdump -d -M intel` prints Intel syntax. This course writes Intel syntax and starts each file with:
```
.intel_syntax noprefix
```
`noprefix` means registers need no `%`.

| Intel | AT&T |
|-------|------|
| `mov rax, 42` | `movq $42, %rax` |
| `mov eax, [rbx]` | `movl (%rbx), %eax` |
| `add rax, rcx` | `addq %rcx, %rax` |
| `mov rax, [rbx+rcx*4+8]` | `movq 8(%rbx,%rcx,4), %rax` |

Box: NASM uses Intel-like syntax but differs from GNU `as` in directives (`section .text`, `global _start`, `db`/`dd` instead of `.byte`/`.long`) and in memory operands (`mov eax, [x]` always means a memory read in NASM; in GNU Intel syntax you write `[rip+x]` or `OFFSET x` and the rules differ). This course does not use NASM.

### 6. Memory and the process layout
A Linux process sees a virtual address space. The kernel maps parts of it:
- `.text`: your code. Read and execute, not write.
- `.rodata`: constants. Read only.
- `.data`: initialized variables. Read and write.
- `.bss`: zero-initialized variables. Read and write.
- heap: grows when the program asks for memory.
- stack: used for calls and local data. It grows toward lower addresses.
Memory is addressed by bytes. A multi-byte value uses several consecutive bytes. x86 is little endian: the lowest byte comes first.
```
value 0x11223344 stored at address A:
A+0: 44   A+1: 33   A+2: 22   A+3: 11
```
This module does not read memory. The next steps for memory are in a later course module.

### 7. Flags
`rflags` holds status bits. The ones you meet first:
- ZF (zero flag): the last result was 0.
- SF (sign flag): the top bit of the last result is 1.
- CF (carry flag): unsigned carry or borrow out of the top bit.
- OF (overflow flag): signed result did not fit.
`add`, `sub`, `cmp`, `and`, `test`, and others set them. `mov` does not change any flag. You can see the flags in `gdb` with `info registers eflags`.

### 8. Instruction encoding basics
An x86-64 instruction is 1 to 15 bytes. The parts are, in order, all optional except the opcode:
1. Legacy prefixes (operand size `66`, `lock`, `rep`, and others).
2. REX prefix (`0x40`-`0x4F`): selects 64-bit size (`W` bit) and the registers r8-r15 (`R`, `X`, `B` bits).
3. Opcode (1 to 3 bytes).
4. ModRM byte (and SIB byte): picks the registers or the memory operand.
5. Displacement and immediate: constants inside the instruction.
Example: `mov rdi, 42` can assemble to `48 c7 c7 2a 00 00 00`. That is REX.W (`48`), opcode `c7`, ModRM `c7`, and a 32-bit immediate `2a 00 00 00` (42, little endian).
```
objdump -d -M intel ex1
  401000: 48 c7 c7 2a 00 00 00   mov rdi,0x2a
```
The assembler picks the shortest correct encoding. `mov edi, 42` is `bf 2a 00 00 00` (5 bytes) and gives the same result in `rdi` because of the rule that 32-bit writes clear the upper half.

### 9. The toolchain
Source (`.s`) -> `as` -> object file (`.o`) -> `ld` -> executable (ELF file).
```
as -o ex1.o ex1.s       # assemble
ld -o ex1 ex1.o         # link
./ex1; echo $?          # run and print the exit status
```
Useful tools:
- `objdump -d -M intel ex1`: disassemble the code, Intel syntax.
- `objdump -s -j .data ex1`: dump a section as bytes.
- `readelf -h ex1`: ELF header (entry point address).
- `readelf -S ex1`: section list.
- `nm ex1`: symbols.
- `as -g` adds debug info so `gdb` shows source lines.
`ld` needs one symbol that marks the entry point: `_start`. You must export it with `.globl _start`. Without libc nobody calls `main` for you.

### 10. Your first program
```
.intel_syntax noprefix
.globl _start
.text
_start:
    mov rdi, 42      # exit status
    mov rax, 60      # syscall number: exit
    syscall
```
The `syscall` instruction asks the kernel to do work. On Linux x86-64, `rax` holds the syscall number and `rdi`, `rsi`, `rdx`, `r10`, `r8`, `r9` hold up to six arguments. `exit` is number 60 and takes one argument, the status. The shell shows only the low 8 bits (0-255).
If your program does not call `exit`, the CPU runs on into whatever bytes follow and the program crashes with a segmentation fault. Always end `_start` with `exit`.

### 11. Directives
Lines that start with `.` are for the assembler, not for the CPU:
- `.text`, `.data`, `.bss`, `.section .rodata`: choose the section.
- `.globl name`: export a symbol to the linker.
- `.byte`, `.word`, `.long`, `.quad`: reserve and fill data (1, 2, 4, 8 bytes).
- `.ascii "text"`, `.asciz "text"`: bytes of text, with or without a final 0 byte.
- `.equ NAME, value`: a named constant.
Labels end with `:` and give a name to an address.

### 12. Arithmetic and moves you need now
```
mov rax, 6            # rax = 6
mov rbx, 7
imul rax, rbx         # rax = rax * rbx
add rax, 1            # rax = rax + 1
sub rax, 2
shr rax, 8            # logical shift right by 8 bits
movzx edi, al         # edi = al, upper bits zero
```
`movzx` zero-extends a smaller value into a bigger register. `movsx` sign-extends. `shr` shifts in zeros from the left.
Immediate limits: most instructions accept a 32-bit signed immediate. Only `mov reg, imm64` takes a full 64-bit constant (the assembler writes `movabs` in AT&T output).

### 13. Debugging with gdb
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
(gdb) layout regs        # optional text UI
```
`stepi` (short `si`) runs exactly one machine instruction. `nexti` (`ni`) is the same but does not enter calls. After each step, compare the registers with what you expect. This is the fastest way to learn the machine.

### 14. Reading AT&T output
Compile a C function and look at the output:
```
int f(int a, int b) { return a * 2 + b; }
```
```
gcc -O1 -S -o - f.c        # AT&T, with extra directives
gcc -O1 -S -masm=intel -o - f.c    # Intel syntax
```
Typical AT&T result: `leal (%rsi,%rdi,2), %eax` then `ret`. Read it from right to left: destination is last. `(%rsi,%rdi,2)` means `rsi + rdi*2`. In Intel syntax: `lea eax, [rsi+rdi*2]`. The C argument `a` is in `edi` and `b` in `esi` (the calling convention is a later topic).

### 15. Summary of habits
- Start each file with `.intel_syntax noprefix`.
- Prefer 32-bit moves for small constants. They are shorter and clear the upper half.
- Always end `_start` with the `exit` syscall.
- Check every step with `gdb` before you guess.

## Coming from another language
In Python, Java, JavaScript, or C#, a variable has a type and a name. In assembly a register has only a size. The same 64 bits can be an integer, a pointer, or a boolean. Nothing checks it. Your instruction choice (`add`, `imul`, `movzx`) is the type system.

## Tasks
1. File `ex1.s`. Goal: exit with status 42. Hint: put 42 in `rdi`, 60 in `rax`, then `syscall`. Test: `./ex1` returns status 42.
2. File `ex2.s`. Goal: compute 6 * 7 in registers and exit with the result. Hint: `imul rax, rbx`, then move the result to `rdi`. Test: status 42.
3. File `ex3.s`. Goal: `rax` holds `0x1122334455667788`. Exit with the second lowest byte (`0x77`, which is 119). Hint: shift right by 8, then `movzx edi, al`. Test: status 119.

## Run the tests
```
cd solution
make test
```
Expected: `3 passed, 0 failed`. In `project/` before you do the tasks: `0 passed, 3 failed`.

## Common mistakes
- Forget `.globl _start`: `ld` warns "cannot find entry symbol _start" and the program crashes.
- Forget the `exit` syscall: the program runs into random bytes and crashes.
- Mix up operand order. In Intel syntax the destination is first. In AT&T syntax it is last.
- Write `mov al, 5` and expect the upper bits to become 0. They stay unchanged.
- Use a status above 255. The shell shows `status & 0xFF`.

## Going further
- Change `ex2.s` to exit with 100 + 5. Check with `objdump -d` how the encoding changes.
- Write a program that exits with `ah` after you load `0x1234` into `ax`.
- Use `gdb` to find the value of `rflags` before and after `sub rax, rax`. Which flags change?
- Compare `mov rax, 0` and `xor eax, eax` with `objdump -d`: how many bytes does each use?

## Verification
Ran on Debian 13, GNU as/ld 2.44, gcc 14.2: `make test` in `solution/` gave "3 passed, 0 failed". In `project/` the build works and `make test` gave "0 passed, 3 failed" (exit status not 0). Encoding examples and the `gcc -S` example were written from knowledge and were not all run: not confirmed byte by byte.

## Sources
Sources listed, not re-read for this module. Anything not checked is "not confirmed".
- Intel 64 and IA-32 Architectures Software Developer's Manual: https://www.intel.com/content/www/us/en/developer/articles/technical/intel-sdm.html (registers, encoding, flags)
- GNU as manual: https://sourceware.org/binutils/docs/as/ (directives, Intel syntax: https://sourceware.org/binutils/docs/as/i386_002dSyntax.html)
- Linux syscall table (x86-64): https://man7.org/linux/man-pages/man2/syscall.2.html and https://man7.org/linux/man-pages/man2/exit.2.html
- System V AMD64 ABI: https://gitlab.com/x86-psABIs/x86-64-ABI
- objdump manual: https://sourceware.org/binutils/docs/binutils/objdump.html
- gdb manual: https://sourceware.org/gdb/current/onlinedocs/gdb.html/
- Design decisions in the project (three programs, test script) are the author's own.
