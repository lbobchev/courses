#!/usr/bin/env bash
set -euo pipefail

task_1() {
  grep -rn TODO src | sort
}

task_2() {
  grep -rnE 'def (fetch|parse)_[a-z_]+' src | sort
}

task_3() {
  rg --sort path -l parse_config
}

task_4() {
  rg --sort path -c TODO
}

task_5() {
  rg --sort path -t py -o --no-filename 'def \w+'
}

task_6() {
  rg --sort path -l -g '*.js' render
}

task_7() {
  rg --sort path -nF 'os.environ["HOME"]'
}

task_8() {
  rg --sort path -n -C1 'raise ValueError'
}

task_9() {
  rg --sort path -U -n 'try:\n.*\n\s*except'
}

task_10() {
  rg --sort path --json TODO src | jq -r 'select(.type == "match") | "\(.data.path.text):\(.data.line_number)"'
}

task_11() {
  rg --sort path -u -l parse_config
}

task_12() {
  local code=0
  rg -q zzz_none || code=$?
  echo "$code"
}

task_13() {
  find . -path ./vendor -prune -o -name '*.py' -print | sort
}

task_14() {
  find . -path ./.git -prune -o -type f -newer marker.ref -print | sort
}

task_15() {
  find . -path ./.git -prune -o -name '*.txt' -print0 | xargs -0 grep -l release | sort
}

task_16() {
  find . -path ./.git -prune -o -type f -size +1k -print
}

task_17() {
  find src -name '*.py' -exec grep -c import {} + | sort
}

"$@"
