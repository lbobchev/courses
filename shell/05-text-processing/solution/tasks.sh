#!/usr/bin/env bash
set -euo pipefail
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

task_1() {
  awk '{print $4}' access.log | sort | uniq -c | sort -k1,1nr -k2,2
}

task_2() {
  cut -d' ' -f1 access.log | sort -u
}

task_3() {
  tr 'A-Z' 'a-z' <words.txt | tr -cs 'a-z' '\n' | sort | uniq -c | sort -k1,1nr -k2,2
}

task_4() {
  paste -d, names.txt scores.txt
  paste -sd';' names.txt
}

task_5() {
  awk '{b[$1] += $5} END {for (ip in b) print ip, b[ip]}' access.log | sort
}

task_6() {
  awk '$4 >= 500 {print $3, $4}' access.log
}

task_7() {
  awk '{s += $6} END {printf "%.1f\n", s / NR}' access.log
}

task_8() {
  sort -k6,6nr -k3,3 access.log | head -n 3 | cut -d' ' -f3,6
}

task_9() {
  awk -F, 'NR > 1 {t += $2 * $3} END {printf "%.2f\n", t}' sales.csv
}

task_10() {
  awk -F, '{print NF}' people.csv | sort | uniq -c
  python3 -c 'import csv, sys; [print(r[1]) for r in list(csv.reader(sys.stdin))[1:]]' <people.csv
}

task_11() {
  jq -r '.[] | select(.level == "error") | .id' events.json
}

task_12() {
  jq -r --arg u bob '.[] | select(.user == $u) | .ms' events.json
}

task_13() {
  jq -c 'group_by(.user) | map({user: .[0].user, count: length})[]' events.json
}

task_14() {
  jq -r '.[] | [.id, .user, .ms] | @tsv' events.json
}

task_15() {
  jq -r '.[] | "\(.id) \(.tag // "none")"' events.json
}

task_16() {
  jq '[.[].ms] | add' events.json
}

task_17() {
  "$ROOT/bin/logreport" access.log
}

task_18() {
  "$ROOT/bin/logreport" bad.log 2>&1
}

task_19() {
  "$ROOT/bin/logreport" empty.log
}

task_20() {
  "$ROOT/bin/logreport" nofile.log 2>&1 || echo "exit: $?"
}

task_21() {
  "$ROOT/bin/jsonreport" events.json
}

task_22() {
  "$ROOT/bin/jsonreport" none.json
}

task_23() {
  "$ROOT/bin/jsonreport" broken.json 2>&1 || echo "exit: $?"
}

task_24() {
  "$ROOT/bin/jsonreport" 2>&1 || echo "exit: $?"
}

"$@"
