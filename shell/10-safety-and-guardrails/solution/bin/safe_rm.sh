#!/usr/bin/env bash
set -uo pipefail

dry=0
if [ "${1:-}" = "-n" ]; then
  dry=1
  shift
fi
if [ $# -eq 0 ]; then
  echo "usage: safe_rm.sh [-n] PATH..." >&2
  exit 2
fi
if [ -z "${SAFE_ROOT:-}" ] || [ ! -d "$SAFE_ROOT" ]; then
  echo "SAFE_ROOT is not set to a folder" >&2
  exit 2
fi
root=$(realpath -- "$SAFE_ROOT")
if [ "$root" = "/" ] || [ "$root" = "$(realpath -- "${HOME:-/nonexistent}" 2>/dev/null)" ]; then
  echo "unsafe SAFE_ROOT" >&2
  exit 2
fi

targets=()
for arg in "$@"; do
  if [ -z "$arg" ]; then
    echo "refused: empty path" >&2
    exit 3
  fi
  parent=$(realpath -m -- "$(dirname -- "$arg")")
  target="$parent/$(basename -- "$arg")"
  if [ "$target" = "$root" ]; then
    echo "refused: path is SAFE_ROOT" >&2
    exit 3
  fi
  case "$target" in
    "$root/.trash" | "$root/.trash/"*)
      echo "refused: path is in the trash: $arg" >&2
      exit 3
      ;;
    "$root"/*) ;;
    *)
      echo "refused: outside SAFE_ROOT: $arg" >&2
      exit 3
      ;;
  esac
  if [ ! -e "$target" ] && [ ! -L "$target" ]; then
    echo "refused: not found: $arg" >&2
    exit 4
  fi
  targets+=("$target")
done

for target in "${targets[@]}"; do
  rel=${target#"$root"/}
  if [ "$dry" = 1 ]; then
    echo "would trash $rel"
    continue
  fi
  mkdir -p -- "$root/.trash"
  name=$(basename -- "$target")
  n=1
  while [ -e "$root/.trash/$name.$n" ] || [ -L "$root/.trash/$name.$n" ]; do
    n=$((n + 1))
  done
  mv -- "$target" "$root/.trash/$name.$n"
  echo "trashed $rel -> .trash/$name.$n"
done
