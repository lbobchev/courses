#!/usr/bin/env bash
set -uo pipefail
while IFS= read -r name; do
  case "$name" in
    *TOKEN* | *KEY* | *SECRET* | *PASSWORD*) printf '%s=***\n' "$name" ;;
    *) printf '%s=%s\n' "$name" "${!name}" ;;
  esac
done < <(compgen -e | grep '^APP_' | sort)
