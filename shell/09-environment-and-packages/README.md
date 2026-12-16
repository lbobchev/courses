# Environment and packages: PATH, variables, project-local tools, and permissions

> **Level:** Beginner to Intermediate · **Time:** 3-4 hours · **Tested with:** bash 5.2, GNU coreutils, python3 3.13 (`venv`), node 24 and npm 11 (optional)

## What you will build

You will build a `doctor` script that reports which tools exist and which version each tool has.
The script exits with a non-zero code when a tool is missing, so that a program can act on the result.
You will also build `show_env.sh`, which prints environment variables and hides the values of secrets.
Twelve short tasks teach the rules behind these scripts: `PATH`, variable scope, startup files, project-local packages, permissions, and temporary folders.

## What you will learn

- Explain how the shell finds a command with `PATH`.
- Test that a tool exists with `command -v`, and tell a built-in from a file with `type -t`.
- Explain which variables a child process sees.
- Explain which startup files a non-interactive shell reads.
- Install packages in the project folder and not in the system.
- Read and set file permissions with `chmod` and `umask`.
- Recognize the risks of `sudo`.
- Create temporary files and folders in a safe way.

## Before you start

You need these skills:

- You can run a command and a script in a terminal.
- You know what a file path and a file permission are.
- You can read a short bash function.

Setup:

1. Open a terminal in the module folder and run `cd project`.
2. Make sure that `bash`, `python3`, `stat`, `mktemp`, and `make` exist. `npm` and `node` are optional (task 7).
3. Run `make test`. All tests fail at the start.
4. Edit `tasks.sh`, `bin/doctor.sh`, and `bin/show_env.sh`. Replace each `TODO(n)` with working code.
5. Run `make test` until the last line says `14 passed, 0 failed`.

The runner sets `HOME` to a temporary folder for each task, so no test reads your own `.bashrc`.
The runner prints `skip` for task 7 when `npm` is not installed.

## Why the environment matters for agents

An agent harness (the program that runs the model and its tools) usually starts each command in a new non-interactive shell.
(This is the general pattern. A specific product can differ. Not confirmed for any named product.)
The agent often cannot see why a command fails. A missing tool, a wrong `PATH`, or a variable that is not exported looks like an unclear error.
A short check of the environment at the start saves many wrong guesses.

The rules for this module:

1. Check before you use: is the tool there, and which version is it?
2. Install in the project folder. Do not change the system.
3. Give a command only the variables that it needs.
4. Never print a secret.

## PATH

`PATH` is a list of folders, separated by `:`.
When you type a command name without a slash, the shell looks in each folder from left to right.
It runs the first match.

```bash
p="/usr/bin::/opt/tool:/bin"
printf '%s\n' "${p//:/$'\n'}" | awk '{ printf "%d %s\n", NR, ($0 == "" ? "<cwd>" : $0) }'
```

```text
1 /usr/bin
2 <cwd>
3 /opt/tool
4 /bin
```

An empty entry (`::`, a leading `:`, or a trailing `:`) means the current folder.
This is a security risk: a file in the current folder can replace a system command.
Never add `.` or an empty entry to `PATH`.

Rules for a script:

- To prepend a project folder, write `PATH="$PWD/bin:$PATH"`. The project folder wins.
- To append, write `PATH="$PATH:/extra/bin"`. The system wins.
- `export PATH=...` in a script changes `PATH` only for that script and its children. It does not change the shell that called the script.

## Find a command: command -v, type, and which

```bash
have() { command -v "$1" >/dev/null 2>&1; }
for t in sh nosuchtool_xyz; do
  if have "$t"; then echo "$t: yes"; else echo "$t: no"; fi
done
```

`command -v <name>` prints how the shell would run the name. It exits with 0 if it finds the name, and with 1 if not.
It is a bash built-in, so it works when no `which` program is installed.
`which` is an external program. It does not know built-ins and functions, and it differs between systems. Avoid it in scripts.

`type -t <name>` prints one word:

| Word | Meaning |
| --- | --- |
| `builtin` | A built-in command such as `cd` |
| `file` | A program in a folder of `PATH` |
| `function` | A shell function |
| `alias` | An alias (not in a non-interactive shell) |
| `keyword` | A reserved word such as `if` |
| (empty) | Not found. The exit code is 1 |

`type -a <name>` lists all matches. It shows when a function hides a program.
A new `PATH` may not take effect for a command that the shell remembered. Run `hash -r` to clear the memory.

## Variables and scope

A shell variable is not visible to a child process unless you export it.

```bash
FOO=outer
bash -c 'echo "child sees: ${FOO-unset}"'      # child sees: unset
export FOO
bash -c 'echo "child sees: ${FOO-unset}"'      # child sees: outer
FOO=inline bash -c 'echo "inline: $FOO"'       # inline: inline
env -i "$BASH" -c 'echo "${HOME-unset}"'       # unset
```

- `export NAME` puts the variable in the environment of all later children.
- `NAME=value command` sets the variable for this one command only.
- `env -i command` runs the command with an empty environment. Use it to test that a script does not rely on hidden variables. Give the full path of `bash` (`"$BASH"`), because `PATH` is empty.
- A child can never change the variables of its parent. A script that you run cannot set a variable in your shell. Use `source script.sh` for that.
- `${NAME-default}` uses the default only if the variable is unset. `${NAME:-default}` also uses it if the variable is empty.

An agent harness often runs each command in a new shell, so `export` in one call does not last until the next call.
Put values that must stay in a file, and read them with `source`.

## Startup files

Which files does bash read when it starts?
This list shows the rules of bash 5.2 that the tests demonstrate:

| Kind of shell | Reads |
| --- | --- |
| Non-interactive (`bash -c`, `bash script.sh`) | The file named by `BASH_ENV`, if it is set. Nothing else. |
| Interactive, not a login shell | `~/.bashrc` |
| Login shell | `/etc/profile`, then the first of `~/.bash_profile`, `~/.bash_login`, `~/.profile` |

The consequence: an alias, a function, or a `PATH` change in `~/.bashrc` is not there for a non-interactive command.

```bash
bash -c 'echo plain'                                                   # plain
bash --noprofile --rcfile ./.bashrc -i -c 'echo interactive' </dev/null   # bashrc loaded, then interactive
BASH_ENV=./env.sh bash -c 'echo "from BASH_ENV: ${FROM_ENV-unset}"'    # from BASH_ENV: yes
```

If a tool is installed by a version manager that changes `PATH` in `~/.bashrc`, a non-interactive command cannot find it.
Fix the problem in one of these ways:

1. Use the full path of the tool.
2. Put `PATH` in a file that the harness sources, or set `BASH_ENV`.
3. Start the command with `bash -lc '...'` to read the login files. Check first that this does not print text or ask a question.

Many `.bashrc` files start with a check that stops when the shell is not interactive (`case $- in *i*) ;; *) return;; esac`).
Code after that check never runs for an agent.

## Python: a project-local virtual environment

A virtual environment (venv) is a folder with its own Python interpreter and its own package folder.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install requests
.venv/bin/python script.py
```

You do not need to "activate" the venv.
Call the interpreter in the folder directly. Activation only puts `.venv/bin` at the front of `PATH`.
In the test, `python3 -m venv --without-pip .venv` makes the venv without `pip`, so that no network and no `ensurepip` is needed.
On Debian and Ubuntu, the default `venv` needs the system package `python3-venv`. Without it, `venv` stops with an error about `ensurepip`.
The file `.venv/pyvenv.cfg` shows `include-system-site-packages = false`, which means the venv does not see system packages.

```bash
.venv/bin/python -c 'import sys; print(sys.prefix != sys.base_prefix)'
```

```text
True
```

Add `.venv/` to `.gitignore`. Never install into the system Python with `sudo pip install`.

## Node: node_modules in the project

`npm install` puts packages in `./node_modules` of the project and records them in `package.json`.
A program that a package provides is in `node_modules/.bin`. Run it with `npx <name>` or `./node_modules/.bin/<name>`.
Global installs (`npm install -g`) change the system or the user prefix. Avoid them in an agent task.

The test installs a folder from the disk, so no registry is used:

```bash
mkdir app && cd app
npm init -y >/dev/null
npm install ../localpkg --offline --no-audit --no-fund --silent
node -e "console.log(require('localpkg').hi())"
```

The npm manual says that a folder outside the project root is installed as a symbolic link.
Use `npm ci` in a pipeline: it installs exactly what the lock file lists, and it fails if `package.json` and the lock file differ.
Set `npm_config_cache` to a folder in the project if you do not want to write in the home folder.

## Rust: cargo (not run in this module)

Cargo builds in the `target/` folder of the project, so a build is already project-local.
`cargo install --root <dir> <crate>` installs a program in a folder that you choose, and `CARGO_HOME` moves the cache.
Cargo is not installed on the author's machine, so no test uses it. These two facts are not confirmed on a source page.

## Permissions: chmod and umask

Each file has three groups of permission bits: owner, group, and others.
Each group has read (4), write (2), and execute (1).
`644` means owner read and write, all others read only. `755` adds execute.

```bash
stat -c '%a %n' file      # print the number and the name
chmod 640 file            # set the exact mode
chmod +x script.sh        # add execute for all
chmod u+x,go-w file       # add execute for the owner, remove write for group and others
```

A script without the execute bit fails when you run `./script.sh`. The shell reports the exit code 126 ("permission denied").
`bash script.sh` works without the bit, because bash reads the file as data.

The `umask` removes bits from every new file and folder.

| `umask` | New file | New folder |
| --- | --- | --- |
| `022` | `644` | `755` |
| `077` | `600` | `700` |

A new file starts from `666` and a new folder from `777`. The umask removes its bits.
Use `umask 077` in a script that creates files with private data.
A `umask` in a subshell `( umask 077; ... )` does not change the caller.

Avoid `chmod -R 777`. It lets every user change the files, and it hides the real problem.
Avoid `chmod -R` with a variable that can be empty.

## sudo and its risks

`sudo` runs a command as the root user. Root can change or delete any file.

- An agent must not run `sudo`. The command can ask for a password and hang, or it can change the system.
- `sudo pip install` and `sudo npm install -g` write files that belong to root into the project or the home folder. Later, a normal user cannot remove them.
- `curl ... | sudo sh` runs code that you did not read as root.
- A package manager that needs `sudo` (for example `apt`) is a task for a person.

To find scripts that call `sudo`:

```bash
grep -rlw sudo scripts | sort
grep -rnw sudo scripts | sort
```

`-w` matches the whole word, `-l` lists the file names, and `-n` adds the line numbers.
When a command fails with "permission denied", find the cause. Do not fix it with `sudo`.

## Temporary files and folders: mktemp

`mktemp` creates a unique name and creates the file or folder in one atomic step.
A fixed name such as `/tmp/out.txt` is a risk: another process can create it first, or two runs can use the same file.

```bash
export TMPDIR="$PWD/scratch"
d=$(mktemp -d)
(trap 'rm -rf "$d"' EXIT; touch "$d/x")
```

- `mktemp` makes a file with mode `600`. `mktemp -d` makes a folder with mode `700`.
- The default name is `tmp.XXXXXXXXXX` in `$TMPDIR` (or `/tmp` if the variable is not set).
- Always remove the folder. `trap '...' EXIT` runs the removal when the script ends, also after an error.
- A variable in `rm -rf "$d"` must never be empty. Use `rm -rf "${d:?}"` in the trap.

## The doctor script

A `doctor` script lists the tools that a task needs, and shows the version of each tool.

```bash
for tool in "$@"; do
  if command -v "$tool" >/dev/null 2>&1; then
    version=$("$tool" --version 2>&1 | head -n 1)
    printf 'ok      %s %s\n' "$tool" "${version:-unknown}"
  else
    printf 'missing %s\n' "$tool"
    status=1
  fi
done
exit "$status"
```

Set `status=0` before the loop. The exit code makes the result usable in `if` and in a pipeline.
Some tools do not know `--version`. They print an error or nothing. The script shows the first line or `unknown`. It never stops.

## Do not print secrets

`env` and `printenv` print every variable, also a token or a password.
`show_env.sh` prints only variables that start with `APP_`, and replaces the value of `TOKEN`, `KEY`, `SECRET`, and `PASSWORD` names with `***`.

```bash
env -i PATH="$PATH" APP_NAME=demo APP_API_KEY=abc APP_DB_PASSWORD=x APP_MODE=test OTHER=1 bin/show_env.sh
```

```text
APP_API_KEY=***
APP_DB_PASSWORD=***
APP_MODE=test
APP_NAME=demo
```

An allowlist (print only known names) is safer than a denylist (hide known bad names).
This script uses both. Names that you did not expect are not printed at all.
The fixture values are fake. Never put a real secret in a test or in a README.

## Coming from another language

Python has `os.environ`, `shutil.which`, and `tempfile.TemporaryDirectory`.
Node.js has `process.env`, `fs.mkdtemp`, and the `which` package.
Java has `System.getenv` and `Files.createTempDirectory`.
The ideas are the same in each language: look up the tool before you run it, pass the environment on purpose, and delete temporary data.

## Project tasks

1. Print the entries of a `PATH` string with numbers. Mark the empty entry.
2. Write `have()` with `command -v` and test two names.
3. Print `type -t` for a built-in, a file, a function, a keyword, and a missing name.
4. Show the effect of `export`, `NAME=value command`, and `env -i`.
5. Show what a plain `bash -c`, an interactive bash, and `BASH_ENV` read.
6. Make a venv in `.venv` and show that it is separate from the base Python.
7. Install a local package with npm and run it. (Skipped when `npm` is missing.)
8. Show the modes that `umask 022` and `umask 077` give. Then use `chmod 640`.
9. Show exit code 126 for a script without the execute bit.
10. List the files and the lines that use `sudo`.
11. Make a temporary folder in `./scratch`, and remove it with a trap.
12. Write `bin/doctor.sh` and print three tools.
13. Make `doctor.sh` exit with 1 when a tool is missing.
14. Write `bin/show_env.sh`.

## Run the tests

```bash
cd solution
make test
```

Expected last line: `14 passed, 0 failed`.
In `project/`, `make test` prints `0 passed, 14 failed` before you start.
`make clean` removes temporary files.

## Common mistakes

- You use `which` in a script. It is not the same on each system.
- You put `.` or an empty entry in `PATH`.
- You use `export` in one command and expect the value in the next command of an agent.
- You depend on `.bashrc` in a non-interactive command.
- You use `sudo` to fix a permission error.
- You use a fixed file name in `/tmp`.
- You run `rm -rf "$d"` with an empty `d`.
- You print `env` into a log and leak a token.

## Going further

- Add the option `--json` to `doctor.sh` and print the result with `jq`.
- Make `doctor.sh` read a list of required versions and compare them with `sort -V`.
- Make `show_env.sh` read the allowed prefixes from an argument.
- Write a script that finds all empty entries in `PATH` and warns about them.

## Verification status

- `make test` in `solution/`: `14 passed, 0 failed` (bash 5.2, python3 3.13.5, node 24.17, npm 11.13).
- `make test` in `project/`: `0 passed, 14 failed`.
- The `tests/` folders of `project/` and `solution/` are identical.
- NOT RUN: `cargo` (not installed). The section on Rust is not tested.
- NOT RUN: `pip install` of a package from a registry (no network in tests).
- NOT RUN: `sudo` (no test runs it. Task 10 only searches text).

## Sources

- https://docs.python.org/3/library/venv.html - `python -m venv`, no activation needed, `--without-pip`, content of a venv (checked 2026-12-16).
- https://docs.npmjs.com/cli/v11/commands/npm-install - local folder dependency is a symbolic link, `node_modules`, `npm ci` (checked 2026-12-16). The page does not confirm `--offline` and `--no-audit`.
- https://www.gnu.org/software/coreutils/manual/html_node/mktemp-invocation.html - `mktemp -d`, default template `tmp.XXXXXXXXXX`, `TMPDIR`, private permissions (checked 2026-12-16).
- https://www.gnu.org/software/bash/manual/html_node/Bash-Startup-Files.html - startup files (not confirmed on the source page: the page was not reachable on 2026-12-16. The behavior of `bash -c`, `--rcfile`, and `BASH_ENV` is shown by the tests with bash 5.2).
- `command -v`, `type -t`, `umask`, and `export`: behavior shown by the tests with bash 5.2 (not confirmed on a source page).
- Cargo facts: not confirmed.
- The pattern of agent harnesses is a general description, not confirmed for any product.

Content without a source is the author's own design.
