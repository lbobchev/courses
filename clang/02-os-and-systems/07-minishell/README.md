# Build a mini shell in C: tokenizer, parser, pipelines, redirections and built-ins

> **Level:** Advanced · **Time:** 8-10 hours · **Tested with:** ISO C23 with POSIX.1-2008; tested with GCC 14.2.0, Clang 19.1.7, glibc 2.41, Linux 6.12

## What you will build

You build a small command shell, `minishell`. It reads a line, splits it into tokens (with single and double quotes), parses the tokens into a pipeline of commands with `<`, `>` and `>>` redirections, and runs it. It has the built-ins `cd` and `exit`, it keeps the exit status of the last command, and it survives `Ctrl+C`. The code is split into a library (`shell.c`, `shell.h`) that you can test without a terminal, and a short main loop (`minishell.c`). Tests check the parser with many lines, run real commands, and drive the shell with scripted input.

## What you will learn

- Write a tokenizer that handles quotes and operators without spaces, in place and without `malloc`.
- Turn tokens into a pipeline structure and report syntax errors.
- Run an n-command pipeline with n-1 pipes, close the right descriptors and wait for all children.
- Apply redirections in a child process before `exec`.
- Explain why `cd` and `exit` must be built into the shell.
- Handle signals in a shell: the shell survives `Ctrl+C`, the children do not.
- Report exit statuses as a real shell does (`127`, `126`, `128 + signal`).

## Before you start

### Skills you need

- You can write C with structs, arrays, pointers, strings and `enum`, and check return values and `errno`.
- You can use a Unix shell: pipes, redirections (`>`, `>>`, `<`), quotes, `cd`, `echo $?`.
- You know `fork`, `execvp`, `waitpid`, `pipe` and `dup2`. Recap: `fork` makes a child. `execvp` replaces the program of the child and searches the `PATH`. `waitpid` gives the status of a child. `pipe(fds)` gives a read end `fds[0]` and a write end `fds[1]`. `dup2(old, new)` makes `new` a copy of `old`. A reader sees end of file only when every write end is closed.
- You can compile with `gcc -std=c23 -Wall -Wextra -Wpedantic` and read a Makefile.

### Setup

1. Install the tools. You need GCC 13 or newer (or Clang 18), GNU Make and a Linux system. The script tests use `sh`, `seq`, `printf`, `sort`, `tr`, `wc`, `ls`, `pkill`, `mktemp` and `timeout`.
   ```bash
   cd project            # or: cd solution
   make                  # builds ./minishell
   make test             # builds and runs tests/test_shell.c and tests/run.sh
   make asan             # same tests with AddressSanitizer + UBSan
   make clean
   ./minishell           # type commands; exit with 'exit' or Ctrl+D
   echo 'echo hi | tr a-z A-Z' | ./minishell      # HI (no prompt when input is not a terminal)
   ```

## 1. What a shell does
- A shell is a loop: print a prompt, read a line, understand it, run it, wait, repeat.
- "Understand" has stages. Real shells do: tokenize, parse, expand (variables, globs, `~`), set up redirections and pipes, then `fork` and `exec`. This module does the first, second, and the last two.
- The shell is just a program. `ls` is not part of it. The shell starts `/bin/ls` in a child process. Only a few commands are inside the shell, because they must change the shell itself (`cd`, `exit`).
- A prompt is shown only when standard input is a terminal: `isatty(STDIN_FILENO)`. Otherwise a script would fill the output with prompts.
```c
bool interactive = isatty(STDIN_FILENO);
while (read_line(line, sizeof line, interactive)) {
    /* tokenize, parse, run */
}
```

## 2. Reading a line safely
- `fgets(line, size, stdin)` reads at most `size - 1` bytes and keeps the `'\n'`. Remove it with `line[strcspn(line, "\n")] = '\0'`.
- `fgets` returns `nullptr` at end of file (`Ctrl+D` at the prompt) and on error. A signal can also interrupt it: then `errno == EINTR` and `ferror(stdin)` is true. Call `clearerr(stdin)` and read again. If you treat that as end of file, `Ctrl+C` ends your shell.
- A line longer than the buffer comes in pieces. A production shell grows the buffer (`getline`). This module uses a fixed 1024 bytes and says so.

## 3. Tokenizing
- A token is the smallest piece that has a meaning: a word or an operator (`|`, `<`, `>`, `>>`).
- Why not `strtok(line, " \t")`? It cannot split `a|b` or `echo hi>file`, and it cannot keep `"two words"` together. Real input has both.
- Rules in this module:
  - Blanks (space and tab) separate words.
  - `|`, `<`, `>` outside quotes are operators, even with no blank around them. `>>` is one operator.
  - Single quotes and double quotes group characters. The quote marks are removed. Inside quotes, `|`, `<`, `>` and blanks are plain text.
  - Pieces that touch each other make one word: `a"b c"d` is the word `ab cd`.
  - An empty pair of quotes makes an empty word (`echo "" x` has two arguments after `echo`).
  - A quote that never closes is an error.
  - No backslash escapes, no variables, no globbing. Real shells have all of these. Double quotes in this module behave like single quotes.
- The tokenizer works in place. A word never gets longer than its source text (quotes are removed, nothing is added). So you can write the cleaned word back into the same buffer with a write pointer that stays at or behind the read pointer, and you need no `malloc`.
- Trap: you must end each word with `'\0'`. That byte can overwrite the character that ended the word, for example the `|` in `a|b`, when the word has no quotes (read and write pointer are equal). Save the delimiter character before you write the `'\0'`, and handle the delimiter from your copy.
```c
char delimiter = *read;       /* save first */
*write++ = '\0';              /* may overwrite *read */
add_token(WORD, word);
if (delimiter == '\0') {
    return SH_OK;
}
read++;                       /* the delimiter is consumed */
if (!is_operator(delimiter)) {
    continue;                 /* it was a blank */
}
/* handle the operator in 'delimiter' */
```
- Operator tokens carry no text. Their kind says it all. The `>` operator checks one character ahead for the second `>`.
- Limit the number of tokens. A fixed array and a clear error (`SH_ERR_TOO_LONG`) are better than a buffer overflow.

## 4. The grammar
- A line is a pipeline: `command ( '|' command )*`.
- A command is words and redirections in any order: `cat < in.txt -n > out.txt` is `cat -n` with input from `in.txt` and output to `out.txt`.
- A redirection operator must be followed by a word, the file name.
- Every command must have at least one word (the program name). A line with only a redirection, or with an empty command between pipes, is a syntax error.
- Syntax errors in this module: `| ls`, `ls |`, `ls | | wc`, `ls >`, `ls <`, `ls > | wc`, `ls > > x`, `> out`, `ls | > out`.
- If one redirection of the same kind appears twice, the last one wins (as in `bash`). The earlier file is not opened here. Real shells open and create each one.

## 5. The parser output
- Fixed-size structs keep the code simple and fast:
```c
typedef struct {
    char *argv[SH_MAX_ARGS];   /* ends with nullptr, ready for execvp */
    char *infile;              /* nullptr if none */
    char *outfile;
    bool append;
} sh_command;

typedef struct {
    sh_command commands[SH_MAX_COMMANDS];
    size_t count;
} sh_pipeline;
```
- The `char *` pointers point into the line buffer. The pipeline is valid only while the line buffer lives. Do not read the next line before you finish the pipeline.
- `argv` must end with `nullptr`. Start from an all-zero struct (`memset`) and allow at most `SH_MAX_ARGS - 1` words.
- Return an error enum and a function that turns it into text. Do not print inside the parser. The caller decides what to print.

## 6. Run one command
- `fork`, then in the child `execvp(argv[0], argv)`. The parent calls `waitpid` and takes the status.
- `execvp` searches the directories in `PATH` when the name has no `/`. It only returns when it fails.
- If `exec` fails, the child must print a message and `_exit` with a code. Never `return` from `main` or call `exit` there: that runs the cleanup code of the parent twice.
- Exit codes of shells:
  - `0`: success. `1` to `125`: errors from the program itself.
  - `126`: the command was found but cannot run (no permission, not an executable file).
  - `127`: command not found.
  - `128 + n`: the command was killed by signal `n` (`130` for `SIGINT`, `143` for `SIGTERM`).
  - `2`: used here for a syntax error.
```c
int sh_exit_status(int wait_status)
{
    if (WIFEXITED(wait_status)) {
        return WEXITSTATUS(wait_status);
    }
    if (WIFSIGNALED(wait_status)) {
        return 128 + WTERMSIG(wait_status);
    }
    return 1;
}
```
- Save `errno` before you call `perror`. `perror` can change `errno`, and then your `127` or `126` decision uses a wrong value.

## 7. Redirections
- A redirection is `open` plus `dup2` plus `close`, done in the child before `exec`.
```c
int fd = open(path, O_WRONLY | O_CREAT | O_TRUNC, 0644);   /* O_APPEND for >> */
if (fd == -1) {
    return -1;
}
dup2(fd, STDOUT_FILENO);
close(fd);
```
- `>` truncates the file (`O_TRUNC`). `>>` appends (`O_APPEND`). `<` opens for reading (`O_RDONLY`).
- Do it in the child, not in the shell. If you did it in the shell, you would change the shell's own descriptors, and you would have to undo it.
- If `open` fails (no file, no permission), the child prints the path and the reason (`cat: /no/such/file: No such file or directory` style) and exits with `1`. The shell goes on. A good message names the file that failed, so the function that applies redirections reports which path failed.
- Order of precedence: a redirection beats a pipe. In `ls > out | wc`, the output of `ls` goes to `out` and `wc` gets nothing. The child first connects the pipe and then applies the redirection, so the redirection wins.

## 8. Pipelines
- For `c1 | c2 | c3` make two pipes. Start all three children. Do not wait for `c1` before you start `c2`: `c1` can write more than the pipe holds and would block for ever.
- Loop over the commands with a variable `previous_read` (the read end of the pipe from the last command, or `-1`):
  1. If this is not the last command, `pipe(fds)`. Otherwise `fds = {-1, -1}`.
  2. `fork`. Child: `dup2(previous_read, 0)` if it is open; `dup2(fds[1], 1)` if it is open; close `previous_read`, `fds[0]` and `fds[1]`; apply redirections; `exec`.
  3. Parent: close `previous_read` (it is open) and close `fds[1]`. Set `previous_read = fds[0]`.
- After the loop, close the last `previous_read` if still open. Then wait for each child in order.
- The parent must close the write ends. A write end that stays open in the shell means that the next command never sees end of file.
- The status of the pipeline is the status of the last command. (`bash` with `pipefail` uses another rule.)
- If `pipe` or `fork` fails half way, stop, but still wait for the children that you started, then report the error. Do not leak zombies.
```c
pid_t pid = spawn_command(&pipeline->commands[i], previous_read, fds[1], fds[0]);
if (previous_read >= 0) {
    close(previous_read);
}
if (fds[1] >= 0) {
    close(fds[1]);
}
previous_read = fds[0];
```

## 9. Built-ins
- `cd` calls `chdir`. A child cannot change the directory of its parent. So `cd` must run inside the shell process. The same holds for `exit` and for `export` and `unset` (variables of the shell).
- In this module the built-ins run only when the line is a single command. In a pipeline (`cd /tmp | cat`) `cd` would change only a subshell, so it has no effect in real shells either. Here it is looked up as an external program and fails with `127`.
- `cd` with no argument goes to `$HOME`. With two or more arguments it is an error and does not change the directory. A failed `chdir` prints a message and sets status `1`.
- `exit` ends the shell. `exit 5` ends with status `5`. `exit` without an argument uses the status of the last command. Mask the number with `& 0xff`: a process exit status has 8 bits.
- At end of input the shell ends with the last status, so `printf 'true\n' | ./minishell` exits with `0`, and `printf 'false\n' | ./minishell` exits with `1`.

## 10. Signals in a shell
- The terminal sends `SIGINT` (`Ctrl+C`) to every process of the foreground process group. That is the shell and its children.
- The shell must survive. Install a handler for `SIGINT` that only writes a newline. Do not use `SA_RESTART`, so that `fgets` returns and the prompt comes back. A handler must call only async-signal-safe functions, so use `write`.
- Ignore `SIGQUIT` (`Ctrl+\`) in the shell.
- Children must die on `Ctrl+C`. A handler is reset by `exec`, but an ignored signal stays ignored. So the child sets `SIGINT` and `SIGQUIT` back to `SIG_DFL` before `exec`.
- `waitpid` can return `-1` with `EINTR` when the handler runs while the shell waits. Loop and call again.
- This module does not do job control (background jobs with `&`, `Ctrl+Z`, `fg`, `bg`). Real shells put each pipeline in its own process group (`setpgid`) and give it the terminal (`tcsetpgrp`).

## 11. Descriptors and zombies
- Every child must end up waited for. Run `ps` in another terminal to look for `Z` states.
- Every pipe end must be closed in the right places. A leak in a long-lived shell ends with `EMFILE` after about 1000 commands.
- The test counts open descriptors before and after 40 pipelines. It compares `ls /proc/self/fd | wc -l` inside the shell with the same command outside, to show that children inherit only `0`, `1` and `2`.
- A shell that reads commands from a file keeps that file open as standard input. Children inherit it. That is normal.
- If you open other files in the shell, use `O_CLOEXEC`.

## 12. Error messages and statuses
- Print errors to standard error. Normal output goes to standard output. The tests rely on this: they compare standard output only.
- Start messages with the program name: `minishell: unterminated quote`. Use `strerror(errno)` or `perror`.
- A syntax error sets the status to `2` and does not run anything. An unknown command is `127`. A failed redirection is `1`.
- Keep going after an error. A shell that exits on a typing mistake is not usable.

## 13. Security
- Never pass user text to `system()` or `sh -c`. The text would go through a second parse, and the user can add `; rm -rf ...`.
- Here the argument array goes straight to `execvp`. No second parse can happen. `echo "a; b"` prints `a; b`.
- `execvp` searches the `PATH`. A `PATH` with an empty entry or `.` runs programs from the current directory. For a program with higher rights, use full paths.

## 14. How to test a shell
- Unit tests for pure functions: tokenizer and parser, with many small lines. They need no processes and are fast.
- Tests for processes: run real, standard commands (`true`, `false`, `echo`, `sort`, `seq`) and check results and statuses.
- Script tests: send a script to the shell on standard input, capture standard output, and compare it with the expected text.
- Signal tests: start the shell in the background, send `kill -INT`, check that the shell lives and that the next command runs.
- Use a temporary directory for the files that tests create. Use `timeout` or an `alarm` so that a hang ends the test.

## 15. Where real shells go further
- Variables and expansion: `$HOME`, `$?`, `${x}`, `~`, command substitution `$(...)`, arithmetic.
- Globbing: `*.c` is expanded by the shell with `glob(3)` before `exec`.
- Lists and conditions: `a; b`, `a && b`, `a || b`, `(subshell)`, `if`, `while`, functions.
- Redirection of other descriptors: `2>file`, `2>&1`, here documents `<<EOF`, process substitution.
- Background jobs, job control, history, line editing (`readline`), completion.
- Many of these can be added to the tokenizer and parser with small changes. The process code (fork, pipes, dup2, wait) stays the same.

## 16. `fork` and `exec` or `posix_spawn`
- `fork` is the natural fit for a shell: between `fork` and `exec` the child can do any setup (redirections, signals, process group) with ordinary code.
- `posix_spawn` does the same with a list of "file actions" (`posix_spawn_file_actions_adddup2` and `addclose`). It is faster for big processes and safer in threaded programs, and it is more verbose.
- `vfork` shares memory with the parent until `exec`. It is fast but easy to misuse.

## Coming from another language

- Python: `subprocess.run(["sort"], stdin=f, stdout=g)` and `subprocess.Popen` with `PIPE` do the fork, dup2 and exec work. `shlex.split` is a tokenizer with quotes.
- Java: `ProcessBuilder` with `redirectInput` and `redirectOutput`, and `ProcessBuilder.startPipeline`. Go: `os/exec` with `cmd.Stdin` and `cmd.Stdout`. Node.js: `child_process.spawn`.
- These libraries do what your shell code does. They take a list of arguments (no shell parse), so there is no injection.

## Project tasks

1. `sh_tokenize` (`TODO(1)`). Goal: split a line into word and operator tokens, in place, with quotes. Hints: a read pointer and a write pointer; save the delimiter before you write `'\0'`; check `'>'` followed by `'>'`; return `SH_ERR_QUOTE` for an open quote and `SH_ERR_TOO_LONG` for too many tokens. Tests: words, blanks and tabs, operators with and without blanks, `>>`, quotes that keep operators and blanks, joined pieces, empty quotes, unclosed quotes, and the token limit.
2. `sh_parse` (`TODO(2)`). Goal: build the `sh_pipeline` from the tokens. Hints: zero the output first; keep `argv` ended by `nullptr`; check that a redirection has a file word; check that every command has a word. Tests: a simple command, a three-command pipeline, `<`, `>` and `>>`, last redirection wins, operators inside quotes are words, nine kinds of syntax error, too many words (70), too many commands (17), exactly 16 commands.
3. `sh_exit_status` (`TODO(3)`). Goal: turn a `waitpid` status into a shell status. Hints: `WIFEXITED`, `WEXITSTATUS`, `WIFSIGNALED`, `WTERMSIG`. Tests: `0`, `3`, `127`, signal 9 and signal 2.
4. `sh_apply_redirections` (`TODO(4)`). Goal: connect `infile` and `outfile` in the current process. Hints: `open`, `dup2`, `close`; `O_APPEND` or `O_TRUNC`; store the failed path in `*failed_path`; keep `errno`. Tests: through `sh_run_pipeline`: write a file, append to it, shorten it, read it back, and a missing input file gives status `1`.
5. `sh_run_pipeline` (`TODO(5)`). Goal: run all commands at the same time, connected by pipes, and return the status of the last. Hints: the three steps in the comment; the given `spawn_command` closes the unused ends in the child; the parent closes write ends at once. Tests: `true`, `false`, `exit 42`, a command killed by `SIGTERM` (`143`), `false | true` (`0`), `true | false` (`1`), a missing command (`127`), files and pipes together, the numbers 1 to 20000 through three commands, no leaked descriptors after 40 runs, no zombies.
6. `sh_builtin_cd` (`TODO(6)`). Goal: change the directory of the shell. Hints: `getenv("HOME")`; `EINVAL` when `HOME` is missing; `E2BIG` for too many arguments. Tests: `cd /tmp`, a missing directory (`ENOENT`, no change), two arguments (no change), no argument with `HOME` set, no argument with `HOME` unset.
7. Explore (no `TODO`). The main loop in `minishell.c` is given. Read it. Run `./minishell` in a terminal. Press `Ctrl+C` at the prompt and during `sleep 5`. Type `ls | wc -l`, `echo "a | b"`, `cat < /etc/hostname`, `echo $?` (not supported: see what happens) and `no-such-program`.

## Run the tests

```bash
cd solution
make test      # expect: 205 passed, 0 failed  and  32 passed, 0 failed
make asan      # expect: the same two lines
```
In `project/` the tests fail until you finish the tasks (`21 passed, 184 failed` and `1 passed, 31 failed`). The first number comes from `tests/test_shell.c` and the second from `tests/run.sh`.

## Common mistakes

- You use `strtok` and cannot handle `a|b` or quotes.
- You write the `'\0'` of a word over the operator that follows it.
- You forget to close the write end of a pipe in the shell, and the last command in the pipeline never ends.
- You wait for each child before you start the next one, and a big output blocks for ever.
- You forget `_exit` after a failed `exec` in the child, and two shells run.
- You treat `EINTR` from `fgets` as end of file, and `Ctrl+C` closes the shell.
- You leave `SIGINT` ignored in the children.
- You do `cd` in a child process.
- You call `perror` before you read `errno`, and the exit code is wrong.
- You use `system()` for the command.

## Going further

- Add `$?` expansion: replace the token `$?` with the last status.
- Add `;` and `&&` and `||` between pipelines.
- Add `2>file` and `2>&1`.
- Add `&` for background jobs and a `jobs` built-in. Reap with `waitpid(-1, ..., WNOHANG)`.
- Add globbing with `glob(3)` for words that have `*` or `?` (and are not quoted).
- Replace `fgets` with `getline` so that long lines work.

## Verification status

Re-run on 2026-12-16 with GCC 14.2 on this machine (GNU Make 4.4):
- `cd solution && make test`: `205 passed, 0 failed` and `32 passed, 0 failed`. Exit code 0. PASSED.
- `cd solution && make clean`: run after the test.
- NOT RUN: `make asan` (not repeated in this run), `project/` tests (not repeated in this run), `valgrind` (needs valgrind), and `clang` builds (needs clang). The result that the author recorded stays in the list below.

Author's record:

Run on 2026-12-15 with GCC 14.2.0, Clang 19.1.7, glibc 2.41, Linux 6.12 (Debian 13):
- `cd solution && make test`: `205 passed, 0 failed` and `32 passed, 0 failed`; no warnings with `-std=c23 -Wall -Wextra -Wpedantic`. Run 4 times: the same result each time.
- `cd solution && make asan`: the same two lines; no sanitizer report.
- `valgrind -q --error-exitcode=9 ./test_shell` on the solution: no report, exit code 0. `echo 'echo hi | tr a-z A-Z' | valgrind -q ./minishell` printed `HI` with no report.
- `clang -std=c23 -Wall -Wextra -Wpedantic -c` on the solution sources: no warnings.
- `cd project && make test`: builds with no warnings; tests fail as designed (`21 passed, 184 failed` and `1 passed, 31 failed`).
- `diff -r solution/tests project/tests`: identical.
- NOT RUN: the interactive prompt on a real terminal (`isatty` is true), `Ctrl+C` typed in a terminal (the test sends `kill -INT` to the shell and `pkill -INT` to a `sleep` child), `Ctrl+D` at a prompt, macOS or BSD, a non-glibc C library (musl), `posix_spawn` and `glob` code (described only), lines longer than 1024 bytes.
- NOT CHECKED against a source: the exact exit-code conventions of shells other than `bash` and `dash` (`126`, `127`, `128 + n`), the statement that `bash` opens every earlier redirection file.

## Sources

Sources listed, not re-read for this module. Facts in the theory come from my own knowledge and from the behavior of the tests on glibc 2.41 and Linux 6.12.
- https://pubs.opengroup.org/onlinepubs/9699919799/utilities/V3_chap02.html (POSIX shell command language: quoting, pipelines, redirection, exit status)
- https://man7.org/linux/man-pages/man3/exec.3.html (`execvp`, `PATH` search)
- https://man7.org/linux/man-pages/man2/fork.2.html and https://man7.org/linux/man-pages/man2/waitpid.2.html
- https://man7.org/linux/man-pages/man2/pipe.2.html and https://man7.org/linux/man-pages/man2/dup.2.html
- https://man7.org/linux/man-pages/man2/chdir.2.html and https://man7.org/linux/man-pages/man3/fgets.3.html
- https://man7.org/linux/man-pages/man7/signal.7.html and https://man7.org/linux/man-pages/man7/signal-safety.7.html
- https://man7.org/linux/man-pages/man3/posix_spawn.3.html and https://man7.org/linux/man-pages/man3/glob.3.html
- https://www.gnu.org/software/libc/manual/html_node/Implementing-a-Shell.html (GNU C Library: implementing a shell, job control)
- https://en.cppreference.com/w/c/23 (C23 `nullptr`, `constexpr`, `[[nodiscard]]`)
My own design: the `shell` API, the in-place tokenizer, the test set.
Content without a source is the author's own design.
