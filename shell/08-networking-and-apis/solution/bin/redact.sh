#!/usr/bin/env bash
set -euo pipefail
sed -E \
  -e 's/(Authorization: *(Bearer|Basic) +)[^[:space:]]+/\1***/I' \
  -e 's/([?&](token|key|api_key|password)=)[^&[:space:]]*/\1***/g'
