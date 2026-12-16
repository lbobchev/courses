#!/usr/bin/env bash
set -uo pipefail
# TODO(6): usage: safe_rm.sh [-n] PATH... with SAFE_ROOT set. Move each path to $SAFE_ROOT/.trash/<name>.<n> (the smallest free n).
# TODO(6): print "trashed <relative path> -> .trash/<name>.<n>". With -n print "would trash <relative path>" (TODO 9).
# TODO(7): refuse a path that is outside SAFE_ROOT: print "refused: outside SAFE_ROOT: <arg>" to stderr and exit 3.
# TODO(8): resolve ".." and symbolic links in the parent folder with realpath -m before you compare. A link itself may be trashed.
# TODO(10): refuse an empty path ("refused: empty path") and SAFE_ROOT itself ("refused: path is SAFE_ROOT"). Exit 3.
# TODO(11): check all paths first. If one is refused, trash nothing. A missing path: "refused: not found: <arg>", exit 4.
echo TODO
exit 1
