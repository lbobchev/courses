#!/usr/bin/env bash
set -euo pipefail
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

task_1() {
  # TODO(1): Run "ls missing_file" so that its error message goes to stdout, and ignore the failure.
  echo TODO
}

task_2() {
  # TODO(2): Print the exit code of "grep -q nomatch data.txt".
  echo TODO
}

task_3() {
  # TODO(3): Run "bash noisy.sh" and show only what it writes to stderr.
  echo TODO
}

task_4() {
  # TODO(4): Run "timeout 1 sleep 5" and print its exit code.
  echo TODO
}

task_5() {
  # TODO(5): Print the name of the directory sub from a subshell, then show that the shell stayed in the top directory.
  echo TODO
}

task_6() {
  # TODO(6): Show that an exported variable does not survive a child bash, and that a one-command prefix assignment does.
  echo TODO
}

count_args() { echo "$#"; }

task_7() {
  # TODO(7): Print the argument count for an unquoted variable, a quoted variable, and a single-quoted string.
  echo TODO
}

task_8() {
  # TODO(8): Write config.ini with a quoted here-doc (literal $HOME) and an unquoted here-doc (expanded $NAME), then print it.
  echo TODO
}

task_9() {
  "$ROOT/bin/run_limited.sh" 5 seq 1 10
}

task_10() {
  "$ROOT/bin/run_limited.sh" 5 bash ./fail3.sh || echo "wrapper exit: $?"
}

task_11() {
  "$ROOT/bin/run_limited.sh" 1 bash -c 'echo start; sleep 5' || echo "wrapper exit: $?"
}

task_12() {
  "$ROOT/bin/run_limited.sh" 2>&1 || echo "wrapper exit: $?"
}

"$@"
