#!/usr/bin/env bash
set -euo pipefail
path=${1:?usage: call_api.sh PATH}
# TODO(12): exit 2 with "API_TOKEN is not set" on stderr when the variable is empty.
# TODO(12): send the token without putting it in the argument list: print a header line with printf and pipe it to curl --config -.
# TODO(12): use -sS --fail-with-body --max-time 5 and the URL "http://127.0.0.1:${PORT:?}$path".
echo TODO
