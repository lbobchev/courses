#!/bin/sh
set -eu
report=$1
min=$2
status=0
awk -v min="$min" '
/^File / { file = $2; gsub(/\047/, "", file) }
/^Lines executed:/ {
    split($2, a, ":")
    pct = a[2] + 0
    if (file == "") { next }
    printf "%s %.2f%%\n", file, pct
    if (file ~ /src\/(parse|monitor)\.c$/ && pct < min) { bad = 1 }
    file = ""
}
END { exit bad }' "$report" || status=1
if [ "$status" -ne 0 ]; then
    echo "line coverage is below $min percent"
fi
exit "$status"
