# The Linux Command Line That Coding Agents Use: Learn-by-Doing Course

A project-based course on the shell commands that coding agents and scripts use: non-interactive commands whose output a program or a language model reads.

The course is for developers who use or build coding agents, and for anyone who wants to work in a terminal in a scriptable and safe way.

Each module has short tasks with one command line as the answer, and a small tool that you build.

Tested with: bash 5.2; GNU coreutils; GNU grep, sed, findutils; mawk 1.3.4 (the lessons use POSIX awk only); git 2.47; jq 1.7; curl 8.14; ripgrep 14; Python 3.13.5; Node.js 24.17 and npm 11.13 (optional).

## What you need

- Basic use of a terminal. The first module starts from the shell basics.
- A Linux or WSL2 environment with bash 5.2 or newer and the GNU tools.
- Some modules also use `git`, `jq`, `curl`, `rg` (ripgrep), and `python3`. Each module lists its own tools. A task that needs a missing optional tool is skipped with a `skip` line.
- No root access is needed. The tests work in a temporary folder and remove it.

## How each module works

```
module-name/
├── README.md      # Theory, tasks, tests, common mistakes, sources
├── project/       # Starter code with TODO(n) tasks; it builds, its tests fail
└── solution/      # Complete reference code; all tests pass
```

1. Read the `README.md` of the module.
2. Open `project/` and finish the `TODO(n)` tasks one by one.
3. Run `make test` in `project/`. The last result line is `N passed, M failed`.
4. Compare with `solution/` when you are stuck, or to check your work.

Reading modules (the number 00 in some courses) have no `project/` and no `solution/`. You can buy and use each module alone.

## Modules (10 modules)

| Module | Level | Time | What you build |
|--------|-------|------|----------------|
| [Shell Basics for Automation](01-shell-basics-for-automation/) | Beginner | 3-4 hours | `run_limited.sh`, a wrapper that runs one command under a time limit, joins its output, and prints the exit code and the last lines. |
| [Reading Files from the Command Line](02-reading-files/) | Beginner | 3-4 hours | `peek`, a script that prints a range of lines with line numbers, refuses a binary file, and uses clear exit codes, plus eleven short tasks. |
| [Searching Code with grep, ripgrep, and find](03-searching-code/) | Beginner to Intermediate | 4-5 hours | Answers to 17 search questions about a fixture repository with `grep`, `rg`, and `find`, each as one command line. |
| [Editing Files Safely from the Command Line](04-editing-files-safely/) | Intermediate | 4-5 hours | `replace_once`, a script that replaces one exact text in a file with an atomic write, plus ten short tasks. |
| [Text Processing: sort, awk, and jq](05-text-processing/) | Intermediate | 4-5 hours | Two report scripts, `logreport` for a web access log and `jsonreport` for JSON events, plus 16 pipeline tasks with `sort`, `awk`, and `jq`. |
| [Git for coding agents: read, change, and undo safely](06-git-for-agents/) | Intermediate | 4-5 hours | Solutions to 13 tasks on a fixture repository: status, diff, log, blame, commit, stash, worktree, and a safe clean. |
| [Processes and jobs: start, wait for, and stop what you started](07-processes-and-jobs/) | Intermediate | 4-5 hours | Four scripts that start a local web server in the background, wait for its port, and stop only the process that you started. |
| [Networking and APIs from the command line: curl, jq, and safe secrets](08-networking-and-apis/) | Intermediate | 4-5 hours | Solutions to 15 `curl` and `jq` tasks against a local test API, and two small tools that handle errors and secrets safely. |
| [Environment and packages: PATH, variables, project-local tools, and permissions](09-environment-and-packages/) | Beginner to Intermediate | 3-4 hours | A `doctor` script that reports tools and versions, and `show_env.sh`, which prints variables and hides secret values. |
| [Safety and guardrails: dangerous commands, safe deletion, and command classification](10-safety-and-guardrails/) | Intermediate | 5-6 hours | `safe_rm.sh`, a deletion command that cannot leave a chosen root, a command classifier, and 17 tasks. |

## Course layout

```
shell/
├── 01-shell-basics-for-automation/
├── 02-reading-files/
├── 03-searching-code/
├── 04-editing-files-safely/
├── 05-text-processing/
├── 06-git-for-agents/
├── 07-processes-and-jobs/
├── 08-networking-and-apis/
├── 09-environment-and-packages/
├── 10-safety-and-guardrails/
├── README.md      # This catalog
└── STATUS.md      # State, checks not run, open points
```

## Standards and sources

- POSIX (shell and utilities) for portable commands; the lessons use POSIX awk only.
- GNU Bash 5.2 and GNU coreutils, as installed on the build machine.
- Git 2.47 documentation at git-scm.com for the git commands.
- RFC 4180 (CSV) and the `jq` 1.7 manual.
- curl 8.14 documentation, as checked with `curl --manual` on the build machine.
- OWASP Top 10 for LLM Applications, LLM01 (prompt injection), as the reason for command guardrails.

Each module lists its sources in its own `Sources` section, with the date of the check.

## Course status

`STATUS.md` lists the state of every module, the checks that were not run, and the open points.
