#!/usr/bin/env bash
set -euo pipefail
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

task_1() {
  # TODO(1): Count the HTTP status codes (column 4) in access.log. Print "COUNT CODE" lines, most frequent first, equal counts by code.
  echo TODO
}

task_2() {
  # TODO(2): Print the unique client IPs (column 1) in sorted order, with cut.
  echo TODO
}

task_3() {
  # TODO(3): Print the word frequency of words.txt, ignoring case: lower-case the text, split on non-letters with tr, count with uniq -c. Most frequent first, ties by word.
  echo TODO
}

task_4() {
  # TODO(4): Print "name,score" lines with paste, then print all names on one line separated by ";".
  echo TODO
}

task_5() {
  # TODO(5): Print the sum of bytes (column 5) for each IP as "IP BYTES", sorted by IP (awk array).
  echo TODO
}

task_6() {
  # TODO(6): Print "PATH STATUS" for each request with status 500 or higher (awk).
  echo TODO
}

task_7() {
  # TODO(7): Print the average of the time column (column 6) with one decimal (awk, printf).
  echo TODO
}

task_8() {
  # TODO(8): Print the 3 slowest requests as "PATH MS": numeric sort on column 6 (descending), ties by path.
  echo TODO
}

task_9() {
  # TODO(9): Print the total of price * qty from sales.csv with two decimals. Skip the header row.
  echo TODO
}

task_10() {
  # TODO(10): Print how many lines of people.csv have each field count (naive split on commas). Then print the name column with a real CSV parser (python3 csv module) to show the difference.
  echo TODO
}

task_11() {
  # TODO(11): Print the id of each event whose level is error (jq).
  echo TODO
}

task_12() {
  # TODO(12): Print the ms of the events of user bob. Pass the user with jq --arg.
  echo TODO
}

task_13() {
  # TODO(13): Print one compact JSON object per user: {"user":...,"count":...}, sorted by user (jq group_by).
  echo TODO
}

task_14() {
  # TODO(14): Print id, user, and ms of each event as tab separated values (jq @tsv).
  echo TODO
}

task_15() {
  # TODO(15): Print "ID TAG" for each event. If the tag is missing, print none (jq alternative operator).
  echo TODO
}

task_16() {
  # TODO(16): Print the sum of all ms values as one number (jq add).
  echo TODO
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
