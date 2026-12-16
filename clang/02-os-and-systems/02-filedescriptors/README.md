# File descriptors on Linux and POSIX: read, write, dup2 and redirection
> **Level:** Intermediate · **Time:** 4-6 hours · **Tested with:** ISO C23 with POSIX.1-2008; GCC 14.2.0, Clang 19.1.7, glibc 2.41, Linux 6.12

## What you will build
You build a small library (`fdio`) with five functions. It has a `read` that survives signals. It has a `write` that always writes all bytes. It has a copy loop that sends one input to many outputs. It has a pair that redirects a descriptor to a file and puts it back.

You use the library in a command-line tool (`tee`). The tool copies standard input to standard output and to files.

The tests use real pipes, real signals and child processes. They prove that each function handles the hard cases.

## What you will learn
- Explain what a file descriptor is and how descriptors, open file descriptions and files relate.
- Write a loop that handles short reads, short writes and `EINTR` correctly.
- Redirect standard output to a file with `dup2` and restore it later.
- Set and clear the close-on-exec flag and explain why leaked descriptors cause bugs.
- Explain `SIGPIPE` and `EPIPE`, and why a writer must handle both.
- Find leaked descriptors with `/proc/self/fd`.
- Say when to use a descriptor (`read`, `write`) and when to use a stream (`FILE *`, `fread`).

## Before you start
### Prerequisites (skills)
- You can write C functions with pointers, arrays and `size_t`, and check return values.
- You can use a Unix shell: run a command, use `>`, `>>`, `<` and `|`, and read `ls -l`.
- You can compile with `gcc -std=c23 -Wall -Wextra -Wpedantic` and read a Makefile.
- Recap: a process is a running program. Many C functions return `-1` on failure and set the global `errno` to a code. `strerror(errno)` gives the text.
- `EINTR` is the code for "a signal interrupted the call". A signal is a short message that the kernel sends to a process.

### Setup
1. Check that you have GCC 13 or newer (or Clang 18), GNU Make, and a Linux system.
2. Go to the project folder and build the tool:
```bash
cd project            # or: cd solution
make                  # builds ./tee
```
3. Run the tests and the other checks:
```bash
make test             # builds and runs tests/test_fdio.c
make asan             # tests with AddressSanitizer + UBSan
make clean
```
4. Try the tool:
```bash
echo hello | ./tee out.txt     # prints hello and writes it to out.txt
echo more  | ./tee -a out.txt  # appends
```

## 1. What a file descriptor is
- A file descriptor (fd) is a small non-negative integer.
- It is an index into a table that the kernel keeps for each process.
- Descriptors `0`, `1` and `2` are standard input, standard output and standard error.
- The macros are `STDIN_FILENO`, `STDOUT_FILENO` and `STDERR_FILENO` in `<unistd.h>`.
- A descriptor can refer to a regular file, a directory, a pipe, a socket, a terminal or a device. The same calls work for all of them.
- `open`, `pipe`, `socket` and `dup` return the lowest free descriptor number. This rule is the base of every redirection trick.
```c
#include <fcntl.h>
#include <unistd.h>

int fd = open("data.txt", O_RDONLY | O_CLOEXEC);
if (fd == -1) {
    perror("open");
    return 1;
}
```
- Look at the table of a running process with `ls -l /proc/<pid>/fd`. In your own program, use `/proc/self/fd`.

## 2. Three tables: descriptor, open file description, inode
- Each process has a descriptor table. An entry points to an open file description.
- The open file descriptions are in a table that all processes share.
- The open file description holds the file offset, the status flags (`O_APPEND`, `O_NONBLOCK`) and the access mode.
- It points to the file itself (an inode).
- Two descriptors can point to the same open file description. This happens after `dup`, `dup2` and `fork`.
- They then share the offset. A read on one moves the position of the other.
- Two separate `open` calls on the same path make two open file descriptions with two offsets.
- The flag `FD_CLOEXEC` belongs to the descriptor, not to the open file description.
- The flags `O_APPEND` and `O_NONBLOCK` belong to the open file description.
```c
int a = open("f.txt", O_RDONLY);
int b = dup(a);          /* same open file description, same offset */
int c = open("f.txt", O_RDONLY);   /* new description, own offset */
```

## 3. `open` and its flags
- Signature: `int open(const char *path, int flags, mode_t mode)`.
- The `mode` argument matters only with `O_CREAT`. Always pass it then.
- Access mode: exactly one of `O_RDONLY`, `O_WRONLY`, `O_RDWR`.
- Common flags: `O_CREAT` (create), `O_EXCL` (with `O_CREAT`: fail with `EEXIST` if the file exists), `O_TRUNC` (cut to length 0), `O_APPEND` (every write goes to the end), `O_CLOEXEC` (close on `exec`), and `O_NONBLOCK`.
- The mode you pass is reduced by the process `umask`. With mode `0644` and umask `022`, the file gets `0644`. With umask `077`, it gets `0600`.
- Set `O_CLOEXEC` in the call. Setting it later with `fcntl` leaves a short time window. In that window, another thread can `fork` and `exec` and leak the descriptor.
```c
int out = open("log.txt", O_WRONLY | O_CREAT | O_APPEND | O_CLOEXEC, 0644);
```
- `O_APPEND` makes "seek to end and write" one atomic step. Many processes can append to one log file without overwriting each other (on a local file system).
- `O_EXCL` with `O_CREAT` is the safe way to create a lock file or a temporary file. It is atomic.

## 4. `read`
- Signature: `ssize_t read(int fd, void *buf, size_t count)`.
- The result is the number of bytes read, `0` at end of file, or `-1` on error.
- `read` may return fewer bytes than you ask for. This is a short read.
- A short read is normal for pipes, sockets and terminals. A regular file returns fewer bytes only near the end of the file.
- `0` means end of file. It does not mean error, and it does not mean "no data now".
- On a non-blocking descriptor, "no data now" is `-1` with `EAGAIN`.
- `read` does not add a `'\0'`. If you want a C string, add it yourself and keep room for it.
```c
char buf[4096];
ssize_t n = read(fd, buf, sizeof buf);
if (n == -1) {
    perror("read");
} else if (n == 0) {
    /* end of file */
}
```
- Never use `size_t` for the result. A `size_t` cannot hold `-1`. Use `ssize_t`.

## 5. `EINTR`: interrupted system calls
- If a signal handler runs while a call blocks, the call can return `-1` with `errno == EINTR`.
- Nothing is wrong. You must call it again.
- This happens only for handlers that were installed without `SA_RESTART`. For some calls it happens even with `SA_RESTART`.
- A library must not assume which one.
- Write one small function and use it everywhere.
```c
ssize_t fd_read_retry(int fd, void *buf, size_t count)
{
    ssize_t n;
    do {
        n = read(fd, buf, count);
    } while (n == -1 && errno == EINTR);
    return n;
}
```
- Do not retry `close` on `EINTR` on Linux. The descriptor is already released.
- A second `close` can close a descriptor that another thread just opened.
- If your program has no signal handlers, `EINTR` still appears in one case. A debugger or a stop signal (`SIGSTOP`, then `SIGCONT`) can interrupt a call.

## 6. `write` and short writes
- Signature: `ssize_t write(int fd, const void *buf, size_t count)`. The result is the number of bytes written or `-1`.
- `write` can write fewer bytes than you ask for.
- Reasons: a pipe or socket has no more room, a signal arrives after some bytes, the disk is full, or a resource limit is hit.
- A correct program loops until all bytes are written. Advance the pointer and reduce the count.
```c
ssize_t fd_write_all(int fd, const void *buf, size_t count)
{
    const char *p = buf;
    size_t remaining = count;
    while (remaining > 0) {
        ssize_t n = write(fd, p, remaining);
        if (n == -1) {
            if (errno == EINTR) {
                continue;
            }
            return -1;
        }
        p += n;
        remaining -= (size_t)n;
    }
    return (ssize_t)count;
}
```
- A `write` of `0` bytes with `count > 0` should not happen for a regular file. If it does, a loop can spin forever. Treat it as an error in production code.
- On a blocking pipe, a `write` of up to `PIPE_BUF` bytes (4096 on Linux) is atomic. The bytes of two writers are not mixed.
- A larger write can be split, and then the bytes can be mixed.

## 7. Errors on `write`: `EPIPE` and `SIGPIPE`
- If you write to a pipe or socket whose reader has closed, the kernel sends `SIGPIPE` to your process.
- The default action kills the process, silently.
- If `SIGPIPE` is ignored or blocked, `write` fails with `EPIPE` instead.
- A command-line filter such as `tee` should do one of two things. It can die from `SIGPIPE` (the shell shows exit status 141). Or it can ignore the signal and handle `EPIPE`.
- A server must ignore `SIGPIPE`. Otherwise, one closed client kills the server.
```c
#include <signal.h>
signal(SIGPIPE, SIG_IGN);    /* then check write() for -1 and EPIPE */
```
- Other common write errors are `ENOSPC` (disk full), `EDQUOT` (quota), `EBADF` (not open for writing), `EFBIG`, and `EIO`.
- Always check the result of `close` on a file you wrote. On network file systems, the last error can appear only at `close`.

## 8. `lseek`, `pread` and `pwrite`
- `off_t lseek(int fd, off_t offset, int whence)` moves the offset.
- `whence` is `SEEK_SET`, `SEEK_CUR` or `SEEK_END`. The call returns the new offset.
- A pipe is not seekable. You get `ESPIPE`.
- `pread(fd, buf, n, offset)` and `pwrite` read and write at a given offset. They do not change the shared offset.
- They are safe when several threads use one descriptor.
```c
off_t size = lseek(fd, 0, SEEK_END);       /* file size, offset now at the end */
lseek(fd, 0, SEEK_SET);                    /* back to the start */
char head[16];
ssize_t n = pread(fd, head, sizeof head, 0);   /* first 16 bytes, offset not moved */
```
- Seeking past the end and writing makes a sparse file. A sparse file has a hole that reads as zeros.

## 9. `dup`, `dup2` and `dup3`
- `int dup(int fd)` returns a new descriptor. It is the lowest free number, and it points to the same open file description.
- `int dup2(int oldfd, int newfd)` makes `newfd` point to the same open file description as `oldfd`.
- If `newfd` is open, `dup2` closes it first, in one atomic step.
- If `oldfd == newfd`, nothing happens and `dup2` returns `newfd`.
- `int dup3(int oldfd, int newfd, int flags)` is like `dup2`. It can set `O_CLOEXEC` on the new descriptor.
- It fails with `EINVAL` if `oldfd == newfd`.
- `dup` and `dup2` clear the close-on-exec flag of the new descriptor. That is why a `dup2` to `STDOUT_FILENO` survives `exec`.
- `fcntl(fd, F_DUPFD_CLOEXEC, min)` returns the lowest free descriptor that is `>= min`, with close-on-exec set.

## 10. Redirection: how a shell does `cmd > file`
- A redirection is not magic. The shell opens the file, and it uses `dup2` to put the file on descriptor 1.
- Then the shell closes the extra descriptor and runs the command. The command does not know about the change.
```c
int file = open("out.txt", O_WRONLY | O_CREAT | O_TRUNC, 0644);
dup2(file, STDOUT_FILENO);   /* descriptor 1 now points to out.txt */
close(file);                 /* the extra number is not needed */
execlp("ls", "ls", (char *)nullptr);
```
- To redirect and later go back, save the old target first.
- Save it with `saved = fcntl(1, F_DUPFD_CLOEXEC, 3)`. Then redirect and do the work. Then run `dup2(saved, 1)` and `close(saved)`.
- Flush the stdio buffer before you change the descriptor under it. Otherwise, buffered text goes to the wrong file. Call `fflush(stdout)` before and after.
- Order matters. `cmd > out 2>&1` sends both to `out`.
- `cmd 2>&1 > out` sends errors to the old standard output.
- The shell processes redirections from left to right with `dup2`.

## 11. Close-on-exec and leaked descriptors
- `exec` keeps all open descriptors, unless they have `FD_CLOEXEC`.
- A leaked descriptor in a child can keep a pipe open. The reader then never sees end of file.
- A leaked descriptor can also keep a file or a socket open after you "closed" it.
- Set `O_CLOEXEC` at `open`, `pipe2(fds, O_CLOEXEC)`, `socket(..., SOCK_CLOEXEC, ...)`, `F_DUPFD_CLOEXEC`, and `dup3(..., O_CLOEXEC)`.
- `fork` copies the table. Both processes must close the ends they do not use.
- Count open descriptors in a test. This catches leaks early.
```c
#include <dirent.h>
int count_open_fds(void)
{
    DIR *dir = opendir("/proc/self/fd");
    int count = 0;
    while (readdir(dir) != nullptr) {
        count++;
    }
    closedir(dir);
    return count;
}
```
- The count includes `.` and `..`, and the descriptor of `opendir` itself. Compare two counts, not the absolute number.
- Limits: `ulimit -n` shows the soft limit (often 1024).
- When you reach the limit, `open` fails with `EMFILE`. The system-wide limit gives `ENFILE`.

## 12. Non-blocking mode with `fcntl`
- `fcntl(fd, F_GETFL)` returns the status flags.
- `fcntl(fd, F_SETFL, flags | O_NONBLOCK)` sets non-blocking mode.
- In non-blocking mode, `read` and `write` do not wait. They fail with `EAGAIN` (or `EWOULDBLOCK`, the same value on Linux) if they would have to wait.
- Do not call `F_SETFL` with only `O_NONBLOCK`. You would drop the other flags.
- Read the flags, change one bit, and write them back.
```c
int flags = fcntl(fd, F_GETFL);
if (flags == -1 || fcntl(fd, F_SETFL, flags | O_NONBLOCK) == -1) {
    perror("fcntl");
}
```
- `O_NONBLOCK` is a flag of the open file description. A `dup` or a `fork` shares it.
- Setting it on your end of a pipe also sets it for the other process that shares the description.

## 13. Descriptors and `FILE *` streams
- A `FILE *` (from `fopen`) is a buffer around a descriptor. `fileno(fp)` gives the descriptor.
- `fdopen(fd, "w")` makes a stream from a descriptor.
- Mixing both on one file is a common bug. The stream has bytes in its buffer that the descriptor does not see. Flush with `fflush` before you use the descriptor directly.
- `printf` to a pipe or file is fully buffered. The text appears when the buffer is full, at `fflush`, or at normal exit.
- After `fork`, both processes can write the same buffer twice. Call `fflush(nullptr)` before `fork`.
- Use descriptors when you need exact control: pipes, sockets, `dup2`, `O_NONBLOCK`, `poll`.
- Use streams for simple text and when you want buffering.
- `close(fd)` does not flush a stream. `fclose(fp)` flushes and closes the descriptor. Never call both on the same descriptor.

## 14. Copying one input to many outputs (`tee`)
- The loop reads a block, writes the whole block to each output, and repeats until `read` returns `0`.
- Use one buffer of 4096 or more bytes. Use `fd_read_retry` and `fd_write_all`.
- Standard output is also an output. `tee` writes to it first, then to each file.
- Decide what to do when one output fails. A simple rule: stop and report the error with `-1`.
- The real `tee` continues with the other files.
```c
int tee_copy(int in_fd, const int out_fds[], size_t out_count)
{
    char buffer[4096];
    for (;;) {
        ssize_t n = fd_read_retry(in_fd, buffer, sizeof buffer);
        if (n == -1) {
            return -1;
        }
        if (n == 0) {
            return 0;
        }
        for (size_t i = 0; i < out_count; i++) {
            if (fd_write_all(out_fds[i], buffer, (size_t)n) == -1) {
                return -1;
            }
        }
    }
}
```

## 15. Durability: `fsync`
- `write` returns when the kernel has the data in memory, not on disk. After a power loss, the data can be lost.
- `fsync(fd)` waits until the data and the metadata are on the device.
- `fdatasync(fd)` skips metadata that is not needed to read the data back.
- To replace a file safely, follow these steps. Write a temporary file in the same directory. Then `fsync` it. Then `rename` it over the old name. Then `fsync` the directory.
- `fsync` is slow. Use it only where loss is not acceptable.

## 16. Tools
- `strace -e trace=openat,read,write,dup2,close ./tee out.txt` shows each call (if `strace` is installed).
- `lsof -p <pid>` lists the open files of a process. `ls -l /proc/<pid>/fd` does the same.
- `cat /proc/<pid>/fdinfo/3` shows the offset and the flags of descriptor 3.
- `valgrind --track-fds=yes ./program` reports descriptors that are still open at exit.

## Coming from another language
- Python: `os.read`, `os.write`, `os.dup2`. A Python file object (`open()`) is like a `FILE *` with extra layers. `os.write` also returns the bytes written, and it can be short.
- Java: `FileInputStream` and `FileOutputStream` hide the loop. `FileChannel.write` can write fewer bytes, as in C.
- JavaScript (Node.js): `fs.readSync(fd, ...)` and `fs.writeSync(fd, ...)` use the same integer descriptors.

## Project tasks
1. `fd_read_retry` and `fd_write_all` (`TODO(1)`). Goal: `read` that retries on `EINTR`, and `write` that writes all bytes. Hints: use a `do`/`while` loop for `read`. For `write`, advance a `const char *` and reduce `remaining`. Tests: basic read and write, a `read` interrupted by a `SIGALRM` timer, a 300000-byte write into a small pipe with a slow reader, and a write to a closed pipe (`-1` with `EPIPE`).
2. `tee_copy` (`TODO(2)`). Goal: copy `in_fd` to every output until end of file. Hints: 4096-byte buffer, use the two functions from task 1, return `0` at end of file and `-1` on error. Tests: copy to two files; a large input from a file; an invalid input descriptor (`-1`); an invalid output descriptor (error only when data arrives).
3. `redirect_fd` and `restore_fd` (`TODO(3)`). Goal: make a descriptor point to a file and put it back. Hints: follow the four steps in the comment. Use `F_DUPFD_CLOEXEC` with minimum `3`. Keep the first `errno`, and close what you opened on every error path. Tests: redirect, write, restore (also with `O_APPEND`); a failing `open` (`ENOENT`) and a bad target descriptor (`EBADF`) change nothing; no descriptor leaks.
4. Explore (no `TODO`). Run `echo hello | strace -f ./tee out.txt` if you have `strace`. Run `./tee /nonexistent/file < /dev/null` and read the message. Run `yes | ./tee out.txt | head -1` and look at the exit status with `echo ${PIPESTATUS[@]}`.

## Run the tests
```bash
cd solution
make test      # expect: 254 passed, 0 failed
make asan      # expect: 254 passed, 0 failed
```
In `project/`, the tests fail until you finish the tasks (`225 passed, 29 failed`).

## Common mistakes
- You assume `write` writes everything. It does not. Loop.
- You assume `read` fills the buffer. It does not. Use the returned count.
- You treat `EINTR` as a real error and stop.
- You forget to close the extra descriptor after `dup2`, and the file stays open until exit.
- You forget `O_CLOEXEC`, and a child process keeps your file or pipe open.
- You call `dup2(saved, 1)` but forget to flush `stdout` first, and text goes to the wrong file.
- You use `fgets` and `read` on the same file and lose data in the stream buffer.
- You do not check the result of `close`.

## Going further
- Add a `-i` option to `tee` that ignores `SIGINT`, like the real `tee`.
- Write `fd_copy_all(in, out)` with `sendfile` or `copy_file_range`. Compare the speed with the read-write loop.
- Write `with_stdout_to_file(path, fn)` that runs a function while standard output goes to a file. Then it restores standard output.
- Make `tee_copy` continue with the other outputs when one fails. Report the first error at the end.

## Verification status
Run on 2026-12-15 with GCC 14.2.0, Clang 19.1.7, glibc 2.41, Linux 6.12 (Debian 13):
- `cd solution && make test`: `254 passed, 0 failed`. No warnings with `-std=c23 -Wall -Wextra -Wpedantic`.
- `cd solution && make asan`: `254 passed, 0 failed`. No sanitizer report.
- `cd project && make test`: builds with no warnings. The tests fail as designed (`225 passed, 29 failed`).
- `clang -std=c23 -Wall -Wextra -Wpedantic -c` on the solution sources: no warnings.
- `diff -r solution/tests project/tests`: identical.
- Open problem: `valgrind ./test_fdio` on the solution reports one failed check (`tests/test_fdio.c:153`, the child of the large-write test). The same test passes without valgrind and under AddressSanitizer. The cause is not found.
- NOT RUN: macOS or BSD, a non-glibc C library (musl), network file systems, `strace` output (the tool is not installed on the test machine).
- NOT CHECKED against a source: the statement that `close` must not be retried on `EINTR` for every Unix (it is true for Linux), the `PIPE_BUF` value on other systems.

## Sources
Sources listed, not re-read for this module. Facts in the theory come from my own knowledge and from the behavior of the tests on glibc 2.41 and Linux 6.12.
- https://man7.org/linux/man-pages/man2/open.2.html (listed, not re-read: flags, `O_CLOEXEC`, `O_EXCL`, `O_APPEND`; section 3)
- https://man7.org/linux/man-pages/man2/read.2.html (listed, not re-read: short reads, `EINTR`, `EAGAIN`; sections 4 and 5)
- https://man7.org/linux/man-pages/man2/write.2.html (listed, not re-read: short writes, `EPIPE`, `PIPE_BUF` atomicity; sections 6 and 7)
- https://man7.org/linux/man-pages/man2/dup.2.html (listed, not re-read: `dup`, `dup2`, `dup3`; section 9)
- https://man7.org/linux/man-pages/man2/fcntl.2.html (listed, not re-read: `F_DUPFD_CLOEXEC`, `F_GETFL`, `F_SETFL`; sections 9 and 12)
- https://man7.org/linux/man-pages/man2/close.2.html (listed, not re-read: the `EINTR` note on `close`; section 5)
- https://man7.org/linux/man-pages/man7/signal.7.html (listed, not re-read: `SA_RESTART` and interrupted calls; section 5)
- https://man7.org/linux/man-pages/man7/pipe.7.html (listed, not re-read: `SIGPIPE`, `PIPE_BUF`; section 7)
- https://man7.org/linux/man-pages/man2/fsync.2.html (listed, not re-read: section 15)
- https://pubs.opengroup.org/onlinepubs/9699919799/ (listed, not re-read: POSIX.1-2008)
- https://en.cppreference.com/w/c/23 (listed, not re-read: C23 `nullptr`, `[[nodiscard]]`)

Content without a source is the author's own design. The `fdio` API, the `tee` tool, and the test set are the author's own design.
