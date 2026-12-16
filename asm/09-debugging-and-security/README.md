# Debugging and Defending Assembly: gdb, Crashes, and Stack Protection

> **Level:** Advanced · **Time:** 5-6 hours · **Tested with:** GNU as 2.44, gcc 14.2 (C23), GNU readelf 2.44, x86-64 Linux. gdb was not available (see Verification status).

This lab is for authorized, local use only.
The module is defensive.
It teaches you to find faults and to understand the protections.
It has no working exploit.

## What you will build

You get four assembly functions that have one fault each.
You find each fault, repair it, and run the tests.
You also learn how a debugger shows a crash, how the stack is laid out, and how a canary, NX, ASLR, PIE, and CET protect a program.
The tests repair-check the four functions and check the protection flags of gcc and the linker.

## What you will learn

- Use gdb to step through assembly, show registers, and show memory.
- Read a crash: the signal, the instruction, and the registers.
- Draw the stack frame of a function and find the return address.
- Explain a buffer overflow at the instruction level, and write the bounds check that prevents it.
- Explain stack canaries, NX, ASLR, PIE, RELRO, and CET (shadow stack and `endbr64`).
- Describe return-oriented programming as a concept, and name the defenses.
- Fix a wrong condition, a misaligned stack, and an unbalanced stack.

## Before you start

You need these skills:

- You can read and write simple x86-64 functions in Intel syntax.
- You know that `call` pushes a return address and `ret` pops it.
- You know the System V calling convention: arguments in `rdi`, `rsi`, `rdx`, `rcx`, and callee-saved registers `rbx`, `rbp`, `r12` to `r15`.
- You can use `make` and a shell.

Recap: the stack grows toward lower addresses.
Before a `call`, `rsp` must be a multiple of 16.

Setup:

1. Make sure that `gcc`, `as`, `readelf`, and `make` are installed.
2. Go to the folder `project/`.
3. Run `make test` to build and run the tests. The starter builds, but seven tests fail.
4. Run `make clean` to remove the build output.

To use the debugger you also need `gdb`.
This machine does not have it.
The sections about gdb show the commands.
NOT RUN: needs `gdb`.

## 1. Start gdb

Build with debug information and without optimization.
The Makefile uses `-g`.

```
gdb ./test_bin
```

The most useful commands:

| Command | Action |
|---|---|
| `break max_u32` | Stop at the start of the function. |
| `run` | Start the program. |
| `stepi` (or `si`) | Run one machine instruction. |
| `continue` | Run until the next stop. |
| `info registers` | Show all general registers. |
| `x/8gx $rsp` | Show 8 quadwords at `rsp`, in hexadecimal. |
| `x/6i $rip` | Show 6 instructions from the current one. |
| `bt` | Show the call stack. |
| `set disassembly-flavor intel` | Use Intel syntax in gdb. |

The format of `x` is `x/NFU address`: `N` is the count, `F` the format (`x`, `d`, `s`, `i`), and `U` the unit (`b`, `h`, `w`, `g` for 8 bytes).

NOT RUN: needs `gdb`. The commands come from the gdb manual.

## 2. Read a crash

When a program crashes, the kernel sends it a signal.
The signal `SIGSEGV` means an access to memory that the program may not use.
The signal `SIGILL` means an instruction that the CPU cannot run.
The signal `SIGABRT` often comes from a failed protection check, for example a broken canary.

In gdb the stop message shows the signal and the instruction:

```
Program received signal SIGSEGV, Segmentation fault.
0x0000000000000001 in ?? ()
```

An address like `0x1` in `rip` means that the program jumped to a bad address.
This almost always means that `ret` took a wrong value from the stack.
The first check is `x/4gx $rsp`: look at what `ret` popped.

For a crash inside a function, run `x/i $rip` and check each register in the memory operand.
A register with a value of 0 or a small number is a null or bad pointer.

## 3. The stack frame

A function call has this stack layout.
The addresses grow upward on the page.

```
higher addresses
    ...                  frame of the caller
    argument 7 and up    (only if there are more than 6 arguments)
    return address       pushed by call          <- rsp at entry
    saved rbp            (if the function uses a frame pointer)
    saved callee-saved registers
    local variables      for example a char buf[32]
    padding              keeps rsp a multiple of 16
lower addresses                                   <- rsp
```

A local array is at a lower address than the saved registers and the return address.
A write that goes past the end of the array moves toward higher addresses.
It first changes the other locals, then the saved registers, then the return address.
This is the basic layout reason for a stack buffer overflow.

The `ret` instruction takes the value at `[rsp]` and jumps to it.
If the data of an attacker changed that value, the attacker chooses where the program goes.
All protections in this module aim to stop this chain.
The best protection is the first one: do not write past the end.

## 4. Bug 1: a copy without a bound

The first function in `fixme.s` is `copy_name`.
It copies a zero-terminated string to a buffer.
The starter code does this:

```
copy_name:
    xor eax, eax
.Lcn_loop:
    movzx ecx, byte ptr [rdx + rax]
    mov [rdi + rax], cl
    test cl, cl
    jz .Lcn_end
    inc rax
    jmp .Lcn_loop
```

The function never looks at `cap`, the size of the buffer.
This is the same fault as `strcpy` in C.
A long input writes past the end of the buffer.

The repair has these parts:

1. If `cap` is 0, write nothing and return 0.
2. Copy at most `cap - 1` bytes.
3. Always write a zero byte after the last copied byte.
4. Return the number of bytes copied, without the zero byte.

The test uses a buffer in the middle of a larger array that is filled with the byte `0x7E`.
It checks that the bytes before and after the allowed range still have the value `0x7E`.


## 5. Bug 2: a signed jump for unsigned data

The function `max_u32` returns the largest of `n` unsigned 32-bit numbers.
It uses `jle` to skip a smaller value.
The instruction `jle` is a signed condition.
A value of `0x80000000` and above is a negative number in a signed compare, so it is "smaller" than 5.

The fix is an unsigned condition: `jbe`.
Use the flags to see the fault.
In gdb, run `stepi` to the `cmp`, and run `info registers eflags`.
Compare `CF` and `SF`/`OF`: unsigned conditions read `CF` and `ZF`, and signed conditions read `SF`, `OF`, and `ZF`.

A signed/unsigned mismatch is a source of real vulnerabilities.
A length that is compared as a signed number can pass a check with a negative value.
The same value is then a huge unsigned length in `memcpy`.
Always use one type for sizes.
In C, use `size_t`, and in assembly, use the unsigned conditions `ja`, `jb`, `jae`, `jbe`.

## 6. Bug 3: a misaligned stack

The function `sum_logged` calls the function `probe` before it sums an array.
It saves `rdi` and `rsi` in the callee-saved registers `rbx` and `r12`.

The System V ABI has a rule: `rsp` must be a multiple of 16 immediately before a `call`.
At the entry of a function, `rsp` is 8 more than a multiple of 16, because `call` pushed 8 bytes.
Each `push` takes 8 bytes.
The function in the starter does 2 pushes.
Then `rsp` is 8 more than a multiple of 16 again, at the `call`.
The rule is broken.

```
entry          rsp = 16k + 8
push rbx       rsp = 16k
push r12       rsp = 16k - 8      (a multiple of 16, plus 8)
call probe     misaligned
```

The repair is one more 8 bytes: `sub rsp, 8` after the pushes and `add rsp, 8` before the pops.
A third `push` works too.

Why does the rule exist?
The compiler uses instructions such as `movaps` on stack slots.
These instructions need a 16-byte aligned address and fault if the address is not aligned.

The test function `probe` is a small assembly routine.
It checks the value of `rsp` at its entry and sets a flag when the rule is broken.
The flag makes the fault deterministic.
In gdb you can check the same: break on the callee and run `p $rsp % 16`.
At the first instruction of the callee, the value must be 8 (NOT RUN: needs `gdb`).

## 7. Bug 4: an unbalanced stack

The function `min_i64` starts with `push rbx`.
For an empty array (`n = 0`), the starter code jumps to a `ret` that has no matching `pop`.

```
min_i64:
    push rbx
    ...
    test rsi, rsi
    jz .Lmn_empty
    ...
.Lmn_empty:
    ret                  # [rsp] is the saved rbx, not the return address
```

The `ret` takes the saved `rbx` value as the return address.
The program jumps to a random value and crashes with `SIGSEGV`.
The registers show that `rip` is a strange address.
`x/gx $rsp - 8` shows the value that `ret` took.

The rule: every path that leaves a function must undo all the pushes in reverse order.
A good style has one exit label with all the `pop` instructions.
All early exits jump to that label.

```
.Lmn_done:
    pop rbx
    ret
```

The correct result for `n = 0` is `INT64_MAX`.

## 8. Stack canaries

A stack canary is a secret value between the local buffers and the return address.
The function writes it at the entry and checks it before the return.
If a buffer overflow changed the canary, the check fails, and the program stops before `ret`.

gcc makes this with the options `-fstack-protector`, `-fstack-protector-strong`, and `-fstack-protector-all`.
The option `-fstack-protector` protects functions that have a vulnerable object, such as a buffer of 8 bytes or more.
The option `-fstack-protector-strong` also protects functions with any local array and functions that take the address of a local variable.
The option `-fstack-protector-all` protects every function.
Many Linux distributions turn on a "strong" level by default.

The result in the file `tests/canary.c` (compiled with `-fstack-protector-strong -O1`):

```
fill:
	sub	rsp, 56
	mov	rsi, rdi
	mov	rax, QWORD PTR fs:40
	mov	QWORD PTR 40[rsp], rax
	xor	eax, eax
	mov	rdi, rsp
	call	strcpy@PLT
	movsx	eax, BYTE PTR [rsp]
	mov	rdx, QWORD PTR 40[rsp]
	sub	rdx, QWORD PTR fs:40
	jne	.L4
	add	rsp, 56
	ret
.L4:
	call	__stack_chk_fail@PLT
```

Read it:

1. `mov rax, fs:40` reads the canary. On Linux x86-64, the register `fs` points to the thread data, and offset 40 has the guard value.
2. The value is saved at `[rsp+40]`, above the 32-byte buffer at `[rsp]`.
3. After the copy, the code reads the saved value and subtracts the guard.
4. If the result is not 0, `__stack_chk_fail` stops the program.

The canary has limits:

- It protects the return address, not other data in the frame. A write to a nearby pointer or to another local can still change behavior.
- A leak of the canary value, for example by a format string, removes the protection.
- It does not stop an attack that writes to one chosen address and skips the canary.


## 9. NX, the non-executable stack

NX (no-execute, also called DEP or W^X) is a page bit of the CPU.
A page can be writable or executable, and the system tries not to allow both.
A buffer on the stack is data, so the CPU refuses to run it as code.

The ELF file has a header entry `GNU_STACK` with flags.
The flags `RW` mean that the stack is not executable.
The flags `RWE` mean that the program asks for an executable stack.

```
readelf -lW test_bin | grep GNU_STACK
  GNU_STACK      0x000000 0x0000000000000000 0x0000000000000000 0x000000 0x000000 RW  0x10
```

An assembly file without the section `.note.GNU-stack` makes the linker guess an executable stack.
This is why each `.s` file in this module ends with:

```
.section .note.GNU-stack,"",@progbits
```

The test checks that the flags are `RW`.
NX removed the simple attack of "write code to the stack and jump to it".
It did not remove attacks that reuse code that is already in memory (see section 12).

## 10. ASLR and PIE

ASLR (address space layout randomization) puts the stack, the heap, and the libraries at random addresses at each run.
An attacker then does not know the address of a target.
The Linux kernel setting is `/proc/sys/kernel/randomize_va_space`.

| Value | Meaning |
|---|---|
| 0 | No randomization. |
| 1 | The stack, the mmap area (libraries), and the vDSO page are random. A PIE binary has a random base. |
| 2 | Also the heap (`brk`). This is the usual default. |

On the machine that ran the tests, the value was 2.

The code of a normal executable stays at a fixed address, so ASLR cannot move it.
A PIE (position-independent executable) can be loaded at any address, so ASLR moves its code too.
A PIE has the ELF type `DYN`, and a non-PIE has the type `EXEC`.

```
gcc -fPIE -pie -o pie canary.c
readelf -h pie | grep Type          # DYN
gcc -no-pie -o nopie canary.c
readelf -h nopie | grep Type        # EXEC
```

In a PIE, code reaches its data with RIP-relative addressing, for example `lea rsi, [rip + msg]`.
It does not use absolute 32-bit addresses.
The tests in this module use `-no-pie`, because the learner code uses simple addressing.

ASLR is a probability defense.

## 11. Control-flow integrity: CET

Intel CET (Control-flow Enforcement Technology) has two parts.

**Indirect branch tracking (IBT).**
When IBT is on, an indirect `call` or `jmp` must land on an `endbr64` instruction.
The compiler puts `endbr64` at the start of each function that other code can call by pointer.
A jump into the middle of a function then faults.

**Shadow stack.**
The CPU keeps a second stack that only `call` and `ret` can write.
At `call`, the CPU pushes the return address on both stacks.
At `ret`, it compares the two values.
If they differ, the CPU raises a fault.
An overflow that changes the normal stack cannot change the shadow stack.

The gcc option `-fcf-protection=full` makes the code CET-ready.
It adds `endbr64` for IBT and marks the file for the shadow stack.
The test checks that `endbr64` appears with `full` and does not appear with `none`.

The Linux kernel documentation says that user-space shadow stack is supported on x86, enabled per thread with `arch_prctl()` and the codes `ARCH_SHSTK_ENABLE` and `ARCH_SHSTK_DISABLE`.
The same page says that of IBT only the kernel part is supported, not user space.
You need CPU support, kernel support, and libraries that are built for it.


## 12. Return-oriented programming (concept)

After NX, an attacker cannot run injected code.
A different approach reuses code that already exists in the program and its libraries.
Return-oriented programming (ROP) connects small pieces of existing code that end in `ret`.
Each piece does a small job.
The attacker puts the addresses of the pieces on the stack, and each `ret` goes to the next piece.

This module does not teach how to find or chain such pieces.
The defensive points are enough:

- A shadow stack stops it, because `ret` does not match.
- ASLR makes the addresses unknown.
- A canary stops the overflow before the first `ret`.
- A language with checked bounds removes the overflow at the start.

The lesson for an assembly programmer: the root fault is the unchecked write.
All other layers only make the use of the fault harder.

## Project tasks

All tasks are in `project/fixme.s`.
The tests are in `project/tests/`.

1. **TODO(1) `copy_name`.** Copy at most `cap - 1` bytes, add a zero byte, and return the count. Nothing is written when `cap` is 0.
2. **TODO(2) `max_u32`.** Use an unsigned condition. The test uses `0x80000001` and `0xFFFFFFF0`.
3. **TODO(3) `sum_logged`.** Make `rsp` a multiple of 16 at the `call`.
4. **TODO(4) `min_i64`.** Remove the stack imbalance on the path for `n = 0`.

For each task, first make the fault visible: run the test and read the failing line.
With gdb, set a breakpoint at the function and use `stepi`, `info registers`, and `x/8gx $rsp`.
Write the repair, and run `make test` again.

## Run the tests

```
cd solution
make test
```

Expected result for `solution/`: `25 passed, 0 failed`.

The result has 17 checks for the functions and 8 checks for the hardening options.
Each function test runs in a child process, so a crash shows as one failed test and not as a stop of the whole run.
The script `tests/hardening.sh` compiles `tests/canary.c` with different options and reads the result with `grep` and `readelf`.
The last line has the form `N passed, M failed`.
The exit status is not 0 when a test fails.

## Common mistakes

- You fix the symptom in the test and not the cause. A copy without a bound is wrong for every input, not only for the test input.
- You write `sub rsp, 8` but forget `add rsp, 8` before the pops.
- You use a signed jump for a size or an address.
- You test only with a short input. A fault at a size limit shows only with a size at the limit and with a size one above it.
- You turn off a protection (`-fno-stack-protector`, `-z execstack`) to remove a warning. Repair the cause instead.

## Going further

- Add a hand-written canary to `copy_name`: store a constant below the buffer before the copy and check it after. Think about why a fixed constant is weaker than a random one.
- Build `canary.c` with `-fstack-protector-all` and count the functions that have a check.

## Verification status

Checked on 2026-12-16 with gcc 14.2 (Debian 14.2.0-19), GNU as 2.44, and GNU readelf 2.44:

- `make test` in `solution/` printed `25 passed, 0 failed`.
- `make test` in `project/` built the code and printed `18 passed, 7 failed`. The exit status was not 0. One of the failures is a crash with signal 11.
- `diff -r` of the two `tests/` folders showed no difference.
- The assembly listing in section 8 is the real output of `gcc -O1 -S -fstack-protector-strong -masm=intel`.
- The value 2 of `randomize_va_space` was read on this machine.
- NOT RUN: needs `gdb`. All gdb sessions and the gdb output in sections 1, 2, 6, and 7 are not run. The commands come from the gdb manual (not confirmed).
- NOT RUN: a CPU and kernel with CET. The shadow stack behavior is from the kernel documentation only.
- Not confirmed: the statement that many distributions turn on the "strong" level by default.

## Sources

"Not confirmed" means that the author did not read the page in this update.

- https://gcc.gnu.org/onlinedocs/gcc/Instrumentation-Options.html : `-fstack-protector`, `-fstack-protector-strong`, `-fstack-protector-all`, `-fstack-clash-protection`, and `-fcf-protection` (including its use in `-fhardened`). (checked 2026-12-16)
- https://www.kernel.org/doc/html/latest/admin-guide/sysctl/kernel.html : the values 0, 1, and 2 of `randomize_va_space`. (checked 2026-12-16)
- https://docs.kernel.org/arch/x86/shstk.html : user shadow stack on x86, `arch_prctl()` codes, and the status that only user shadow stack and kernel IBT are supported. (checked 2026-12-16)
- https://sourceware.org/gdb/current/onlinedocs/gdb.html/ : gdb commands `x`, `stepi`, `info registers`, `bt`. (not confirmed)
- https://www.intel.com/content/www/us/en/developer/articles/technical/intel-sdm.html : Intel SDM: `CALL`, `RET`, `ENDBR64`, and the CET chapters. (not confirmed)
- https://gitlab.com/x86-psABIs/x86-64-ABI : System V AMD64 ABI: stack alignment before a call, callee-saved registers. (not confirmed as text)
- https://owasp.org/www-community/vulnerabilities/Buffer_Overflow : OWASP description of buffer overflows. (not confirmed)
- https://cwe.mitre.org/data/definitions/121.html : CWE-121 stack-based buffer overflow. (not confirmed)

Content without a source is the author's own design.
