#!/bin/sh
set -eu
build_dir=$1
db="$build_dir/compile_commands.json"
[ -f "$db" ] || { echo "missing $db"; exit 1; }
grep -q '"file":.*src/ts.c' "$db" || { echo "no entry for ts.c"; exit 1; }
grep -q -- '-std=c2' "$db" || { echo "no C23 flag in the database"; exit 1; }
echo "compile_commands.json ok"
