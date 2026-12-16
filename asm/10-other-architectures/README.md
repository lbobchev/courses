# Other Architectures: AArch64 and RISC-V Next to x86-64

> **Level:** Intermediate · **Time:** 4-5 hours · **Tested with:** GNU as 2.44, gcc 14.2 (C23), x86-64 Linux. The AArch64 and RISC-V code was not assembled (see Verification status).

## What you will build

You read four small functions in AArch64 assembly and in RISC-V assembly.
You write the same functions in x86-64 assembly, and a C test driver checks them.
You then write a tiny Linux program for each of AArch64 and RISC-V that prints `ok` and exits with status 7.
The two new programs are not run on this machine.
A script checks them as text.

## What you will learn

- Compare the register files of x86-64, AArch64, and RISC-V.
- Explain the load/store design and why x86-64 does not follow it.
- Read the calling conventions of AAPCS64 and of the RISC-V ABI.
- Make a Linux system call on each of the three architectures.
- Translate a loop from one instruction set to another.
- Name the main differences in conditional execution, immediates, and addressing.

## Before you start

You need these skills:

- You can read and write a simple loop in x86-64 assembly (Intel syntax).
- You know the System V calling convention on x86-64: arguments in `rdi`, `rsi`, `rdx`, `rcx`, `r8`, `r9`, result in `rax`.
- You know what a system call is.
- You can use `make`.

Recap: the instruction `syscall` on x86-64 takes the number in `rax` and the arguments in `rdi`, `rsi`, `rdx`, `r10`, `r8`, `r9`.

Setup:

1. Make sure that `gcc`, `as`, and `make` are installed.
2. Go to the folder `project/`.
3. Run `make test` to build the x86-64 functions and run the tests. The starter builds, but the tests fail.
4. Run `make clean` to remove the build output.

You can run the other two architectures only with a cross toolchain and an emulator, for example `aarch64-linux-gnu-as`, `riscv64-linux-gnu-as`, and QEMU user mode.
The test script assembles `arm/ok.s` and `riscv/ok.s` when it finds these tools, and it prints `SKIP` when it does not.
This machine does not have these tools.

## 1. Why three architectures

Most software that you write runs on x86-64.
Phones, tablets, many servers, and Apple laptops run AArch64 (the 64-bit mode of the Arm architecture).
RISC-V is an open instruction set that is growing in embedded devices and in research.
If you can read all three, you can read the output of a compiler for any target.

The three instruction sets have different ideas.
x86-64 has a long history and many instruction forms.
AArch64 and RISC-V are newer and more regular.
The next sections compare them.

## 2. Register files

| Item | x86-64 | AArch64 | RISC-V (RV64) |
|---|---|---|---|
| General registers | 16 (`rax` to `r15`) | 31 (`x0` to `x30`) and `sp` | 32 (`x0` to `x31`) |
| Zero register | none | `xzr` (reads 0, ignores writes) | `x0` / `zero` |
| Stack pointer | `rsp` | `sp` | `sp` (`x2`) |
| Return address | pushed on the stack by `call` | `x30` (`lr`), set by `bl` | `ra` (`x1`), set by `jal` |
| Program counter | `rip` (not general) | not a general register | `pc` (not a general register) |
| Flags register | `rflags` | `NZCV` | none |
| Register width | 64 bits | 64 bits (`x`), or 32 bits (`w`) | 64 bits |

Three points are important.

1. x86-64 has fewer registers. The compiler spills more values to the stack.
2. AArch64 and RISC-V have a register that always reads 0. This gives a free `mov` (`add x0, xzr, x1`) and a free compare with zero.
3. RISC-V has no flags register. A conditional branch compares two registers itself.

On AArch64 a write to `w0` (the 32-bit view) clears the upper 32 bits of `x0`.
This is the same rule as a write to `eax` on x86-64.

## 3. Load/store architecture

AArch64 and RISC-V are load/store architectures.
Only the load and store instructions touch memory.
All arithmetic works on registers.

On x86-64 an arithmetic instruction can use a memory operand: `add rax, [rdi]`.
On AArch64 you need two instructions:

```
ldr x4, [x0]        // load
add x2, x2, x4      // add
```

On RISC-V:

```
ld  t3, 0(a0)       # load
add t0, t0, t3      # add
```

The reason is a simple pipeline.
Each instruction has one job, and all instructions have the same length (4 bytes for the base sets).
x86-64 instructions have lengths from 1 to 15 bytes.
A modern x86-64 CPU splits its complex instructions into simple internal operations, so the gap in speed is small.
The gap in the decoder design is large.

The effect on code: a program for AArch64 or RISC-V often has more instructions than the x86-64 version, and each instruction is easy to decode.

## 4. Operand order and operand count

| | x86-64 (Intel) | AArch64 | RISC-V |
|---|---|---|---|
| Add | `add rax, rbx` | `add x0, x0, x1` | `add a0, a0, a1` |
| Operands | 2 (the destination is also a source) | 3 | 3 |
| Order | destination first | destination first | destination first |

The AArch64 and RISC-V instructions have a separate destination.
You can write `add x0, x1, x2`, and `x1` and `x2` stay as they are.
On x86-64 you need a `mov` first, or the instruction `lea`.

The comment character is different:

| Architecture | Comment |
|---|---|
| x86-64 (GNU as) | `#` |
| AArch64 (GNU as) | `//` |
| RISC-V (GNU as) | `#` |

AArch64 `#` marks an immediate value: `mov x2, #1`.
RISC-V and x86-64 Intel syntax have no marker for an immediate.

## 5. Addressing modes

x86-64 has one general form: `[base + index*scale + displacement]`.
The other two have simpler forms.

| Need | x86-64 | AArch64 | RISC-V |
|---|---|---|---|
| Base and displacement | `[rdi + 8]` | `[x0, #8]` | `8(a0)` |
| Base and index | `[rdi + rcx]` | `[x0, x3]` | needs `add t2, a0, t1` first |
| Base, index and scale | `[rdi + rcx*8]` | `[x0, x3, lsl #3]` | needs `slli` and `add` first |
| Post-increment | not in one instruction | `ldr x4, [x0], #8` | not in one instruction |

RISC-V has only the form `offset(base)` with a 12-bit signed offset.
To read `a[i]` you shift the index, add it to the base, and then load.
You see this in `sum_array` in `examples/funcs_riscv64.s`:

```
slli t2, t1, 3       # i * 8
add  t2, a0, t2      # a + i * 8
ld   t3, 0(t2)       # load a[i]
```

AArch64 does the same in one instruction:

```
ldr x4, [x0, x3, lsl #3]
```

## 6. Immediates and large constants

A fixed-length instruction has no room for a 64-bit constant.
Each architecture solves this in its own way.

- x86-64 has `movabs rax, 0x8000000000000000`: a 10-byte instruction with a 64-bit immediate.
- AArch64 builds a constant from 16-bit parts with `movz` (set) and `movk` (keep other bits): `movz x2, #0x8000, lsl #48`.
- RISC-V builds a constant with `lui` (upper 20 bits) and `addi` (lower 12 bits). The assembler pseudo-instruction `li` makes the sequence for you. For `0x8000000000000000` the examples use `li t0, 1` and `slli t0, t0, 63`.

The assembler hides much of this.
`mov x2, #1` and `li t0, 1` are single instructions, and a large value becomes a short sequence.

## 7. Conditions and branches

x86-64 and AArch64 use flags.
A compare sets them, and the next instruction reads them.

```
cmp x3, x1          // AArch64: set flags from x3 - x1
b.hs .Ldone         // branch if unsigned higher or same
```

```
cmp rcx, rsi        # x86-64
jae .Ldone          # branch if above or equal (unsigned)
```

The condition `hs` of AArch64 means the same as `ae` on x86-64.
The AArch64 `lo` is the same as `b` (below).
The signed conditions `lt`, `le`, `gt`, and `ge` exist on both.

RISC-V has no flags.
The branch instruction contains the compare.

```
bgeu t1, a1, 2f     # branch if t1 >= a1, unsigned
```

The RISC-V branches are `beq`, `bne`, `blt`, `bge`, `bltu`, and `bgeu`.
There is no "less or equal" branch.
The assembler gives the pseudo-instruction `ble a, b, label`, and it swaps the operands to `bge b, a, label`.

AArch64 has a conditional select: `csel x2, x4, x2, gt` means `x2 = (gt) ? x4 : x2`.
It does the job of `cmovg` on x86-64.
RISC-V (without an extension) has no conditional move, so a compiler uses a branch.
AArch64 also has `cbz` and `cbnz`: compare a register with zero and branch, without flags.
RISC-V has `beqz` and `bnez`, which are pseudo-instructions for `beq` with `x0`.

## 8. Calls and returns

| | x86-64 | AArch64 | RISC-V |
|---|---|---|---|
| Call | `call f` | `bl f` | `jal ra, f` (or the pseudo `call f`) |
| Return | `ret` | `ret` (jumps to `x30`) | `ret` (pseudo for `jalr x0, 0(ra)`) |
| Return address in | memory (stack) | `x30` | `ra` |

On x86-64 the return address goes on the stack.
On AArch64 and RISC-V it goes into a register.
A function that calls another function must save the register first.
A leaf function (no calls) does not need to save it and does not touch the stack.

The functions in `examples/` are all leaf functions, so they have no prologue.

## 9. Calling conventions

The three standards that you need:

- The System V AMD64 ABI for x86-64.
- AAPCS64 (Procedure Call Standard for the Arm 64-bit Architecture) for AArch64.
- The RISC-V ELF psABI calling convention.

| Item | x86-64 System V | AArch64 AAPCS64 | RISC-V psABI |
|---|---|---|---|
| Integer arguments | `rdi`, `rsi`, `rdx`, `rcx`, `r8`, `r9` | `x0` to `x7` | `a0` to `a7` (`x10` to `x17`) |
| Return value | `rax` (and `rdx`) | `x0` (and `x1`) | `a0` (and `a1`) |
| Callee-saved | `rbx`, `rbp`, `r12` to `r15` | `x19` to `x28`, `x29` (frame pointer) | `s0` to `s11` |
| Return address | on the stack | `x30` (link register) | `ra` (caller-saved) |
| Stack alignment | 16 bytes at a `call` | 16 bytes (`sp` mod 16 = 0) | 16 bytes |
| Scratch (caller-saved) | `rax`, `rcx`, `rdx`, `rsi`, `rdi`, `r8` to `r11` | `x0` to `x15` (and `x16`, `x17`, `x18` have special roles) | `t0` to `t6`, `a0` to `a7` |

Note the number of argument registers: 6 on x86-64, and 8 on the other two.
A function with 7 or 8 integer arguments passes them in registers on AArch64 and RISC-V, and on the stack on x86-64.

On AArch64, `x8` carries the address for a large result.
`x16` and `x17` are scratch registers that the linker can use in call stubs.
The register `x18` is reserved by some platforms, so portable code does not use it.
On RISC-V, `gp` (`x3`) and `tp` (`x4`) are fixed.
Your code must not change them.

The RISC-V register names show the convention: `a` for argument, `s` for saved, `t` for temporary.

## 10. System calls

The three architectures use the same Linux kernel, but the instruction and the registers are different.

| | x86-64 | AArch64 | RISC-V |
|---|---|---|---|
| Instruction | `syscall` | `svc #0` | `ecall` |
| Number in | `rax` | `x8` | `a7` |
| Arguments | `rdi`, `rsi`, `rdx`, `r10`, `r8`, `r9` | `x0` to `x5` | `a0` to `a5` |
| Result in | `rax` | `x0` | `a0` |

The numbers are different.

| Call | x86-64 | AArch64 and RISC-V |
|---|---|---|
| `read` | 0 | 63 |
| `write` | 1 | 64 |
| `openat` | 257 | 56 |
| `close` | 3 | 57 |
| `exit` | 60 | 93 |
| `exit_group` | 231 | 94 |

AArch64 and RISC-V use one shared table, the "asm-generic" table.
This table has no `open`, only `openat`.
x86-64 has its own older table, which has both.

The call that prints `hello` on AArch64:

```
mov x0, #1              // fd 1
adr x1, msg             // address of the text
mov x2, #6              // length
mov x8, #64             // write
svc #0
mov x0, #0
mov x8, #93             // exit
svc #0
```

The same on RISC-V:

```
li  a0, 1
lla a1, msg
li  a2, 6
li  a7, 64
ecall
li  a0, 0
li  a7, 93
ecall
```

The instruction `adr` and the pseudo-instruction `lla` both compute an address that is relative to the program counter.
The files `examples/hello_aarch64.s` and `examples/hello_riscv64.s` have the complete programs.
The start symbol is `_start`, as on x86-64, when you link without the C library.

## 11. Instruction length and encoding

| | x86-64 | AArch64 | RISC-V |
|---|---|---|---|
| Instruction length | 1 to 15 bytes | 4 bytes | 4 bytes (2 bytes with the `C` extension) |
| Endianness | little | little (as used by Linux) | little |

The fixed length makes a decoder simple and makes jumps to a wrong address in the middle of an instruction impossible.
On x86-64 a jump into the middle of an instruction can run a different instruction.

RISC-V is modular.
The base integer set is called `I`.
Extensions add multiply and divide (`M`), atomic operations (`A`), floating point (`F`, `D`), and compressed 16-bit instructions (`C`).
A Linux system usually has the set `RV64GC`, which is the base plus `M`, `A`, `F`, `D`, and `C`.
The extension for vectors is `V`.

## 12. Translate step by step

Take `my_strlen`.

AArch64:

```
my_strlen:
    mov x1, xzr
.Llen_loop:
    ldrb w2, [x0, x1]
    cbz w2, .Llen_done
    add x1, x1, #1
    b .Llen_loop
.Llen_done:
    mov x0, x1
    ret
```

The method to translate:

1. Write down the register mapping. The argument is `x0` on AArch64 and `rdi` on x86-64. The result is `x0` and `rax`.
2. Translate the instructions one by one. `ldrb w2, [x0, x1]` becomes `movzx` or a `cmp byte ptr [rdi + rax], 0`.
3. Merge the load and the test on x86-64, because a memory operand is allowed.
4. Keep the loop structure. Do not try to improve it.
5. Check that the result is in the register that the x86-64 ABI uses.

The x86-64 result of this translation is in `solution/x86.s`.
Compare your version with it after you finish.

## Coming from another language

- Java and C# run on all three architectures without a change. The JIT compiler picks the instructions.
- In Python the interpreter hides the architecture. You see it only in a native extension.
- In C, the same source builds on all three with the right compiler. This is why compiler output is a good teacher.

## Project tasks

1. **TODO(1) `sum_array`** in `project/x86.s`. Translate it from `examples/funcs_aarch64.s`. The array has 64-bit integers.
2. **TODO(2) `max_i64`** in `project/x86.s`. Return `INT64_MIN` for an empty array. Use a signed condition.
3. **TODO(3) `fib_iter`** in `project/x86.s`. Translate it from `examples/funcs_riscv64.s`. The tests use `fib(93)`, the largest value that fits in 64 bits.
4. **TODO(4) `my_strlen`** in `project/x86.s`. Return the length of a zero-terminated string.
5. **TODO(5)** in `project/arm/ok.s`. Write an AArch64 program that writes `ok` and a new line to fd 1 and exits with status 7. The tests check the file as text, and they assemble it if `aarch64-linux-gnu-as` exists.
6. **TODO(6)** in `project/riscv/ok.s`. Write the same program for RISC-V. The tests check the file as text, and they assemble it if `riscv64-linux-gnu-as` exists.

For tasks 5 and 6, use the system call numbers in section 10 and the examples in `project/examples/`.

## Run the tests

```
cd solution
make test
```

Expected result for `solution/`: `18 passed, 0 failed`.

The result has 16 checks of the x86-64 functions and 2 text checks.
It also has one optional assemble check for each of the two other architectures.
Without the cross assemblers these two print `SKIP` and do not count.
The text checks look for the instruction (`svc #0` or `ecall`), the call numbers 64 and 93, and the exit status 7.
They do not prove that the program runs.
The last line has the form `N passed, M failed`.
The exit status is not 0 when a test fails.

## Common mistakes

- You use the x86-64 system call numbers on AArch64. The numbers are different.
- You use `rcx` for the fourth syscall argument. On x86-64 it is `r10`.
- You forget that RISC-V has no "less or equal" branch instruction. Swap the operands and use `bge`.
- You use `bgt` with unsigned data. Use `bgtu`, or the unsigned form of the condition.
- You assume that AArch64 `#` starts a comment. On AArch64 GNU as, `//` is the comment, and `#` marks an immediate.
- You assume that the argument registers are the same. The first argument is `rdi`, `x0`, and `a0`.
- You copy the instructions one by one and keep the "load then add" structure on x86-64. Use a memory operand.

## Going further

- Compile `funcs.c` of any C code with a cross compiler (`aarch64-linux-gnu-gcc -S`) on a machine that has one. Compare the three outputs.
- Write `mycat`-style code (open, read, write loop) in RISC-V assembly.
- Read the AAPCS64 specification chapter about stack frames and write a function with a frame record (`stp x29, x30, [sp, #-16]!`).
- Look at the RISC-V `V` extension and compare it with SSE and AVX.

## Verification status

Checked on 2026-12-16 with gcc 14.2 (Debian) and GNU as 2.44:

- `make test` in `solution/` printed `18 passed, 0 failed`.
- `make test` in `project/` built the code and printed `3 passed, 15 failed`. The exit status was not 0.
- `diff -r` of the two `tests/` folders showed no difference.
- NOT RUN: needs `aarch64-linux-gnu-as` and `riscv64-linux-gnu-as`. The files in `arm/`, `riscv/`, and `examples/*aarch64*`, `examples/*riscv64*` were never assembled. A syntax error can be in them.
- NOT RUN: needs QEMU user mode. No AArch64 or RISC-V program ran.
- The register tables and system call numbers for the three architectures were read from the sources in the list below.
- Not confirmed: the instruction forms (`csel`, `movz`, `lla`, `bgeu`) come from the author's knowledge of the Arm and RISC-V assembly manuals. The statement that `jalr x0, 0(ra)` is the expansion of `ret` is also from memory.

## Sources

"Not confirmed" means that the author did not read the page in this update.

- https://man7.org/linux/man-pages/man2/syscall.2.html : the instruction, number register, argument registers, and result register for x86-64 (`syscall`, `rax`), arm64 (`svc #0`, `x8`), and riscv (`ecall`, `a7`). (checked 2026-12-16)
- https://raw.githubusercontent.com/torvalds/linux/master/include/uapi/asm-generic/unistd.h : numbers for AArch64 and RISC-V: read 63, write 64, openat 56, close 57, exit 93, exit_group 94. (checked 2026-12-16)
- https://raw.githubusercontent.com/torvalds/linux/master/arch/x86/entry/syscalls/syscall_64.tbl : numbers for x86-64. (checked 2026-12-16)
- https://github.com/ARM-software/abi-aa/blob/main/aapcs64/aapcs64.rst : AAPCS64: `x0` to `x7` arguments, `x8` indirect result, `x16` and `x17` scratch, `x18` platform register, `x19` to `x28` callee-saved, `x29` frame pointer, `x30` link register, `sp` 16-byte aligned. (checked 2026-12-16)
- https://raw.githubusercontent.com/riscv-non-isa/riscv-elf-psabi-doc/master/riscv-cc.adoc : RISC-V calling convention: `a0` to `a7`, `a0` and `a1` return, `s0` to `s11` callee-saved, `ra` caller-saved, `gp` and `tp` fixed, 16-byte `sp` alignment. (checked 2026-12-16)
- https://gitlab.com/x86-psABIs/x86-64-ABI : System V AMD64 ABI. (not confirmed as text)
- https://developer.arm.com/documentation/ddi0487/latest : Arm Architecture Reference Manual for A-profile: `csel`, `movz`, `cbz`, `ldr` forms, 4-byte instructions. (not confirmed)
- https://github.com/riscv/riscv-isa-manual : RISC-V ISA manual: branches, `lui`/`addi`, extensions `I M A F D C V`, 2-byte compressed instructions. (not confirmed)
- https://www.intel.com/content/www/us/en/developer/articles/technical/intel-sdm.html : Intel SDM: `MOVABS`, `CMOVcc`, instruction length of 1 to 15 bytes. (not confirmed)

Content without a source is the author's own design.
