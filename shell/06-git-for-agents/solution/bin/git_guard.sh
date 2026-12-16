#!/usr/bin/env bash
set -uo pipefail

is_destructive() {
  local args=("$@") i=0 sub="" a
  while [ "$i" -lt "${#args[@]}" ]; do
    a=${args[$i]}
    case "$a" in
      -C | -c) i=$((i + 2)) ;;
      -*) i=$((i + 1)) ;;
      *) sub=$a; i=$((i + 1)); break ;;
    esac
  done
  [ -n "$sub" ] || return 1
  local rest=("${args[@]:$i}") dry=0 force=0 hard=0
  for a in "${rest[@]}"; do
    case "$a" in
      -n | --dry-run) dry=1 ;;
      --hard) hard=1 ;;
      --force | -f | --force-with-lease*) force=1 ;;
      --*) ;;
      -*f*) [ "$sub" = clean ] && force=1 ;;
    esac
  done
  case "$sub" in
    reset) [ "$hard" = 1 ] ;;
    clean) [ "$dry" = 0 ] && [ "$force" = 1 ] ;;
    push)
      for a in "${rest[@]}"; do
        case "$a" in
          --force | -f | --force-if-includes | +*) return 0 ;;
        esac
      done
      return 1
      ;;
    restore | checkout)
      for a in "${rest[@]}"; do
        [ "$a" = "--" ] && return 0
        [ "$a" = "." ] && return 0
      done
      return 1
      ;;
    branch)
      for a in "${rest[@]}"; do
        [ "$a" = "-D" ] && return 0
      done
      return 1
      ;;
    *) return 1 ;;
  esac
}

if [ "${1:-}" = "--check" ]; then
  shift
  if is_destructive "$@"; then echo destructive; else echo ok; fi
  exit 0
fi

if [ $# -eq 0 ]; then
  echo "usage: git_guard.sh [--check] GIT_ARGS..." >&2
  exit 2
fi

if is_destructive "$@" && [ "${ALLOW_DESTRUCTIVE:-0}" != 1 ]; then
  echo "refused: destructive command: git $*" >&2
  echo "set ALLOW_DESTRUCTIVE=1 to run it" >&2
  exit 3
fi
exec git "$@"
