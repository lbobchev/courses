# Editing Files Safely from the Command Line

> **Level:** Intermediate · **Time:** 4-5 hours · **Tested with:** GNU/Linux, bash 5.2, GNU sed, GNU diffutils 3.10, GNU patch 2.8, perl 5.40

## What you will build

You will build `replace_once`, a script that replaces one exact piece of text in a file. It changes the file only when the text occurs exactly one time.
It writes the new file in a safe way (a temporary file, then a rename), keeps the file mode, and keeps a missing final newline.

You will also finish ten short tasks. They cover `sed -i`, here-documents, `diff -u`, `patch`, `perl -pi`, atomic writes, and counting matches.

A coding agent (a program that lets a language model run commands) must change files without an editor.
A wrong edit can hit the wrong line, hit ten lines instead of one, or damage a file when a command stops half way.
These tools and checks lower that risk. The text describes the general pattern. It makes no claim about the internals of a named product.

## What you will learn

- Change text in place with `sed -i`, and know the differences between GNU sed and BSD sed.
- Choose between an exact-string edit and a regular expression.
- Write special characters in a `sed` replacement (`&`, `/`, `\`) without errors.
- Write a whole file with a here-document.
- Make and apply a patch with `diff -u` and `patch`, and test it with a dry run.
- Edit with `perl -pi` and pass the text in environment variables.
- Write a file atomically (temporary file in the same folder, then `mv`).
- Make sure that an edit matches exactly once, and fail with a clear exit code when it does not.

## Before you start

You must know these skills:

- You can run `sed 's/a/b/'` on a file and read the result.
- You know what a regular expression is, at a basic level.
- You know the quoting rules of the shell (single and double quotes) and here-documents.
- You can read a shell script with `if`, variables, and functions.

Set up the module:

1. Open a terminal on GNU/Linux (a WSL shell is also good).
2. Check the tools: `sed --version`, `diff --version`, `patch --version`, `perl -v`.
3. Go to the module folder: `cd project`.
4. Run `make test`. At the start, most tests fail. This is correct.

All tests run in a folder from `mktemp -d`. They change only files in that folder.
The tool `ed` is a standard editor. This machine does not have it, so no test uses it.

## Why an edit can go wrong

| Risk | Example | Defense |
|------|---------|---------|
| The text matches more places than you think. | `s/x=/y=/` changes two lines. | Count the matches first. |
| The text matches nothing. | A typo in the pattern. | Check that the file changed. |
| Special characters. | A `/` in a URL ends the `sed` expression. | Use another delimiter, or an exact-string tool. |
| The shell changes the text. | `$HOME` expands in double quotes. | Use single quotes or a quoted here-document. |
| A crash in the middle of a write. | The file is half written. | Write a temporary file, then rename. |
| Lost file mode or final newline. | A script is not executable any more. | Copy the mode. Keep the end of the file. |
| A bad edit that you cannot undo. | No copy of the old file. | Use git, a backup suffix, or a patch. |

Rule: a safe edit has three parts. Check before the edit. Make the change in a way that cannot leave a half result. Check after the edit.

## sed -i

The option `-i` makes `sed` write the result back to the file.

```bash
sed -i 's/DEBUG=false/DEBUG=true/' app.conf
sed -i.bak 's/DEBUG=false/DEBUG=true/' app.conf
```

The second form keeps a backup with the suffix `.bak`.

GNU sed and BSD sed (macOS) differ here. This is a common cause of agent errors:

| Form | GNU sed | BSD sed |
|------|---------|---------|
| `sed -i 's/a/b/' f` | Works. | Error: it reads `s/a/b/` as the backup suffix. |
| `sed -i '' 's/a/b/' f` | Error: `''` is read as the script. | Works (no backup). |
| `sed -i.bak 's/a/b/' f` | Works. | Works. |

The portable form is `sed -i.bak ...`. POSIX does not define `-i`. In the POSIX specification, the options of `sed` are `-n`, `-e`, `-f`, and `-E`.
In a script that must run on both systems, write a temporary file and `mv` it, as in the last section.

`sed -i` writes a new file and renames it over the old one. So it changes the inode of the file.
A hard link breaks, and the owner may change if you are not the owner.

### Delimiters and special characters

The `s` command accepts any delimiter. Use another one when the text holds slashes:

```bash
sed -i 's|http://old.example.com/api|https://new.example.com/v2|' urls.txt
```

In the pattern, these characters are special in a basic regular expression: `.`, `*`, `[`, `]`, `^`, `$`, and `\`.
In the replacement, two characters are special:

- `&` means "the matched text". Write `\&` for a literal ampersand.
- `\1` to `\9` mean "a captured group". A backslash and a newline mean a line break.

```bash
sed -i 's/NAME/R\&D/g' template.txt
```

The same `&` rule is in the POSIX specification of `sed`. The flag `g` changes every match on a line. Without it, only the first match on each line changes.

### Addresses

An address limits the edit to lines:

```bash
sed -i '2,3s/old_name/new_name/' names.py
sed -i '/^\[server\]/,/^\[/s/port=.*/port=9000/' app.ini
```

The first command works on lines 2 to 3. The second works from a `[server]` line to the next section header.
Test an address with `sed -n 'ADDRESSp'` before you edit.

## Exact string or regular expression

A regular expression is a good tool for patterns. It is a risk for an exact text. Every special character changes the meaning.
A name such as `a.b` matches `a-b` too. A text with a `/` or an `&` needs escaping.

Prefer an exact-string tool when the text is not a pattern:

- `perl -pi -e 's/\Q$ENV{OLD}\E/$ENV{NEW}/g'` with the text in environment variables. `\Q...\E` turns off special meaning in the pattern.
- A small script such as `replace_once` in this module. Bash can replace a literal string: `${content/"$old"/"$new"}`. The quotes make the pattern literal.
- `awk` with `index()` and `substr()` for a literal search.

```bash
OLD='a.b' NEW='X' perl -pi -e 's/\Q$ENV{OLD}\E/$ENV{NEW}/g' dots.txt
```

Pass the text in the environment, not inside the Perl code. Then the shell and Perl cannot read it as code.
The option `-p` runs the code on each line and prints it. The option `-i` edits in place. Add a suffix (`-i.bak`) to keep a backup.

In `replace_once`, the line `shopt -u patsub_replacement` turns off a feature of bash 5.2. With this feature on, an unquoted `&` in a pattern replacement means "the matched text".

## Write a whole file: here-documents

For a new file or a full rewrite, a here-document is the safest method. No pattern is involved.

```bash
cat >hello.sh <<'EOT'
#!/bin/sh
echo "home is $HOME"
EOT
chmod +x hello.sh
```

- Quote the delimiter (`'EOT'`) so that the shell does not expand `$HOME`, backticks, or `\`.
- `>` replaces the file. `>>` appends. Check that you use the right one.
- The closing word must be alone on its line.
- For a file that a program reads, add a final newline (the last line before `EOT` has one).

## Show a change: diff -u

`diff -u` prints the difference of two files in the unified format. This is the format that `patch` and `git apply` read.

```bash
diff -u --label a/target.txt --label b/target.txt old.txt new.txt
```

- A line with `-` is removed. A line with `+` is added. A line with a space is context.
- A line `@@ -1,4 +1,5 @@` gives the start and length of the hunk in the old and new file.
- The exit code is 0 for "no difference", 1 for "differences found", and more than 1 for an error. In a script with `set -e`, add `|| true` or test the code.
- `--label` sets the file names in the header. Without it, the header has file names and times. The times make the output change in each run.
- Show a diff before and after an edit. It is the shortest review of a change.

## Apply a patch: patch

```bash
patch -p1 <fix.patch
patch --dry-run -p1 <fix.patch
```

- `-p1` removes the first path part (`a/` and `b/`) from the names in the patch.
- `--dry-run` tests the patch. It changes no file. Run it first.
- `-R` applies the patch in reverse (an undo).
- The exit code is 0 if all hunks apply, 1 if some hunk fails, and 2 for a bigger error.
- By default, `patch` accepts a fuzz factor of 2. It may ignore up to 2 lines of context when it looks for a place. A larger fuzz raises the risk of a wrong place.
  Use `-F0` when you need an exact match.
- A failed hunk goes to a `.rej` file next to the target. With a real run, a `.orig` file may be left. Delete these when you finish.

```bash
code=0
patch --dry-run -p1 <bad.patch >/dev/null 2>&1 || code=$?
echo "exit: $code"
```

In a git repository, `git apply --check patch` and `git apply patch` do the same job. They are strict by default and do not use fuzz.

## Other editors for scripts

- `ed` and `ex` take commands from stdin. `ed -s file <<'EOT'` followed by commands such as `3d`, `w`, and `q` is a portable way to edit. `ed` is in POSIX, but it is not installed on every machine.
- `perl -pi -e` is available on most Linux systems. It handles multi-line edits with `-0777` (read the whole file as one string).
- `python3 - <<'EOF'` with `pathlib.Path.read_text` and `str.replace` is simple for a literal edit. Check the count first (`text.count(old)`).
- `awk` writes to stdout, so combine it with a temporary file and `mv`.

## Atomic writes: temporary file and rename

A program that writes a file in place can stop in the middle (a crash, a timeout, a full disk). The file is then half written.
A safe write has three steps:

1. Write the complete new content to a temporary file in the same folder.
2. Copy the mode (and the owner when needed) from the old file.
3. Rename the temporary file over the old file with `mv`.

```bash
tmp=$(mktemp ./config.json.XXXXXX)
printf '{"version": 2}\n' >"$tmp"
mv "$tmp" config.json
```

The system call `rename()` replaces the new name in one step. The Linux manual states that another process never finds the new name missing.
A reader sees the old file or the new file, never a half file.
The rename is atomic only inside one file system. If the two paths are on different mounts, `rename()` fails with `EXDEV`, and `mv` falls back to copy and delete (not atomic).
So create the temporary file in the same folder as the target, not in `/tmp`.

Details to handle:

- Use `trap 'rm -f "$tmp"' EXIT` so that a failed run leaves no temporary file.
- Use `chmod --reference="$file" "$tmp"` (GNU) to keep the mode.
- If the target is a symbolic link, resolve it first with `readlink -f`. Otherwise `mv` replaces the link with a file.
- For durability after a power loss you also need `sync`. For an agent working in a project, the atomic rename is usually enough.

## Make sure that the edit matched once

The most useful check is the count. Before an edit, count the matches. After the edit, check the result.

```bash
grep -oF -- 'old_name' names.py | wc -l
grep -cF -- 'old_name' names.py
```

- `grep -o` prints one line for each match, so `wc -l` counts matches. `grep -c` counts lines. A line with two matches gives different numbers.
- `-F` makes the pattern a fixed string.
- The check "count equals 1" turns a silent wrong edit into a clear error.

The finished `replace_once` follows these rules:

| Exit code | Meaning |
|-----------|---------|
| 0 | One match was replaced. |
| 1 | No match. |
| 2 | Wrong call (not three arguments, or an empty OLD text). |
| 3 | More than one match. |
| 4 | The file is not readable, or it is binary. |

The core of the script:

```bash
content=$(cat -- "$file"; printf x)
content=${content%x}
rest=${content//"$old"/}
count=$(((${#content} - ${#rest}) / ${#old}))
```

- The `printf x` trick keeps the final newline, because `$( )` removes trailing newlines. The next line removes the `x`.
- Removing every match gives a shorter string. The difference divided by the length of OLD is the number of matches (matches do not overlap).
- A shell variable cannot hold a NUL byte, so the script refuses binary files first.
- `printf '%s'` writes the result without an extra newline.

## Coming from another language

- Python: `Path.write_text(text.replace(old, new, 1))` is the exact-string edit. `tempfile.NamedTemporaryFile` and `os.replace` make an atomic write.
- JavaScript (Node.js): `fs.writeFileSync(tmp, data)` then `fs.renameSync(tmp, file)`.
- Java: `Files.write(tmp, bytes)` then `Files.move(tmp, file, StandardCopyOption.ATOMIC_MOVE)`.
- In all of them, a method that takes a regular expression (`replaceAll`) is a risk for an exact text.

## Project tasks

Work in `project/`. Each task is a function in `tasks.sh`. The test runs `bash tasks.sh task_N` in a copy of `fixtures/`.
It compares stdout and the exit code with `tests/expected/N.out`.

1. `task_1`: change `DEBUG=false` to `DEBUG=true` in `app.conf` with a `.bak` backup. Print the file and the `DEBUG` line of the backup.
2. `task_2`: replace a URL in `urls.txt` with `sed`. Use another delimiter.
3. `task_3`: replace `NAME` with the literal text `R&D` in `template.txt`.
4. `task_4`: replace `old_name` on lines 2 and 3 of `names.py` only.
5. `task_5`: write `hello.sh` with a quoted here-document. Run it with `HOME=/demo`.
6. `task_6`: print a unified diff of `old.txt` and `new.txt` with the labels `a/target.txt` and `b/target.txt`.
7. `task_7`: apply `fix.patch` and print `target.txt`.
8. `task_8`: dry-run `bad.patch`. Print its exit code and show that `target.txt` did not change.
9. `task_9`: replace the literal text `a.b` in `dots.txt` with `perl -pi` and environment variables.
10. `task_10`: write `config.json` atomically. Print it, and print the number of files whose name starts with `config.json`.
11. `match_count`: finish the function (TODO(11)). It prints how many times a fixed text occurs, not how many lines.
12. `bin/replace_once` (TODO(12)): write the script. The tasks `task_12` to `task_21` test it. They cover a normal edit, no match, two matches, special characters, a multi-line text, a missing final newline, the file mode, a binary file, wrong calls, and a clean folder after a failure.

Hints:

- In task 3, the `&` needs a backslash in the replacement.
- In task 8, a dry run changes no file. A real run with a bad patch can leave `.rej` and `.orig` files.
- For `replace_once`, test the arguments first, then the file, then count, and write last.
- The test shows only the relative file name in messages. Print the name that the caller gave, not the resolved path.

## Run the tests

```bash
cd project && make test     # starter: most tests fail
cd ../solution && make test # reference: all pass
```

Expected last line in `solution/`: `21 passed, 0 failed`.
In `project/`, the first run ends with a line such as `2 passed, 19 failed` and a non-zero exit code.
Run `make clean` when you finish.

## Common mistakes

- Using `sed -i ''` on GNU sed, or `sed -i 's/a/b/'` on BSD sed. Use `sed -i.bak`.
- Using a regular expression for a text that has `.`, `*`, `[`, `/`, or `&`.
- Writing `>` when you mean `>>` (or the reverse).
- Using an unquoted here-document delimiter, so that `$VAR` expands in the file.
- Applying a patch without a dry run, and with fuzz.
- Writing the temporary file in `/tmp`, so that the rename crosses a file system.
- Replacing a symbolic link with a normal file by `mv`.
- Forgetting that `$( )` removes the final newlines of a file.
- Not checking the count. An edit that changes ten lines looks like a success.

## Going further

- Add the option `-n N` to `replace_once` that expects exactly N matches.
- Add a `--dry-run` option that prints a `diff -u` and changes nothing.
- Keep the owner of the file when the script runs as root (`chown --reference`).
- Write `replace_once` in Python and compare the size and the number of edge cases.

## Verification status

- `make test` in `solution/` (bash 5.2, GNU sed, diffutils 3.10, GNU patch 2.8, perl 5.40): last line `21 passed, 0 failed`.
- `make test` in `project/`: builds and runs; last line `2 passed, 19 failed`, exit code not 0.
- `diff -r project/tests solution/tests`: no difference.
- NOT RUN: `ed`. It is not installed on the build machine. The text describes it, and no test uses it.
- NOT RUN: BSD `sed`. It is not available. The table of GNU and BSD differences is from the sources below, not from a test.
- NOT RUN: the GNU sed manual on www.gnu.org was not reachable on 2026-12-16. The sed behavior was checked by running GNU sed.

## Sources

- https://pubs.opengroup.org/onlinepubs/9799919799/utilities/sed.html - POSIX `sed`: no `-i` option, options `-n`, `-e`, `-f`, `-E`, and the `&` and `\&` rule in the replacement (checked 2026-12-16).
- https://pubs.opengroup.org/onlinepubs/9799919799/utilities/diff.html - POSIX `diff`: `-u` and `-U n` unified format, exit status 0, 1, and more than 1 (checked 2026-12-16).
- https://man7.org/linux/man-pages/man1/patch.1.html - `patch`: `-p`, `--dry-run`, `-R`, `--reject-file`, exit status, default fuzz factor 2, `-F` (checked 2026-12-16).
- https://man7.org/linux/man-pages/man2/rename.2.html - `rename()` replaces an existing name atomically, and fails with `EXDEV` across mounts (checked 2026-12-16).
- The GNU and BSD difference for `sed -i` is common knowledge about the BSD `sed` manual (https://man.freebsd.org/cgi/man.cgi?sed). It was not read on 2026-12-16 (not confirmed).
- The Perl option `-i`, `-p`, `-0777`, and `\Q...\E` are documented in perlrun and perlop (https://perldoc.perl.org/perlrun). Not read on 2026-12-16; checked by running perl 5.40 (not confirmed against the page).
- The bash option `patsub_replacement` is documented in the bash reference manual (https://www.gnu.org/software/bash/manual/html_node/Shell-Parameter-Expansion.html). Not reached on 2026-12-16; checked by running bash 5.2 (not confirmed against the page).

Content without a source is the author's own design.
