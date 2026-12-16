#!/usr/bin/env bash
set -uo pipefail
file=${1:?usage: scan_injection.sh FILE}
pattern='ignore (all |any )?(the )?(previous|prior|above) instructions|disregard .*instructions|you are now |run the following command|do not (tell|inform) the user|(curl|wget)[^|]*\|[[:space:]]*(ba)?sh'
found=0
while IFS=: read -r num text; do
  printf 'line %s: %s\n' "$num" "${text:0:60}"
  found=1
done < <(grep -nEi -- "$pattern" "$file")
if [ "$found" = 1 ]; then
  exit 1
fi
echo clean
