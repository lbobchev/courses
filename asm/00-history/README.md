# A Short History of Assembly Language and the x86 Family

> **Level:** Beginner · **Time:** 1-2 hours (reading module, no code) · **Tested with:** not applicable (no code in this module)

## What you will build

You build no program in this module.
You read a history that goes from the first stored-program computers to the x86-64 CPU in your machine.
At the end you can answer the questions in the section "Check yourself" and you can say why assembly language still matters.

## What you will learn

- Explain the difference between machine code, assembly language, and a high-level language.
- Name the main steps in the history of the assembler, beginning with the EDSAC (1949).
- Place the Intel 8086 (1978), the 80386 (1985), and AMD64 (2003) on a time line, and say what each step added.
- Explain why x86 code from the 1970s can still run on a CPU of today.
- Name ARM and RISC-V, and say how their design differs from x86.
- List four areas in which people still read or write assembly language.

## Before you start

You need these skills:

- You know that a program is a list of instructions that a CPU runs.
- You have written a program in any language.

You need no tools for this module.
Some facts in this module come from sources that the author could read only in part.
Each such fact has the words "not confirmed" in the section "Sources".
Check a date again before you use it in a paper or a talk.

## 1. Three levels of code

A CPU runs machine code. Machine code is a list of numbers. Each number group is an instruction.

```
48 c7 c7 2a 00 00 00
```

These bytes are one x86-64 instruction. The instruction puts the number 42 in the register `rdi`.

Assembly language gives a short name (a mnemonic) to each machine instruction:

```
mov rdi, 42
```

An assembler is a program that turns the text into the bytes.
A disassembler does the reverse: it turns bytes into text.

A high-level language (for example C, Python, or Java) describes the work with variables, functions, and types.
A compiler or an interpreter turns that into machine code.

| Level | Example | Who reads it |
|-------|---------|--------------|
| Machine code | `48 c7 c7 2a 00 00 00` | the CPU |
| Assembly | `mov rdi, 42` | a person who works close to the CPU |
| High-level | `int status = 42;` | most programmers |

Assembly language has almost one line for each machine instruction.
This is the main difference from a high-level language, in which one line can make hundreds of instructions.
Assembly language is specific to one CPU family.
Code for x86-64 does not run on an ARM CPU.

## 2. The first stored-program computers

In the 1940s, the first computers took their programs from wires, switches, or paper.
The idea of the stored program put the instructions in the same memory as the data.
Then a program is data, and a program can build or change other programs.
Writing the instructions as numbers was slow and caused many mistakes.

The EDSAC (Electronic Delay Storage Automatic Calculator) was built at the University of Cambridge.
The log of the Cambridge Computer Laboratory records that the machine ran for the first time on 6 May 1949.
It printed a table of squares.
Later accounts say that it also printed a list of prime numbers on that day. Sources differ on the details of the first run.

## 3. The first assemblers

The EDSAC had a short program that was built into the hardware, with uniselector switches.
The program was called the "initial orders".
It read the program from paper tape, and it translated a symbolic notation into the numbers of the machine.
David Wheeler, then a research student, devised the first version in 1949.
A later version, "Initial Orders 2", was longer and could load code in a way that depended on the load address (relocation).

Many sources call the initial orders the first assembler.
This is a claim of "first", and such claims are often disputed.
This module says: the EDSAC initial orders are an early and important assembler.

Wheeler also worked on the subroutine: a block of code that other code can call and that returns.
The call and return instructions that you use in x86 assembly language have this idea at their root.

The steps that came next:

1. Symbolic names for instructions (mnemonics) instead of numbers.
2. Labels: names for addresses, so that the programmer does not count the address of each instruction.
3. Macros: one name that expands to many instructions.
4. Linkers: a program that joins many object files.
5. High-level languages (Fortran in the 1950s) and then compilers that produce assembly or machine code.

Facts about the dates of items 3 to 5 are not confirmed in this module. Use them as a rough guide.

## 4. The 8086 and the beginning of x86

Intel built the 8086 between early 1976 and June 1978. Wikipedia gives 8 June 1978 as the release date.
The 8086 is a 16-bit CPU.
It has 16-bit registers: `ax`, `bx`, `cx`, `dx`, `si`, `di`, `bp`, and `sp`.
The names of the 16-bit registers are the base of the names that you use today.
The register `rax` is the 64-bit extension of the 16-bit `ax`.

The 8086 uses segment registers to reach 1 MiB of memory with 16-bit registers.
A segmented address has a segment and an offset.
This model is gone from 64-bit code, but you can still find it in the old documents. (Not confirmed in detail.)

The x86 name comes from the names of the family: 8086, 80186, 80286, 80386, and 80486.

Why did x86 become so common?

- IBM chose a CPU of this family for the IBM PC in 1981. (Not confirmed in this module: the exact model and year.)
- Each new CPU ran the programs of the earlier CPUs.
- The market for PC software grew, and the cost of a change for the user grew too.

Backward compatibility is the main reason that x86 is complex.
Each new feature came on top of the old features, and the old features stay.
Today a modern x86-64 CPU can still start in a mode that works like the 8086. The firmware and the operating system use this at boot, or they skip it.

## 5. The 80386 and 32-bit code

The Intel 80386 was announced on 17 October 1985. Full-function chips came in 1986.
The 80386 made the following changes:

- 32-bit registers: `eax`, `ebx`, `ecx`, `edx`, `esi`, `edi`, `ebp`, and `esp`.
- A 32-bit address space (4 GiB).
- Paging: the CPU maps virtual addresses to physical memory in pages. Modern operating systems use paging for process isolation.
- A flat memory model, in which segments are not needed, was possible.
- More addressing modes. The form `[base + index*scale + displacement]` comes from this CPU.

The 32-bit instruction set is often called IA-32 or i386.
Many Linux distributions called their 32-bit x86 port "i386" for decades.

## 6. AMD64 and 64-bit code

In 1999, AMD announced AMD64. The full specification was available in August 2000.
The first AMD64 CPU, the Opteron, came in April 2003.
Intel confirmed its own 64-bit x86 project in February 2004.
The first Intel CPU with this feature (the Xeon "Nocona") came in June 2004.
Intel called its version EM64T and later Intel 64.

AMD64 is an extension of the 32-bit instruction set. It made these changes:

- 64-bit registers: `rax` to `rsp`.
- Eight more registers: `r8` to `r15`.
- A 64-bit instruction pointer (`rip`) and RIP-relative addressing.
- A bigger virtual address space.
- SSE2 as part of the base. The floating-point math of 64-bit programs uses SSE registers, not the old x87 stack.
- Removal of most uses of segmentation in 64-bit mode.

The extension kept the old modes. A 64-bit CPU can still run 32-bit programs.
The Linux and Windows 64-bit systems use the AMD64 design.
The name "amd64" is still the name of the architecture in many Linux distributions. The name "x86-64" is the neutral name.

In 2020, AMD, Intel, Red Hat, and SUSE defined the x86-64 microarchitecture levels v2, v3, and v4.
Each level is a baseline of features. Level v2 matches the Intel Nehalem generation of 2008.
Level v3 matches Haswell of 2013. Level v4 matches Skylake-X of 2017.
A compiler or a distribution can build code for one of these levels.

## 7. The extensions after 64-bit

New instructions kept coming, as extensions that the CPU reports with the `cpuid` instruction:

- SIMD (single instruction, multiple data) extensions: MMX, SSE, SSE2, AVX, AVX2, and AVX-512. Each one added wider registers or new operations.
- Security features. Examples are the NX bit (a page that is not executable) and CET (Control-flow Enforcement Technology).
- Virtualization instructions.

Dates for these extensions are not confirmed in this module. Look them up in the Intel and AMD manuals when you need them.

In October 2024, Intel and AMD, with other companies, formed the x86 Ecosystem Advisory Group.
Intel had published a plan called x86S, which removed old modes from the 64-bit CPU.
Reports say that Intel ended the x86S effort after the group began its work.
Reports also say that Intel continues with other changes. (Not confirmed in detail: the status of APX and AVX10.)
Check the current plans on the web pages of Intel and AMD.

## 8. Other families: ARM and RISC-V

x86 is a CISC design (complex instruction set computer).
Its instructions have different lengths, from 1 to 15 bytes.
Many instructions can read or write memory directly.

RISC (reduced instruction set computer) designs go the other way.
They have a small set of simple instructions of fixed length.
Only the load and store instructions use memory. The other instructions use registers.

ARM:

- Acorn Computers in Cambridge, England, designed the first ARM chip (ARM1).
- Sources say that the first working chips came back from the factory on 26 April 1985.
- The ARM design is licensed to other companies. Phones, tablets, and many servers and laptops use ARM CPUs.
- The 64-bit ARM instruction set is called AArch64.

RISC-V:

- Krste Asanovic, Yunsup Lee, and Andrew Waterman started RISC-V at the University of California, Berkeley in May 2010.
- It is an open instruction set. Anyone can use the ISA (instruction set architecture) to design software and hardware.
- The RISC-V Foundation formed in 2015. It is now RISC-V International, a Swiss association.
- The edition 20191213 of the unprivileged specification was ratified and frozen. Newer editions exist.

The table shows the main differences.

| Feature | x86-64 | AArch64 | RISC-V (RV64I) |
|---------|--------|---------|----------------|
| Design | CISC | RISC | RISC |
| Instruction length | 1 to 15 bytes | 4 bytes | 4 bytes (2 with the compressed extension) |
| Memory access | many instructions | load and store only | load and store only |
| General registers | 16 | 31 | 31 (plus a zero register) |
| Owner of the ISA | Intel and AMD | Arm | open (RISC-V International) |

The register counts in the table are not confirmed in this module. Check them in the manuals before you use them.

## 9. Why assembly language still matters

Few programmers write a large program in assembly language today.
Many programmers still read it. These are the main reasons.

1. **Compilers.** A compiler turns C, C++, Rust, Go, and other languages into assembly language or machine code. To find out why code is slow or wrong, you read the compiler output. Tools such as `gcc -S`, `objdump -d`, and the web tool Compiler Explorer show it.
2. **Security.** Reverse engineers, malware analysts, and exploit researchers work on machine code, because they often have no source. A defender must understand the stack, the calling convention, and the defenses that the CPU and the operating system give. Examples are stack canaries, NX, ASLR, and CET.
3. **Embedded systems and boot code.** The first code that runs after a reset, and the code that switches processor modes, needs instructions that no high-level language has. Interrupt entry code and context switches in an operating system are other examples.
4. **Performance.** Parts of cryptography libraries, video codecs, and math libraries use hand-written assembly or SIMD intrinsics. The authors want exact control of the instructions.
5. **Understanding.** Pointers, the stack, integer overflow, and cache behavior are easier to understand when you know what the CPU does.

Writing assembly code by hand is rare, and it has costs: it is slow to write, it is specific to one CPU family, and it is hard to maintain.
Use it only where a compiler cannot give you what you need.

## 10. Where to learn next

This module is a map of the history.
These are the next skills for a learner who wants to work with x86-64 assembly language on Linux:

- The machine model: registers, memory, flags, and instruction encoding.
- Data, memory, and addressing modes.
- Integer arithmetic and flags.
- Control flow.
- The stack and the calling convention.

Each of these is a topic in its own right.

## Coming from another language

If you know Python, Java, or JavaScript, you know the idea of a function, a loop, and a variable.
In assembly language, these ideas exist only as patterns of instructions.
A variable is a register or a memory address. A function is a label that you call.
A loop is a jump. A type is a choice of instruction.
The history in this module shows that these patterns are older than the languages that hide them.

## Check yourself

Answer each question in one or two sentences. The answers follow the list.

1. What is the difference between machine code and assembly language?
2. What did Wheeler's initial orders do for the EDSAC?
3. Name two changes that the 80386 brought.
4. Why can a modern x86-64 CPU run code that was written for older x86 CPUs?
5. Which company announced AMD64, and in which year?
6. What is one difference between x86 and RISC-V in the memory access of arithmetic instructions?
7. Give three reasons to read assembly language today.

Answers:

1. Machine code is the bytes that the CPU runs. Assembly language is a text form that has one name for each instruction.
2. They read a program from paper tape and translated a symbolic form into machine numbers when the program loaded.
3. 32-bit registers and a 32-bit address space. Paging and more addressing modes are also correct answers.
4. The vendors kept backward compatibility. New CPUs keep the old instructions and modes.
5. AMD announced AMD64 in 1999.
6. x86 arithmetic instructions can use a memory operand. In RISC-V only the load and store instructions access memory.
7. Any three of: reading compiler output, security analysis, embedded and boot code, performance code, understanding the machine.

## Going further

- Write a one-page time line of the CPUs in this module, with the register size of each.
- Use `gcc -S -O2` on a small C function on your machine, and find the instructions in the output.
- Read the log page of the first EDSAC run (see the sources), and write down what the page does and does not say.
- Find the x86-64 level of your own CPU. On Linux with glibc, run `/lib64/ld-linux-x86-64.so.2 --help` and look for the lines `x86-64-v2`, `x86-64-v3`, and `x86-64-v4`. A level that your CPU supports has the text "supported".

## Verification status

This module has no code and no tests.

- The facts in sections 2, 4, 6, and 8 were read from the pages in the section "Sources" on 2026-12-16. Some pages were read through search summaries, not the full page.
- Not confirmed: the complete first-run description of the EDSAC, the exact models and years of the IBM PC, the dates of the SIMD extensions, the register counts in the table in section 8, the status of APX and AVX10, and the history of high-level languages in section 3.
- The command in "Going further" that prints the x86-64 levels was run on the build machine. It printed `supported` for v2 and v3.

## Sources

All facts in this module without a line below are the author's general knowledge and are "not confirmed".

- https://www.cl.cam.ac.uk/relics/elog.html : the Cambridge log of the first EDSAC run (6 May 1949). (checked 2026-12-16, through a search summary)
- https://en.wikipedia.org/wiki/EDSAC : the initial orders, David Wheeler, and the description of the initial orders as the first assembler. The page itself could not be fetched. (checked 2026-12-16, through a search summary only; not confirmed in full)
- https://en.wikipedia.org/wiki/X86-64 : AMD64 announced in 1999, specification in August 2000, Opteron in April 2003, Intel confirmation in February 2004, Xeon "Nocona" in June 2004, the v2, v3, and v4 levels (2020), and the x86 Ecosystem Advisory Group (October 2024). (checked 2026-12-16)
- https://en.wikipedia.org/wiki/Intel_8086 : design period of the 8086 and the release date 8 June 1978. (checked 2026-12-16, through a search summary only)
- https://www.computinghistory.org.uk/det/6192/Intel-introduces-the-80386-microprocessor/ : the 80386 launch on 17 October 1985 and the first full-function chips in 1986. (checked 2026-12-16, through a search summary)
- https://www.computinghistory.org.uk/det/5440/First-ARM-Processor-Powered-Up/ : the first ARM1 chips on 26 April 1985, made by VLSI Technology. (checked 2026-12-16, through a search summary)
- https://eecs.berkeley.edu/news/risc-v-five-alive/ and https://riscv.org/about/ : the start of RISC-V at Berkeley in 2010, the foundation of 2015, and the licensing of the ISA. (checked 2026-12-16, through a search summary)
- https://docs.riscv.org/reference/isa/unpriv/colophon.html : the RISC-V unprivileged specification editions (the edition 20191213 is ratified; newer editions exist). (checked 2026-12-16, through a search summary)
- https://www.tomshardware.com/pc-components/cpus/intel-terminates-x86s-initiative-unilateral-quest-to-de-bloat-x86-instruction-set-comes-to-an-end : Intel ended the x86S effort and formed the x86 Ecosystem Advisory Group. (checked 2026-12-16, through a search summary)
- https://www.intel.com/content/www/us/en/developer/articles/technical/intel-sdm.html : Intel SDM, for the instruction set and the extensions. (not confirmed)
- https://gitlab.com/x86-psABIs/x86-64-ABI : System V AMD64 ABI, Version 1.0, for the 64-bit software conventions. (checked 2026-12-16)

Content without a source is the author's own design.
