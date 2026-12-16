#!/usr/bin/env bash
set -euo pipefail
git init -q .
mv dot.gitignore .gitignore
mkdir -p build node_modules/pkg assets
printf 'function parse_config() {}\n' >build/bundle.js
printf 'module.exports = "parse_config";\n' >node_modules/pkg/index.js
printf '2026-01-01 INFO start\n2026-01-01 ERROR boom\n' >debug.log
head -c 2048 /dev/zero >assets/logo.bin
find . -path ./.git -prune -o -type f -exec touch -d 2020-01-01 {} +
touch -d 2022-01-01 marker.ref
touch -d 2023-01-01 src/net/client.py docs/notes.txt
