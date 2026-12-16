#!/usr/bin/env bash
set -euo pipefail
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
GUARD="$ROOT/bin/git_guard.sh"

task_1() {
  # TODO(1): print the short status of the repository "repo" (use git -C repo).
  echo TODO
}

task_2() {
  # TODO(2): print only the names of files that differ from HEAD (staged and unstaged).
  echo TODO
}

task_3() {
  # TODO(3): print the diff statistics between HEAD~2 and HEAD.
  echo TODO
}

task_4() {
  # TODO(4): print the subjects (only) of the last 3 commits, newest first.
  echo TODO
}

task_5() {
  # TODO(5): print the subject of the commit that added the string debug=false to config.txt (git log -S).
  echo TODO
}

task_6() {
  # TODO(6): print the subject of the commit that last changed line 2 of util.py (git blame --porcelain).
  echo TODO
}

task_7() {
  # TODO(7): create branch fix/greeting, stage app.py, and commit it with a two-paragraph message from a here-doc.
  # TODO(7): then print the branch name, the full message of the last commit, and the short status.
  echo TODO
}

task_8() {
  # TODO(8): stash the changes with the message wip, print status and stash list, pop the stash, print status again.
  echo TODO
}

task_9() {
  # TODO(9): add a worktree "wt" for branch feature/login, list its files, count the worktrees, remove it, count again.
  echo TODO
}

task_10() {
  # TODO(10): preview what git clean would remove (no deletion), then show that scratch.log still exists.
  echo TODO
}

task_11() {
  # TODO(11): for each line of guard_cases.txt print "<line> => <verdict>" using "$GUARD" --check.
  echo TODO
}

task_12() {
  # TODO(12): run "$GUARD" -C repo reset --hard, print "exit: N" for its exit code, then print the short status.
  echo TODO
}

task_13() {
  # TODO(13): run a forced git clean through the guard with ALLOW_DESTRUCTIVE=1, then print the short status.
  echo TODO
}

"$@"
