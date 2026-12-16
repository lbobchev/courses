# Course spec: x86-64 assembly language (NEW folder /home/lbobc/dev/courses/asm)
Read STANDARD.md, then LITE.md (LITE overrides: ~300 lines theory per NOTES.md, NO web reads, sources listed but not re-read).
Audience: general developers who know one programming language; each module is sold alone (no cross-module references).
Target: x86-64 Linux, System V AMD64 ABI, GNU assembler (binutils `as`) with `.intel_syntax noprefix` as the main syntax.
Every module also shows how to READ the AT&T syntax that gcc -S and objdump print by default. NASM is not installed: mention NASM syntax
differences in a short box only. Tools available: as, ld, gcc 14, clang 19, gdb, objdump, readelf. No QEMU, no cross-compilers.
Each project/ and solution/ has a Makefile with all/test/clean. Test command: `make test` (a C test driver that calls the assembly functions
with a tiny CHECK macro, or tests/run.sh that checks program output and exit codes; prints "N passed, M failed"; exit != 0 on failure).
Pure-assembly programs link with `ld` (no libc) where the module is about the bare process; functions called from C link with gcc.
Mark learner tasks TODO(n) in the .s starter files; starter must assemble and link (stub returns 0 / wrong value so tests fail).

Modules (folder names exact):
00-history: reading module, no code. From machine code and the first assemblers (EDSAC initial orders, 1949) to x86 (8086 1978, 80386 1985,
   AMD64 2003), ARM and RISC-V; why assembly still matters (compilers, security, embedded, performance). Facts you are unsure of: "not confirmed".
01-machine-model: CPU, registers (rax..r15, sub-registers), memory, flags, instruction encoding basics, the toolchain (as, ld, objdump, gdb).
   Project: exit with a computed status code, no libc (syscall exit).
02-data-and-addressing: .data/.bss/.rodata, sizes (byte/word/dword/qword), mov variants, lea, addressing modes [base+index*scale+disp], RIP-relative, endianness.
   Project: array sum and copy functions called from C.
03-arithmetic-and-flags: add/sub/imul/idiv/neg, inc/dec, flags CF/ZF/SF/OF, signed vs unsigned, bit ops and shifts, overflow detection.
   Project: checked add/mul returning an overflow flag; popcount by hand.
04-control-flow: cmp/test, conditional jumps (signed vs unsigned), loops, cmov, setcc, jump tables for switch. Project: strlen, strchr, a switch-based calculator.
05-stack-and-calling-convention: push/pop/call/ret, stack frames, rbp, 16-byte alignment, System V argument registers, callee/caller-saved,
   red zone, recursion. Project: recursive factorial/fibonacci + a function that calls a C callback.
06-syscalls-and-programs: the syscall instruction, Linux syscall numbers and argument registers, write/read/open/close/exit, _start, argc/argv on the stack, errno-style returns.
   Project: a no-libc `cat` clone (tests/run.sh compares output).
07-reading-compiler-output: gcc/clang -S, -O0 vs -O2, Compiler Explorer as further reading, recognizing loops/calls/inlining, -fverbose-asm, objdump -d -M intel.
   Project: given C functions and their compiled assembly, write matching hand versions + answer questions in a QUESTIONS.md checked by run.sh (keywords).
08-simd: SSE/AVX registers, movdqu/vmovdqu, packed add/compare, alignment, cpuid feature check, intrinsics comparison.
   Project: SIMD byte search / array add with a scalar fallback chosen by cpuid; tests compare with a C reference.
09-debugging-and-security: gdb (stepi, info registers, x/), reading crashes, stack layout and buffer overflows at the instruction level, canaries,
   NX, ASLR/PIE, CET (endbr64), ROP concept (no working exploit). Project: find and fix 4 bugs in given assembly functions with gdb; tests.
10-other-architectures: AArch64 and RISC-V side by side with x86-64 (registers, load/store design, calling conventions, syscalls).
   Reading + translation exercises; code is assembled only if a cross toolchain exists — NOT RUN locally; tests check the x86-64 parts only.
Report file: /tmp/claude-1000/s/219490398957/scratchpad/reports/asm.md
