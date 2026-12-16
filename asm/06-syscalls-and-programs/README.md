# System Calls and Whole Programs: Talk to Linux Without libc

> **Level:** Intermediate · **Time:** 4-5 hours · **Tested with:** GNU as 2.44, GNU ld 2.44, x86-64 Linux (Debian, kernel 6.18)

## What you will build

You write `mycat`, a small clone of the `cat` command.
The program has no C library.
It starts at `_start`, reads its own arguments from the stack, and talks to the Linux kernel with the `syscall` instruction.
A shell script runs the program on many files and compares the output.

## What you will learn

- Call the Linux kernel with the `syscall` instruction. Put the number and the arguments in the correct registers.
- Use `read`, `write`, `open`, `close`, and `exit`.
- Find `argc` and `argv` on the stack at the start of a process.
- Read a kernel error from a result between `-4095` and `-1`.
- Handle a short write and an interrupted call.
- Link a program with `ld` and without the C library.
- Find the system call number for each architecture.

## Before you start

You need these skills:

- You can write simple x86-64 instructions in Intel syntax (`mov`, `add`, `cmp`, `jmp`, and `call`).
- You can use a register as a pointer, for example `[rdi + rax]`.
- You can use `make` and run a program in a shell.

Recap: a function in this module gets its first arguments in `rdi`, `rsi`, and `rdx`.
It returns a value in `rax`.
The instruction `call` pushes the return address on the stack.
The instruction `ret` pops it.

Setup:

1. Make sure that `as`, `ld`, `make`, and `sh` are installed.
2. Go to the folder `project/`.
3. Run `make test` to build `mycat` and run the tests. The starter builds, but the tests fail.
4. Run `make clean` to remove the build output.

The folder `solution/` has the complete program.

## 1. What a system call is

A normal program cannot touch a disk, a screen, or a network card.
Only the kernel can do that.
A program asks the kernel for a service with a system call (a controlled jump into the kernel).
The kernel runs the service and returns to the program.

On x86-64 Linux, the instruction `syscall` makes the jump.
You choose the service with a number in `eax`.
You give the arguments in registers.
The kernel returns the result in `rax`.

A library function such as `write()` in the C library is a thin wrapper.
It puts the number and the arguments in the registers, runs `syscall`, and sets `errno` when the result is an error.
In this module you write the wrapper work yourself.

## 2. The register convention for syscall

The convention for `syscall` is not the same as the convention for a function call.

| Item | Register |
|---|---|
| System call number | `rax` |
| Argument 1 | `rdi` |
| Argument 2 | `rsi` |
| Argument 3 | `rdx` |
| Argument 4 | `r10` |
| Argument 5 | `r8` |
| Argument 6 | `r9` |
| Result | `rax` |

A function call uses `rcx` as argument 4.
A system call uses `r10`, because the instruction `syscall` writes the return address to `rcx`.
The instruction also writes the flags to `r11`.
After `syscall`, the registers `rcx` and `r11` have new values.
The kernel keeps all other registers, except `rax`.

```
mov eax, 1          # number of write
mov edi, 1          # fd 1 = standard output
lea rsi, [rip + msg]
mov edx, 6          # length
syscall
```

Because the kernel keeps `rdi`, `rsi`, and `rdx`, you can use them again after the call.
The function `write_all` in this module depends on this fact.

## 3. System call numbers

Each system call has a number.
The numbers are different on each architecture.
This module uses these numbers for x86-64.

| Name | Number | Arguments |
|---|---|---|
| `read` | 0 | fd, buffer, count |
| `write` | 1 | fd, buffer, count |
| `open` | 2 | path, flags, mode |
| `close` | 3 | fd |
| `exit` | 60 | status |
| `exit_group` | 231 | status |
| `openat` | 257 | dirfd, path, flags, mode |

The kernel source file `arch/x86/entry/syscalls/syscall_64.tbl` is the official list.
Do not copy numbers from a table for a different architecture.
The same call `write` has number 64 on AArch64 and on RISC-V.

The call `exit` ends the calling thread.
The call `exit_group` ends all threads of the process.
For a program with one thread, the two calls have the same effect.
The C library uses `exit_group`.

## 4. Return values and errors

A system call that fails returns a negative number in `rax`.
The number is `-errno`.
The valid error values are `-1` to `-4095`.
A value outside this range is a success.

```
syscall
test rax, rax
js .Lerror          # SF is set when rax is negative
```

The C library changes the negative value to `-1` and stores the positive error number in `errno`.
In assembly there is no `errno`.
You test the sign of `rax` and use the value.

The file `<errno.h>` defines the numbers.
These numbers are important here:

- `EINTR` is 4. A signal stopped the call. Try again.
- `EBADF` is 9. The file descriptor is not valid.
- `EISDIR` is 21. The path is a directory.
- `ENOENT` is 2. The file does not exist.

## 5. File descriptors

A file descriptor (fd) is a small integer that names an open file in the process.
Every process starts with three open descriptors.

| fd | Name |
|---|---|
| 0 | standard input |
| 1 | standard output |
| 2 | standard error |

The call `open` returns the lowest free number.
For a normal program this is 3 for the first file.
The call `close` frees the number.

The flag `O_RDONLY` has the value 0.
For `open(path, O_RDONLY)` you set `esi` to 0 and `edx` to 0.
The flags for other modes have other values, for example `O_WRONLY` is 1 and `O_CREAT` is 0x40.
Read the values from the man page `open(2)`.

## 6. The write call and a short write

The call `write(fd, buf, count)` writes up to `count` bytes.
The result is the number of bytes that the kernel wrote.
The result can be less than `count`.
This is a short write.
A short write happens, for example, with a pipe or after a signal.

To write all bytes, repeat the call with the rest of the data.

```
# rdi = fd, rsi = buffer, rdx = length; returns 0 or -errno
write_all:
.Lw_loop:
    test rdx, rdx
    jz .Lw_ok
    mov eax, 1
    syscall
    cmp rax, -4         # -EINTR
    je .Lw_loop
    test rax, rax
    js .Lw_out
    add rsi, rax        # move past the bytes that were written
    sub rdx, rax        # fewer bytes remain
    jmp .Lw_loop
.Lw_ok:
    xor eax, eax
.Lw_out:
    ret
```

The loop works because `rdi`, `rsi`, and `rdx` are not changed by `syscall`.
The loop also stops for a count of 0, so a call with no data does nothing.

## 7. The read call and the end of the file

The call `read(fd, buf, count)` reads up to `count` bytes.
The result has three cases:

1. A positive number is the count of bytes that the kernel put in the buffer.
2. The value 0 means the end of the file.
3. A negative value is `-errno`.

A positive result can be less than `count`.
Do not assume that a read fills the buffer.
A read from a terminal returns one line, and a read from a pipe returns what is there.

The copy loop is a standard pattern:

```
.Lloop:
    mov edi, ebx            # fd saved in ebx
    lea rsi, [rip + buf]
    mov edx, 65536
    mov eax, 0              # read
    syscall
    test rax, rax
    jz .Ldone               # end of file
    js .Lerror
    mov rdx, rax            # write exactly what we read
    mov edi, 1
    lea rsi, [rip + buf]
    call write_all
    jmp .Lloop
```

You keep the fd in `rbx`.
The register `rbx` is callee-saved, so your own functions must save it with `push` and restore it with `pop`.

## 8. The process start: _start

A program that links without the C library has no `main`.
The linker uses the symbol `_start` as the entry point.
The kernel jumps to `_start` after it sets up the stack.

At `_start`, the stack has this layout.
The stack pointer `rsp` points to `argc`.

```
rsp ->  argc            (8 bytes)
        argv[0]         pointer to the program name
        argv[1]         pointer to the first argument
        ...
        argv[argc-1]
        0               end marker (NULL)
        envp[0] ...     environment strings
```

The code at `_start` has no caller.
There is no return address on the stack, so do not use `ret`.
End the program with the system call `exit`.

```
_start:
    mov rbx, [rsp]          # argc
    lea r12, [rsp + 8]      # address of argv[0]
```

The values at `_start` also have rules in the System V AMD64 ABI.
`rsp` is 16-byte aligned at `_start`.
A `call` from `_start` then gives a callee the usual alignment of `rsp + 8`.
The `rdx` register holds a function pointer for `atexit` in the ABI.
A program without the C library ignores that value.

## 9. Link a program without libc

The commands for a pure assembly program are short.

```
as -o mycat.o mycat.s
ld -o mycat mycat.o
```

The linker `ld` uses `_start` as the entry point by default.
You do not link the C library and you do not use `gcc`.
The result is a static executable.
Its size is a few KiB.

Use `readelf -h mycat` to see the entry address.

## 10. Data sections for the program

The program needs two kinds of data.

- Text for the messages. Put it in `.rodata`. It is read-only.
- A buffer for the data from the file. Put it in `.bss`. The kernel gives zero bytes and the file stores no content for it.

```
.section .rodata
msg_prefix: .asciz "mycat: "

.bss
.lcomm buf, 65536
```

A buffer of 64 KiB is a good size.
A larger buffer makes fewer system calls.

Do not put a big buffer on the stack in `_start`.
The `.bss` section avoids the problem.

## 11. Report an error to standard error

When a file does not open, `mycat` writes a message to fd 2.
The format is `mycat: PATH: cannot open`.
The program then goes on with the next file.
At the end, the exit status is 1.

Writing the message needs three `write_all` calls: the prefix, the path, and the reason.
The function `report_error` does this.
It keeps the path in `rbx` and the reason in `r12`, because `str_len` and `write_all` change the other registers.

The exit status is a number from 0 to 255.
The value 0 means success.
The shell reads it with `$?`.
This is why the test script can check the status.

## 12. The complete flow

1. At `_start`, read `argc` and `argv`.
2. If `argc` is 1, call `copy_fd` with fd 0.
3. For each argument, call `cat_path`.
4. `cat_path` opens the file, calls `copy_fd`, and closes the file.
5. On any error, the program writes a message and sets the status to 1.
6. At the end, call `exit` with the status.

The register `r13` holds the status in `_start`.
Each function that you call must keep `r13`.
The functions in this module save the registers that they change.

A directory is an interesting case.
The call `open` on a directory with `O_RDONLY` succeeds.
The first `read` fails with `EISDIR`.
The program must report "cannot read" and not crash.

## 13. Tools to watch the system calls

The tool `strace` prints each system call of a program.
This machine does not have `strace`.
NOT RUN: needs `strace`.

## 14. Other architectures and the C library

The idea is the same on all Linux systems.
Only the instruction, the number, and the registers change.

| Architecture | Instruction | Number in | Arguments | Number of `write` |
|---|---|---|---|---|
| x86-64 | `syscall` | `rax` | `rdi`, `rsi`, `rdx`, `r10`, `r8`, `r9` | 1 |
| AArch64 | `svc #0` | `x8` | `x0` to `x5` | 64 |
| RISC-V | `ecall` | `a7` | `a0` to `a5` | 64 |

On AArch64 and RISC-V, `open` does not exist.
These architectures only have `openat`.
The call `openat(AT_FDCWD, path, flags, mode)` is the same as `open`, and `AT_FDCWD` is `-100`.

On x86-64 you can use `openat` too.
New code often prefers `openat`, because it is the base call on all architectures.

## Coming from another language

- In C and Python, `open()` and `read()` return `-1` and set `errno`. Here the kernel returns `-errno` in `rax` directly.
- In Python, `sys.argv` is a list. Here `argv` is an array of pointers on the stack.
- In Java and C#, a stream hides short reads. Here you loop yourself.

## Project tasks

All tasks are in `project/mycat.s`.

1. **TODO(1) `str_len`.** Return the length of the zero-terminated string at `rdi`. The tests use this through the error messages.
2. **TODO(2) `write_all`.** Write all bytes. Repeat after a short write. Retry on `-EINTR`. Return 0 or `-errno`. The tests check large outputs through a pipe.
3. **TODO(3) `copy_fd`.** Read from the fd in a loop and write each chunk to fd 1. Stop at the end of the file. The tests use a file of 200000 bytes, which needs several reads.
4. **TODO(4) `cat_path`.** Open the file, copy it, close it. Print an error message and return 1 on a failure. The tests check a missing file and a directory.
5. **TODO(5) `_start`.** Read `argc` and `argv`. Read standard input when there is no argument. Exit with the status. The tests check files in sequence, standard input, and the exit status.

Hint: the function `report_error` in the starter is complete.
It calls `str_len` and `write_all`, so tasks 1 and 2 come first.

## Run the tests

```
cd solution
make test
```

Expected result for `solution/`: `16 passed, 0 failed`.

The script `tests/run.sh` runs `./mycat` on these cases:

- one file, two files, and an empty file;
- a file of 200000 random bytes, also through a pipe;
- a file with bytes 0 and 255;
- standard input;
- a missing file, with the message and the status 1;
- a missing file followed by a good file;
- a directory.

The last line of the output has the form `N passed, M failed`.
The exit status is not 0 when a test fails.

## Common mistakes

- You use `rcx` as argument 4 of a system call. Use `r10`.
- You forget that `syscall` changes `rcx` and `r11`. Do not keep a value in these registers across the call.
- You assume that `write` writes all bytes. Loop until the count is 0.
- You write the bytes that you asked to read and not the bytes that `read` returned. Use the result of `read` as the count.
- You end `_start` with `ret`. There is no return address. Call `exit`.
- You test only `eax` for a 64-bit result. Use `test rax, rax` and `js`.
- You use a `.data` buffer of 64 KiB. This makes the file larger. Use `.bss`.

## Going further

- Add the option `-n` that numbers the output lines.
- Use `openat` with `AT_FDCWD` and compare with `open`.
- Use the call `sendfile` or `copy_file_range` for a faster copy. Read their man pages first.
- Write `mycat` for AArch64 with the numbers from the table in section 14.

## Verification status

Checked on 2026-12-16 with GNU as 2.44 and GNU ld 2.44 (Debian):

- `make test` in `solution/` printed `16 passed, 0 failed`.
- `make test` in `project/` built the program and printed `4 passed, 12 failed`. The exit status was not 0.
- `diff -r` of the two `tests/` folders showed no difference.
- `make clean` ran in both folders.
- NOT RUN: needs `strace`. The `strace` output in section 13 is not shown.

## Sources

"Not confirmed" means that the author did not read the page in this update.

- https://man7.org/linux/man-pages/man2/syscall.2.html : the register tables for `syscall`, `svc #0`, and `ecall`: number in `rax`, `x8`, and `a7`, and the argument registers of each architecture. (checked 2026-12-16)
- https://raw.githubusercontent.com/torvalds/linux/master/arch/x86/entry/syscalls/syscall_64.tbl : x86-64 numbers for read 0, write 1, open 2, close 3, exit 60, exit_group 231, openat 257. (checked 2026-12-16)
- https://raw.githubusercontent.com/torvalds/linux/master/include/uapi/asm-generic/unistd.h : numbers read 63, write 64, openat 56, close 57, exit 93, exit_group 94. (checked 2026-12-16)
- https://man7.org/linux/man-pages/man2/write.2.html : short writes. (not confirmed)
- https://man7.org/linux/man-pages/man2/open.2.html : flags and `openat`. (not confirmed)
- https://gitlab.com/x86-psABIs/x86-64-ABI : System V AMD64 ABI, process start (A.2.1 and 3.4), `rcx` and `r11` clobber, callee-saved registers. (read as a PDF that the tool could not decode, not confirmed)
- https://sourceware.org/binutils/docs/as/ : GNU as directives such as `.lcomm` and `.set`. (not confirmed)

The error range `-4095` to `-1` and the clobber of `rcx` and `r11` come from the author's knowledge of the Linux x86-64 entry code (not confirmed).
Content without a source is the author's own design.
