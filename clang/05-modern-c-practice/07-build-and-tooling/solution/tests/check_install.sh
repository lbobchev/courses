#!/bin/sh
set -eu
build_dir=$1
prefix=$(mktemp -d)
trap 'rm -rf "$prefix"' EXIT
cmake --install "$build_dir" --prefix "$prefix" > /dev/null
[ -f "$prefix/include/textstat/textstat.h" ] || { echo "header not installed"; exit 1; }
[ -x "$prefix/bin/tsstat" ] || { echo "tsstat not installed"; exit 1; }
[ -n "$(find "$prefix" -name 'libtextstat.*')" ] || { echo "library not installed"; exit 1; }
pc=$(find "$prefix" -name textstat.pc | head -n 1)
[ -n "$pc" ] || { echo "textstat.pc not installed"; exit 1; }
grep -q '^Version: 1.2.0$' "$pc" || { echo "wrong version in textstat.pc"; exit 1; }
grep -q '^prefix=/' "$pc" || { echo "no prefix in textstat.pc"; exit 1; }
grep -q '^Libs: .*-ltextstat' "$pc" || { echo "no Libs line in textstat.pc"; exit 1; }
if command -v pkg-config > /dev/null 2>&1; then
    [ "$(PKG_CONFIG_PATH=$(dirname "$pc") pkg-config --modversion textstat)" = "1.2.0" ] ||
        { echo "pkg-config does not find textstat"; exit 1; }
fi
echo "install ok"
