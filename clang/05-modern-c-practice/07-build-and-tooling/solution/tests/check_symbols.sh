#!/bin/sh
set -eu
lib=$1
[ -f "$lib" ] || { echo "missing $lib"; exit 1; }
exported=$(nm -D --defined-only --extern-only "$lib" | awk '$2 == "T" { print $3 }')
echo "$exported" | grep -qx ts_count || { echo "ts_count is not exported"; exit 1; }
echo "$exported" | grep -qx ts_version || { echo "ts_version is not exported"; exit 1; }
if echo "$exported" | grep -qx scan_word_end; then
    echo "scan_word_end must be hidden"
    exit 1
fi
others=$(echo "$exported" | grep -v '^ts_' | grep -v '^_' || true)
[ -z "$others" ] || { echo "unexpected exports: $others"; exit 1; }
echo "symbols ok"
