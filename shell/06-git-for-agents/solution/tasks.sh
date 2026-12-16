#!/usr/bin/env bash
set -euo pipefail
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
GUARD="$ROOT/bin/git_guard.sh"

task_1() {
  git -C repo status --short
}

task_2() {
  git -C repo diff --name-only HEAD
}

task_3() {
  git -C repo diff --stat HEAD~2 HEAD
}

task_4() {
  git -C repo log --format=%s -n 3
}

task_5() {
  git -C repo log -S'debug=false' --format=%s -- config.txt
}

task_6() {
  git -C repo blame -L 2,2 --porcelain util.py | sed -n 's/^summary //p'
}

task_7() {
  git -C repo switch -c fix/greeting
  git -C repo add app.py
  git -C repo commit -q -F - <<'MSG'
Improve the greeting text

Add a comma and an exclamation mark.
MSG
  git -C repo branch --show-current
  git -C repo log -1 --format=%B
  git -C repo status --short
}

task_8() {
  git -C repo stash push -q -m wip
  git -C repo status --short
  git -C repo stash list
  git -C repo stash pop -q
  git -C repo status --short
}

task_9() {
  git -C repo worktree add -q "$PWD/wt" feature/login
  ls wt
  git -C repo worktree list | wc -l
  git -C repo worktree remove wt
  git -C repo worktree list | wc -l
}

task_10() {
  git -C repo clean -n
  ls repo/scratch.log
}

task_11() {
  while IFS= read -r line; do
    printf '%s => %s\n' "$line" "$("$GUARD" --check $line)"
  done < guard_cases.txt
}

task_12() {
  code=0
  "$GUARD" -C repo reset --hard || code=$?
  echo "exit: $code"
  git -C repo status --short
}

task_13() {
  ALLOW_DESTRUCTIVE=1 "$GUARD" -C repo clean -f
  git -C repo status --short
}

"$@"
