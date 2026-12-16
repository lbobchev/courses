# Format String Attacks in C: Read, Write, and the One-Line Fix

> **Level:** Advanced · **Time:** 4-5 hours · **Tested with:** ISO C23 (`-std=c23`) on Linux x86-64, GCC 14.2 and Python 3.13.5

**Authorized lab notice.** This module teaches a real memory-corruption attack so that you can recognize and fix it. Run the exploit only against the `vuln_fmt` binary this module builds. Use a machine that you own or control, and work offline. Attacking a program or a service that is not yours, or that you do not have written permission to test, is a crime in most countries.

## What you will build

Two small command-line programs that read one line and print it. `vuln_fmt` passes that line straight to `printf` as the format string. So any `%` sequence in the input is read as a format directive instead of plain text. You write the Python exploit that uses this to overwrite a global flag variable, `can_win`, from 0 to a non-zero value. That makes the program call a function it should never reach. Then you fix the same bug in `vuln_fmt_fixed`, so that no input can ever be read as a format string.

## What you will learn

- Explain why `printf(user_input)` is dangerous and `printf("%s", user_input)` is not.
- Use `%x` and `%p` to read values the program never intended to expose (a format-string read).
- Use `%n` to write the count of characters printed so far to an address (a format-string write).
- Use positional arguments (`%N$`) to choose which stack slot a directive reads or writes.
- Explain why a NUL byte inside a C string ends the string, and how that limits where raw addresses can sit inside a crafted payload.
- Fix the bug by giving `printf` a fixed format string and passing user data only as an argument.

## Before you start

### Prerequisites (skills)

- You can write C with pointers, `struct`, and variadic calls such as `printf`.
- You know the stack layout of a function call on x86-64 at the level of "locals, then a saved frame pointer, then a return address". A short recap is not repeated here.
- You can read `objdump` output: a symbol table and a disassembly.
- You can run `python3` scripts and pipe one program's output into another.

### Setup

You need `gcc` 14 or newer, `objdump`, `python3`, and Linux on x86-64. No Internet is needed.

1. Open a terminal and go to the project folder. Build and test the lab.

   ```
   cd project
   make            # builds ./vuln_fmt (with the lab flags) and ./vuln_fmt_fixed
   make test       # builds and runs the lab tests; fails until the tasks are done
   make clean
   ```

2. To try the exploit by hand, read the address of `can_win`. Then pipe the payload into `vuln_fmt`. The program should print "You Win!".

   ```
   objdump -t vuln_fmt | grep can_win      # read the address of can_win
   python3 exploit_fmt.py | ./vuln_fmt     # should print "You Win!"
   ```

`vuln_fmt` is compiled with `-fno-stack-protector -no-pie -O0`. A stack canary and PIE do not stop this particular attack (section 6 explains why). Turning them off, and keeping `-O0`, keeps the stack layout simple. It also matches the layout this module's numbers were measured on. `vuln_fmt_fixed` is compiled with the course's normal flags.

## 1. How `printf` reads its arguments

1. `printf` and its relatives (`fprintf`, `sprintf`, `snprintf`, and others) are variadic. The number and type of the arguments after the format string are not fixed by the function's own signature. `printf` finds out how many arguments to read, and of what type, only by scanning the format string itself, one `%` directive at a time.
2. On x86-64 Linux (the System V calling convention), the first six integer or pointer arguments of a call go in fixed registers (`%rdi`, `%rsi`, `%rdx`, `%rcx`, `%r8`, `%r9`). Further arguments go on the stack, above the return address. `printf`'s own first argument (the format string pointer) uses `%rdi`. A normal call such as `printf("%s %d\n", name, count)` places `name` in `%rsi` and `count` in `%rdx`. The two `%` directives read exactly those two registers, in order.
3. `printf` has no way to check that the format string's directive count matches the number of real arguments the caller passed. If the format string asks for more values than the caller supplied, `printf` still reads whatever happens to be in the next register or the next stack slot. Those values can be leftovers from earlier computations, saved registers, or other local variables. That data was never meant to be an argument to this call.
4. `%N$` (a digit `N` followed by a dollar sign) asks for argument number `N` directly, instead of the next one in sequence. `%1$x`, `%2$x`, `%3$x`, and so on read the 1st, 2nd, and 3rd argument slot in the calling convention's order (registers first, then the stack). No other directive is needed in between. This module's exploit depends on this form.

## 2. The vulnerability: user data as the format string

1. The bug is one line:

```c
printf(buf);
```

   `buf` holds whatever the user typed. If it contains no `%`, this behaves like `printf("%s", buf)` would, with no extra work. If it contains `%x`, `%p`, `%s`, or `%n`, `printf` treats those as real directives. It reads arguments for them, even though the call passed none.
2. This is a confusion between data and code. The format string is not inert text here. It is a small program that tells `printf` what to read from the stack and from memory. The attacker wrote that program by choosing what to type.
3. A fixed sequence of digits such as `%s`, `%d`, or `%x` in example documentation or a log message is not dangerous by itself. Nothing here warns against format strings in general. The danger is calling `printf`, or any function in that family, with a format string whose content you do not control.
4. The same mistake exists wherever user data reaches a formatting function as the format argument, not only in `printf`. The calls `syslog(user_input)` and `fprintf(f, user_input)`, and similar calls, all have the same hole.

## 3. Reading the stack: a leak primitive

1. `%x` reads one 32-bit value from the next argument slot and prints it in hex, with no `0x` prefix. `%p` reads one pointer-sized value and prints it with a `0x` prefix. Repeating the directive walks further along the argument list each time:

```
input:  %x.%x.%x.%x.%x.%x
output: 78252e78.fbad2088....   (six values nobody intended to pass)
```

2. `%s` is more dangerous to use for probing. It reads a pointer from the next slot, and then it reads memory at that address as a C string, looking for a NUL byte. If the value in that slot is not a valid pointer, `%s` dereferences garbage, and the program usually crashes. `%s%s%s%s%s` is a quick way to find this. A careful attacker uses `%x` or `%p` first, to find a slot that looks like a plausible pointer, before trying `%s` on it.
3. To find which `%N$` slot holds a known marker, put the marker first in the input. Then ask for a range of slots with `%p`:

```
input:  AAAAAAAA.%1$p.%2$p.%3$p.%4$p.%5$p.%6$p.%7$p.%8$p
output: ...0x4141414141414141...          (this is "AAAAAAAA" in hex)
```

   `0x41` is the ASCII code for `A`. Eight of them packed into one 64-bit value is `0x4141414141414141`. The slot number where this value shows up is the slot that corresponds to the very first 8 bytes of the input buffer. This number depends on the exact compiled binary. The compiler, the flags, and the code around the `printf` call all change it. Always measure it on the binary you are attacking, the way this probe does. Do not assume a textbook number.

## 4. Writing to memory: `%n`

1. `%n` does not print anything. It takes a pointer argument. It writes, to the memory at that address, the number of characters `printf` has already produced for this call, as an `int`. `%hhn` writes only the low 8 bits of that count, to a `char`-sized location. `%hn` writes 16 bits.
2. `%n` turns a formatting function into a limited memory-write primitive. Anyone who controls the format string controls, within limits, what address is written and what value is written there. The value is the character count. Padding such as `%40c` can set that count to an exact number.
3. Because of this, some C libraries (and compilers with `_FORTIFY_SOURCE`) refuse `%n` in a format string that is not a compile-time constant. Some refuse it outright in certain modes. The lab in this module assumes a libc build where it is still allowed, which is still common. Relying on `%n` being blocked is not a fix. The fix is to never let user data become the format string (section 7).
4. Combine `%N$` with `%n` to choose exactly which stack slot is read as the destination pointer:

```
%6$n     -> write to the pointer found in argument slot 6
```

## 5. Building the write: a worked example

1. Goal: change `can_win` (a global `int`, currently 0) to any non-zero value. Then the program's `if (can_win)` check takes the branch that calls `win()`.
2. **Find the address.** `can_win` is a named global, so its address is in the symbol table:

```
objdump -t vuln_fmt | grep can_win
```

3. **Find the argument slot.** Probe with the method in section 3. On the exact binary this module measured, the first 8 bytes of the input land in argument slot 6. This number is specific to this compiler, these flags, and this source file. A changed `main` measures differently. For example, a `main` that still takes `argc` and `argv` uses two more argument registers before the call to `printf`.
4. **Place the address, not at the front.** The address of `can_win` is a small number (`0x0000000000040405c` padded to 8 bytes). Its low-to-high byte order (little-endian) is `5c 40 40 00 00 00 00 00`. That gives a NUL byte at position 3. `printf` reads the format string as an ordinary NUL-terminated C string. If the raw address sits at the very front of the input, format parsing stops at that NUL. It never reaches a `%n` directive placed after it. So put the format directives first, in plain ASCII (no NUL byte can appear in them). Put the raw address after them:

```
prefix  = b"%c%7$hhn"      # exactly 8 bytes, so the address lands on an 8-byte boundary
payload = prefix + struct.pack("<Q", CAN_WIN_ADDR)
```

5. The argument slot number in the directive must point at the address's new position, not its old one. Shifting the address 8 bytes later in the input shifts it one argument slot later too, because slots advance by one for each 8-byte stack word. So slot 6 (the input's start) becomes slot 7 once 8 bytes of prefix come before it.
6. `%c` consumes one argument. Its value does not matter, because `%c` prints it as a single character. So `printf` has produced exactly 1 character by the time `%7$hhn` runs. `%7$hhn` then writes the byte value 1 to the address in slot 7. `can_win` becomes 1, which is non-zero.
7. The full exploit is one line beyond this: `python3 exploit_fmt.py | ./vuln_fmt` now prints `You Win!`, because `main`'s `if (can_win)` is now true.

## 6. Why common stack mitigations do not stop this

1. A stack canary (`-fstack-protector`) checks one value, just before the saved return address, on function return. This attack never touches the stack between the buffer and the return address. It writes to a named global variable in a completely different part of memory (`.bss`). The canary has nothing to detect.
2. PIE (`-pie`) randomizes the base address the whole program is loaded at. That includes where `can_win` and `win()` end up. It does make the fixed addresses from a non-PIE `objdump` run useless. So an attacker needs another step: a leak of the program's base address, often through the very same format-string read primitive from section 3. That leak lets the attacker compute the real addresses at run time. PIE does not remove the `%n` write capability itself.
3. ASLR, NX, and the other stack-overflow defenses are about controlling what runs and where code is placed. A format-string write can target any writable address the attacker can name. That includes far more than the stack: global flags, function pointers, saved state in heap allocations, and, classically, entries in the Global Offset Table (GOT). The GOT is a table of addresses that the dynamic linker fills in for library calls. Overwriting a GOT entry there redirects every future call to that library function.
4. The only complete fix is in the source code: never pass attacker-influenced data as a format string. Section 7 is that fix. It closes the bug regardless of canary, PIE, or ASLR settings.

## 7. The fix

1. The rule: a format string is either a string literal written by the programmer, or built only from trusted pieces. Nothing from outside the program's control is a format string.
2. `vuln_fmt_fixed.c` changes one call:

```c
printf("%s", buf);
```

   `buf` is now an ordinary `%s` argument. `printf` prints it as plain text, in full. Any `%` characters inside it have no special meaning: they are just characters to print.
3. This is a one-line fix with no loss of behavior for a program that only wanted to echo the user's input back. It is not a workaround or a mitigation. After it, there is no format string under attacker control anywhere in the program. So there is nothing left to exploit by this route.
4. `gcc` and `clang` can catch some cases of this bug at compile time, with `-Wformat-security` (part of `-Wformat=2`). The compiler does this when the format string argument is not a string literal and the call is one of the known formatting functions. This module compiles with `-Wall -Wextra -Wpedantic`, which does not include `-Wformat-security`. Check for it deliberately in real code, because the default warning set misses this bug.
5. Keep this rule for every formatting call, not only `printf`: `fprintf`, `sprintf`, `snprintf`, `syslog`, and any custom logging function with a `printf`-style first argument.

## Coming from another language

Java's `String.format`, Python's f-strings, and JavaScript template literals build the template at compile time from source code the programmer wrote. A value substituted into them is only ever data, never a new directive. There is no `%n` equivalent, and no way for a runtime string value to add formatting behavior in any of them. C's `printf` family is different. The format string is read and interpreted at run time, with no required link back to the source code that built it. So it must be a value the programmer trusts completely.

## Project tasks

1. **Fix `vuln_fmt_fixed.c`.** Goal: change `printf(buf)` to `printf("%s", buf)`. Test: an input full of format specifiers (`%x.%x.%s.%n`) is printed back as plain text with no crash, and the exploit payload for `vuln_fmt` no longer sets `can_win`.
2. **Find the address of `can_win`.** Goal: set `CAN_WIN_ADDR` in `exploit_fmt.py`. Hint: `objdump -t vuln_fmt | grep can_win`.
3. **Find the argument slot.** Goal: set `STACK_OFFSET` in `exploit_fmt.py`. Hint: send a probe such as `AAAAAAAA.%1$p.%2$p. ... .%10$p` to `./vuln_fmt`, and find which `$N` shows `0x4141414141414141`.
4. **Build the write.** Goal: finish `main()` in `exploit_fmt.py` so it writes a non-zero byte to `CAN_WIN_ADDR`. Hints: put the `%` directives before the raw address bytes, not after. Keep the prefix's length a multiple of 8 bytes, so the address lands on the argument slot you expect. Test: `python3 exploit_fmt.py | ./vuln_fmt` prints `You Win!`.

## Run the tests

```
cd solution && make test
```

Expected result for `solution/`: `10 passed, 0 failed`. In `project/`, before the tasks are done: `7 passed, 3 failed`, exit code 1.

## Common mistakes

- Put the raw target address at the very start of the payload. A NUL byte inside a small address ends `printf`'s reading of the format string before any `%n` directive after it can run.
- Forget that shifting bytes earlier in the input shifts the argument slot number too. The two numbers (byte offset and `%N$` slot) must be recomputed together.
- Use `%s` to probe an unknown slot before checking with `%x` or `%p` that it looks like a valid pointer. A bad guess crashes the program on a bad dereference.
- Measure the offset on one binary and reuse the number after changing the source code, the compiler flags, or even just adding a parameter to `main`. Any of these can move the slot.
- Keep `-fstack-protector` or `-pie` enabled and expect either one to stop this particular bug. Section 6 explains why they do not.

## Going further

- Rebuild `vuln_fmt` with its original `main(int argc, char *argv[])` signature. Reprobe the argument slot, and show that the number changes.
- Use the same write primitive to overwrite a GOT entry (for example the entry for `exit`) with the address of `win()`. Find the entry with `objdump -R vuln_fmt`. Do this instead of overwriting `can_win`.
- Add `-D_FORTIFY_SOURCE=3` to the lab build and see whether it rejects the `%n` directive with a runtime message. Read what the glibc documentation says `_FORTIFY_SOURCE` checks for `%n`.
- Write a second exploit that first leaks a stack or library address with `%p`. It computes an address at run time instead of reading it from a non-PIE `objdump` run. Run it against a build with `-pie` turned back on.

## Verification status

Run on 2026-12-15 with GCC 14.2.0, Python 3.13.5, Linux (Debian, glibc 2.41), x86-64:

- `solution/`: `make test` gave `10 passed, 0 failed` in repeated runs. The address of `can_win` and the argument slot number (6, shifting to 7 once the 8-byte prefix is added) were measured on this machine and this exact build. They are specific to this compiler, these flags, this source file, and `-O0`.
- `project/`: `make` builds both binaries with 0 warnings. `make test` gave `7 passed, 3 failed`, exit code 1. It failed exactly the three unfinished tasks: the format string is not yet fixed, and the exploit does not yet set `can_win`.
- clang 19: NOT RUN for this module.
- `-D_FORTIFY_SOURCE=3` against `vuln_fmt`, a GOT-overwrite exploit, and a PIE-enabled run with a leaked base address: NOT RUN. They are left for the learner in "Going further".

## Sources

Sources listed, not re-read for this module. Facts come from the author's knowledge and from running the tests on this machine.

- https://man7.org/linux/man-pages/man3/printf.3.html : `printf` family, `%n`, `%N$`, field width.
- https://en.cppreference.com/w/c/io/fprintf : the C standard's description of the conversion specifications, including `n`.
- https://gcc.gnu.org/onlinedocs/gcc/Warning-Options.html : `-Wformat-security`, `-Wformat=2`.
- https://www.gnu.org/software/libc/manual/html_node/Source-Fortification.html : `_FORTIFY_SOURCE` and its checks on `%n` (not confirmed in detail).
- https://en.wikipedia.org/wiki/Uncontrolled_format_string : the format-string vulnerability class (not confirmed in detail).
- https://en.wikipedia.org/wiki/Global_Offset_Table : the GOT, used in "Going further" (not confirmed in detail).
- https://cwe.mitre.org/data/definitions/134.html : uncontrolled format string (CWE-134).
- Not from a source: the exact `CAN_WIN_ADDR` and `STACK_OFFSET` values (read and probed on this build), the module design, and the test list.

Content without a source is the author's own design.
