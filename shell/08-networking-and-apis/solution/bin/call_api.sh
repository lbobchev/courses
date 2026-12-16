#!/usr/bin/env bash
set -euo pipefail
path=${1:?usage: call_api.sh PATH}
[ -n "${API_TOKEN:-}" ] || { echo "API_TOKEN is not set" >&2; exit 2; }
printf 'header = "Authorization: Bearer %s"\n' "$API_TOKEN" |
  curl -sS --fail-with-body --max-time 5 --config - "http://127.0.0.1:${PORT:?}$path"
