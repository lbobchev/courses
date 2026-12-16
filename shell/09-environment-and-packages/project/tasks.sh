#!/usr/bin/env bash
set -euo pipefail
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
BIN="$ROOT/bin"

task_1() {
  # TODO(1): split the string p on ":" and print "<number> <entry>" for each entry. Print <cwd> for an empty entry.
  echo TODO
}

task_2() {
  # TODO(2): define have() with command -v. For sh and nosuchtool_xyz print "<name>: yes" or "<name>: no".
  echo TODO
}

task_3() {
  # TODO(3): for cd, ls, ll (a function that you define), if, and nosuchtool_xyz print "<name>: <type -t result>".
  echo TODO
}

task_4() {
  # TODO(4): show that a child shell sees FOO only after export. Also show "FOO=inline cmd", and env -i with "$BASH". Use the exact echo texts of the expected file.
  echo TODO
}

task_5() {
  # TODO(5): run: bash -c with echo plain; an interactive bash with --noprofile --rcfile ./.bashrc and echo interactive; bash with BASH_ENV=./env.sh printing FROM_ENV.
  echo TODO
}

task_6() {
  # TODO(6): create a project-local venv in .venv without pip. Print whether it differs from the base Python, the venv folder name, and include-system-site-packages from pyvenv.cfg.
  echo TODO
}

task_7() {
  # TODO(7): in a new folder app: npm init -y, install ../localpkg offline without audit and fund, run it with node, and list node_modules. Use a local npm cache.
  echo TODO
}

task_8() {
  # TODO(8): show the modes 644/755 for umask 022 and 600/700 for umask 077 with stat -c, then chmod 640 a and print it.
  echo TODO
}

task_9() {
  # TODO(9): run ./hello.sh without the execute bit and print "without x bit: N", run it with bash, then chmod +x and run it.
  echo TODO
}

task_10() {
  # TODO(10): print the files that use sudo (grep -rlw), then the matching lines with line numbers, both sorted.
  echo TODO
}

task_11() {
  # TODO(11): set TMPDIR to ./scratch, make a temp dir with mktemp -d, print its location check and mode, remove it with a trap in a subshell, and print removed or still there.
  echo TODO
}

task_12() {
  # TODO(12): run bin/doctor.sh for tool_a tool_c tool_d with fakebin first in PATH. Print "exit: N".
  echo TODO
}

task_13() {
  # TODO(13): run bin/doctor.sh for tool_a and tool_missing_xyz. Print "exit: N" with the exit code.
  echo TODO
}

task_14() {
  # TODO(14): run bin/show_env.sh in a clean environment (env -i) with APP_NAME, APP_API_KEY, APP_DB_PASSWORD, APP_MODE, and OTHER set.
  echo TODO
}

"$@"
