# The Stack and the Calling Convention: Functions in x86-64 Assembly

> **Level:** Intermediate · **Time:** 5-6 hours · **Tested with:** GNU as 2.44, gcc 14.2 (C23), x86-64 Linux

## What you will build

You write five assembly functions that C code calls, and that call C code.
Two functions are recursive (`fact` and `fib`).
One function takes seven arguments, so the seventh argument is on the stack.
One function calls a C function pointer for each element of an array.
One function builds a decimal text in a local buffer on the stack.
The tests also check that your functions keep the registers that a function must keep, and that the stack is aligned at each call.

## What you will learn

- Explain what `push`, `pop`, `call`, and `ret` do to `rsp` and to memory.
- Build and remove a stack frame, with and without `rbp`.
- Pass arguments and return values by the System V AMD64 rules, including the arguments that go on the stack.
- Name the callee-saved registers and the caller-saved registers, and save and restore them.
- Keep the stack aligned to 16 bytes at each `call`.
- Explain the red zone and when you can use it.
- Write a recursive function and a function that calls a callback.

## Before you start

You need these skills:

- You can write a function in Intel syntax with loops and conditional jumps.
- You know that a C function receives its arguments and returns a value, and you know what a pointer is.
- You can use `make` and run a C test program.

Set up the module:

1. Install `gcc`, `as` (package `binutils`), and `make`.
2. Open a shell in the `project/` folder.
3. Run `make test`. It builds `test_bin` from `tests/test.c`, `stack.s`, and `tests/helper.s`, and then runs it.
4. Run `make clean` to remove the build output.

The starter builds, but the tests fail. The `solution/` folder has the complete code.
The file `tests/helper.s` is test code. Do not change it.

## 1. The stack

The stack is a region of memory that the CPU uses with the register `rsp` (the stack pointer).
On x86-64 the stack grows toward lower addresses.
`rsp` holds the address of the top item, which is the item at the lowest address.

```
push rax        # rsp = rsp - 8, then store rax at [rsp]
pop rbx         # load rbx from [rsp], then rsp = rsp + 8
```

- `push` and `pop` work on 8 bytes in 64-bit code.
- You can also use `rsp` as a normal base register: `mov rax, [rsp+8]`.
- `sub rsp, 32` reserves 32 bytes. `add rsp, 32` frees them.
- Memory below `rsp` is free space. Signal handlers and other code can overwrite it. The only exception is the red zone (section 9).

## 2. call and ret

```
call fact       # push the address of the next instruction, then jump to fact
ret             # pop an address from the stack, then jump to it
```

- `call` pushes the return address. `rsp` becomes 8 lower.
- `ret` takes the return address from `[rsp]`. If `rsp` does not point to the return address, the program jumps to a wrong address.
- This is why every `push` needs a `pop`, and every `sub rsp, n` needs an `add rsp, n`, before `ret`.
- An indirect call takes the address from a register or memory: `call rbx` or `call qword ptr [rax+8]`.

## 3. The System V AMD64 calling convention

The System V AMD64 ABI (application binary interface) says how functions call each other on Linux.
Compilers, assembly code, and libraries all follow it.

Arguments:

- The first six integer or pointer arguments go in `rdi`, `rsi`, `rdx`, `rcx`, `r8`, and `r9`, in this order.
- The first eight floating-point arguments go in `xmm0` to `xmm7`.
- More arguments go on the stack. The code pushes them in right-to-left order, and each uses a slot of 8 bytes.
- Types smaller than 64 bits: the caller does not promise anything about the upper bits of the register for most types. Use only the part that the type needs.

Return values:

- An integer or a pointer returns in `rax`.
- A 128-bit integer (or a small struct of two integer fields) returns in `rax` and `rdx`.
- A floating-point value returns in `xmm0`.
- A large struct returns through memory. The caller passes a hidden pointer in `rdi`.

Other rules:

- For a call to a function with a variable argument list (for example `printf`), `al` holds the number of vector registers that the call uses.
- The direction flag (DF) must be clear when a function starts and when it returns.

## 4. Caller-saved and callee-saved registers

| Kind | Registers | Meaning |
|------|-----------|---------|
| Callee-saved | `rbx`, `rbp`, `r12`, `r13`, `r14`, `r15` (and `rsp`) | A function that changes them must restore them before `ret`. |
| Caller-saved | `rax`, `rcx`, `rdx`, `rsi`, `rdi`, `r8`, `r9`, `r10`, `r11`, and all `xmm` registers | Any function can change them. The caller must save a value that it needs after a call. |

The practical rule:
a value that must live across a `call` goes into a callee-saved register, or into the stack frame.
A function that uses `rbx` first pushes it, and pops it before `ret`.

The tests of this module call your functions with magic numbers in all callee-saved registers.
After the call, the tests compare the registers with the magic numbers.
The test also gives `map_sum` a callback that changes every caller-saved register.

## 5. Stack alignment

At the moment that a `call` instruction runs, `rsp` must be a multiple of 16.
The ABI states: the stack needs to be 16 byte aligned immediately before the `call` instruction (32 or 64 bytes for `__m256` or `__m512` arguments on the stack).

Inside the called function, `call` has pushed 8 bytes.
So at function entry, `rsp` is 8 more than a multiple of 16.
The code that you write needs this count:

- At entry, `rsp` is 8 modulo 16.
- Each `push` changes `rsp` by 8.
- Before your own `call`, the sum must give 0 modulo 16.

Example. A function that pushes one register:

```
fact:
    push rbx        # entry rsp = 8 mod 16, after the push it is 0 mod 16
    ...
    call fact       # rsp is a multiple of 16: correct
    pop rbx
    ret
```

A function that pushes two registers needs 8 more bytes (`sub rsp, 8`) before it calls:

```
    push rbx
    push r12
    sub rsp, 8      # 8 + 8 + 8 + 8 = 32, a multiple of 16
    call something
    add rsp, 8
    pop r12
    pop rbx
    ret
```

Why it matters: code in the C library uses aligned SSE instructions such as `movaps` on stack data.
A wrong alignment can crash in a library function that is far from your bug.
The test callback `clobber_cb` checks `rsp` at entry and returns an error value if it is not 8 modulo 16.

## 6. Stack frames and rbp

A stack frame is the part of the stack that one function call uses.
The classic frame uses `rbp` as a fixed point:

```
push rbp            # save the caller's rbp
mov rbp, rsp        # rbp is now a fixed point in this frame
sub rsp, 32         # space for local variables, at [rbp-32] to [rbp-1]
...
leave               # same as: mov rsp, rbp ; pop rbp
ret
```

- Locals have negative offsets from `rbp`: `[rbp-8]`. Stack arguments have positive offsets: `[rbp+16]` is the seventh argument.
- `rbp` stays the same during the function. So the code finds each variable even when `rsp` changes with pushes.
- `leave` also frees all locals.
- The frame pointer is optional. With `-O1` and above, gcc 14.2 omits it on x86-64 and uses `rsp`-relative addresses.
- Tools that walk the stack (debuggers, profilers) use the frame pointer, or use unwind tables (`.eh_frame`). This module does not write unwind directives.

The `-O0` output of gcc 14.2 for a small function `h` that calls `g`:

```
h:
    push rbp
    mov rbp, rsp
    sub rsp, 32
    mov QWORD PTR -24[rbp], rdi
    ...
    call g@PLT
    ...
    leave
    ret
```

The `-O1` output is shorter. It does not use `rbp`. It keeps `n` in `rbx`:

```
h:
    push rbx
    mov rbx, rdi
    call g@PLT
    add rax, rbx
    pop rbx
    ret
```

## 7. Recursion

A recursive function uses the stack to keep one set of values for each call.
For factorial, the function must keep `n` across the recursive call.
It keeps `n` in `rbx`, and it saves the old `rbx` first:

```
fact:
    push rbx
    mov rbx, rdi
    cmp rdi, 1
    jbe 1f
    lea rdi, [rdi-1]
    call fact
    imul rax, rbx
    pop rbx
    ret
1:  mov eax, 1
    pop rbx
    ret
```

The function `fib` calls itself two times.
It keeps `n` in `rbx` and the first result in `r12`.
It uses a frame with `rbp`, so one `lea rsp, [rbp-16]` restores the stack at the end:

```
fib:
    push rbp
    mov rbp, rsp
    push rbx
    push r12
    cmp rdi, 2
    jb 1f
    mov rbx, rdi
    lea rdi, [rbx-1]
    call fib
    mov r12, rax
    lea rdi, [rbx-2]
    call fib
    add rax, r12
    jmp 2f
1:  mov rax, rdi
2:  lea rsp, [rbp-16]
    pop r12
    pop rbx
    pop rbp
    ret
```

The alignment works: the entry value is 8 modulo 16, and 3 pushes add 24, so `rsp` is a multiple of 16 at each `call`.
Each level of recursion uses stack memory. A deep recursion can exhaust the stack. The default Linux stack limit is 8 MiB for the main thread (`ulimit -s`).

## 8. Arguments on the stack

The seventh integer argument is on the stack.
At function entry, `[rsp]` holds the return address, and `[rsp+8]` holds the seventh argument.

```
sum7:
    lea rax, [rdi+rsi]
    add rax, rdx
    add rax, rcx
    add rax, r8
    add rax, r9
    add rax, [rsp+8]
    ret
```

- With a frame pointer, the seventh argument is at `[rbp+16]`, because of the return address and the saved `rbp`.
- The caller removes the stack arguments after the call. The callee does not.
- When you call a function that takes more than six arguments, push the stack arguments last-to-first, and keep the alignment at the `call`.

## 9. The red zone

The ABI says that the 128 bytes below `rsp` (`-128(%rsp)` to `-1(%rsp)`) belong to the current function.
Signal handlers and interrupts do not change them.
The ABI calls this the red zone.

- A leaf function (a function that calls no other function) can use the red zone for locals without `sub rsp, n`.
- A function that makes a `call` must not use the red zone. The `call` pushes the return address into it.
- Kernel code does not follow the red zone rule. The ABI says to compile kernel code with `-mno-red-zone`.

```
leaf:
    mov [rsp-8], rdi        # a local in the red zone
    mov rax, [rsp-8]
    add rax, rax
    ret
```

## 10. A local buffer: number to text

`u64_to_dec` writes the decimal digits of a number backward into a local buffer, and then copies them forward to the output.

```
u64_to_dec:
    push rbp
    mov rbp, rsp
    sub rsp, 32             # 32 bytes: enough for 20 digits
    mov rax, rdi
    mov r9d, 10
    mov r8, rbp             # r8 = end of the buffer
1:  xor edx, edx
    div r9                  # rax = rax / 10, rdx = rax % 10
    add dl, '0'
    dec r8
    mov [r8], dl
    test rax, rax
    jnz 1b
    mov rcx, rbp
    sub rcx, r8             # rcx = number of digits
    mov rax, rcx            # return value
2:  mov dl, [r8]
    mov [rsi], dl
    inc r8
    inc rsi
    dec rcx
    jnz 2b
    mov byte ptr [rsi], 0
    leave
    ret
```

- The largest `uint64_t` has 20 decimal digits, so 32 bytes are enough.
- The loop is a `do-while`, so the number 0 gives the text "0".
- This function calls nothing, so it could use the red zone and skip `sub rsp, 32`. The version above uses a frame to show the pattern.
- A buffer on the stack with a size that depends on input is the root of a stack buffer overflow. Check each size.

## 11. Calling a C callback

```
int64_t map_sum(int64_t (*fn)(int64_t), const int64_t *a, size_t n);
```

The function calls `fn` for each element and returns the sum of the results.
It needs four values across the calls: `fn`, the pointer, the count, and the total.
It keeps them in four callee-saved registers.

```
map_sum:
    push rbx
    push r12
    push r13
    push r14
    sub rsp, 8              # entry 8 + 4 pushes * 8 = 40; 40 + 8 = 48, a multiple of 16
    mov rbx, rdi            # fn
    mov r12, rsi            # pointer
    mov r13, rdx            # count
    xor r14d, r14d          # total
1:  test r13, r13
    jz 2f
    mov rdi, [r12]
    call rbx
    add r14, rax
    add r12, 8
    dec r13
    jmp 1b
2:  mov rax, r14
    add rsp, 8
    pop r14
    pop r13
    pop r12
    pop rbx
    ret
```

The callee can change `rcx`, `rdx`, `rsi`, `rdi`, `r8` to `r11`, and `rax`.
That is why the loop state lives in the callee-saved registers.

## 12. Debug and read the stack

With `gdb` you can look at the stack. This part is optional.

```
(gdb) x/8gx $rsp          # 8 qwords from the stack top
(gdb) info frame
(gdb) bt                  # backtrace
(gdb) p $rsp & 0xf        # alignment: 0 at a call, 8 at function entry
```

Without `gdb`, use `objdump -d -M intel test_bin` to read the code, and add a check such as the `test spl, 8` test that `clobber_cb` uses.

## 13. Security note

The return address is on the stack next to local buffers.
A write past the end of a local buffer can change the return address.
Modern systems add defenses: stack canaries, non-executable stacks, address randomization, and CET shadow stacks.
This module shows the layout so that you understand the risk. It does not show an attack.

## Coming from another language

In Python, Java, and JavaScript, the runtime creates a frame for each call and keeps the variables for you.
Here you do this work yourself: you reserve space, save the registers, keep the alignment, and free the space.
A missing `pop` in assembly does not raise an error. The function returns to a wrong address.

## Project tasks

1. `uint64_t fact(uint64_t n)`: recursive factorial. `fact(0)` and `fact(1)` are 1. Save `n` in `rbx` across the call, and restore `rbx`.
2. `uint64_t fib(uint64_t n)`: recursive Fibonacci. `fib(0)` is 0 and `fib(1)` is 1. Keep the first result in a callee-saved register. Check the alignment at each call.
3. `int64_t sum7(int64_t a, ..., int64_t g)`: return the sum of seven arguments. The seventh is at `[rsp+8]` at entry.
4. `int64_t map_sum(int64_t (*fn)(int64_t), const int64_t *a, size_t n)`: return the sum of `fn(a[i])`. Use callee-saved registers and keep the alignment.
5. `size_t u64_to_dec(uint64_t v, char *out)`: write the decimal text and a 0 byte to `out`, and return the number of digits. Build the digits backward in a local buffer on the stack.

In `project/stack.s`, each task is a `TODO(n)` comment.

## Run the tests

```
cd solution && make test
```

The expected last line is `28 passed, 0 failed`.
The starter in `project/` prints `4 passed, 24 failed`, and `make` exits with a status that is not 0.
A missing `pop` can cause a segmentation fault. The test program then ends without a result line.

## Common mistakes

- You push a register and forget to pop it before `ret`. The function returns to a wrong address.
- You do not count the alignment. A call to a C library function crashes in an SSE instruction.
- You keep a value in `rcx` or `rdx` across a `call`. The callee changes both registers.
- You use the red zone in a function that makes a call.
- You use `rbx` without saving it. The caller's value is lost.
- You read the seventh argument at `[rsp]` instead of `[rsp+8]`. `[rsp]` holds the return address.
- You use `leave` in a function that did not set up `rbp`.

## Going further

- Write `fact_iter` with a loop and compare the code size with the recursive version.
- Write `ackermann(m, n)` and see how fast the stack grows.
- Call `printf` from assembly with the correct alignment and with `al` set to 0.
- Compile `fib` with `gcc -O2` and compare the result with your code.

## Verification status

Checked on 2026-12-16 with gcc 14.2 and GNU as 2.44 (Debian):

- `make test` in `solution/` printed `28 passed, 0 failed`.
- `make test` in `project/` built the code and printed `4 passed, 24 failed`. The exit status was not 0.
- `diff -r` of the two `tests/` folders showed no difference.
- The test helper was checked with a changed copy of `fact` that did not restore `rbx`. The test program failed (segmentation fault), as expected.
- The `gcc -O0` and `gcc -O1 -S` output for `h` was run and matches section 6.
- Not confirmed: the register rules for types smaller than 64 bits, and the variable-argument rule for `al`, come from the ABI document and were not tested here.
- NOT RUN: needs `gdb`. The commands in section 12 come from the gdb manual.

## Sources

"Not confirmed" means that the author did not read the page in this update.

- https://gitlab.com/x86-psABIs/x86-64-ABI : System V Application Binary Interface, AMD64 Architecture Processor Supplement, Version 1.0. The 16-byte alignment before `call` (32 or 64 for `__m256` or `__m512` arguments), the red zone of 128 bytes below `rsp`, the callee-saved registers, the use of `al` for variable argument calls, the register classes, and the kernel option `-mno-red-zone`. (checked 2026-12-16, read from the PDF build of the document)
- https://www.intel.com/content/www/us/en/developer/articles/technical/intel-sdm.html : Intel SDM. Behavior of `PUSH`, `POP`, `CALL`, `RET`, `LEAVE`, and `ENDBR64`. (not confirmed)
- https://sourceware.org/binutils/docs/as/ : GNU as manual. Directives and Intel syntax. (not confirmed)
- https://sourceware.org/gdb/current/onlinedocs/gdb.html/ : gdb commands. (not confirmed)

The compiler output in section 6 comes from commands that the author ran (checked 2026-12-16).
Content without a source is the author's own design.
