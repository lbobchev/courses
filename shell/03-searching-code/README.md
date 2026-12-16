# Searching Code with grep, ripgrep, and find

> **Level:** Beginner to Intermediate · **Time:** 4-5 hours · **Tested with:** GNU/Linux, bash 5.2, GNU grep, GNU findutils, ripgrep (`rg`) 14, `jq` 1.7, git 2.47

## What you will build

You will answer 17 search questions about a small fixture repository. Each answer is one command line.
The questions cover text search (`grep`, `rg`), file search (`find`), and the way these tools handle ignored files, spaces in file names, and output order.

A coding agent (a program that lets a language model run commands) must find the right code before it can change it.
It does this with search commands, not with a person who knows the project. The tool and the options that you choose decide
if the result is short and exact, or long and noisy. This module teaches the general pattern. It makes no claim about the internals of a named product.

## What you will learn

- Search a tree of files for text with `grep -rn` and `grep -E`.
- Use `rg` with globs, file types, counts, file lists, context lines, fixed strings, and multiline patterns.
- Explain which files `rg` skips by default and how to turn that off.
- Read the exit code of a search tool correctly (0, 1, and 2).
- Get a stable, sorted output from tools that work in parallel.
- Read machine output with `rg --json` and `jq`.
- Find files by name, path, age, and size with `find`, and skip folders with `-prune`.
- Pass file names that contain spaces from `find` to `xargs` safely.

## Before you start

You must know these skills:

- You can use a pipe (`|`) and read an exit code.
- You know what a regular expression is (a pattern for text), at a basic level.
- You can use quotes in the shell so that the shell does not change a pattern.

Set up the module:

1. Open a terminal on GNU/Linux (a WSL shell is also good).
2. Check the tools: `grep --version`, `find --version`, `rg --version`, `jq --version`, `git --version`.
3. Go to the module folder: `cd project`.
4. Run `make test`. At the start, all tests fail. This is correct.

The test runner builds a git repository in a temporary folder for each task. It makes ignored files and sets file dates.
Nothing outside the temporary folder changes. No network is needed.

The tools `fd` and `tree` are good tools too. This module does not need them. Some systems do not have them.

## The fixture repository

Every task runs in a copy of this repository:

```text
src/main.py  src/util.py  src/net/client.py
web/app.js   web/app.test.js
tests/test_main.py
docs/README.md  docs/notes.txt  "docs/release notes.txt"
config/settings.yaml  config/db.json
vendor/lib.py
.env.example  .gitignore  marker.ref
```

The runner also creates files that `.gitignore` hides (`build/`, `node_modules/`, `debug.log`) and a binary file `assets/logo.bin` of 2048 bytes.
Two files (`src/net/client.py` and `docs/notes.txt`) are newer than `marker.ref`. All other files are older.

## How to choose a search tool

| Need | Tool |
|------|------|
| Text inside files | `rg`, or `grep -r` when `rg` is not installed |
| File names, sizes, dates | `find` |
| Text in the lines that git tracks | `git grep` |
| A list of the files that `rg` would search | `rg --files` |

The tool `rg` is not part of GNU/Linux by default. A harness or a machine may not have it. Write a fallback with `command -v rg`.
The tool `grep` is nearly always present.

## grep: the basics

`grep` prints the lines of its input that match a pattern.

```bash
grep -rn TODO src
```

- `-r` searches a directory tree. It does not follow symbolic links. `-R` follows all of them.
- `-n` prints the line number.
- `-i` ignores the case. `-w` matches whole words. `-v` prints the lines that do not match.
- `-F` treats the pattern as a fixed string, not a regular expression.
- `-E` uses extended regular expressions (ERE). Without it, `grep` uses basic regular expressions (BRE), where `+`, `?`, `|`, `(`, and `)` need a backslash.
- `-l` prints only the file names. `-c` prints a count of lines per file. `-q` prints nothing and only sets the exit code.
- `-A N`, `-B N`, `-C N` print N lines after, before, and around a match.
- `-I` ignores binary files. `--include='*.py'` and `--exclude-dir=node_modules` filter files and folders.

```bash
grep -rnE 'def (fetch|parse)_[a-z_]+' src
```

The option `-P` (Perl regular expressions) is a GNU extension. It is not in POSIX. Not every `grep` has it.

Order warning: `grep -r` prints files in the order of the directory. This order can differ between machines. Pipe the output to `sort` if you must compare it.

### Exit codes

| Code | Meaning |
|------|---------|
| 0 | At least one line matched. |
| 1 | No line matched. This is not an error. |
| 2 | An error occurred (for example, a file is missing). |

In a script with `set -e`, a search with no match stops the script. Handle it on purpose:

```bash
code=0
rg -q zzz_none || code=$?
echo "$code"
```

An agent that reads "exit code 1 and no output" must understand this as "nothing found", not "the tool failed".

## ripgrep (rg)

The tool `rg` searches a tree recursively. It is fast. It has good defaults for source code.

```bash
rg parse_config
```

### What rg skips by default

According to the ripgrep guide, `rg` skips:

- Files that match `.gitignore`, `.ignore`, and `.rgignore` rules.
- Hidden files and folders (names that start with a dot).
- Binary files (files with a NUL byte).
- Symbolic links (it does not follow them).

These flags turn the filters off, one level at a time:

| Flag | Effect |
|------|--------|
| `-u` | Do not use ignore files. |
| `-uu` | Also search hidden files and folders. |
| `-uuu` | Also search binary files. |
| `--hidden` | Search hidden files only. Ignore files still apply. |
| `--no-ignore` | Do not use ignore files. Hidden files are still skipped. |

Know this trap: `rg` reads a `.gitignore` file only when the folder is inside a git repository.
In a plain folder, it does not apply the rules. The flag `--no-require-git` applies them anyway.
The fixture runner runs `git init` for this reason.

Know the second trap: a search that finds nothing may be wrong because of a filter. If a result surprises you, run the same search with `-uu`.
If `rg` finds the text then, a filter hid it.

### Choose files: globs and types

```bash
rg -l -g '*.js' render
rg -t py -o --no-filename 'def \w+'
rg -g '!vendor' parse_config
```

- `-g GLOB` includes files that match a glob. A glob that starts with `!` excludes files. A later glob wins over an earlier one.
- `-t TYPE` searches only files of a type (`py`, `js`, `rust`, and others). `-T TYPE` excludes a type. `rg --type-list` shows all types.
- `--files` prints the files that `rg` would search, without a pattern. Use it to see what the filters do.
- Always quote a glob. Without quotes, the shell expands `*.js` before `rg` sees it.

### Choose the output

| Flag | Output |
|------|--------|
| `-n` | Line numbers (this is the default on a terminal; set it in a script). |
| `-l` | Only the names of files that match. |
| `-c` | The number of matching lines for each file. |
| `-o` | Only the matched text. |
| `--no-filename` | No file name in front of a line. |
| `-A N`, `-B N`, `-C N` | Context lines. |
| `-F` | A fixed string. Use it when the text has characters such as `(`, `[`, `.`. |
| `-w` | Whole words. |
| `-i`, `-S` | Ignore case. Smart case (ignore case only for an all-lowercase pattern). |

When stdout is not a terminal, `rg` prints no colors, no heading, and a `path:line:text` format. This format is stable for programs.

```bash
rg --sort path -nF 'os.environ["HOME"]'
rg --sort path -n -C1 'raise ValueError'
```

In the second command, a line with `:` after the file name is a match. A line with `-` is a context line.
A line with `--` separates groups.

### Stable order: --sort

`rg` searches files in parallel. The order of files in the output can change from run to run.
Add `--sort path` for a repeatable order. The ripgrep help states that sorting stops the parallel search, so it is slower on big trees.
Use it when a test or a diff compares the output. Do not use it on huge trees when the order does not matter.

### Multiline search

By default, a pattern cannot match across a line break. The flag `-U` (`--multiline`) lifts this rule.

```bash
rg --sort path -U -n 'try:\n.*\n\s*except'
```

In multiline mode, `\n` matches a line break. The dot does not match `\n`, unless you add `(?s)`.
With `-U`, the output shows every line of the match.

### Machine output: --json

```bash
rg --sort path --json TODO src | jq -r 'select(.type == "match") | "\(.data.path.text):\(.data.line_number)"'
```

The option `--json` prints one JSON object per line (JSON Lines). Each object has a `type` (`begin`, `match`, `context`, `end`, `summary`) and a `data` field.
A `match` object has `path`, `lines`, `line_number`, `absolute_offset`, and `submatches`.
A path or a line text is under `text` when it is valid UTF-8. Otherwise it is under `bytes` as base64.
Use `--json` when the next step is a program. Use the normal output when a person or a model reads it.

### Exit codes

`rg` uses 0 for a match, 1 for no match, and 2 for an error. If `rg` could search no files because of a filter, it prints a warning and exits with 2.

## find

`find` walks a tree and tests each file against an expression. It does not read file content.

```bash
find . -name '*.py'
find . -type f -size +1k
find . -type f -newer marker.ref
```

Main tests:

| Test | Meaning |
|------|---------|
| `-name 'GLOB'` | The base name matches a glob. Quote the glob. |
| `-path 'GLOB'` | The whole path matches a glob. |
| `-type f` / `-type d` | A regular file / a directory. |
| `-newer FILE` | Modified after `FILE`. |
| `-mtime -1` | Modified less than one day ago. |
| `-size +1k` | Larger than 1 KiB. A GNU unit; POSIX counts in 512-byte blocks, or bytes with the suffix `c`. |
| `-empty` | An empty file or folder. |

Actions:

| Action | Meaning |
|--------|---------|
| `-print` | Print the path (the default when no action is given). |
| `-print0` | Print the path and a NUL byte. |
| `-exec CMD {} \;` | Run `CMD` once for each file. |
| `-exec CMD {} +` | Run `CMD` with many files at a time. |
| `-delete` | Delete the file. Dangerous. |

### Skip a folder: -prune

```bash
find . -path ./vendor -prune -o -name '*.py' -print
```

Read it as: "if the path is `./vendor`, prune it; otherwise, if the name matches, print it".
You must put `-print` at the end. Without an action in the second branch, `find` also prints the pruned path.
The operator `-o` means "or". `-a` (and) is the default between tests.

The folder `.git` has many files. Prune it when you test dates or sizes:

```bash
find . -path ./.git -prune -o -type f -newer marker.ref -print
```

### Safe file names: -print0 and xargs -0

A file name can contain a space or a newline. A plain pipe splits such a name.
`docs/release notes.txt` becomes two words.

```bash
find . -path ./.git -prune -o -name '*.txt' -print0 | xargs -0 grep -l release
```

- `-print0` ends each name with a NUL byte. A file name cannot contain a NUL byte, so this is safe.
- `xargs -0` reads names that end with NUL. POSIX added `-0` and `-print0` in its 2024 edition. GNU tools have had them for a long time.
- `xargs` runs the command with as many names as fit. It does so once, or a few times.

`-exec ... {} +` does the same job without a pipe:

```bash
find src -name '*.py' -exec grep -c import {} +
```

The result of `find` has no fixed order. Pipe it to `sort` when you compare it.

## Choose and narrow: a method

1. Start with the file list: `rg --files -g '*.py' | head`.
2. Search for one exact name: `rg -nw parse_config`.
3. If there are too many results, count by file (`-c`) or list only files (`-l`).
4. Narrow with a type (`-t`) or a glob (`-g`).
5. Read one range of the right file (see a tool such as `sed -n 'a,bp'`).
6. If you find nothing, make the search wider (`-i`, `-uu`) before you decide that the text does not exist.

Keep the output short. A good search command returns few lines. Add `| head -n 50` when the size is not known.

## Coming from another language

- IDE "find in files" is the same as `rg -n`. The IDE hides ignored files like `rg` does.
- Python `pathlib.Path.rglob('*.py')` is `find . -name '*.py'`.
- Node.js `glob` packages follow the same glob rules, but `**` needs the right option.
- `git grep` searches only tracked files. It is a good choice in a git repository.

## Project tasks

Work in `project/`. Each task is a function in `tasks.sh`. Replace `echo TODO` with one command line.
The test runs `bash tasks.sh task_N` in a copy of the fixture repository and compares stdout with `tests/expected/N.out`.

1. `task_1`: list every `TODO` line under `src` with `grep`. Sort the result.
2. `task_2`: with `grep -E`, list the function definitions under `src` whose names start with `fetch_` or `parse_`.
3. `task_3`: list the files that contain `parse_config`, sorted by path. Ignored files must not appear.
4. `task_4`: print the count of `TODO` lines for each file.
5. `task_5`: print only the text `def NAME` of each Python function, with no file names.
6. `task_6`: list the JavaScript files that contain `render`.
7. `task_7`: find the literal text `os.environ["HOME"]`.
8. `task_8`: show each `raise ValueError` line with one line of context on each side.
9. `task_9`: find a `try:` line, one body line, and an `except` line with a multiline pattern.
10. `task_10`: print `FILE:LINE` for each `TODO` under `src` with `rg --json` and `jq`.
11. `task_11`: list the files with `parse_config`, including the files that `.gitignore` hides.
12. `task_12`: print the exit code of `rg` for a text that does not exist.
13. `task_13`: list all `.py` files without the folder `vendor`.
14. `task_14`: list the regular files that are newer than `marker.ref`, without `.git`.
15. `task_15`: list the `.txt` files with the word `release`. Handle the space in a file name.
16. `task_16`: list the regular files larger than 1 KiB, without `.git`.
17. `task_17`: count the lines with `import` in each `.py` file under `src` with `find -exec`.

Hints:

- For tasks that use `rg`, add `--sort path`. The test compares exact output.
- For tasks 13 to 17, pipe to `sort` where the task says so.
- Use `rg --files` and `rg -uu` to check what the filters do.

## Run the tests

```bash
cd project && make test     # starter: tests fail
cd ../solution && make test # reference: all pass
```

Expected last line in `solution/`: `17 passed, 0 failed`.
In `project/`, the first run ends with `0 passed, 17 failed` and a non-zero exit code.
Run `make clean` when you finish.

## Common mistakes

- Taking exit code 1 from `grep` or `rg` as an error. It means "no match".
- Searching with `rg` and not knowing that it skips ignored, hidden, and binary files.
- Writing `-name *.py` without quotes. The shell expands the glob in the current folder.
- Using `find ... | xargs` without `-print0` and `-0`. A name with a space breaks.
- Forgetting `-print` after `-prune ... -o`. The pruned folder then appears in the output.
- Comparing the output of `rg` without `--sort path`. The order changes.
- Searching a regular expression when the text has special characters. Use `-F`.
- Using `-newer` or `-size` without pruning `.git`. Git files change often.

## Going further

- Write a function `search` that uses `rg` when it exists, and `grep -rnI` when it does not.
- Find all files that contain `TODO` but not `FIXME` with `rg -l TODO | xargs -d '\n' grep -L FIXME`.
- Replace task 10 with a `jq` program that prints a JSON array of objects `{file, line, text}`.
- Compare `git grep -n TODO` with `rg -n TODO` on a repository that has untracked files.

## Verification status

- `make test` in `solution/` (bash 5.2, GNU grep, GNU findutils, ripgrep 14, jq 1.7, git 2.47): last line `17 passed, 0 failed`.
- `make test` in `project/`: builds and runs; last line `0 passed, 17 failed`, exit code not 0.
- `diff -r project/tests solution/tests`: no difference.
- Checked by running `rg` 14: `.gitignore` rules do not apply outside a git repository, `--no-require-git` applies them, and a search that reads no file exits with 2.
- NOT RUN: `fd` and `tree`. They are not installed on the build machine. No test uses them.
- NOT RUN: GNU grep and GNU findutils manuals on www.gnu.org were not reachable on 2026-12-16. Facts about `grep` and GNU-only `find` options come from running GNU grep and GNU find.

## Sources

- https://raw.githubusercontent.com/BurntSushi/ripgrep/master/GUIDE.md - ripgrep default filters (ignore files, hidden, binary, symbolic links), `-u`, `-uu`, `-uuu`, `-g`, `-t`, `-U`, `-F`, `-c`, `--files` (checked 2026-12-16). The guide does not cover `-l` and `--json`.
- https://raw.githubusercontent.com/BurntSushi/ripgrep/master/crates/core/flags/defs.rs - ripgrep flag help for `-l`, `-c`, `--hidden`, `--glob` (checked 2026-12-16). The part about `--sort`, `--json`, and `--no-require-git` was not in the text that was read; those facts come from `rg --help` of ripgrep 14 on the build machine.
- https://raw.githubusercontent.com/BurntSushi/ripgrep/master/crates/printer/src/jsont.rs - JSON message types `begin`, `match`, `context`, `end` and their fields (checked 2026-12-16). The type `summary` was not in the text that was read (not confirmed there).
- https://pubs.opengroup.org/onlinepubs/9799919799/utilities/find.html - POSIX `find`: `-prune`, `-newer`, `-size`, `-exec ... {} +`, `-print0` (new in Issue 8), `-path`, `-name`, exit status (checked 2026-12-16).
- https://pubs.opengroup.org/onlinepubs/9799919799/utilities/xargs.html - POSIX `xargs`: `-0` added in Issue 8, default splitting of input, exit status (checked 2026-12-16).
- The exit codes of `grep` (0, 1, 2) come from the GNU grep manual at https://www.gnu.org/software/grep/manual/grep.html. Not reached on 2026-12-16; checked by running GNU grep (not confirmed against the page).
- The `jq` filter syntax is from the jq manual at https://jqlang.org/manual/. Not reached on 2026-12-16; checked by running jq 1.7 (not confirmed against the page).

Content without a source is the author's own design.
