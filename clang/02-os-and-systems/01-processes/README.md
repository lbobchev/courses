# Processes on Linux and POSIX: fork, exec, wait and posix_spawn
> **Level:** Intermediate · **Time:** 5-7 hours · **Tested with:** ISO C23 with POSIX.1-2008; GCC 14.2.0, Clang 19.1.7, glibc 2.41, Linux 6.12

## What you will build
You build a small process launcher library (`procs`) and a command-line tool (`processes`). The library starts a program in a child process in two ways. It uses `fork` plus `execvp`, and it uses `posix_spawnp`. It waits for the program and reports how it ended. The program ended either with a normal exit and a code, or with death by a signal.

The fork version reports the real reason when the program cannot start. For example, it reports `ENOENT`. It uses a pipe that closes on `exec`. Tests start real commands. They check that no zombie process stays behind.

## What you will learn
- Explain what `fork`, `exec` and `wait` do and what a child inherits.
- Start a program, wait for it, and decode its exit status and termination signal.
- Report an `exec` failure to the parent with a close-on-exec pipe.
- Explain zombies and orphans and prevent zombies.
- Use `posix_spawnp` and say when it is better than `fork`.
- Explain why a child that fails to exec must call `_exit` and not `exit`.
- Name the risks of `system()` and of `fork` in a threaded program.

## Before you start
### Prerequisites (skills)
- You can write C functions with pointers, strings and arrays of strings, and handle error return values and `errno`.
- You can use a Unix shell: run a command, read its exit status with `echo $?`, use `ps`.
- You can compile with `gcc -std=c23 -Wall -Wextra -Wpedantic` and read a Makefile.
- Recap: a process is a running program. It has its own memory, its own table of open files (file descriptors, small integers where 0 is standard input, 1 is standard output and 2 is standard error), and a process ID (PID). A C function that fails often returns `-1` and sets the global `errno` to a code. `strerror(errno)` gives the text.

### Setup
1. Check that you have GCC 13 or newer (or Clang 18), GNU Make, and a Linux or other POSIX system.
2. Go to the project folder and build the tool:
```bash
cd project            # or: cd solution
make                  # builds ./processes
```
3. Run the tests and the other checks:
```bash
make test             # builds and runs tests/test_procs.c
make asan             # tests with AddressSanitizer + UBSan
make clean
```
4. Try the tool:
```bash
./processes sh -c 'exit 3'      # Child exited with status 3
./processes --spawn sleep 0.1   # use posix_spawnp
```

## 1. What a process is
- A process is a program in execution. It has a PID (`getpid()`) and a parent PID (`getppid()`).
- A process has an address space (code, data, heap, stack). It has a table of open file descriptors, a current directory, and an environment (variables such as `PATH`).
- A process also has signal dispositions and resource limits.
- The kernel keeps a process table. Every process except the first (PID 1, `init` or `systemd`) has a parent.
- A process can create other processes. This builds a tree (`pstree`, `ps -ef --forest`).
- Look at a process: `cat /proc/PID/status`, `ls -l /proc/PID/fd`, `cat /proc/PID/maps`.

## 2. `fork`
```c
pid_t pid = fork();
if (pid == -1) {
    perror("fork");              /* no child was made */
} else if (pid == 0) {
    /* child: runs here, with a copy of the parent */
} else {
    /* parent: pid is the child's PID */
}
```
- `fork` makes a copy of the calling process.
- The call returns twice. It returns `0` in the child and the child's PID in the parent.
- On failure, it returns `-1` and sets `errno`. Examples are `EAGAIN` (limit reached) and `ENOMEM`.
- The child gets a copy of the address space. The pages are shared until one side writes (copy-on-write).
- The child also gets the same open file descriptors. They point to the same open file descriptions, so the file offset is shared.
- The child gets the same environment, the same signal handlers, and the same current directory.
- The child does not inherit the PID, pending signals, timers, or file locks.
- In a multi-threaded program, the child does not inherit any thread except the one that called `fork`.
- Each process has its own copy of every variable. A change in the child does not change the parent.
- Output buffering trap: the stdio buffer is copied too. If `printf("hello")` stays in the buffer (no newline, output to a pipe) and you fork, both processes print `hello` later. Call `fflush(nullptr)` before `fork`.
- A fork of a large process is cheap because of copy-on-write. The page tables are still copied. For a huge parent, `posix_spawn` or `vfork` is faster.
- A fork bomb makes processes without limit. Limits: `ulimit -u`, `RLIMIT_NPROC`.

## 3. The `exec` family
```c
execl("/bin/ls", "ls", "-l", (char *)nullptr);
execlp("ls", "ls", "-l", (char *)nullptr);
char *args[] = {"ls", "-l", nullptr};
execv("/bin/ls", args);
execvp("ls", args);               /* searches PATH */
execve("/bin/ls", args, environ); /* sets the environment */
```
- `exec` replaces the program in the current process with a new one. The PID stays. The old code, heap and stack are gone.
- On success, `exec` does not return.
- Names: `l` = arguments as a list ending with a null pointer, `v` = arguments as a vector (array), `p` = search `PATH`, `e` = pass the environment.
- `argv[0]` is the name the program sees for itself. By convention it is the command name.
- The array must end with a null pointer. Cast the last `nullptr` in a variadic call: `(char *)nullptr`.
- If `exec` returns, it failed. Possible errors are `ENOENT` (no such file), `EACCES` (not executable, or a directory in the path denies search), `ENOEXEC` (not a valid executable format), and `E2BIG`. Print an error and call `_exit`.
- File descriptors stay open across `exec` unless they have the close-on-exec flag (`FD_CLOEXEC`, or `O_CLOEXEC` at `open`).
- Set the flag on descriptors the new program must not see. This avoids leaking a descriptor into a child.
- `execvp` on a file without a `#!` line that is not a binary tries `/bin/sh` (a glibc behavior).

## 4. `exit`, `_exit` and what the child should call
- `exit(status)` runs the functions registered with `atexit`. It flushes and closes all stdio streams, then ends the process.
- `_exit(status)` ends the process at once, with no cleanup.
- Only the low 8 bits of the status reach the parent (0 to 255).
- In a child that was made by `fork` and has not called `exec` yet, use `_exit`.
- If you use `exit`, the child flushes the stdio buffers it inherited from the parent. The parent's pending output then appears two times.
- The `atexit` handlers of the parent would also run in the child.
- Convention for the shell: `127` means "command not found", `126` means "found but not executable", `128 + n` means "killed by signal n".
- Only the shell makes the last one. The true exit status of a killed process is the signal, not a number.
- `main` returning `r` is the same as `exit(r)`.

## 5. `wait` and `waitpid`
```c
int status;
pid_t r = waitpid(pid, &status, 0);
if (r == -1) { /* error: ECHILD (no such child), EINTR (a signal interrupted) */ }
```
- `wait(&status)` waits for any child.
- `waitpid(pid, &status, options)` waits for a given child (`pid > 0`), any child (`-1`), or any child of a process group.
- Options: `WNOHANG` (return 0 at once if the child has not changed state), `WUNTRACED` (also report stopped children), `WCONTINUED`.
- `status` is a bit field. Decode it with macros. Never compare it with a number.

| Macro | Meaning |
|-------|---------|
| `WIFEXITED(s)` then `WEXITSTATUS(s)` | the child called `exit` or returned from `main`; the code is 0 to 255 |
| `WIFSIGNALED(s)` then `WTERMSIG(s)` | a signal killed the child; `WCOREDUMP(s)` tells if it made a core file |
| `WIFSTOPPED(s)` then `WSTOPSIG(s)` | stopped (only with `WUNTRACED` or tracing) |
| `WIFCONTINUED(s)` | continued with `SIGCONT` |

- `waitpid` can fail with `EINTR`. This happens when a signal handler runs while the parent waits, and the handler was installed without `SA_RESTART`.
- Always loop on `EINTR`, as `wait_for` does.
- `waitpid(-1, nullptr, WNOHANG)` returns `-1` with `ECHILD` when no child is left. The tests use this to check that no zombie remains.
- `waitid` gives more control. It can leave the child waitable with `WNOWAIT`.
- On Linux 5.4 and newer, `pidfd_open` gives a file descriptor for a process. This fits into `poll` loops.

## 6. Zombies and orphans
- A zombie is a child that has ended, but its parent has not called `wait` yet.
- The kernel keeps its exit status and a process table entry. `ps` shows state `Z` (`<defunct>`).
- A zombie uses no memory, but it holds a PID. Many zombies can fill the process table.
- Prevent zombies: call `wait` or `waitpid` for every child.
- For many children, reap in a `SIGCHLD` handler with `waitpid(-1, &s, WNOHANG)` in a loop. See the signals material for details.
- Another option is to set `SIGCHLD` to `SIG_IGN`. On Linux and POSIX, the children are then reaped automatically, but you lose their status.
- An orphan is a child whose parent ended. The kernel gives it a new parent. The new parent is PID 1, or the nearest process that was marked as a "subreaper" (`prctl(PR_SET_CHILD_SUBREAPER)`).
- That process reaps the orphan when it ends.
- Daemons use a double fork. The grandchild is an orphan that PID 1 reaps. Modern services use `systemd` instead.
- Try it: run `sh -c 'sleep 1 & exit'`. Then run `ps -o pid,ppid,stat,cmd`. The `sleep` parent is 1 (or your subreaper).

## 7. The error-report pipe: knowing why `exec` failed
- After `fork`, the parent cannot see if the child's `exec` worked.
- A child that exits with 127 looks the same as a program that returns 127 itself.
- The standard solution: make a pipe before `fork`, and mark both ends close-on-exec.
- If `exec` fails, the child writes `errno` to the pipe and calls `_exit`.
- If `exec` works, the kernel closes the pipe. The parent reads 0 bytes.
```c
int report[2];
pipe(report);
fcntl(report[0], F_SETFD, FD_CLOEXEC);
fcntl(report[1], F_SETFD, FD_CLOEXEC);
pid_t pid = fork();
if (pid == 0) {
    close(report[0]);
    execvp(argv[0], argv);
    int exec_errno = errno;
    ssize_t w = write(report[1], &exec_errno, sizeof exec_errno);
    (void)w;
    _exit(127);
}
close(report[1]);
int child_errno = 0;
ssize_t got = read(report[0], &child_errno, sizeof child_errno);   /* 0 bytes if exec worked */
```
- The parent must still call `waitpid` for the child that failed. The module does it before it returns the error.
- `pipe2(fds, O_CLOEXEC)` (GNU, needs `_GNU_SOURCE`) sets the flag in one call.
- It also avoids a race with another thread that forks between `pipe` and `fcntl`. POSIX 2024 adds `pipe2`.
- Use `write` with a small value (an `int`). Writes up to `PIPE_BUF` bytes are atomic.

## 8. `posix_spawn`
```c
#include <spawn.h>
extern char **environ;

pid_t pid;
int rc = posix_spawnp(&pid, argv[0], nullptr, nullptr, argv, environ);
if (rc != 0) {
    errno = rc;           /* the error is the return value, not -1 */
}
```
- `posix_spawn` and `posix_spawnp` start a new program in one call. This works like `fork` then `exec`, but it does not run your code in a half-forked child.
- The signature from the man page is: `int posix_spawnp(pid_t *restrict pid, const char *restrict file, const posix_spawn_file_actions_t *restrict file_actions, const posix_spawnattr_t *restrict attrp, char *const argv[restrict], char *const envp[restrict]);`
- `posix_spawnp` differs from `posix_spawn` only in the `PATH` search.
- The return value is `0` or an error number. It is not `-1`.
- On glibc, the function reports an error from the exec step (`ENOENT`). So you do not need the report pipe.
- If the child fails during setup, or fails at `exec` after the function returned (on some systems), it exits with status 127 (from the man page).
- The parent calls `waitpid` on the PID as usual.
- File actions change the child's descriptors before `exec`. They run in the order you add them.
- The calls are `posix_spawn_file_actions_init`, `..._addopen`, `..._addclose`, `..._adddup2`, and `..._destroy`.
- Example for `cmd > out.txt`:
```c
posix_spawn_file_actions_t fa;
posix_spawn_file_actions_init(&fa);
posix_spawn_file_actions_addopen(&fa, STDOUT_FILENO, "out.txt", O_WRONLY | O_CREAT | O_TRUNC, 0644);
posix_spawnp(&pid, "cmd", &fa, nullptr, argv, environ);
posix_spawn_file_actions_destroy(&fa);
```
- Attributes (`posix_spawnattr_t`) set the signal mask, reset signal handlers to default, set the process group (`POSIX_SPAWN_SETPGROUP`), and set the scheduler.

When to use which:
- `posix_spawn`: start a program with a few simple changes. It is safer in multi-threaded programs. It is fast for big parents. On Linux, glibc uses `clone(CLONE_VM | CLONE_VFORK)`.
- `fork` + `exec`: use this when you need to run arbitrary code between the two steps. Examples are a change of directory, set limits, drop privileges, or complicated redirects.
- `fork` without `exec`: use this for a worker that shares the parent's data. An example is a server worker or a snapshot.

## 9. Environment and `argv`
- The environment is an array of `NAME=value` strings. It is declared as `extern char **environ;`. You declare it yourself, because it is not in a standard header.
- Access the environment with `getenv`, `setenv`, `unsetenv`, and `putenv`. `getenv` returns a pointer that you must not change.
- A child inherits the environment of the parent through `fork`.
- With `execve` or `posix_spawn`, you can pass another environment (`envp`). For example, remove secrets or set `LANG=C`.
- `PATH` is searched by `execvp` and `posix_spawnp`. An empty entry in `PATH` means the current directory. This is a security risk.
- Never build a command line as one string for a shell with user data. See `system`. Pass an `argv` array.

## 10. `system`, `popen` and their risks
- `system("cmd")` runs `/bin/sh -c "cmd"` and waits. It returns the wait status.
- The shell interprets the string. It reads `;`, `&&`, `$()`, quotes, and globs.
- If any part comes from a user, that is a command injection hole.
- `popen("cmd", "r")` starts a shell and gives a `FILE *` to read its output (or write to its input). Close it with `pclose`, which waits.
- Prefer `fork` or `posix_spawn` with an `argv` array and no shell.
- `system` also changes signal handling while it waits. It ignores `SIGINT` and `SIGQUIT`, and it blocks `SIGCHLD`.

## 11. `fork` in a multi-threaded program
- The child has only one thread, a copy of the calling thread. Other threads vanish.
- Their locks stay locked. A mutex held by another thread at the time of `fork` stays locked forever in the child.
- `malloc` has its own lock. So a child that calls `malloc` can deadlock.
- After `fork` in a multi-threaded program, call only async-signal-safe functions until `exec`.
- The POSIX list includes `write`, `close`, `dup2`, `execve`, `_exit`, `open`, `read`, `signal`, and `sigaction`.
- `printf` and `malloc` are not on the list. The `signal-safety(7)` man page (fetched) says that stdio functions are not async-signal-safe.
- This is a good reason to prefer `posix_spawn`. Or start child processes before you start threads.
- `pthread_atfork` registers handlers that run around `fork`. They are hard to get right.

## 12. `vfork` and `clone` (short)
- `vfork` suspends the parent until the child calls `exec` or `_exit`. The child shares the parent's memory.
- It is fast but dangerous. The child must do nothing except `exec` or `_exit`. `posix_spawn` uses the same idea safely.
- `clone` (Linux) is the general system call. `fork` and thread creation are special cases.
- Flags select what is shared: memory, files, signals, namespaces. For example, `CLONE_NEWPID` makes a container.

## 13. Designing the launcher API
- Return `0` or `-1` with `errno`. Put the result in an out parameter (`proc_status`).
- `[[nodiscard]]` makes the compiler warn when the caller ignores the result.
- Keep the decoding in one function (`proc_decode`). Both launch methods then share it.
- Tests can call `proc_decode` with fake status numbers. For example, `3 << 8` means "exit 3", and `9` means "killed by signal 9".
- Do not print in the library. The tool (`processes.c`) prints.
- Do not use the shell.
- Test with real commands that all POSIX systems have: `true`, `false`, `sh -c`.
- The tests check these cases: exit codes 0, 1, 7, 127; a death by `SIGKILL`; arguments pass through; `ENOENT` and `EACCES` for bad commands; and 100 launches leave no zombies.

## Coming from another language
- Python: `subprocess.run(["ls", "-l"])` does what `proc_run_spawn` does. It raises `FileNotFoundError` for `ENOENT`. `os.fork` is the C `fork`.
- Java: `ProcessBuilder` and `Process.waitFor()`. Go: `os/exec`. Node.js: `child_process.spawn`.
- All of these use `fork`+`exec` or `posix_spawn` underneath. C gives you the primitives.

## Project tasks
1. `proc_decode` (`TODO(1)`). Turn a `waitpid` status into a `proc_status`. Hints: `WIFEXITED`, `WEXITSTATUS`, `WIFSIGNALED`, `WTERMSIG`. Start from an all-zero struct. Tests: `test_decode` with fake status numbers.
2. `proc_run_fork` (`TODO(2)`). Fork, exec with `execvp`, report an exec failure through the close-on-exec pipe, wait, and decode. Hints: follow the five steps in the comment. Use `_exit(127)` in the child. Loop on `EINTR`. Tests: exit codes, a killed child, arguments, `ENOENT`, `EACCES`, a command that exits with 127 by itself (must be a success), and no zombies.
3. `proc_run_spawn` (`TODO(3)`). The same with `posix_spawnp`. Hints: the error is the return value. Set `errno` from it. Tests: the same cases as the fork version.
4. `proc_describe` (`TODO(4)`). Text for the status. Hints: `strsignal` for the name. Tests: all three states and a buffer that is too small.
5. Explore (no TODO). Run `./processes sleep 5` in one terminal. Run `ps -o pid,ppid,stat,cmd --forest` in another. Make a zombie on purpose: write a small program that forks and then sleeps without `wait`. Look at it with `ps`.

## Run the tests
```bash
cd solution
make test      # expect: 47 passed, 0 failed
make asan      # expect: 47 passed, 0 failed
```
In `project/`, the tests fail until you finish the tasks (`9 passed, 38 failed`).

## Common mistakes
- You call `exit` instead of `_exit` in a child after a failed `exec`. Buffered output then appears twice.
- You do not call `wait`, and you leave zombies.
- You read the raw `status` instead of using `WEXITSTATUS`.
- You forget `(char *)nullptr` at the end of `execl`, or the `nullptr` at the end of `argv`.
- You do not set `errno` from the return value of `posix_spawnp`.
- You use `system()` with user input.
- You forget to flush stdio before `fork`.
- You treat an `EINTR` from `waitpid` as a real error.

## Going further
- Add `proc_run_with_timeout(argv, seconds, out)`. It kills the child with `SIGKILL` after the timeout. Use `waitpid` with `WNOHANG` in a loop with `nanosleep`, or use a `SIGALRM`.
- Add redirection of the child's standard output to a file with `posix_spawn_file_actions_addopen`.
- Write `run_pipeline(argv1, argv2)` that connects two commands with a pipe.
- Use `pidfd_open` (Linux 5.3 and newer) and `poll` to wait for a child with a timeout.

## Verification status
Run on 2026-12-14 with GCC 14.2.0, Clang 19.1.7, glibc 2.41, Linux 6.12 (Debian 13):
- `cd solution && make test`: `47 passed, 0 failed`. No warnings with `-std=c23 -Wall -Wextra -Wpedantic`.
- `cd solution && make asan`: `47 passed, 0 failed`. No sanitizer report.
- `clang -std=c23 -Wall -Wextra -Wpedantic -c solution/procs.c`: no warnings.
- `./processes sh -c 'exit 3'` printed `Child exited with status 3`. `./processes --spawn sh -c 'kill -TERM $$'` printed `Child killed by signal 15 (Terminated)`. `./processes nosuch` printed `No such file or directory` and exited with 127.
- `valgrind -q ./processes true`: no errors.
- `cd project && make test`: builds with no warnings. The tests fail as designed (`9 passed, 38 failed`).
- `diff -r solution/tests project/tests`: identical.
- NOT RUN: macOS or BSD, a non-glibc C library (musl), `pipe2`, `waitid`, `pidfd_open`, tests with many threads.
- NOT CHECKED against a source: the statement that glibc `posix_spawn` uses `clone(CLONE_VM | CLONE_VFORK)`, the `system()` signal behavior details, `pipe2` in POSIX 2024, the `PATH` empty entry rule, `pidfd_open` kernel version.

## Sources
Checked with WebFetch on 2026-12-14:
- https://man7.org/linux/man-pages/man3/posix_spawn.3.html: checks the `posix_spawnp` signature, the return value, the file actions, and exit status 127 (section 8).
- https://man7.org/linux/man-pages/man7/signal-safety.7.html: checks that `write` and `waitpid` are async-signal-safe, and that stdio including `printf` is not (section 11).
- https://en.cppreference.com/w/c/23 (earlier in this work): checks C23 `nullptr` and `[[nodiscard]]`.

Checked by running code (glibc 2.41, Linux 6.12): all behaviors in the tests (`ENOENT`, `EACCES`, status decoding, no zombies).

Listed, not fetched (treat as unchecked):
- https://man7.org/linux/man-pages/man7/credentials.7.html (section 1)
- https://pubs.opengroup.org/onlinepubs/9699919799/ (POSIX.1-2008, sections 1 and 12)
- https://man7.org/linux/man-pages/man2/fork.2.html (section 2)
- https://man7.org/linux/man-pages/man3/exec.3.html (section 3)
- https://man7.org/linux/man-pages/man3/exit.3.html (section 4)
- https://man7.org/linux/man-pages/man2/_exit.2.html (section 4)
- https://man7.org/linux/man-pages/man2/wait.2.html (sections 5 and 6)
- https://man7.org/linux/man-pages/man2/pipe.2.html (section 7)
- https://man7.org/linux/man-pages/man3/system.3.html (section 10)
- https://man7.org/linux/man-pages/man2/clone.2.html (section 12)

Content without a source is the author's own design. Section 13 and the test set are the author's own design.
