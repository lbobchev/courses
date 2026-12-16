# Stack Buffer Overflows in C: Exploit and Fix

> **Level:** Advanced · **Time:** 4-5 hours · **Tested with:** ISO C23 (`-std=c23`) on Linux x86-64, GCC 14.2 and Python 3.13

**Authorized lab notice.** This module teaches a real stack-smashing attack so that you can recognize and fix it. Run the exploit only against the `vuln` binary this module builds. Use a machine that you own or control, and work offline. Attacking a program or a service that is not yours, or that you do not have written permission to test, is a crime in most countries.

## What you will build

Two small command-line programs that read one line of text and print it back. `vuln` has a stack buffer overflow. A write past the end of a local array lets an attacker redirect the program to a function it should never reach. You write the Python exploit that does this, by computing an offset and an address. Then you fix the same bug in `vuln_fixed`, so that no input, however long, can move the return address.

## What you will learn

- Explain the stack layout of a function call on x86-64: return address, saved frame pointer, and locals.
- Explain why an unbounded read into a fixed-size buffer is a security bug, not only a correctness bug.
- Find the byte offset from a buffer to the saved return address by reading a disassembly.
- Build a payload of padding and a packed address, and send it to redirect control flow.
- Read the table of common stack-protection flags and say what each one stops.
- Fix an overflow by bounding every read to the size of its destination buffer.

## Before you start

### Prerequisites (skills)

- You can write C with pointers, arrays, and functions.
- You know what the stack is, in outline: a region of memory that grows and shrinks as functions are called and return. It holds local variables and the address to return to.
- You can read a little x86-64 assembly output, or you are ready to learn it from this module.
- You can run `python3` scripts and pipe one program's output into another.

### Setup

You need `gcc` 14 or newer, `objdump`, `python3`, and Linux on x86-64. No Internet is needed.

1. Open a terminal and go to the project folder. Build and test the lab.

   ```
   cd project
   make            # builds ./vuln (with the lab flags) and ./vuln_fixed
   make test       # builds and runs the lab tests; fails until the tasks are done
   make clean
   ```

2. To try the exploit by hand, read the address of `win()`. Then pipe the payload into `vuln`. The program should print "You win!".

   ```
   objdump -d vuln | grep '<win>:'      # read the address of win()
   python3 exploit.py | ./vuln          # should print "You win!"
   ```

`vuln` is compiled with `-fno-stack-protector -no-pie -z execstack -O0`. Every one of these flags turns off a real defense (section 5), so that the lab shows the bug on its own. `vuln_fixed` is compiled with the course's normal flags, with every protection the toolchain gives by default.

## 1. A function call on the stack

1. The stack is a region of memory that a program uses for function calls. It grows toward lower addresses on x86-64. Each active function has a stack frame. A frame holds its local variables, the address saved so that execution can return to the caller, and a saved pointer to the caller's frame.
2. `%rsp` (stack pointer) points at the top (lowest address) of the current frame. `%rbp` (frame pointer) is set once, at the start of the function, to a fixed point inside the frame. The compiler then reaches the locals and the saved values with a constant offset from `%rbp`. This module's binaries keep `%rbp`, because `-O0` turns off the optimization that removes it.
3. A `call` instruction pushes the return address (the instruction right after the `call`) and jumps to the callee. A plain function prologue then saves the caller's `%rbp` and sets a new frame:

```
push %rbp
mov  %rsp,%rbp
sub  $N,%rsp      ; N bytes of local variables
```

4. The order on the stack, from the lowest address to the highest, for a function with one local array and no other locals: the array, the saved `%rbp`, the return address, then the caller's stack. A write that runs past the end of the array first reaches the saved `%rbp`, then the return address.
5. The function epilogue undoes this:

```
leave   ; mov %rbp,%rsp ; pop %rbp
ret     ; pop the return address into %rip
```

   `ret` takes whatever 8 bytes sit at the current `%rsp` and jumps there. It does not check that those 8 bytes are the address the `call` originally pushed.

## 2. The bug: an unbounded write into a fixed buffer

1. `vuln.c` declares `char buf[64]` and then calls `scanf("%s", buf)`. The `%s` conversion of `scanf` reads characters until whitespace. It writes a NUL after them, with no limit on the count. If the input has 200 non-whitespace bytes, `scanf` writes 200 bytes and a NUL into a 64-byte array. So 137 bytes land outside `buf`.
2. The old C standard library had `gets(buf)`, with the same problem: no length argument at all. ISO C11 removed `gets` from the language. It still does not exist in C23. `scanf("%s", buf)` with no field width, and `read(fd, buf, n)` with an `n` larger than the buffer, are just as dangerous. They still compile today. The danger is not the function name. The danger is a write whose length the code does not check against the size of the destination.
3. A compiler can warn about some of these calls when the sizes are known at compile time (`-Wstringop-overflow` for a fixed-size `read`). It cannot always warn for `scanf`, because the length of the input is not known until the program runs. Do not rely on the compiler to catch this class of bug. Read every call that writes into a buffer, and check its bound yourself.
4. The write happens inside the call to `scanf`, before the function that called it does anything else. By the time `vulnerable()` reaches its next line, the stack past `buf` already holds attacker-chosen bytes.

## 3. Build the exploit

1. Goal: make `vulnerable()` return into `win()` instead of back into `main()`. The payload is padding up to the saved return address, then 8 bytes that hold the address of `win()`.
2. **Find the offset.** Disassemble `vulnerable()`:

```
objdump -d vuln   (relevant lines)
  push   %rbp
  mov    %rsp,%rbp
  sub    $0x40,%rsp        ; 0x40 = 64: exactly the size of buf, no gap
  ...
  lea    -0x40(%rbp),%rax  ; &buf is rbp - 64
```

   `buf` starts at `%rbp - 64`. The saved `%rbp` sits at `%rbp + 0` (8 bytes). The return address sits right after it, at `%rbp + 8` (8 bytes). So the offset from the start of `buf` to the return address is 64 (the array) + 8 (the saved `%rbp`) = 72 bytes. This number comes from reading the disassembly, not from guessing. A different local variable, a different compiler, or stack-protector flags would change it.
3. **Find the target address.** `-no-pie` turns off position-independent code. So the program's own code sits at the same fixed addresses every run. ASLR still moves the stack and shared libraries, but not code in the main executable. Read the address of `win()` from the symbol table or the disassembly:

```
objdump -d vuln | grep '<win>:'
```

4. **Build the payload.** Use 72 bytes of filler. Then pack the address of `win()` as 8 little-endian bytes. x86-64 is little-endian, so the least significant byte comes first.

```python
payload = b"A" * OFFSET
payload += struct.pack("<Q", WIN_ADDR)
sys.stdout.buffer.write(payload)
```

5. Pipe the payload into the program: `python3 exploit.py | ./vuln`. `scanf("%s", buf)` reads the whole line, because it has no embedded whitespace. It writes all 80 bytes starting at `buf`, and it overwrites the saved return address. When `vulnerable()` executes `ret`, it jumps into `win()`.
6. `win()` prints its message. Then it returns into whatever 8 bytes happen to sit above the payload on the stack. Those bytes are not a valid return address, so the program crashes right after. That crash is expected and harmless here. The attack already did its job (it ran `win()`) before the crash. A payload that chains further calls, or that places real shellcode and jumps to it, can keep running past this point. This module stops at one hijacked call, which is enough to show the idea.
7. A changed environment can shift the stack and change the offset slightly between machines. It does not change between runs on the same machine with the same build and the same shell, because the layout inside one stack frame does not depend on where the stack starts. If the exploit stops working after a change to the compiler, the flags, or the source file, redo step 2.

## 4. Why this is dangerous beyond "the program prints the wrong thing"

1. `win()` in this lab only prints a message. A real exploit puts attacker-chosen machine code on the stack. Classically, the code follows a long run of `0x90` NOP instructions, a "NOP sled". The sled makes a jump anywhere in it reach the code. The exploit then sets the return address to a point inside that code, or inside a library function such as `system()`, with arguments the attacker controls. The second case is a "return-to-libc" attack. Either way, the attacker's data becomes the program's next instructions or its next function call, with the full rights of the running process.
2. The size of the overflow matters. A payload that reaches only a few bytes past `buf` can already flip a nearby flag variable or corrupt a pointer used later. A payload that reaches the return address can redirect execution completely. The attacker needs exact knowledge of the layout. The defense in section 5 makes that knowledge expensive or useless, even when it is known.

## 5. Mitigations and what each one stops

| Mitigation | What it does | Compiler or linker flag | Stops this lab? |
|---|---|---|---|
| Stack canary | A random value between the locals and the saved `%rbp`; checked before `ret` | `-fstack-protector-strong` (the course default) | Yes: a changed canary aborts the program before `ret` runs |
| PIE | Randomizes the base address of the program's own code | `-fpie -pie` (the course default) | Yes: `win()` has no fixed address to jump to |
| ASLR | Randomizes the stack base address and library base addresses | OS default, off only when disabled by the OS | Partly: it does not change the offset inside one frame, so a stack-only overflow with a known code address (`-no-pie`) still works |
| NX / non-executable stack | Marks stack memory as non-executable, so stored shellcode cannot run | default; this lab turns it off with `-z execstack` | Stops shellcode on the stack; does not stop a jump to existing code such as `win()` |
| Bounds-checked read | The program itself never writes past the buffer | fix the code (section 6) | Yes, completely: there is no overflow to exploit |

1. `vuln` in this module is built with every one of the first four turned off (`-fno-stack-protector -no-pie -z execstack`, plus `-O0` so the compiler keeps the simple frame layout this module explains). So you see the raw bug. A real build never ships with these flags.
2. Mitigations are defense in depth. Each one can be bypassed on its own with enough work and enough leaked information. For example, a separate bug that leaks a stack or code address defeats ASLR and PIE. The one fix with no bypass is to remove the bug: never write more than a buffer can hold.

## 6. The fix

1. The rule: before you write into a fixed-size buffer, know the buffer's size. Never ask a function to write more than that size minus room for a terminator, if you need one.
2. `vuln_fixed.c` reads with `read(0, buf, sizeof buf - 1)`. `read` returns the number of bytes it actually stored, 0 at end of input, or -1 on error. It never writes more than the third argument says, so it cannot write past `buf`.

```c
ssize_t n = read(0, buf, sizeof buf - 1);
if (n < 0)
    n = 0;
buf[n] = '\0';
```

3. Write the limit as `sizeof buf - 1`, computed from the array itself, not as a separate number such as `63`. If the array's declared size ever changes, the bound changes with it. The two values cannot drift apart.
4. `read` does not add a terminator. Add `buf[n] = '\0'` yourself, with `n` clamped to 0 or more, before you use `buf` as a C string (for example in `printf("%s", buf)`).
5. A caller that sends more than 63 bytes in one write is not attacked. The extra bytes simply stay unread. In a pipe, they wait for the next `read`. The program here calls `read` only once, and it exits after printing the first 63 bytes. No write ever lands outside `buf`, so there is no offset to find and no address to aim at.
6. `scanf("%s", buf)` can be made safe with a field width that matches the buffer. For example, `scanf("%63s", buf)` works for a 64-byte array, with 1 byte reserved for the NUL. This module's fix uses `read` with an explicit byte count instead, because the bound is easier to see and to check.

## Coming from another language

Java, Python, and JavaScript all check array and string bounds at every access. They raise an exception on a violation, so this exact bug cannot happen in ordinary code written in them. Rust's `unsafe` blocks turn off that checking and reintroduce the same risk. The stack layout reasoning in this module applies there too.

## Project tasks

1. **Find the offset and the address.** Goal: set `OFFSET` and `WIN_ADDR` in `exploit.py`. Hints: use `objdump -d vuln` for both the frame size of `vulnerable()` and the address of `win()`. Test: `python3 exploit.py | ./vuln` prints `You win!`.
2. (continued in the same file) Keep `OFFSET` and `WIN_ADDR` as two separate constants, not one combined number. A reader can then see which part is padding and which part is the address.
3. **Fix `vuln_fixed.c`.** Goal: replace the unbounded `scanf("%s", buf)` with a `read` bounded to `sizeof buf - 1`, followed by a NUL terminator at the byte count read. Test: the exploit payload, and a 100000-byte input, both leave `vuln_fixed` running normally with no `You win!` line.

## Run the tests

```
cd solution && make test
```

Expected result for `solution/`: `9 passed, 0 failed`. In `project/`, before the tasks are done: `7 passed, 2 failed`, exit code 1.

## Common mistakes

- Guess the offset instead of reading it from the disassembly. A wrong guess by even one byte overwrites the wrong bytes, and the program crashes instead of jumping to `win()`.
- Pack the address in big-endian order. x86-64 is little-endian, so `struct.pack("<Q", addr)` is required, not `">Q"`.
- Bound a `read` or a `scanf` to the size of the buffer in bytes, then still allow one more byte for a terminator without subtracting it from the bound.
- Trust a compiler warning to catch every unbounded write. `scanf` and `read` with a runtime-computed length often give no warning at all.
- Leave the lab flags (`-fno-stack-protector -no-pie -z execstack`) on a program that is not the lab target.

## Going further

- Change `vuln.c` to call `win("/bin/sh")`-style with an argument. Extend the payload to set up that argument in the right register before the jump. This needs a short return-oriented chain, or a direct write to `%rdi` before the call, since `win` takes no argument in this module.
- Rebuild `vuln` with `-fstack-protector-strong` only (keep `-no-pie -z execstack -O0`). Show that the same exploit now aborts with a stack-smashing message instead of running `win()`.
- Rebuild `vuln` with PIE on. Show that the address from the earlier `objdump` run no longer points at `win()`.
- Write a second exploit that uses a NOP sled and a small shellcode payload placed on the stack. Show that it needs the executable stack flag (`-z execstack`) this lab turns on.

## Verification status

Run on 2026-12-15 with GCC 14.2.0, Python 3.13.5, Linux (Debian, glibc 2.41), x86-64:

- `solution/`: `make test` gave `9 passed, 0 failed` in three runs. The offset (72) and the address of `win()` were read from `objdump` output on this machine and build. They are specific to this compiler, these flags, and `-O0`.
- `project/`: `make` builds both binaries with 0 warnings. `make test` gave `7 passed, 2 failed`, exit code 1, failing exactly the two unfinished tasks (the exploit does not yet hit `win()`, and `vuln_fixed` is not yet bounded).
- clang 19: NOT RUN for this module.
- `make asan`: not offered for this module. AddressSanitizer adds redzones around `buf`. It changes the stack layout and frame size that the exploit's offset depends on. So an ASan build is not a meaningful test of this exact exploit. ASan on `vuln` would report the overflow and abort before `win()` runs. That is the expected ASan behavior, not a bug in the lab.
- A build with `-fstack-protector-strong` or `-pie` on `vuln`, and the "Going further" exercises: NOT RUN. They are left for the learner.

## Sources

Sources listed, not re-read for this module. Facts come from the author's knowledge and from running the tests on this machine.

- https://man7.org/linux/man-pages/man3/scanf.3.html : `scanf`, the `%s` conversion, field widths.
- https://man7.org/linux/man-pages/man2/read.2.html : `read`, its return value, partial reads.
- https://en.cppreference.com/w/c/io/fscanf : C23 status of `scanf`; `gets` removed since C11.
- https://man7.org/linux/man-pages/man1/objdump.1.html : reading a disassembly and the symbol table.
- https://gcc.gnu.org/onlinedocs/gcc/Instrumentation-Options.html : `-fstack-protector-strong`, `-fstack-protector`.
- https://en.wikipedia.org/wiki/Address_space_layout_randomization : ASLR (not confirmed in detail).
- https://en.wikipedia.org/wiki/Position-independent_code : PIE and `-no-pie` (not confirmed in detail).
- https://en.wikipedia.org/wiki/NOP_slide : the NOP sled technique (not confirmed in detail).
- https://en.wikipedia.org/wiki/Return-to-libc_attack : return-to-libc (further reading only, not confirmed in detail).
- https://cwe.mitre.org/data/definitions/121.html : stack-based buffer overflow (CWE-121).
- Not from a source: the exact `OFFSET` and `WIN_ADDR` values (read from this build's own disassembly), the module design, and the test list.

Content without a source is the author's own design.
