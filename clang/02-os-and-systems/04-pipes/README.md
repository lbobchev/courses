# Pipes on Linux and POSIX: pipe, fork, dup2 and pipelines
> **Level:** Intermediate · **Time:** 5-7 hours · **Tested with:** ISO C23 with POSIX.1-2008 and Linux extensions (`F_GETPIPE_SZ`); GCC 14.2.0, Clang 19.1.7, glibc 2.41, Linux 6.12

## What you will build
You build a library (`pipeutil`) and a tool (`pipes`).

The library does these things:
- It runs a command and captures its output through a pipe.
- It runs a pipeline `left | right` like a shell.
- It sends a message to a child process and reads the answer through two pipes.
- It measures the capacity of a pipe.
- It shows the `EPIPE` error.

The tests check exit statuses, large outputs, missing programs, leaked descriptors and zombie processes.

## What you will learn
- Create a pipe and explain which end reads and which end writes.
- Explain end of file on a pipe, and why a forgotten write end hangs a program.
- Connect the standard output of one process to the standard input of another with `dup2`.
- Build a two-command pipeline and wait for both commands.
- Use two pipes for two-way communication and avoid a deadlock.
- Explain `SIGPIPE`, `EPIPE`, the pipe capacity and non-blocking mode.
- Choose between `pipe`, a named pipe (FIFO), `popen` and a socket pair.

## Before you start
### Prerequisites (skills)
- You can write C functions with pointers, arrays and strings, and check return values and `errno`.
- You can use a Unix shell, including `|`, `>` and `echo $?`.
- You can write `fork`, `execvp` and `waitpid` code.
- Recap: `fork` makes a copy of the process. The child gets a copy of the descriptor table. `execvp` replaces the program. `waitpid` waits for a child and gives its status.
- You know file descriptors.
- Recap: a descriptor is a small integer. `read(fd, ...)` and `write(fd, ...)` can transfer fewer bytes than you ask for. `dup2(old, new)` makes `new` point to the same open file as `old`.

### Setup
1. Check that you have GCC 13 or newer (or Clang 18), GNU Make, and a Linux system. The tests use the commands `echo`, `printf`, `sort`, `seq`, `wc`, `head`, `tr`, `rev`, `cat` and `sh`.
2. Go to the project folder and build the tool:
```bash
cd project            # or: cd solution
make                  # builds ./pipes
```
3. Run the tests and the other checks:
```bash
make test             # builds and runs tests/test_pipes.c
make asan             # tests with AddressSanitizer + UBSan
make clean
```
4. Try the tool:
```bash
./pipes ping hello                              # Parent received: HELLO
./pipes run echo hi                             # hi
./pipes pipe seq 1 5 '|' tail -n 2              # 4 and 5
```

## 1. What a pipe is
- A pipe is a buffer in the kernel with two ends.
- You write bytes at one end and read them at the other end, in the same order (first in, first out).
- `pipe(fds)` makes the pipe and puts two descriptors in the array. `fds[0]` is the read end. `fds[1]` is the write end.
- A way to remember: `0` is like standard input, and `1` is like standard output.
```c
#include <unistd.h>

int fds[2];
if (pipe(fds) == -1) {
    perror("pipe");
    return 1;
}
write(fds[1], "hi", 2);
char buf[8];
ssize_t n = read(fds[0], buf, sizeof buf);   /* n == 2 */
```
- A pipe has no name and no file. It exists while some process holds a descriptor for it.
- In `ls -l /proc/self/fd` you see `pipe:[inode]`.
- The default capacity on Linux is 65536 bytes (16 pages). Other systems differ. For example, macOS starts with 16384.
- A pipe in one process is useless. It becomes useful after `fork`, because the child has a copy of both descriptors.

## 2. The rules of reading and writing
- `read` on an empty pipe blocks until data arrives.
- `read` returns `0` (end of file) only when the buffer is empty and every write end is closed, in all processes.
- `read` returns what is there, up to your count. It does not wait to fill your buffer.
- Two writes of 5 bytes can come back as one read of 10 bytes, or as three reads.
- `write` on a full pipe blocks until a reader makes room.
- `write` to a pipe with no read end open fails with `EPIPE`. The kernel also sends `SIGPIPE` to the writer. The default action of `SIGPIPE` ends the process.
- A `write` of at most `PIPE_BUF` bytes (4096 on Linux) is atomic. Its bytes are never mixed with bytes of another writer. A bigger write can be split.
- Write end closed and no more data: the reader gets end of file.
- Read end closed: the writer gets `EPIPE`.
- This is the whole protocol for "I am done".

## 3. A pipe is a stream of bytes
- A pipe keeps no boundaries between writes. If your messages must stay separate, you need a rule (a framing):
  - end of file means "message ends" (one message per pipe, as in this module),
  - a delimiter such as `'\n'`,
  - a length in front of the data, for example 4 bytes in network order and then the data.
- For many small messages with kept boundaries, use a packet pipe (`pipe2(fds, O_DIRECT)` on Linux 3.4 and newer). Or use a `socketpair(AF_UNIX, SOCK_SEQPACKET, ...)`.
```c
int sv[2];
socketpair(AF_UNIX, SOCK_STREAM, 0, sv);   /* one pair, both ends read AND write */
```

## 4. Pipe and `fork`: close the ends you do not use
- After `fork`, parent and child both hold both ends.
- Each side must close the ends it does not use. This is not tidy style. It is needed for the end-of-file rule.
- If the reader keeps a copy of the write end, it never sees end of file. One write end is still open (its own). The program waits forever.
- If the writer keeps a copy of the read end, it never gets `EPIPE` when the real reader dies.
```c
int fds[2];
pipe(fds);
pid_t pid = fork();
if (pid == 0) {                 /* child: reader */
    close(fds[1]);
    char buf[64];
    ssize_t n;
    while ((n = read(fds[0], buf, sizeof buf)) > 0) {
        write(STDOUT_FILENO, buf, (size_t)n);
    }
    close(fds[0]);
    _exit(0);
}
close(fds[0]);                  /* parent: writer */
write(fds[1], "hello\n", 6);
close(fds[1]);                  /* end of file for the child */
waitpid(pid, nullptr, 0);
```
- In a child that did not call `exec`, finish with `_exit`, not `exit`.
- `exit` flushes the stdio buffers that the child copied, and the text appears twice.

## 5. A message with an answer: two pipes
- A pipe goes one way. For a question and an answer, use two pipes: `to_child` and `to_parent`.
- Each process closes two of the four descriptors.
- The parent keeps `to_child[1]` (write) and `to_parent[0]` (read). The child keeps `to_child[0]` and `to_parent[1]`.
- The parent must close `to_child[1]` after it sent the message. This is the end of file that tells the child "the message is complete".
- Without it, the child waits for more data, the parent waits for the answer, and nobody moves. This is a deadlock.
- The child in this module reads until end of file. It changes the letters to upper case, writes the answer, and exits. The parent reads until end of file, and then waits for the child.
```c
close(to_child[0]);
close(to_parent[1]);
write_all(to_child[1], message, len);
close(to_child[1]);               /* signal: no more data */
read_all(to_parent[0], reply, ...);
close(to_parent[0]);
waitpid(pid, &status, 0);
```

## 6. Deadlock by full pipes
- Two processes can block each other.
- Example: the parent writes 1 MB into the child, and the child writes its answer back as it reads.
- The child's output pipe fills up (64 KB) because the parent does not read yet. The child blocks in `write`, so it stops reading.
- The parent blocks in `write` too. Both wait forever.
- Solutions:
  - Read and write at the same time with `poll` or `select` and non-blocking descriptors.
  - Use one thread for each direction.
  - Write the input to a temporary file.
- The same problem appears when you read the standard output and standard error of a child through two pipes. If you read all of one before you read the other, the child can block on the other. Use `poll`.
- This module avoids the problem. The message is at most 255 bytes, much less than the pipe capacity.

## 7. Redirect a child with `dup2`
- To make a program write into a pipe, connect descriptor `1` to the write end before `exec`. The program does not know.
```c
pid_t pid = fork();
if (pid == 0) {
    dup2(fds[1], STDOUT_FILENO);   /* stdout -> pipe */
    close(fds[0]);                 /* close all the pipe descriptors that you do not need */
    close(fds[1]);
    execvp(argv[0], argv);
    _exit(127);                    /* only if exec failed */
}
close(fds[1]);                     /* parent: reader only */
```
- After `dup2`, the original `fds[1]` is a second descriptor for the same pipe. Close it. Close the other pipe descriptors too.
- A forgotten write end in the child, or in the program that you start, keeps the pipe open. The reader then does not see end of file.
- `_exit(127)` is the shell convention for "command not found". The parent sees exit status 127.
- A `fork` plus `exec` design cannot tell "program missing" from "program returned 127". For exact error reports, use a close-on-exec pipe or `posix_spawn`.

## 8. Read everything a child writes
- Read until end of file. Retry on `EINTR`. Do not stop at the first short read.
- If the output can be bigger than your buffer, keep reading and throw away the rest.
- If you stop reading, the child blocks in `write` when the pipe is full, and `waitpid` never returns.
- Wait for the child after you read. If you wait first, a child with large output blocks forever, because nobody reads.
```c
int pp_read_all(int fd, char *buf, size_t size, size_t *len)
{
    size_t total = 0;
    size_t stored = 0;
    char chunk[4096];
    for (;;) {
        ssize_t n = read(fd, chunk, sizeof chunk);
        if (n == -1) {
            if (errno == EINTR) {
                continue;
            }
            return -1;
        }
        if (n == 0) {
            break;
        }
        total += (size_t)n;
        if (size > 0 && stored < size - 1) {
            size_t room = size - 1 - stored;
            size_t take = (size_t)n < room ? (size_t)n : room;
            memcpy(buf + stored, chunk, take);
            stored += take;
        }
    }
    if (size > 0) {
        buf[stored] = '\0';
    }
    *len = total;
    return 0;
}
```

## 9. A pipeline `left | right`
- A shell runs both commands at the same time. A pipe connects them. The parent shell closes its own copies of the pipe.
- Steps for `left | right` with output captured from `right`:
  1. Make pipe A (between the commands) and pipe B (from `right` to the parent).
  2. Fork `left`: `dup2(A[1], 1)`, close all four descriptors, `exec`.
  3. Fork `right`: `dup2(A[0], 0)`, `dup2(B[1], 1)`, close all four descriptors, `exec`.
  4. In the parent, close `A[0]`, `A[1]` and `B[1]` at once. Keep `B[0]`.
  5. Read `B[0]` until end of file. Close it.
  6. Wait for both children.
- If the parent forgets to close `A[1]`, then `right` never sees end of file, and the whole pipeline hangs. This is the most common pipe bug.
- A shell reports the status of the last command.
- `bash` can also show all statuses with `${PIPESTATUS[@]}`.
- With `set -o pipefail`, the pipeline fails if any command fails.

## 10. `SIGPIPE` in a pipeline
- In `seq 1 1000000 | head -n 1`, `head` ends after one line and closes the read end.
- `seq` writes again and gets `SIGPIPE`. `seq` ends by the signal. This is normal and good. It stops the work that nobody needs.
- A shell shows exit status `141` (`128 + 13`) for a command that `SIGPIPE` ended.
- In the test of this module, the left command is killed by `SIGPIPE`. The library reports it in `left_status` with `WIFSIGNALED` and `WTERMSIG(status) == SIGPIPE`.
- The result of the function is still `0`. The pipeline worked as designed.
- A server that must not die from a broken connection ignores the signal and checks `EPIPE`:
```c
signal(SIGPIPE, SIG_IGN);
if (write(fd, data, len) == -1 && errno == EPIPE) {
    /* the reader has gone */
}
```
- A test that uses `SIGPIPE` must not ignore it in the whole test program. Start with the default action.

## 11. Capacity, non-blocking mode and flags
- Linux gives each pipe 65536 bytes by default.
- `fcntl(fd, F_GETPIPE_SZ)` returns the size. `fcntl(fd, F_SETPIPE_SZ, bytes)` changes it.
- The limit for normal users is in `/proc/sys/fs/pipe-max-size` (1 MB by default).
- A user who makes many pipes can get smaller pipes (4096 bytes).
- Non-blocking mode: `fcntl(fd, F_SETFL, fcntl(fd, F_GETFL) | O_NONBLOCK)`. Then `write` on a full pipe and `read` on an empty pipe fail with `EAGAIN`, and they do not wait.
- To measure the capacity, set the write end to non-blocking. Write one byte at a time until `EAGAIN`, and count the bytes. One-byte writes into the same page join together, so the count equals the capacity.
```c
size_t count = 0;
for (;;) {
    ssize_t n = write(fds[1], "x", 1);
    if (n == 1) {
        count++;
    } else if (n == -1 && errno == EAGAIN) {
        break;
    } else if (n == -1 && errno == EINTR) {
        continue;
    } else {
        return -1;
    }
}
```
- `pipe2(fds, O_CLOEXEC | O_NONBLOCK)` sets flags at creation. `O_CLOEXEC` closes the descriptors on `exec`. This avoids leaks into programs that you start.

## 12. `poll`: wait for several descriptors
- `poll` waits until one of many descriptors is ready.
- Use it to read two pipes (output and errors of a child) without a deadlock.
```c
#include <poll.h>

struct pollfd fds[2] = {{.fd = out_fd, .events = POLLIN}, {.fd = err_fd, .events = POLLIN}};
int open_count = 2;
while (open_count > 0) {
    if (poll(fds, 2, -1) == -1) {
        if (errno == EINTR) {
            continue;
        }
        break;
    }
    for (int i = 0; i < 2; i++) {
        if (fds[i].fd >= 0 && (fds[i].revents & (POLLIN | POLLHUP))) {
            char buf[4096];
            ssize_t n = read(fds[i].fd, buf, sizeof buf);
            if (n <= 0) {
                close(fds[i].fd);
                fds[i].fd = -1;      /* poll ignores negative descriptors */
                open_count--;
            }
        }
    }
}
```
- `POLLHUP` means that the other side closed. There can still be data in the buffer, so read until `read` returns `0`.

## 13. Named pipes (FIFO)
- A named pipe is a pipe with a name in the file system. Unrelated processes can use it.
- Make it with `mkfifo("path", 0600)` or the shell command `mkfifo path`.
- `open` for reading blocks until a writer opens, and the other way round.
- With `O_NONBLOCK`, a read-only `open` succeeds at once. A write-only `open` fails with `ENXIO` if no reader exists.
- Remove it with `unlink` when you are done. It is a file in the file system, and it stays after the programs end.
- Everything else (end of file, `EPIPE`, `PIPE_BUF`) works as for an unnamed pipe.
```c
mkfifo("/tmp/mypipe", 0600);
int fd = open("/tmp/mypipe", O_RDONLY);    /* blocks until a writer opens */
```

## 14. `popen` and `system`
- `FILE *fp = popen("sort", "w")` starts a shell, runs the command, and gives you a stream.
- The stream is either to its standard input (mode `"w"`) or from its standard output (mode `"r"`).
- Close with `pclose(fp)`, which waits and returns the status.
- `popen` is short, but it starts a shell (`sh -c`). A command string that contains user input can run other commands. This is command injection.
- The one-way limit also applies. You cannot read and write.
- Prefer `fork`, `exec` and pipes, or `posix_spawn`, when the arguments come from outside.

## 15. Other ways to talk between processes
- `socketpair`: two connected sockets, both ends read and write. It is good for two-way talk with a child. It can keep message boundaries (`SOCK_SEQPACKET` and `SOCK_DGRAM`).
- Shared memory plus a lock or an event: fastest for large data.
- Files in a temporary directory: simple, but slow and open to races.
- Message queues (`mq_open`): messages with priority, kept by the kernel.
- Use a plain pipe for a simple one-way stream between related processes.

## 16. Check your program
- `ls -l /proc/PID/fd` shows `pipe:[...]` entries. Two processes with the same number share the pipe.
- A hung program: `cat /proc/PID/stack` (as root) or `strace -p PID` shows `read(3, ` or `write(4, `. Look at which end it waits on. Then find who else holds the other end.
- Test for leaks: count `/proc/self/fd` entries before and after many calls. The tests do this.
- Test for zombies: after your function returns, `waitpid(-1, nullptr, WNOHANG)` must fail with `ECHILD`.

## Coming from another language
- Python: `subprocess.run(cmd, capture_output=True)` does what `pp_capture` does. `subprocess.Popen(a, stdout=PIPE)` and `Popen(b, stdin=a.stdout)` is a pipeline. `os.pipe()` is the C `pipe`.
- Java: `ProcessBuilder.start()` and `Process.getInputStream()`; `ProcessBuilder.startPipeline`. Go: `exec.Cmd.StdoutPipe()` and `os.Pipe()`. Node.js: `child_process.spawn` with `stdio: 'pipe'`.
- All of these hide the closing of unused ends. In C, you do it yourself.

## Project tasks
1. `pp_read_all` (`TODO(1)`). Goal: read a descriptor to end of file into a buffer. Hints: retry on `EINTR`. Keep at most `size - 1` bytes and end with `'\0'`. Keep reading when the buffer is full. Store the total in `*len`. Tests: a short text, a buffer that is too small (`len` is the real size), an empty pipe, a bad descriptor (`EBADF`).
2. `pp_capture` (`TODO(2)`). Goal: run a command and capture its standard output. Hints: `pipe`, the given `spawn_child`, close the write end in the parent at once, `pp_read_all`, `close`, `wait_for`. Tests: `echo`, a command with exit status 3, no output, a missing command (status 127), a killed command, output only on standard error, 300000 bytes of output into a 100-byte buffer, 50 calls without leaked descriptors, no zombies.
3. `pp_pipeline` (`TODO(3)`). Goal: run `left | right` and capture the output of `right`. Hints: two pipes. Close every unused end in the parent before you read. Tests: `printf | sort`, `seq 1 50000 | wc -l`, `seq | head -n 1` (left killed by `SIGPIPE`), a missing right command, `echo | rev`, `echo | tr`, 30 calls without leaks, no zombies.
4. `pp_pingpong` (`TODO(4)`). Goal: send a message to a child through one pipe, and read the upper-case answer through another. Hints: close the write end after you send. The child reads to end of file. Use `_exit` in the child. Tests: `ping`, mixed text, an empty message, a message of 255 bytes, a message of 299 bytes (`EMSGSIZE`), a reply buffer that is too small, 30 calls without leaks, no zombies.
5. `pp_capacity` (`TODO(5)`). Goal: measure the capacity of a pipe. Hints: `O_NONBLOCK` on the write end, one byte per write, stop at `EAGAIN`. Tests: the result equals `fcntl(F_GETPIPE_SZ)` and is at least 4096.
6. `pp_write_closed` (`TODO(6)`). Goal: show `EPIPE`. Hints: close the read end, ignore `SIGPIPE` for the write, restore the old action. Tests: the result is `EPIPE`. The `SIGPIPE` action is the same after the call. A child that writes with the default action dies by `SIGPIPE`.
7. Explore (no `TODO`). Run `./pipes pipe yes '|' head -n 3` and read the exit status. Run `./pipes ping "$(head -c 300 /dev/zero | tr '\0' x)"` and read the error.

## Run the tests
```bash
cd solution
make test      # expect: 196 passed, 0 failed
make asan      # expect: 196 passed, 0 failed
```
In `project/`, the tests fail until you finish the tasks (`23 passed, 173 failed`). The test program stops by itself after 60 seconds (`alarm`). So a hang in your code does not block you forever.

## Common mistakes
- You forget to close the write end in the parent, and the reader never sees end of file.
- You forget to close the pipe descriptors in the child after `dup2`, and a second write end stays open.
- You call `waitpid` before you read the output, and a child with big output blocks forever.
- You read with one `read` call and assume you got the whole message.
- You use `exit` in a forked child and get buffered text twice.
- You read two pipes one after the other, and you deadlock when the child fills the second one.
- You store the result of `read` in a `size_t`, so `-1` becomes a huge number.
- You ignore `SIGPIPE` for the whole program without handling `EPIPE`.

## Going further
- Add `pp_capture_both(argv, out, err)` that reads standard output and standard error with `poll`.
- Add input: `pp_filter(argv, input, output)` that writes data to the child and reads the result at the same time. Use `poll` and non-blocking descriptors.
- Make a FIFO with `mkfifo`, and write two small programs, a writer and a reader, that use it.
- Build a pipeline of any length: `pp_pipeline_n(commands, count, ...)`.

## Verification status
Run on 2026-12-15 with GCC 14.2.0, Clang 19.1.7, glibc 2.41, Linux 6.12 (Debian 13):
- `cd solution && make test`: `196 passed, 0 failed`. No warnings with `-std=c23 -Wall -Wextra -Wpedantic`. Run 4 times: the same result each time.
- `cd solution && make asan`: `196 passed, 0 failed`. No sanitizer report.
- `valgrind -q --error-exitcode=9 ./test_pipes` on the solution: no report, exit code 0.
- `clang -std=c23 -Wall -Wextra -Wpedantic -c` on the solution sources: no warnings.
- `./pipes ping hello` printed `Parent received: HELLO`. `./pipes pipe seq 1 5 '|' tail -n 2` printed `4` and `5`.
- `cd project && make test`: builds with no warnings. Tests fail as designed (`23 passed, 173 failed`).
- `diff -r solution/tests project/tests`: identical.
- NOT RUN: macOS or BSD, a non-glibc C library (musl), `O_DIRECT` packet pipes, named pipes, `poll` code (described only). Tests when `pipe-user-pages-soft` makes the capacity smaller than 65536 (the test compares with `F_GETPIPE_SZ`, so it should still pass).
- NOT CHECKED against a source: the macOS pipe size, the `PIPE_BUF` value on other systems, the exact `/proc/sys/fs/pipe-max-size` default, the `ENXIO` rule for a FIFO opened for writing without a reader (listed in the man page, not re-read).

## Sources
Sources listed, not re-read for this module. Facts in the theory come from my own knowledge and from the behavior of the tests on glibc 2.41 and Linux 6.12.
- https://man7.org/linux/man-pages/man2/pipe.2.html (listed, not re-read: `pipe`, `pipe2`, `O_DIRECT`, `F_SETPIPE_SZ`; sections 1, 3 and 11)
- https://man7.org/linux/man-pages/man7/pipe.7.html (listed, not re-read: capacity, `PIPE_BUF`, `SIGPIPE`, end of file rules; sections 1, 2 and 10)
- https://man7.org/linux/man-pages/man2/dup.2.html (listed, not re-read: section 7)
- https://man7.org/linux/man-pages/man2/poll.2.html (listed, not re-read: section 12)
- https://man7.org/linux/man-pages/man3/mkfifo.3.html and https://man7.org/linux/man-pages/man7/fifo.7.html (listed, not re-read: section 13)
- https://man7.org/linux/man-pages/man3/popen.3.html (listed, not re-read: section 14)
- https://man7.org/linux/man-pages/man2/socketpair.2.html (listed, not re-read: section 15)
- https://man7.org/linux/man-pages/man2/fcntl.2.html (listed, not re-read: `F_GETPIPE_SZ`; section 11)
- https://pubs.opengroup.org/onlinepubs/9699919799/ (listed, not re-read: POSIX.1-2008)
- https://en.cppreference.com/w/c/23 (listed, not re-read: C23 `nullptr`, `[[nodiscard]]`)

Content without a source is the author's own design. The `pipeutil` API, the `pipes` tool, and the test set are the author's own design.
