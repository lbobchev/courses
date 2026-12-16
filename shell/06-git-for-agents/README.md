# Git for coding agents: read, change, and undo safely

> **Level:** Intermediate · **Time:** 4-5 hours · **Tested with:** bash 5.2, git 2.47, GNU coreutils

## What you will build

You will solve 13 tasks on a small fixture repository.
The test runner builds this repository again for each task, in a temporary folder.
Ten tasks use plain `git` commands: status, diff, log, blame, commit, stash, worktree, and clean.
Three tasks build a guard script (`bin/git_guard.sh`).
The guard classifies a `git` command as `destructive` or `ok`.
The guard refuses a destructive command unless the caller sets `ALLOW_DESTRUCTIVE=1`.

## What you will learn

- Read the state of a repository with output that a program can parse.
- Find the change, the commit, and the author of a line with `diff`, `log -S`, and `blame`.
- Write a commit message from a here-document, without an editor.
- Save and restore work with `stash` and `worktree`.
- Tell safe `git` commands from destructive ones.
- Preview a destructive command and build a guard that asks for a confirmation.

## Before you start

You need these skills:

- You can run a command in a terminal and read its exit code.
- You know what a commit and a branch are.
- You can write a short bash function and a `case` statement.

Setup:

1. Open a terminal in the module folder.
2. Make sure that `bash`, `git` (version 2.47 or newer), `sed`, and `make` exist.
3. Work in `project/`. Run `cd project`.
4. Run `make test`. All 13 tests fail at the start.
5. Edit `tasks.sh` and `bin/git_guard.sh`. Replace each `TODO(n)` with working code.
6. Run `make test` again until the last line says `13 passed, 0 failed`.

The test runner creates the fixture repository in `repo/` inside a temporary folder.
The runner sets `GIT_CONFIG_GLOBAL=/dev/null` so that your own git settings do not change the result.
The tests never touch your real repositories.

## How a coding agent uses git

An agent harness (the program that runs the model and its tools) usually runs each command in a new non-interactive shell.
The shell has no terminal, so a command that waits for input hangs.
These rules follow from that fact:

1. Never run a command that opens an editor or a pager.
2. Prefer output with a fixed format.
3. Use `git -C <path>` so that the result does not depend on the current folder.
4. Read before you write. Preview before you destroy.

Git opens an editor when you run `git commit` without `-m` or `-F`.
Git starts a pager (a program such as `less`) when the output is longer than the screen and a terminal is present.
Set `GIT_PAGER=cat` or run `git --no-pager <command>` to avoid the pager.
Set `GIT_TERMINAL_PROMPT=0` so that git fails instead of asking for a password.

This module describes the general pattern.
A specific product can behave in a different way (not confirmed for any named product).

## Read the state: status

`git status` has three output formats.
The long format is for people. Its text can change between versions.
The short format (`--short`) prints one line for each path.
The porcelain format (`--porcelain`) has the same layout as the short format.
Git promises that the porcelain format does not change in an incompatible way, and it ignores the user settings.
Use `--porcelain` in a script that other people will run.

```bash
git status --short
```

```text
 M app.py
A  notes.txt
?? scratch.log
```

Each line is `XY path`.
`X` is the state in the index (the staging area). `Y` is the state in the working tree.
A space means no change. `M` means modified. `A` means added. `D` means deleted. `R` means renamed.
`??` means that the path is not tracked.

| Line | Meaning |
| --- | --- |
| `M  a.txt` | Staged change only |
| ` M a.txt` | Change that is not staged |
| `MM a.txt` | Staged change and a later change |
| `?? a.txt` | New file that git does not track |

Two more options help a program.
`--porcelain=v2 --branch` adds the branch name and the commits ahead or behind.
`-z` ends each line with a NUL byte and does not quote the names, so names with spaces are safe.

```bash
if [ -n "$(git status --porcelain)" ]; then
  echo "the working tree is not clean"
fi
```

## Read the changes: diff

`git diff` compares two states.
Without arguments, it compares the working tree with the index.
These forms are the ones that an agent needs most:

```bash
git diff                     # not staged
git diff --staged            # staged
git diff HEAD                # staged and not staged together
git diff main...feature/login  # changes on the branch since it left main
git diff HEAD~2 HEAD --stat  # statistics for a range
git diff --name-only HEAD    # only the names of the files
git diff --name-status HEAD  # names with a status letter
```

Use `--stat` first.
It shows the size of a change and lets you decide if you must read the whole diff.

```bash
git diff --stat HEAD~2 HEAD
```

```text
 app.py     | 2 +-
 config.txt | 2 ++
 2 files changed, 3 insertions(+), 1 deletion(-)
```

The two-dot range `A..B` compares A and B directly.
The three-dot range `A...B` compares B with the common ancestor of A and B.
Use the three-dot range to see what a branch adds.

To limit a diff to a path, put the path after `--`:

```bash
git diff HEAD -- app.py
```

The `--` separator tells git that the words after it are paths and not branch names.
Always use `--` when a path or a name can be mistaken for a branch.

## Read the history: log, show, and blame

`git log` lists commits. The default output is long and can use a pager.
Choose a short format:

```bash
git log --oneline -n 5          # hash and subject
git log --format=%s -n 3        # subject only
git log --format='%h %an %ad %s' --date=short -n 5
git log -p -n 1 -- app.py       # patch of the last change to one file
```

`--format=%s` prints the subject line.
`%B` prints the full message. `%h` prints the short hash.
`-n <number>` limits the number of commits.

### Find when a string appeared: log -S

`git log -S<string>` lists the commits that change the number of occurrences of the string.
This search is called the pickaxe search.
Use `-G<regex>` to match a changed line with a regular expression.

```bash
git log -S'debug=false' --format=%s -- config.txt
```

```text
Add config file
```

This command answers the question "when did this setting appear?" without a read of the whole history.

### Show one commit or one file version: show

```bash
git show HEAD --stat             # message and file statistics
git show HEAD~1:app.py           # the file as it was one commit ago
git show --format= --name-only HEAD
```

The form `<revision>:<path>` prints a file from any commit.
It is a safe way to read an old version without a checkout.

### Find who changed a line: blame

`git blame` shows the last commit that changed each line.
Use `-L` to select lines. Use `--porcelain` for a stable format.

```bash
git blame -L 2,2 --porcelain util.py | sed -n 's/^summary //p'
```

```text
Add util helpers
```

The porcelain output has a header line for each source line.
The `summary` line is the first line of the commit message.
Use `-w` to ignore changes in white space.
Use `git log -L 10,20:util.py` to see all changes of a line range.

## Make a commit without an editor

Write the message from a here-document and pass it with `-F -`.
The text up to the first empty line is the subject. The rest is the body.

```bash
git -C repo switch -c fix/greeting
git -C repo add app.py
git -C repo commit -q -F - <<'MSG'
Improve the greeting text

Add a comma and an exclamation mark.
MSG
```

Quote the here-document marker (`'MSG'`).
Then the shell does not expand `$` or backticks inside the message.

Follow these rules for a commit:

1. Stage the exact files with `git add <path>`. Avoid `git add -A` when the folder can contain scratch files.
2. Read `git diff --staged --stat` before the commit.
3. Write a subject of about 50 characters, then an empty line, then the reason for the change.
4. Do not use `--no-verify` to skip the hooks, unless a person asks you to.
5. Make a new commit to fix a mistake. Use `--amend` only for a commit that nobody else has.

`git switch -c <name>` creates a branch and moves to it.
`git branch --show-current` prints the current branch name and nothing else.
Both commands are easy to parse.

## Save work: stash

`git stash` puts the changes of tracked files on a stack and restores a clean tree.

```bash
git stash push -m wip            # save with a name
git stash push -m ui -- app.py   # save only one path
git stash push -u -m with-new    # also save untracked files
git stash list
git stash pop                    # apply and remove the newest entry
git stash apply stash@{1}        # apply and keep the entry
```

By default, `stash` ignores untracked files.
Add `-u` to include them. Add `-a` to include ignored files too.
If `pop` stops with a conflict, git keeps the entry.
Fix the conflict, then run `git stash drop` yourself.

In the fixture, `git stash push -m wip` saves `app.py` and the staged `notes.txt`.
The untracked `scratch.log` stays in the folder.
After `git stash pop`, `notes.txt` is staged again as a new file (the test output shows `A  notes.txt`).

An agent can use a stash as a short-term safe place before a risky step.
A commit on a scratch branch is often a better safe place, because a commit has a name and appears in the reflog.

## Work in parallel: worktree

A worktree is a second working folder that shares one repository.
Each worktree has its own checked-out branch.
This lets an agent run a task on a branch without a change to the main folder.

```bash
git worktree add ../review feature/login   # existing branch
git worktree add -b try/idea ../idea       # new branch
git worktree list
git worktree remove ../review
git worktree prune
```

Git refuses to check out one branch in two worktrees.
`git worktree remove` refuses to remove a worktree that has changes, unless you add `--force`.
After you delete a worktree folder by hand, run `git worktree prune` to clean the records.

## Safe and destructive commands

A command is destructive when it removes data that git cannot restore.
The most important rule is this: uncommitted changes and untracked files are not in the history.
No git command can bring them back.

| Command | Risk | Safer way |
| --- | --- | --- |
| `git reset --hard` | Discards changes in the index and the working tree | `git stash`, or commit first |
| `git clean -fd`, `-fdx` | Deletes untracked files for ever | `git clean -n` first |
| `git checkout -- .`, `git restore .` | Discards changes of tracked files | `git diff` first, then a stash |
| `git push --force` | Overwrites commits on the remote | `--force-with-lease` |
| `git branch -D` | Deletes a branch with unmerged commits | `git branch -d` |
| `git commit --amend`, `git rebase` | Rewrites history | Use only on commits that are not shared |

`git reset --hard` is the one that does the most damage.
The manual says that `--soft` moves only HEAD, `--mixed` also resets the index, and `--hard` also overwrites the working tree.
A commit that a reset drops stays in the reflog for some time.
Run `git reflog` to find its hash. The changes that were never committed are lost.

`git clean` needs `-f` because `clean.requireForce` is `true` by default.
Run the preview first:

```bash
git -C repo clean -n
```

```text
Would remove scratch.log
```

Add `-d` to include folders. Add `-x` to include ignored files such as build output and `.env` files.
`-x` is the most dangerous option, because ignored files often hold local secrets and settings.

`--force-with-lease` updates the remote branch only if it still has the value that you last saw.
This protects the work of other people. It is not a guarantee when a background `git fetch` updates your remote-tracking branches.
Run `git push --dry-run` to see what the push would do.

## Confirm before you destroy

Use four steps for each destructive command:

1. Say what the command will delete. Run the preview form (`-n`, `--dry-run`, `--stat`, `git diff`).
2. Save what you can lose. Run `git stash push -u` or make a commit on a new branch.
3. Ask the person, or check the allow flag.
4. Run the command and read the result with `git status --short`.

A guard script puts steps 1 to 3 in one place.
It receives the full `git` arguments, classifies them, and refuses a destructive command.

```bash
is_destructive() {
  local args=("$@") i=0 sub="" a
  while [ "$i" -lt "${#args[@]}" ]; do
    a=${args[$i]}
    case "$a" in
      -C | -c) i=$((i + 2)) ;;
      -*) i=$((i + 1)) ;;
      *) sub=$a; i=$((i + 1)); break ;;
    esac
  done
  [ -n "$sub" ] || return 1
  case "$sub" in
    reset) [[ " ${args[*]:$i} " == *" --hard "* ]] ;;
    *) return 1 ;;
  esac
}
```

This is a shortened guard.
The first loop skips the global options `-C <path>` and `-c <name=value>`, which can come before the subcommand.
The `case` statement then decides for each subcommand.
The function returns 0 (true) for a destructive command.

The final part of the script reads the allow flag and runs git:

```bash
if is_destructive "$@" && [ "${ALLOW_DESTRUCTIVE:-0}" != 1 ]; then
  echo "refused: destructive command: git $*" >&2
  exit 3
fi
exec git "$@"
```

Use `exec` so that the exit code of git becomes the exit code of the guard.
A guard of this kind lowers the risk. It does not replace a review, because a model or a person can write the same operation in a form that the guard does not know.
For example, `git reset --hard` has the same effect as `git checkout -f` for the tracked files.
Combine a guard with backups and with the permission rules of the harness.

## Recover from a mistake

| Situation | Command |
| --- | --- |
| A commit was dropped by `reset` | `git reflog`, then `git branch rescue <hash>` |
| A reset must be undone | `git reset --hard ORIG_HEAD` (only if nothing else changed) |
| A file must come back from a commit | `git restore --source=<commit> -- <path>` |
| An entry was dropped from the stash | `git fsck --unreachable` (not confirmed on every setup) |
| Untracked files were cleaned | No git command. Use a backup. |

Always make the rescue branch first. A branch keeps the commit safe from garbage collection.

## Coming from another language

Git has the same two parts as a build tool: a plumbing layer (stable commands for scripts) and a porcelain layer (commands for people).
Python has `subprocess.run(["git", "-C", path, "status", "--porcelain"])`.
JavaScript has `child_process.execFileSync("git", ["status", "--porcelain"])`.
Pass the arguments as a list. Do not build one string, so that spaces in paths cause no error.

## Project tasks

1. Print the short status of `repo`.
2. Print the names of the files that differ from `HEAD`.
3. Print the statistics of the diff between `HEAD~2` and `HEAD`.
4. Print the subjects of the last three commits.
5. Print the subject of the commit that added `debug=false` to `config.txt`.
6. Print the subject of the commit that last changed line 2 of `util.py`.
7. Create `fix/greeting`, stage `app.py`, commit with a here-document, and print the branch, the message, and the status.
8. Stash with the message `wip`, print status and list, pop, and print the status again.
9. Add a worktree for `feature/login`, list its files, count worktrees, remove it, and count again.
10. Preview `git clean` and show that `scratch.log` still exists.
11. Complete `bin/git_guard.sh --check` and print a verdict for each line of `guard_cases.txt`.
12. Make the guard refuse `reset --hard` with exit code 3. Make sure that `app.py` stays modified.
13. Make the guard run a destructive command when `ALLOW_DESTRUCTIVE=1`. Run `clean -f` and print the status.

The test for each task compares the exact output and the exit code with a file in `tests/expected/`.

## Run the tests

```bash
cd solution
make test
```

Expected last line: `13 passed, 0 failed`.
In `project/` the same command prints `0 passed, 13 failed` until you finish the tasks.
`make clean` removes temporary files.

## Common mistakes

- You run `git commit` without `-m` or `-F`. The command waits for an editor.
- You use `git add -A` and commit a scratch file or a secret.
- You use `git clean -fdx` and delete ignored files with local settings.
- You use `git push --force` and not `--force-with-lease`.
- You forget `--` before a path that has the same name as a branch.
- You run `git stash` and forget that untracked files stay, so the tree is not clean.
- You use `git status` (long format) in a script. Use `--porcelain`.

## Going further

- Add `git rebase` and `git commit --amend` to the guard, with a rule that allows them only on a branch that is not pushed.
- Make the guard write each refused command to a log file with a time stamp.
- Use `git worktree` to run two independent tasks, and compare the `git status` of both.
- Extend task 7 with `git commit --trailer` to add a `Co-Authored-By` line.

## Verification status

- `make test` in `solution/`: `13 passed, 0 failed` (bash 5.2, git 2.47).
- `make test` in `project/`: `0 passed, 13 failed`.
- The `tests/` folders of `project/` and `solution/` are identical.
- NOT RUN: `git push` against a real remote. The tests use only `--check` for push commands, because the tests are offline.
- NOT RUN: `git fsck --unreachable` for a dropped stash entry (not confirmed).

## Sources

- https://git-scm.com/docs/git-status - short and porcelain formats, `XY` codes, `-z`, porcelain stability (checked 2026-12-16).
- https://git-scm.com/docs/git-push - `--force`, `--force-with-lease`, `--dry-run` (checked 2026-12-16).
- https://git-scm.com/docs/git-worktree - `add`, `list`, `remove`, `prune`, one branch for each worktree (checked 2026-12-16).
- https://git-scm.com/docs/git-stash - `push -m`, pathspec, `-u`, `pop` and `apply`, conflict behavior (checked 2026-12-16).
- https://git-scm.com/docs/git-clean - `-n`, `-f`, `-d`, `-x`, `clean.requireForce` (checked 2026-12-16).
- https://git-scm.com/docs/git-log - `-S`, `-G`, `--format`, `-n`, `--oneline`, `-L` (checked 2026-12-16).
- https://git-scm.com/docs/git-reset - `--soft`, `--mixed`, `--hard`, `ORIG_HEAD` (checked 2026-12-16).
- https://git-scm.com/docs/git-blame - `-L` syntax, `--porcelain`, `summary` line (checked 2026-12-16).
- https://git-scm.com/docs/git-commit - `-F -`, message format, `--amend`, `--no-verify` (checked 2026-12-16).
- The pattern of agent harnesses (new non-interactive shell for each command) is a general description, not confirmed for any product.
- Reflog recovery of dropped commits: general git knowledge, the reset page only links to `git-reflog` (not confirmed on a source page).

Content without a source is the author's own design.
