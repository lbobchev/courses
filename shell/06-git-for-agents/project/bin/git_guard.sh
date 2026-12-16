#!/usr/bin/env bash
set -uo pipefail

is_destructive() {
  # TODO(11): return 0 for destructive git commands and 1 for all others.
  # TODO(11): skip the global options -C <path> and -c <name=value> before you read the subcommand.
  # TODO(11): destructive: reset --hard, clean with -f and without -n, push --force or -f or a + refspec,
  # TODO(11): branch -D, checkout or restore with "--" or ".". Not destructive: push --force-with-lease.
  return 1
}

if [ "${1:-}" = "--check" ]; then
  shift
  # TODO(11): print "destructive" or "ok" and exit 0.
  echo TODO
  exit 0
fi

if [ $# -eq 0 ]; then
  echo "usage: git_guard.sh [--check] GIT_ARGS..." >&2
  exit 2
fi

# TODO(12): if the command is destructive and ALLOW_DESTRUCTIVE is not 1, print "refused: ..." to stderr and exit 3.
# TODO(13): otherwise run git with the arguments.
echo TODO
