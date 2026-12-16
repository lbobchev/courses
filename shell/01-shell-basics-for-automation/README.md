# Shell Basics for Automation

> **Level:** Beginner · **Time:** 3-4 hours · **Tested with:** GNU/Linux, bash 5.2, GNU coreutils (`timeout`, `tail`, `mktemp`), GNU grep

## What you will build

You will build `run_limited.sh`, a wrapper script. It runs one command under a time limit.
It joins the output of the command (stdout and stderr) in one temporary file.
It prints the exit code and the last three lines of output.
It then exits with the exit code of the command.

You will also finish eight short tasks in `tasks.sh`. Each task shows one rule about how a program, not a person, runs shell commands.

A coding agent (a program that lets a language model run commands) works in this way. It starts a shell,
sends one command, reads the text that comes back, and decides what to do next. This module teaches the rules of that exchange.
The text describes the general pattern. It makes no claim about the internals of a named product.

## What you will learn

- Explain what a non-interactive shell is and how it differs from a terminal session.
- Read and set the exit code (exit status) of a command.
- Separate stdout from stderr and join them with `2>&1`.
- Limit the run time of a command with `timeout`.
- Predict which changes of directory and of variables survive between two commands.
- Quote arguments so that the shell passes them as you intend.
- Write files with here-documents, quoted and unquoted.
- Write a wrapper script that reports the result of a command in a short, stable format.

## Before you start

You must know these skills:

- You can open a terminal and run a command such as `ls` or `echo`.
- You can edit a text file.
- You know that a file path can be absolute or relative.

Set up the module:

1. Open a terminal on GNU/Linux (a WSL shell is also good).
2. Check the shell: `bash --version`. Version 5.x is expected.
3. Check the tools: `timeout --version`, `grep --version`, `make --version`.
4. Go to the module folder: `cd project`.
5. Run `make test`. At the start, most tests fail. This is correct.

All tests run in a folder from `mktemp -d`. They need no network and no root rights.

## How an agent runs a command

A person types in an interactive shell. The shell prints a prompt, reads a line, runs it, and waits for the next line.
An agent harness (the program that connects a model to tools) usually does not do this.
The usual pattern is this:

1. The harness starts a new bash process, often with `bash -c 'COMMAND'`.
2. It connects stdin to nothing (or to `/dev/null`), and stdout and stderr to pipes.
3. It waits until the process ends or a time limit passes.
4. It reads the output text and the exit code, and sends them to the model.

Some harnesses keep one long-lived shell instead. Whether the working directory and the variables survive
between calls is a design choice of each product. Do not assume it. This point is "not confirmed" for any named product.
The section on state, later in this module, shows how to write commands that are safe in both designs.

Run this in a terminal to see the difference between the two modes:

```bash
bash -c 'echo "flags: $-"; [ -t 1 ] && echo "stdout is a terminal" || echo "stdout is not a terminal"'
```

When you run it, stdout is a terminal. When you pipe it (`... | cat`), stdout is not a terminal.
The flags in `$-` of a `bash -c` command do not contain the letter `i`. The letter `i` means "interactive".

What changes in a non-interactive shell:

- No prompt (`PS1` is not set for the shell).
- No job control by default, and no history.
- `~/.bashrc` is not read. Aliases that you set there do not exist.
- A program that tests `[ -t 1 ]` sees a pipe. Many tools then turn off colors and progress bars.
- A program that waits for input (a password prompt, `less`, `vim`, `git commit` without `-m`) hangs until the time limit.

Rule: every command that an agent runs must be able to finish without a person. Give it all input as arguments, files, or here-documents.
Use `--no-pager` or `PAGER=cat` for tools that start a pager.

## Exit codes

Every process ends with a number from 0 to 255. This number is the exit code (exit status).
By convention, 0 means success. Any other number means failure or a special result.

```bash
ls missing_file
echo "exit: $?"
```

The variable `$?` holds the exit code of the last command. Read it at once. The next command replaces it.

Codes that you will see often:

| Code | Meaning |
|------|---------|
| 0 | Success. |
| 1 | General failure. For `grep`, it means "no line matched". |
| 2 | Wrong use of a command. For `grep`, it also means an error such as a missing file. |
| 124 | `timeout` stopped the command because the time limit passed. |
| 125 | `timeout` itself failed. |
| 126 | The command exists but cannot run (for example, no execute permission). |
| 127 | The command was not found. |
| 128 + N | A signal N ended the process. For example, 137 is 128 + 9 (`SIGKILL`) and 143 is 128 + 15 (`SIGTERM`). |

POSIX defines 126 and 127. It states that a value above 128 means a signal ended the command.
The exact number for a signal is implementation-defined.

A non-zero exit code is not always an error. `grep -q nomatch data.txt` exits with 1 when nothing matches.
This is a normal answer. Test the code on purpose:

```bash
code=0
grep -q nomatch data.txt || code=$?
echo "$code"
```

The `|| code=$?` part has two jobs. It stores the code. It also makes the whole line succeed,
so that `set -e` does not stop the script.

### set -e, set -u, and pipefail

Most scripts in this course start with:

```bash
set -euo pipefail
```

- `-e`: stop the script when a simple command fails.
- `-u`: treat an unset variable as an error.
- `-o pipefail`: the exit code of a pipeline is the code of the last command that failed, not of the last command.

Without `pipefail`, the pipeline `false | cat` has the exit code 0. With `pipefail`, it has the exit code 1.

Know the limits of `set -e`. The shell does not stop on a failure in a test position (`if cmd`, `cmd || other`, `cmd && other`, a `while` condition).
Rules differ in subshells and in functions that you call in a test. If a script must handle a failure, check the code yourself.
The wrapper in this module does not use `-e` because it must keep running after the child fails. It uses `-u` and `pipefail`.

## stdout and stderr

A process has two output streams. File descriptor 1 is stdout. File descriptor 2 is stderr.
Programs write results to stdout and diagnostics to stderr. A harness can read both. It may show them mixed or separate.

| Syntax | Effect |
|--------|--------|
| `cmd > file` | Write stdout to `file`. |
| `cmd 2> file` | Write stderr to `file`. |
| `cmd > file 2>&1` | Write stdout and stderr to `file`. |
| `cmd 2>&1 \| other` | Send both streams into the pipe. |
| `cmd > /dev/null` | Throw away stdout. |
| `cmd 2>&1 > /dev/null` | Send stderr into the pipe, throw away stdout. |

The order of redirections matters. The shell reads them from left to right.
`2>&1` means "make fd 2 point to where fd 1 points now".

```bash
bash noisy.sh 2>&1 >/dev/null
```

Here the shell first points fd 2 to the current stdout (the pipe or the terminal). Then it points fd 1 to `/dev/null`.
The result: only stderr stays visible. If you swap the two parts (`>/dev/null 2>&1`), both streams go to `/dev/null`.

Rule: when you need the full picture of a failed command, join the streams with `2>&1`.
The error text then appears next to the lines that caused it.

## Time limits

A command that never ends blocks an agent. The tool `timeout` from GNU coreutils prevents this.

```bash
timeout 1 sleep 5
echo $?
```

The output is `124`. After 1 second, `timeout` sent `SIGTERM` to `sleep`.

Useful options:

| Option | Effect |
|--------|--------|
| `-k 2` | Send `SIGKILL` 2 seconds after the first signal if the command still runs. |
| `-s INT` | Send another signal first. |
| `--preserve-status` | Exit with the status of the command, even after a timeout. |
| `-f` | Keep the command in the foreground process group (only for use from an interactive prompt). |

A command can catch `SIGTERM` and ignore it. In that case, use `-k`. After a `SIGKILL`, the exit code is 137.

```bash
timeout -k 1 2 bash -c 'trap "" TERM; sleep 30'
echo $?
```

Note that `timeout` sends the signal to the command it started. A child process of that command may stay alive in some cases.
For servers and background jobs, use the methods for process control that you have in your tools (process groups, saved PIDs).

## State: directory and variables

Each process has its own working directory and its own environment variables.
A child process gets a copy. A change in the child never goes back to the parent.

```bash
(cd sub && basename "$PWD")
[ -f top.txt ] && echo still-in-top
```

The parentheses start a subshell. The `cd` happens in the subshell only. After the subshell ends, the parent is still in the top directory.

The same rule applies to variables:

```bash
bash -c 'export FOO=bar'
echo "${FOO-unset}"
FOO=x bash -c 'echo "$FOO"'
```

- The first line sets and exports `FOO` inside a child. The child ends and `FOO` is gone.
- The second line prints `unset`. The form `${FOO-unset}` gives the text `unset` when `FOO` is not set. It is safe with `set -u`.
- The third line shows a prefix assignment. `FOO=x` is in the environment of this one command only.

If an agent harness starts a new shell for each command, then `cd` and `export` in one call have no effect on the next call.
If it keeps one shell, they do. To write commands that work in both designs:

- Use absolute paths, or start each command with `cd /path &&`.
- Put a variable and its use in the same command, or use a prefix assignment.
- Use `git -C /path ...` and `make -C /path ...` where a tool has such an option.
- Do not rely on `source venv/bin/activate` in one call for the next call. Call `venv/bin/python` directly.

## Quoting

The shell splits a line into words before it runs the command. Quotes control the splitting and the expansion.

| Form | Rule |
|------|------|
| `'text'` | Single quotes. Everything is literal. No variable or command expands. A single quote cannot occur inside. |
| `"text"` | Double quotes. `$VAR`, `$(cmd)`, and `` `cmd` `` expand. Backslash escapes `$`, `` ` ``, `"`, `\`. No word splitting inside. |
| `\c` | A backslash makes the next character literal. |
| `$'a\tb'` | ANSI-C quoting. Escapes such as `\n` and `\t` become characters. |

The most common error is an unquoted variable that contains a space:

```bash
count_args() { echo "$#"; }
f="a b"
count_args $f
count_args "$f"
count_args '$f'
```

The output is `2`, `1`, `1`. The first call sees two words because the shell split the value. The second call sees one word.
The third call sees the literal text `$f`.

Rules to follow:

1. Always put double quotes around `"$var"` and `"$(cmd)"`.
2. Use single quotes for text that must stay literal, such as a `sed` or `awk` program, or a regular expression.
3. To pass a list of arguments, use an array: `args=(--flag "a b"); cmd "${args[@]}"`.
4. For a text that holds a single quote, close the quotes: `'it'\''s'`, or use a here-document.

Globbing (`*`, `?`, `[a-z]`) also happens on unquoted words. A pattern that matches nothing stays as the literal text, unless you set `shopt -s nullglob`.
Quote the pattern when you pass it to a tool that does its own matching (`find -name '*.txt'`).

## Here-documents

A here-document gives a multi-line text to a command as its stdin. It is the safest way to write a file with several lines from a one-shot command.

```bash
cat >config.ini <<'EOT'
home=$HOME
EOT
NAME=demo
cat >>config.ini <<EOT
name=$NAME
EOT
cat config.ini
```

The output:

```text
home=$HOME
name=demo
```

- If the delimiter is quoted (`<<'EOT'`), the body is literal. `$HOME` stays as it is. Use this for code, JSON, and regular expressions.
- If the delimiter is not quoted (`<<EOT`), the shell expands `$VAR`, `$(cmd)`, and arithmetic in the body.
- `<<-EOT` removes leading tab characters (not spaces) from the body and from the closing line.
- The closing delimiter must be alone on its line, with no spaces before it (unless you use `<<-` with tabs).
- `>` makes a new file or overwrites the old one. `>>` appends.

POSIX defines these rules for here-documents. Rule: for a text that holds no variables, always quote the delimiter.

A here-string (`<<<"text"`) is a short form for one line.

## Design of a wrapper script

An agent reads the output of a command as text. Long output costs tokens and hides the important part. A wrapper helps:

- It adds a time limit, so that nothing blocks.
- It reads stdin from `/dev/null`, so that nothing waits for input.
- It joins stdout and stderr, so that the error stays next to its cause.
- It prints the exit code in a fixed format.
- It prints only the last lines, where the error usually is.
- It passes the exit code of the command on, so that a caller can still use `&&` and `||`.

The finished wrapper has this shape:

```bash
#!/usr/bin/env bash
set -uo pipefail
if [ $# -lt 2 ]; then
  echo "usage: run_limited.sh SECONDS COMMAND [ARG...]" >&2
  exit 2
fi
secs=$1
shift
out=$(mktemp)
trap 'rm -f "$out"' EXIT
timeout "$secs" "$@" >"$out" 2>&1 </dev/null
code=$?
if [ "$code" -eq 124 ]; then
  echo "exit: 124 (timeout after ${secs}s)"
else
  echo "exit: $code"
fi
echo "last 3 lines:"
tail -n 3 "$out"
exit "$code"
```

Points to study:

- `shift` removes the first argument. `"$@"` then holds the command and its arguments, each as one word.
- `mktemp` makes a unique file. `trap ... EXIT` removes it when the script ends, also after an error.
- `code=$?` is the line right after the command. Nothing may run between them.
- The script does not use `set -e`, because it must read `$code` after a failure.
- Exit code 2 for a wrong call follows the convention for "wrong use".

## Coming from another language

- Python: `subprocess.run(cmd, timeout=5, capture_output=True)` does the same job. The shell version is one line.
- JavaScript (Node.js): `child_process.execFile` with a `timeout` option and `stdio` settings.
- Java: `ProcessBuilder` with `redirectErrorStream(true)` joins stdout and stderr like `2>&1`.
- In all of them, a shell string is split by the shell. An argument list is not. The shell form needs the quoting rules above.

## Project tasks

Work in `project/`. Each task is a function in `tasks.sh`. The test runs `bash tasks.sh task_N` in a copy of `fixtures/` and compares the output with `tests/expected/N.out`.

1. `task_1`: run `ls missing_file` so that its error message goes to stdout. Ignore the failure so that `set -e` does not stop the task.
2. `task_2`: print the exit code of `grep -q nomatch data.txt`.
3. `task_3`: run `bash noisy.sh` and show only what it writes to stderr.
4. `task_4`: run `timeout 1 sleep 5` and print its exit code.
5. `task_5`: print the name of the directory `sub` from a subshell. Then show that the shell stayed in the top directory.
6. `task_6`: show that an exported variable does not survive a child bash. Show that a prefix assignment does work for one command.
7. `task_7`: print the argument count for an unquoted variable that holds `a b`, for the quoted variable, and for a single-quoted string.
8. `task_8`: write `config.ini` with a quoted here-document (literal `$HOME`) and an unquoted one (expanded `$NAME`). Print the file.
9. `bin/run_limited.sh` (TODO(9)): finish the wrapper. The tests `task_9` to `task_12` call it. They cover a normal run, a failing command, a timeout, and a wrong call.

Hints:

- For task 3, think about the order of the two redirections.
- For task 9, store `$?` in a variable at once. Test the value 124 for the timeout line.
- In the test runner, stderr of the task is not captured. Only stdout and the exit code count. Redirect on purpose.

## Run the tests

```bash
cd project && make test     # starter: tests fail
cd ../solution && make test # reference: all pass
```

Expected last line in `solution/`: `12 passed, 0 failed`.
In `project/`, the first run ends with a line such as `1 passed, 11 failed` and a non-zero exit code.
Run `make clean` when you finish.

## Common mistakes

- Writing `cmd >/dev/null 2>&1` when you want stderr only. The order of the redirections is wrong for that goal.
- Reading `$?` after another command ran. For example, `echo "failed"; echo $?` prints the code of `echo`.
- Leaving a variable unquoted. A file name with a space then becomes two arguments.
- Using `cd` in one call and expecting the next call to stay there.
- Starting a command that waits for input. Use `</dev/null` and non-interactive options.
- Using `set -e` and then a command that must fail, such as `grep -q`. Add `|| true` or store the code.
- Using `timeout` without a way to see that it fired. Test for the code 124.

## Going further

- Add the option `-k SECONDS` to the wrapper and report 137 as `killed`.
- Print the first 3 lines and the last 3 lines when the output has more than 6 lines.
- Make the wrapper write the full output to a log file and print the path of that file.
- Write a version in Python with `subprocess.run` and compare the two.

## Verification status

- `make test` in `solution/` (bash 5.2, GNU coreutils): last line `12 passed, 0 failed`.
- `make test` in `project/`: builds and runs; last line `1 passed, 11 failed`, exit code not 0.
- `diff -r project/tests solution/tests` and `diff -r project/fixtures solution/fixtures`: no difference.
- The facts about `timeout` exit codes were also checked with the local `timeout --help` and by running the commands (124, 137 after `-k`, 143 with `--preserve-status`).
- NOT RUN: the GNU manual pages on www.gnu.org were not reachable from the build machine on 2026-12-16. The bash facts are checked by running bash 5.2 and by the POSIX text.
- No claim in this module is made about the internals of a named agent product.

## Sources

- https://pubs.opengroup.org/onlinepubs/9799919799/utilities/V3_chap02.html - POSIX Shell Command Language: exit status 126 and 127, status above 128 for signals, quoted and unquoted here-document delimiters, `<<-` (checked 2026-12-16).
- https://www.gnu.org/software/coreutils/manual/html_node/timeout-invocation.html - `timeout` options and exit codes 124, 125, 126, 127, 137. Not reached on 2026-12-16 (network error); the same facts were checked in `timeout --help` of coreutils on the build machine (not confirmed against the web page).
- https://www.gnu.org/software/bash/manual/html_node/Redirections.html - order of redirections, `2>&1`, here-documents. Not reached on 2026-12-16; checked by running bash 5.2 (not confirmed against the web page).
- https://www.gnu.org/software/bash/manual/html_node/Quoting.html - single quotes, double quotes, escape character. Not reached on 2026-12-16; checked by running bash 5.2 (not confirmed against the web page).
- https://www.gnu.org/software/bash/manual/html_node/Is-this-Shell-Interactive_003f.html - how a script tells an interactive shell (`$-`, `PS1`). Fetch returned HTTP 429 on 2026-12-16; checked by running `bash -c 'echo $-'` (not confirmed against the web page).

Content without a source is the author's own design.
