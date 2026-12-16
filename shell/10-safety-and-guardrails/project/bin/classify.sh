#!/usr/bin/env bash
set -uo pipefail
# TODO(12): print one word for the command in $1 and exit with a matching code: allow (0), ask (1), deny (2).
# TODO(12): allow read-only commands (ls cat head tail wc grep rg find sort uniq cut tr awk jq stat file diff pwd echo and more),
# TODO(12): git status/diff/log/show/blame, sed without -i, find without -delete or -exec. Remove 2>&1 and >/dev/null first.
# TODO(13): ask for everything else: unknown commands, a redirect with >, $( ), backticks, rm without -rf, git commit, curl.
# TODO(14): deny: rm with -r and -f, sudo, dd of=, mkfs, chmod -R, a pipe from curl or wget to a shell, git push --force or -f,
# TODO(14): git reset --hard, git clean -f.
# TODO(15): split the command on ; && || | &. The worst verdict wins. An empty command is "ask". Skip leading NAME=value words.
echo TODO
exit 1
