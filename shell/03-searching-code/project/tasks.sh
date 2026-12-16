#!/usr/bin/env bash
set -euo pipefail

task_1() {
  # TODO(1): List every line with TODO under src with file name and line number (grep). Sort the result.
  echo TODO
}

task_2() {
  # TODO(2): With grep -E, list lines under src that define a function whose name starts with fetch_ or parse_. Sort the result.
  echo TODO
}

task_3() {
  # TODO(3): List the files that contain parse_config, one per line, sorted by path (rg). Ignored files must not appear.
  echo TODO
}

task_4() {
  # TODO(4): Print the number of lines with TODO for each file (rg -c), sorted by path.
  echo TODO
}

task_5() {
  # TODO(5): Print only the matched text "def NAME" for each Python function (rg with a type filter), no file names, sorted by path.
  echo TODO
}

task_6() {
  # TODO(6): List the JavaScript files that contain render, with a glob (rg -g).
  echo TODO
}

task_7() {
  # TODO(7): Find the literal text os.environ["HOME"] with line numbers. The text has regex characters.
  echo TODO
}

task_8() {
  # TODO(8): Show each line with raise ValueError and one line of context before and after.
  echo TODO
}

task_9() {
  # TODO(9): Find a try: line, one line of body, then an except line. Print line numbers (rg multiline).
  echo TODO
}

task_10() {
  # TODO(10): Print FILE:LINE for each TODO under src. Use rg --json and jq.
  echo TODO
}

task_11() {
  # TODO(11): List the files with parse_config, also the files that .gitignore hides (not the hidden dot files).
  echo TODO
}

task_12() {
  # TODO(12): Print the exit code of rg when it finds nothing for zzz_none. Do not stop the task.
  echo TODO
}

task_13() {
  # TODO(13): List all .py files, but do not enter the vendor folder (find with -prune), sorted.
  echo TODO
}

task_14() {
  # TODO(14): List the regular files that are newer than marker.ref, without the .git folder, sorted.
  echo TODO
}

task_15() {
  # TODO(15): List the .txt files that contain the word release. File names can have spaces (use -print0 and xargs -0), sorted.
  echo TODO
}

task_16() {
  # TODO(16): List the regular files larger than 1 KiB, without the .git folder.
  echo TODO
}

task_17() {
  # TODO(17): Count the lines with import in each .py file under src, with find -exec ... {} +, sorted.
  echo TODO
}

"$@"
