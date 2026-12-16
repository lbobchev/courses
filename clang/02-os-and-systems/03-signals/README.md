# Signals on Linux and POSIX: sigaction, masks, sigsuspend and SIGCHLD
> **Level:** Intermediate · **Time:** 5-7 hours · **Tested with:** ISO C23 with POSIX.1-2008; GCC 14.2.0, Clang 19.1.7, glibc 2.41, Linux 6.12

## What you will build
You build a small signal library (`sigutil`) and a program (`signals`).

The library does these things:
- It installs handlers with `sigaction`.
- It counts signals in a safe way.
- It blocks and unblocks a signal.
- It waits for a signal without a race.
- It reaps children from a `SIGCHLD` handler.
- It writes text from inside a handler.

The program forks a short-lived child every few ticks and prints dots. It reaps all children without zombies. It shuts down cleanly on `Ctrl+C`.

The tests send real signals to the test process and to the program.

## What you will learn
- Install and remove handlers with `sigaction` and choose the right flags.
- Write a handler that follows the rules for async-signal-safe code.
- Share state between a handler and the main program with `volatile sig_atomic_t`.
- Block signals with a mask and wait for them without a lost wake-up (`sigsuspend`).
- Reap children in a `SIGCHLD` handler without zombies and without lost children.
- Explain why standard signals can merge, and why a handler must preserve `errno`.
- Explain what `fork`, `exec` and threads do to handlers and masks.

## Before you start
### Prerequisites (skills)
- You can write C functions with pointers and structs, and check return values and `errno`.
- You can use a Unix shell: run a command in the background with `&`, use `kill`, `ps` and `Ctrl+C`.
- You can write `fork` and `waitpid` code.
- Recap: `fork` makes a child process. `waitpid` waits for a child to end and returns its status. A child that ended and was not waited for stays in the process table as a zombie.
- You can compile with `gcc -std=c23 -Wall -Wextra -Wpedantic` and read a Makefile.

### Setup
1. Check that you have GCC 13 or newer (or Clang 18), GNU Make, and a Linux system. The tests use `sh`, `ps` and `pgrep`.
2. Go to the project folder and build the program:
```bash
cd project            # or: cd solution
make                  # builds ./signals
```
3. Run the tests and the other checks:
```bash
make test             # builds and runs tests/test_signals.c and tests/run.sh
make asan             # same tests with AddressSanitizer + UBSan
make clean
```
4. Run the program. Press `Ctrl+C` to stop it:
```bash
./signals 200         # one tick every 200 ms; press Ctrl+C to stop
```

## 1. What a signal is
- A signal is a short asynchronous message to a process. The kernel or another process sends it.
- The signal has a number. It has no data, except for real-time signals. It has no queue, except for real-time signals.
- When a signal is delivered, the process does one of three things. It runs the default action, it ignores the signal, or it runs your handler function.
- Default actions: terminate, terminate and write a core dump, ignore, stop, continue.

| Signal | Number (Linux x86-64) | Default | Typical cause |
|---|---|---|---|
| `SIGINT` | 2 | terminate | `Ctrl+C` in the terminal |
| `SIGQUIT` | 3 | core dump | `Ctrl+\` |
| `SIGKILL` | 9 | terminate | `kill -9`; cannot be caught, blocked or ignored |
| `SIGSEGV` | 11 | core dump | invalid memory access |
| `SIGPIPE` | 13 | terminate | write to a pipe with no reader |
| `SIGALRM` | 14 | terminate | `alarm` or a timer ended |
| `SIGTERM` | 15 | terminate | `kill PID`; the polite request to stop |
| `SIGCHLD` | 17 | ignore | a child stopped, continued or ended |
| `SIGSTOP` | 19 | stop | cannot be caught, blocked or ignored |
| `SIGTSTP` | 20 | stop | `Ctrl+Z` |
| `SIGUSR1`, `SIGUSR2` | 10, 12 | terminate | free for your program |

- The numbers differ between systems. Always use the names.
- A process killed by a signal has the exit status `128 + signal number` in a shell.
- `echo $?` shows `130` after `Ctrl+C`, and `143` after `SIGTERM`.

## 2. Sending signals
- From the shell: `kill -TERM 1234`, `kill -USR1 1234`, `kill -l` (list the names).
- From C: `kill(pid, sig)` sends to a process. `raise(sig)` sends to the calling thread. `kill(0, sig)` sends to the process group of the caller.
- `kill(pid, 0)` sends nothing. It only checks that the process exists and that you may signal it.
- The kernel sends `SIGSEGV`, `SIGFPE`, `SIGBUS` and `SIGILL` for faults.
- The kernel sends `SIGPIPE` for a broken pipe, `SIGCHLD` when a child changes state, and `SIGALRM` for timers.
```c
if (kill(child, SIGTERM) == -1) {
    perror("kill");     /* ESRCH: no such process; EPERM: not allowed */
}
```

## 3. `signal` versus `sigaction`
- Do not use `signal()`. Its behavior differs between systems. Some systems reset the handler after one call, and the restart rules differ.
- Use `sigaction()`. It has defined behavior.
```c
#include <signal.h>

struct sigaction action = {.sa_handler = on_signal, .sa_flags = SA_RESTART};
sigemptyset(&action.sa_mask);
if (sigaction(SIGINT, &action, nullptr) == -1) {
    perror("sigaction");
}
```
- Fields: `sa_handler` (a function `void (*)(int)`, or `SIG_DFL`, or `SIG_IGN`).
- `sa_sigaction` is a function with `siginfo_t`. It is used with `SA_SIGINFO`.
- `sa_mask` lists extra signals to block while the handler runs. `sa_flags` holds the flags.
- Always call `sigemptyset(&action.sa_mask)`. Zero initialization with `{0}` or `{}` also works on Linux, but the standard says use `sigemptyset`.
- `sigaction(sig, nullptr, &old)` reads the current action without changing it. The tests use this to check your flags.
- `sigaction` fails with `EINVAL` for `SIGKILL`, `SIGSTOP`, and invalid numbers.
- While a handler runs, its own signal is blocked (unless `SA_NODEFER`). Signals in `sa_mask` are also blocked.

## 4. Flags
- `SA_RESTART`: a blocking call (`read`, `write`, `wait`) that a handler interrupted restarts by itself. Without it, the call fails with `EINTR`.
- `SA_NOCLDSTOP`: for `SIGCHLD`, send the signal only when a child ends. Do not send it when the child stops or continues.
- `SA_SIGINFO`: the handler has the form `void h(int sig, siginfo_t *info, void *ctx)`. `info->si_pid` is the sender.
- `SA_RESETHAND`: reset to default after the first delivery.
- `SA_NODEFER`: do not block the signal while its handler runs.
- Some calls never restart, even with `SA_RESTART`: `nanosleep`, `sleep`, `poll`, `select`, `epoll_wait`, `sigsuspend`. They return `-1` with `EINTR`. Always handle that.
```c
struct sigaction chld = {.sa_handler = sig_reap_handler, .sa_flags = SA_RESTART | SA_NOCLDSTOP};
```

## 5. What a handler may do
- A handler can run between any two instructions of your program. It can run even inside `malloc` or inside `printf`.
- If the handler calls the same function, it can corrupt data or deadlock.
- A handler may call only async-signal-safe functions. The list is in `man 7 signal-safety`.
- The list includes `write`, `read`, `_exit`, `kill`, `waitpid`, `sigaction`, `sigprocmask`, `getpid`, `signal`, and `raise`. Not confirmed for every POSIX version.
- A handler must not call `printf`, `puts`, `malloc`, `free`, `exit`, `pthread_mutex_lock` or most of the standard library. Use `_exit` and `write` instead.
```c
static void handler(int signo)
{
    (void)signo;
    static const char msg[] = "caught\n";
    (void)!write(STDERR_FILENO, msg, sizeof msg - 1);
}
```
- Keep handlers short. The best handler sets a flag or increments a counter, and then returns. The main loop does the real work.

## 6. Share data with the main program
- Use `volatile sig_atomic_t` for a flag or a counter that both sides use.
- `volatile` stops the compiler from caching the value in a register.
- `sig_atomic_t` is an integer type that is read and written in one step.
- C11 and later also allow lock-free atomics in handlers: `atomic_int` and `atomic_flag` (check `ATOMIC_INT_LOCK_FREE == 2`). `sig_atomic_t` is simpler and enough.
- An increment `x++` is not atomic, even for `sig_atomic_t`.
- In a handler that is the only writer, the increment is safe, as long as the main program only reads.
```c
static volatile sig_atomic_t received;

void sig_count_handler(int signo)
{
    received = received + 1;
    (void)signo;
}
```
- Do not store a `struct` or a string in a handler. Store a number, and let the main loop do the rest.

## 7. Preserve `errno`
- A system call inside a handler can change `errno`.
- The code that the handler interrupted may be about to read `errno`. Then it reads the wrong value. This shows a bug that you cannot reproduce.
- Rule: a handler that calls any function that can set `errno` saves it first. It restores `errno` before it returns.
```c
void sig_reap_handler(int signo)
{
    (void)signo;
    int saved_errno = errno;
    while (waitpid(-1, nullptr, WNOHANG) > 0) {
        /* count it */
    }
    errno = saved_errno;
}
```

## 8. The flag pattern and its race
- Common design: the handler sets a flag, and the main loop checks it.
```c
while (!shutdown_requested) {
    do_work();
    sleep_a_bit();
}
```
- Race: the signal can arrive after the check and before the sleep. Then the program sleeps for the whole time before it sees the flag.
- For a short tick, this is fine. For a long sleep, it is a bug.
- Fixes:
  - Block the signal and use `sigsuspend`, `pselect` or `ppoll`. They change the mask and wait in one step.
  - Write a byte into a pipe from the handler (the self-pipe trick), and wait on the pipe.
  - Use `signalfd` (Linux).
- The exit time of the demo program is at most one tick. That is the cost of the simple pattern.

## 9. Blocking signals: the mask and pending signals
- Each thread has a signal mask. The mask is the set of blocked signals.
- A blocked signal that arrives stays pending until you unblock it.
- `sigprocmask(how, &set, &old)` changes the mask (`SIG_BLOCK`, `SIG_UNBLOCK`, `SIG_SETMASK`).
- In a program with threads, use `pthread_sigmask`, with the same arguments.
- Set functions: `sigemptyset`, `sigfillset`, `sigaddset`, `sigdelset`, `sigismember`.
- The set functions return `0` or `-1`. `sigismember` returns `1` or `0`.
```c
int sig_block(int signo, sigset_t *old)
{
    sigset_t set;
    sigemptyset(&set);
    sigaddset(&set, signo);
    return sigprocmask(SIG_BLOCK, &set, old);
}
```
- `sigpending(&set)` shows the signals that are pending.
- Standard signals do not queue. If `SIGUSR1` arrives five times while it is blocked, one is delivered. The test `test_block_coalesces_standard_signals` shows this.
- Real-time signals (`SIGRTMIN` and up, with `sigqueue`) queue and carry a value.
- If a signal that you send to yourself is unblocked by `sigprocmask`, the handler runs before `sigprocmask` returns. POSIX says at least one signal is delivered.
- Use blocking to protect a critical section from a handler. Save the old mask, block, work, and restore the old mask.
- Never "unblock" if the signal was blocked before you began.

## 10. `sigsuspend`: wait without a lost wake-up
- Problem: you want to sleep until a signal arrives. If you check a flag and then call `pause()`, the signal can arrive between the two steps. You then sleep forever.
- Solution: block the signal first. Check the condition. Call `sigsuspend(&mask)`.
- `sigsuspend` sets the mask to `mask` (with the signal unblocked) and sleeps, in one atomic step.
- When a handler has run, `sigsuspend` restores the old mask and returns `-1` with `EINTR`.
```c
int sig_wait_count(int signo, int count)
{
    sigset_t old;
    if (sig_block(signo, &old) == -1) {
        return -1;
    }
    sigset_t wait_mask = old;
    sigdelset(&wait_mask, signo);
    while (received < count) {
        sigsuspend(&wait_mask);
    }
    return sig_restore(&old);
}
```
- Always test the condition in a `while` loop, as with a condition variable. Another signal can wake you.
- `sigwait(&set, &sig)` is an alternative. It blocks the signals in `set`, then `sigwait` takes one without a handler.
- It is a clean design for a thread that does nothing else.

## 11. `SIGCHLD` and zombies
- A child that ends becomes a zombie until the parent calls `wait`. The kernel sends `SIGCHLD` to the parent.
- A `SIGCHLD` handler reaps children. One `SIGCHLD` can stand for many children, because standard signals merge. So the handler must loop.
```c
while (waitpid(-1, nullptr, WNOHANG) > 0) {
    /* reaped one child */
}
```
- `WNOHANG` makes `waitpid` return `0` at once if no child has ended. It returns `-1` with `ECHILD` if there are no children.
- `waitpid` is async-signal-safe. Do not call `printf` in the loop.
- There are two other ways to avoid zombies. You can set the `SIGCHLD` action to `SIG_IGN`. The kernel then reaps the children, and you cannot get their status. Or you can use `SA_NOCLDWAIT`.
- If you call `waitpid(pid, ...)` for one specific child in the main program, and also reap in a handler, the handler can take the child first. Then `waitpid` fails with `ECHILD`. Do not mix both for the same child.
- Test for zombies with `ps -o stat= --ppid PID`. A `Z` shows a zombie. The script `tests/run.sh` does this while the program runs.

## 12. Signals, `fork` and `exec`
- `fork`: the child has the same handlers and the same mask. Pending signals of the parent are not inherited.
- `exec`: handlers that you installed are reset to the default, because the code is gone.
- Signals set to `SIG_IGN` stay ignored. The mask stays. Pending signals stay.
- Because ignored signals stay ignored, a program that sets `SIGINT` to `SIG_IGN` and then runs a child makes a child that ignores `Ctrl+C`. In the child, set the action back to `SIG_DFL` before `exec`.
- A shell ignores `SIGINT` and `SIGQUIT` for itself. It resets them in each child.
```c
struct sigaction dfl = {.sa_handler = SIG_DFL};
sigemptyset(&dfl.sa_mask);
sigaction(SIGINT, &dfl, nullptr);
```

## 13. The terminal, process groups and `Ctrl+C`
- `Ctrl+C` makes the terminal send `SIGINT` to every process of the foreground process group.
- A shell puts a pipeline in one group. So `cmd1 | cmd2` gets the signal in both.
- A signal sent with `kill(pid, SIGINT)` goes to that one process only.
- A test that wants to model `Ctrl+C` for a whole tree must send it to the group: `kill(-pgid, SIGINT)`.
- A background job has no terminal. A background process that reads the terminal gets `SIGTTIN`.

## 14. Signals and threads
- A signal sent to a process (`kill`) is delivered to one thread that does not block it. You do not choose which thread.
- `pthread_kill(thread, sig)` sends to one thread. Faults (`SIGSEGV`) go to the thread that caused them.
- A handler is per process. The mask is per thread.
- Good design for a threaded program: block all signals in the main thread before you create other threads, because threads inherit the mask.
- Then make one thread that calls `sigwait` and handles signals as normal code. No handler is needed.

## 15. Timeouts and timers
- `alarm(seconds)` sends `SIGALRM` after the time. `alarm(0)` cancels it.
- The tests use `alarm(10)` as a watchdog. A bug in your code stops the test, so the test does not hang.
- `setitimer` and `timer_create` give sub-second timers.
- To time out a blocking call, install a `SIGALRM` handler without `SA_RESTART`. Call `alarm`, call the blocking function, and check for `EINTR`.

## 16. Output in a handler
- `printf` is not safe in a handler. The program can be inside `printf` when the signal comes. The handler can then wait for a lock that the interrupted code holds.
- Use `write`. A helper that writes a whole string with a loop is useful. It retries on `EINTR` and keeps `errno`.
```c
int sig_write_str(int fd, const char *text)
{
    int saved_errno = errno;
    size_t left = strlen(text);
    while (left > 0) {
        ssize_t n = write(fd, text, left);
        if (n == -1) {
            if (errno == EINTR) {
                continue;
            }
            return -1;
        }
        text += n;
        left -= (size_t)n;
    }
    errno = saved_errno;
    return 0;
}
```
- `strlen` is async-signal-safe in POSIX.1-2024 and works in practice on glibc. Not confirmed for older standards.
- Do not build text with `snprintf` in a handler. Prepare the text before, or write numbers by hand.

## 17. Typical program structures
- Graceful shutdown: handlers for `SIGINT` and `SIGTERM` set a flag. The main loop leaves, closes files, waits for children, and exits with `0`.
- Reload: a handler for `SIGHUP` sets a flag. The main loop reads the configuration again.
- Do not write handlers for `SIGSEGV` to "continue". You can only log with `write` and `_exit`.
- A server ignores `SIGPIPE` (`signal(SIGPIPE, SIG_IGN)` at start). It checks the result of `write` instead.

## Coming from another language
- Python: `signal.signal(signal.SIGINT, handler)` runs your Python function later, in the main thread, between bytecodes. It hides the safety rules.
- Java: `Runtime.addShutdownHook` runs code at `SIGTERM` or `SIGINT`. Node.js: `process.on('SIGINT', fn)`. Go: `signal.Notify(ch, os.Interrupt)`.
- In these languages, the runtime turns a signal into a normal event. In C, the handler runs at any point. So you must follow the safety rules yourself.

## Project tasks
1. `sig_install` (`TODO(1)`). Goal: a clean wrapper for `sigaction`. Hints: fill a `struct sigaction`, call `sigemptyset`, keep `errno` on failure. Tests: the handler and flags that `sigaction(sig, nullptr, &old)` reports, no `SA_RESTART` when you pass `0`, `EINVAL` for `SIGKILL` and `SIGSTOP`.
2. `sig_count_handler` (`TODO(2)`). Goal: count signals and remember the last number. Hints: only assign to the two `volatile sig_atomic_t` variables. Tests: one, three, and reset after `raise(SIGUSR1)`.
3. `sig_reap_handler` (`TODO(3)`). Goal: reap all ended children and count them. Hints: loop with `waitpid(-1, nullptr, WNOHANG)`, and save and restore `errno`. Tests: 8 children that exit at once give 8 reaped and `ECHILD` afterwards. `errno` stays `EBADF` when you call the handler with no children.
4. `sig_block` and `sig_restore` (`TODO(4)`). Goal: block one signal and restore the old mask. Hints: `sigprocmask` with `SIG_BLOCK` and `SIG_SETMASK`. Tests: the signal is pending while blocked, delivered at restore, and five blocked signals give one delivery.
5. `sig_wait_count` (`TODO(5)`). Goal: wait for N signals without a race. Hints: follow the four steps in the comment. Tests: a child process sends three `SIGUSR1` signals with pauses. A call when the count is already reached returns at once. The mask is restored after the call.
6. `sig_write_str` (`TODO(6)`). Goal: a safe write for handlers. Hints: loop, retry on `EINTR`, restore `errno` only on success. Tests: text arrives complete in a pipe, an empty string works, `EPIPE` is reported (with `SIGPIPE` ignored), and a handler can use it.
7. Explore (no `TODO`). Run `./signals 200` and press `Ctrl+C`. Run it again and send `kill -TERM PID` from another terminal. Remove the reaping from the handler, and watch `ps -o pid,stat,cmd --ppid PID` fill with `Z` entries.

## Run the tests
```bash
cd solution
make test      # expect: 71 passed, 0 failed  and  9 passed, 0 failed
make asan      # expect: the same two lines
```
In `project/`, the tests fail until you finish the tasks (`34 passed, 37 failed` and `4 passed, 5 failed`). The unit test has a timeout alarm. So a wrong `sig_wait_count` ends after 10 seconds and does not hang.

## Common mistakes
- You call `printf` or `malloc` in a handler.
- You reap only one child per `SIGCHLD`, and you leave zombies when two children end together.
- You forget to save and restore `errno` in a handler.
- You check a flag and then sleep, and the signal arrives between the two steps.
- You use `signal()` and get different behavior on another system.
- You forget `volatile`, and the loop never sees the change.
- You leave `SIGINT` ignored in a child that you start with `exec`.
- You unblock a signal at the end of a critical section, but it was blocked before you began. Restore the old mask instead.

## Going further
- Change the program so that it stops only at the third `Ctrl+C`, and prints the count of signals.
- Replace the flag check with `sigsuspend` or `ppoll`. The program then reacts at once, not at the next tick.
- Use `SA_SIGINFO` to print the process ID that sent `SIGUSR1`.
- Use `signalfd` (Linux) and `poll` to read signals as normal events.

## Verification status
Run on 2026-12-15 with GCC 14.2.0, Clang 19.1.7, glibc 2.41, Linux 6.12 (Debian 13):
- `cd solution && make test`: `71 passed, 0 failed` and `9 passed, 0 failed`. No warnings with `-std=c23 -Wall -Wextra -Wpedantic`. Run 3 times: the same result each time.
- `cd solution && make asan`: the same two lines. No sanitizer report.
- `valgrind -q ./test_signals` on the solution: `71 passed, 0 failed`. No report.
- `clang -std=c23 -Wall -Wextra -Wpedantic -c` on the solution sources: no warnings.
- `cd project && make test`: builds with no warnings. Tests fail as designed (`34 passed, 37 failed` and `4 passed, 5 failed`).
- `diff -r solution/tests project/tests`: identical.
- NOT RUN: macOS or BSD, a non-glibc C library (musl), `signalfd`, `sigwait`, `SA_SIGINFO` and real-time signal code (only described), a threaded program with signals.
- NOT CHECKED against a source: that `strlen` is async-signal-safe in older POSIX versions, the signal numbers for other architectures.

## Sources
Sources listed, not re-read for this module. Facts in the theory come from my own knowledge and from the behavior of the tests on glibc 2.41 and Linux 6.12.
- https://man7.org/linux/man-pages/man7/signal.7.html (listed, not re-read: signal list, default actions, `fork` and `exec` rules, calls that never restart; sections 1, 4, 12)
- https://man7.org/linux/man-pages/man2/sigaction.2.html (listed, not re-read: `sigaction`, flags; sections 3 and 4)
- https://man7.org/linux/man-pages/man7/signal-safety.7.html (listed, not re-read: async-signal-safe functions; sections 5 and 16)
- https://man7.org/linux/man-pages/man2/sigprocmask.2.html and https://man7.org/linux/man-pages/man2/sigsuspend.2.html (listed, not re-read: sections 9 and 10)
- https://man7.org/linux/man-pages/man2/waitpid.2.html (listed, not re-read: `WNOHANG`, `SA_NOCLDWAIT`; section 11)
- https://man7.org/linux/man-pages/man2/kill.2.html (listed, not re-read: section 2)
- https://man7.org/linux/man-pages/man3/sigwait.3.html and https://man7.org/linux/man-pages/man2/signalfd.2.html (listed, not re-read: sections 8, 10 and 14)
- https://pubs.opengroup.org/onlinepubs/9699919799/ (listed, not re-read: POSIX.1-2008)
- https://en.cppreference.com/w/c/program/sig_atomic_t (listed, not re-read: `sig_atomic_t`; section 6)
- https://en.cppreference.com/w/c/23 (listed, not re-read: C23 `nullptr`, `constexpr`)

Content without a source is the author's own design. The `sigutil` API, the demo program, and the test set are the author's own design.
