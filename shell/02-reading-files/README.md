# Reading Files from the Command Line

> **Level:** Beginner · **Time:** 3-4 hours · **Tested with:** GNU/Linux, bash 5.2, GNU coreutils (`cat`, `head`, `tail`, `wc`, `od`, `xxd`), GNU sed, GNU awk, `iconv`

## What you will build

You will build `peek`, a small script. It prints a range of lines from a text file. Each line has its line number.
It refuses a binary file. It cuts a very long line. It uses clear exit codes, so a program can read the result.

You will also finish eleven short tasks. They cover the tools that read files: `head`, `tail`, `sed`, `wc`, `iconv`, and `od`.

A coding agent (a program that lets a language model run commands) often reads a file in small parts.
A whole large file costs many tokens and can hide the part that matters. A script such as `peek` gives the model exactly the lines it asked for.
The text describes this general pattern. It makes no claim about the internals of a named product.

## What you will learn

- Print the start, the end, or a range of a file with `head`, `tail`, and `sed`.
- Add line numbers that match the real line numbers of the file.
- Read a big file in ranges and stop reading early.
- Count lines, words, bytes, and characters, and know the difference.
- Detect a binary file with a NUL byte test.
- Find out if a file is valid UTF-8 and convert it from another encoding.
- Find carriage returns (CRLF) and a missing final newline.
- Choose commands that finish without a person (no `less`, no `tail -f` without a limit).

## Before you start

You must know these skills:

- You can run a command in a terminal and use a pipe (`|`).
- You know that a command has an exit code, and that 0 means success.
- You can read a short shell script.

Set up the module:

1. Open a terminal on GNU/Linux (a WSL shell is also good).
2. Check the tools: `head --version`, `sed --version`, `awk --version`, `iconv --version`.
3. Go to the module folder: `cd project`.
4. Run `make test`. At the start, all tests fail. This is correct.

Every test runs in a folder from `mktemp -d`. No test needs a network or root rights.
The tool `file` is not required. Some systems do not have it. The module shows a test that needs no extra tool.

## Why read a file in parts

A file can have millions of lines. A language model reads text as tokens, and its context window is limited.
A person who needs one function does not read a whole book. The same rule applies to an agent:

1. Find the right file and the right line first (search tools do this).
2. Read a small range around the line.
3. Read more only when needed.

Two more rules protect the reader of the output:

- A command must end by itself. Interactive tools (`less`, `more`, `vim`, `nano`) wait for a key press. They hang when no person is present.
- A command must not print a binary file. Raw bytes can break the display and waste tokens.

## Print the start and the end: head and tail

`head` prints the first part of a file. `tail` prints the last part.

```bash
head -n 3 lines.txt
tail -n 2 lines.txt
```

Both tools default to 10 lines. They also work with bytes:

```bash
head -c 10 lines.txt
tail -c 20 lines.txt
```

Special forms of the count:

| Command | Result |
|---------|--------|
| `head -n -2 f` | All lines except the last 2. |
| `tail -n +5 f` | All lines from line 5 to the end. |
| `head -c -N f` | All bytes except the last N. |
| `tail -c +N f` | All bytes from byte N to the end. |

Note that `tail -n +5` means "start at line 5". It skips 4 lines. The plus sign is the difference between "the last 5 lines" and "from line 5".
A suffix after the number multiplies it. For example, `K` is 1024 and `kB` is 1000. The command `head -c 1K f` prints 1024 bytes.

Combine the two tools to cut a range of lines:

```bash
tail -n +5 lines.txt | head -n 3
```

This prints lines 5, 6, and 7. The tool `tail` skips 4 lines and `head` stops after 3 lines.
When `head` stops, the pipe closes and `tail` stops early. A shell may report this as a "broken pipe". It is normal.
If a script uses `set -o pipefail`, such a pipeline can end with a non-zero exit code (141, which is 128 + 13 for `SIGPIPE`).
Use `sed` for a range when you need a clean exit code.

### Follow a file: tail -f

`tail -f file` waits for new lines and never ends. A program that runs it waits until its time limit.
Use these safer forms:

- `timeout 5 tail -f app.log` to watch the log for 5 seconds.
- `tail -n 50 app.log` to see the current end of the log.
- `tail --pid=PID -f app.log` to stop when the process with that PID ends.

The option `-F` (the same as `--follow=name --retry`) follows a name, not a file descriptor.
It keeps working when a log file is rotated (renamed and recreated).

## Print a range: sed -n

The tool `sed` (stream editor) can print any range of lines. The option `-n` turns off the automatic print. The command `p` prints a line.

```bash
sed -n '5,7p' lines.txt
```

Use these address forms:

| Address | Meaning |
|---------|---------|
| `5p` | Line 5. |
| `5,7p` | Lines 5 to 7. |
| `5,+2p` | Line 5 and the two lines after it (a GNU extension). |
| `$p` | The last line. |
| `/start/,/end/p` | From the first line that matches `start` to the next line that matches `end`. |

On a big file, `sed` reads the whole file, even after the range. Add the command `q` (quit) to stop early:

```bash
sed -n '5,7p;7q' lines.txt
```

The `7q` part ends `sed` after line 7. On a file with 10 million lines, this is much faster.
For one line, use `sed -n '2{p;q}' file`.

## Add line numbers

Line numbers let a model name a line exactly ("change line 42"). There are three common tools.

```bash
cat -n lines.txt | sed -n '5,7p'
```

`cat -n` numbers all lines of its input, including empty lines. The output has the number, a tab, and the text.
In this form the numbers are the real line numbers of the file. This is the reason to number first and cut second.

If you cut first (`sed -n '5,7p' file | cat -n`), the numbers start at 1. This is a common error.

Other tools:

- `nl` numbers only non-empty lines by default. Use `nl -ba` to number all lines.
- `grep -n pattern file` prints the real line number and a colon before each match.
- `awk 'NR>=5 && NR<=7 { printf "%5d| %s\n", NR, $0 }' file` gives full control of the format. `peek` uses this form.

## Count: wc

```bash
wc -l <lines.txt
```

The tool `wc` counts lines (`-l`), words (`-w`), bytes (`-c`), characters (`-m`), and the longest line (`-L`).
When you give the file as an argument, `wc` prints the file name after the number. When you read from stdin with `<`, it prints only the number.

Facts about `wc`:

- `-l` counts newline characters. A file whose last line has no newline at the end has one line fewer than you may expect.
- `-c` counts bytes. `-m` counts characters. For text with accents or other non-ASCII characters, the two numbers differ.
  The file `utf8.txt` has 11 bytes and 8 characters in a UTF-8 locale.
- The result of `-m` depends on the locale. In the `C` locale, every byte is one character.
- A word is a sequence of non-space characters.

Use `wc -c` before you read a file. A size check protects you from a very large log.
You can also use `stat -c %s file` (GNU) or `ls -l`.

## Missing final newline and CRLF

Two small details break scripts and edits.

**Missing final newline.** A text line ends with a newline character. Some files have no newline after the last line.
Test it with the last byte:

```bash
if [ -z "$(tail -c 1 no_newline.txt)" ]; then echo "ends with newline"; else echo "missing final newline"; fi
```

The shell removes trailing newlines from `$( ... )`. So the result is empty only if the last byte was a newline.
(An empty file also gives an empty result. Test the size first if this matters.)

**CRLF line endings.** Windows tools end a line with two bytes: carriage return and line feed (`\r\n`). Linux tools expect only `\n`.
A `\r` stays at the end of each line. It breaks string compares, regular expressions with `$`, and shell variables.

```bash
grep -c $'\r' crlf.txt
tr -d '\r' <crlf.txt | wc -c
cat -A crlf.txt
```

- `$'\r'` is ANSI-C quoting. Bash turns it into a real carriage return.
- `cat -A` shows `^M` for a carriage return and `$` at each line end. It also shows tabs as `^I`.
- `tr -d '\r'` removes all carriage returns.

## Binary files

A binary file holds bytes that are not text. Examples are images, archives, and compiled programs.
Printing such a file to a terminal or a model is useless.

A simple and portable test: a text file has no NUL byte (the byte value 0). Most binary files have at least one in their first bytes.

```bash
is_binary() {
  local total clean
  total=$(head -c 8192 -- "$1" | wc -c)
  clean=$(head -c 8192 -- "$1" | tr -d '\000' | wc -c)
  [ "$total" -ne "$clean" ]
}
```

The function reads the first 8192 bytes twice. The second time it removes all NUL bytes. If the byte counts differ, the file has NUL bytes.
This is the same heuristic that tools such as `git` and `grep` use. It is not perfect. A file in UTF-16 has NUL bytes but is text.
A binary file can have no NUL byte in its first 8192 bytes. Treat the test as a guard, not as proof.

Other methods:

- `grep -I` treats a binary file as a non-match. `grep -q -I . file` succeeds for a text file that is not empty.
- `file --mime-encoding file` prints `binary` for binary data. It needs the `file` package, which is not always installed.
- `od -c file | head` and `xxd file | head` show the bytes in a safe form. Use them to look into a binary file.

```bash
xxd latin1.txt | head -n 1
od -An -c binary.bin | head -n 2
```

## Encodings

A text file is a sequence of bytes. An encoding tells how bytes map to characters.
Today the standard on Linux is UTF-8. Older files may use ISO-8859-1 (Latin-1), Windows-1252, or UTF-16.

The tool `iconv` checks and converts encodings.

```bash
iconv -f UTF-8 -t UTF-8 latin1.txt >/dev/null && echo valid || echo invalid
iconv -f ISO-8859-1 -t UTF-8 latin1.txt
iconv -f UTF-8 -t ASCII//TRANSLIT utf8.txt
```

- `-f` is the source encoding. `-t` is the target encoding.
- A conversion from UTF-8 to UTF-8 is a validity test. The command fails with a non-zero code when the input is not valid UTF-8.
- The suffix `//TRANSLIT` replaces a character that the target cannot hold with a similar one. For example, the euro sign becomes `EUR`.
- The option `-c` drops characters that cannot convert.
- `iconv -l` lists all names of encodings.

In the file `latin1.txt`, the letter "é" is one byte (`0xE9`). In UTF-8 the same letter is two bytes (`0xC3 0xA9`).
The byte `0xE9` alone is not valid UTF-8. So `iconv` reports an error.

Rule: do not guess. If a file is not valid UTF-8, find the real encoding from its source (a header, a document, or the person who made it) before you convert it.

## Interactive tools to avoid

| Tool | Problem | Use instead |
|------|---------|-------------|
| `less`, `more` | Wait for key presses. | `head`, `sed -n`, `cat` |
| `vim`, `nano`, `emacs` | Need a terminal. | `sed`, here-documents, a patch |
| `tail -f` | Never ends. | `timeout N tail -f` or `tail -n` |
| `git log`, `git diff` | May start a pager. | `git --no-pager ...` |
| `man` | Starts a pager. | `man cmd \| col -b \| head` |

Many tools start a pager only when stdout is a terminal. In a pipe or an agent harness, they print directly.
You can force this with `PAGER=cat` or `GIT_PAGER=cat`.

## The peek script

`peek` joins the ideas of this module:

```text
usage: peek FILE START [END]
```

- The output line format is the line number (width 5), a pipe sign, a space, and the text: `    5| line 05`.
- `END` defaults to `START + 19`. An `END` after the last line is not an error.
- A line longer than 80 bytes is cut to 80 bytes and `...` follows.
- The exit codes are fixed, so that a caller can react: 0 success, 1 file not readable, 2 wrong call, 3 binary file, 4 `START` is after the last line.

The central part is one `awk` program that stops early:

```bash
awk -v s="$start" -v e="$end" -v w=80 '
  NR >= s {
    line = $0
    if (length(line) > w) line = substr(line, 1, w) "..."
    printf "%5d| %s\n", NR, line
  }
  NR >= e { exit }
  END { if (NR < s) exit 4 }
' "$file"
```

The rule `NR >= e { exit }` stops the read after line `END`. In `awk`, the `END` block still runs after `exit`. It sets code 4 only when the file was shorter than `START`.
Messages for a person go to stderr. Data goes to stdout.

## Coming from another language

- Python: `itertools.islice(open(f), 4, 7)` reads a range. `open(f, encoding='utf-8', errors='strict')` is the strict decode.
- JavaScript (Node.js): `readline` with a line counter, or `fs.createReadStream` with `start` and `end` for bytes.
- Java: `Files.lines(path).skip(4).limit(3)`.
- In every language, read a range as a stream. Do not load the whole file into memory.

## Project tasks

Work in `project/`. Each task is a function in `tasks.sh`. The test runs `bash tasks.sh task_N` in a copy of `fixtures/`. It compares stdout and the exit code with `tests/expected/N.out`.

1. `task_1`: print the first 3 lines of `lines.txt`.
2. `task_2`: print the last 2 lines of `lines.txt`.
3. `task_3`: print the first 10 bytes of `lines.txt`, then a newline.
4. `task_4`: print lines 5 to 7 with their real line numbers, with `cat -n` and `sed`.
5. `task_5`: print lines 5 to 7 with `sed`, and make `sed` stop after line 7.
6. `task_6`: print only the number of lines of `lines.txt`, without the file name.
7. `task_7`: finish `is_binary`. The loop prints `NAME: binary` or `NAME: text`.
8. `task_8`: print `NAME: valid` or `NAME: invalid` for each file, with `iconv`.
9. `task_9`: print `latin1.txt` converted from ISO-8859-1 to UTF-8.
10. `task_10`: print the number of lines with a carriage return, and the number of bytes without carriage returns, in `crlf.txt`.
11. `task_11`: print for each file if it ends with a newline.
12. `bin/peek` (TODO(12)): write the whole script. The tasks `task_12` to `task_20` test it: a normal range, a default end, an end after the last line, a start after the last line, a binary file, a missing file, a wrong range, a long line, and an empty file.

Hints:

- Use `2>&1` in a command if you want to see its error message in the test output. The test runner reads only stdout and the exit code.
- For `peek`, test the arguments first, then the file, then the binary check, then print.
- The result `exit: N` in the expected files is made by `|| echo "exit: $?"` in the task.

## Run the tests

```bash
cd project && make test     # starter: tests fail
cd ../solution && make test # reference: all pass
```

Expected last line in `solution/`: `20 passed, 0 failed`.
In `project/`, the first run ends with `0 passed, 20 failed` and a non-zero exit code.
Run `make clean` when you finish.

## Common mistakes

- Cutting the range first and numbering second. The numbers then start at 1.
- Writing `tail -n 5` when you mean `tail -n +5`.
- Reading a whole big file with `cat` when `sed -n 'a,bp;bq'` is enough.
- Running `tail -f` or `less` in a script. They do not end.
- Treating a file that is not valid UTF-8 as UTF-8. Characters are lost or the tool fails.
- Forgetting a `\r` at the end of each line in a file from Windows.
- Counting lines with `wc -l` and forgetting that a missing final newline gives one line fewer.
- Printing a binary file to a terminal or to a model.

## Going further

- Add the option `-n` to `peek` that turns off the line numbers.
- Add a mode `peek FILE /regex/` that prints 5 lines of context around the first match.
- Let `peek` accept `-` for stdin.
- Add a size guard: refuse a file that is larger than 50 MB unless the caller sets an option.

## Verification status

- `make test` in `solution/` (bash 5.2, GNU coreutils, GNU sed, GNU awk): last line `20 passed, 0 failed`.
- `make test` in `project/`: builds and runs; last line `0 passed, 20 failed`, exit code not 0.
- `diff -r project/tests solution/tests`: no difference.
- NOT RUN: `file --mime-encoding`. The tool `file` is not installed on the build machine. The text mentions it as optional, and no test uses it.
- NOT RUN: GNU manual pages on www.gnu.org were not reachable on 2026-12-16. The tool facts come from the man7.org pages and from running the commands.

## Sources

- https://man7.org/linux/man-pages/man1/head.1.html - `head -n -N`, `-c -N`, size suffixes (checked 2026-12-16).
- https://man7.org/linux/man-pages/man1/tail.1.html - `tail -n +NUM`, `-c +NUM`, difference of `-f` and `-F`, `--pid`, `--retry` (checked 2026-12-16).
- https://man7.org/linux/man-pages/man1/wc.1.html - `wc -l` counts newline characters, `-c`, `-m`, `-w`, `-L` (checked 2026-12-16).
- https://man7.org/linux/man-pages/man1/iconv.1.html - `-f`, `-t`, `-c`, `//TRANSLIT`, non-zero exit on error (checked 2026-12-16). The exact exit status for invalid input is not stated there; it was checked by running `iconv` on the build machine.
- https://man7.org/linux/man-pages/man1/file.1.html - `--mime-encoding`, `--mime-type`, `-b` (checked 2026-12-16). The page gives no reliability statement for the MIME output.
- https://www.gnu.org/software/coreutils/manual/html_node/tail-invocation.html - GNU coreutils manual for `tail`. Fetch returned HTTP 429 on 2026-12-16 (not confirmed against this page).
- https://www.gnu.org/software/sed/manual/sed.html - GNU sed manual: addresses, `q`, `addr,+N`. Not reached on 2026-12-16; the examples were checked by running GNU sed (not confirmed against the page).
- The NUL-byte heuristic is a common practice. It is not taken from one standard (not confirmed).

Content without a source is the author's own design.
