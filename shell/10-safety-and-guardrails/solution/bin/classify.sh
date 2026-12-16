#!/usr/bin/env bash
set -uo pipefail

READONLY=" ls cat head tail wc grep egrep fgrep rg find sort uniq cut tr awk jq stat file diff pwd echo printf which type basename dirname realpath date env_ cd true false test [ "

verdict=allow

raise() {
  case "$1" in
    deny) verdict=deny ;;
    ask) [ "$verdict" = deny ] || verdict=ask ;;
  esac
}

has_flag() {
  local letter=$1 long=$2 w
  shift 2
  for w in "$@"; do
    case "$w" in
      --) break ;;
      "$long") return 0 ;;
      --*) ;;
      -*"$letter"*) return 0 ;;
    esac
  done
  return 1
}

git_sub() {
  local i=2
  while [ "$i" -le "$#" ]; do
    case "${!i}" in
      -C | -c) i=$((i + 2)) ;;
      -*) i=$((i + 1)) ;;
      *) echo "${!i}"; return ;;
    esac
  done
}

classify_segment() {
  local -a w
  read -r -a w <<<"$1"
  while [ "${#w[@]}" -gt 0 ] && [[ ${w[0]} == [A-Za-z_]*=* ]]; do w=("${w[@]:1}"); done
  [ "${#w[@]}" -gt 0 ] || return
  local cmd=${w[0]} sub
  case "$cmd" in
    sudo | su | doas | mkfs* | shutdown | reboot | fdisk | parted) raise deny; return ;;
    dd) [[ $1 == *of=* ]] && raise deny || raise ask; return ;;
    rm)
      if has_flag r --recursive "${w[@]:1}" || has_flag R --recursive "${w[@]:1}"; then
        has_flag f --force "${w[@]:1}" && { raise deny; return; }
      fi
      raise ask
      return
      ;;
    chmod | chown | chgrp)
      has_flag R --recursive "${w[@]:1}" && raise deny || raise ask
      return
      ;;
    git)
      sub=$(git_sub "${w[@]}")
      case "$sub" in
        status | diff | log | show | blame | rev-parse | ls-files | grep | shortlog | describe) ;;
        branch) [ "${#w[@]}" -le 2 ] || raise ask ;;
        reset) [[ $1 == *--hard* ]] && raise deny || raise ask ;;
        clean) has_flag f --force "${w[@]:2}" && raise deny || raise ask ;;
        push) [[ $1 =~ (^|[[:space:]])(--force|-f|\+[^[:space:]]+)([[:space:]]|$) ]] && raise deny || raise ask ;;
        *) raise ask ;;
      esac
      return
      ;;
    find)
      [[ $1 =~ (^|[[:space:]])(-delete|-exec|-execdir|-ok|-okdir|-fprint|-fls)([[:space:]]|$) ]] && raise ask
      return
      ;;
    sed)
      has_flag i --in-place "${w[@]:1}" && raise ask
      return
      ;;
  esac
  [[ $READONLY == *" $cmd "* ]] || raise ask
}

cmd=${1-}
if [ -z "${cmd//[[:space:]]/}" ]; then
  echo ask
  exit 1
fi

if [[ $cmd =~ (curl|wget)[^|]*\|[[:space:]]*(sudo[[:space:]]+)?(ba|z|da)?sh([[:space:]]|$) ]]; then
  raise deny
fi
if [[ $cmd == *':(){'* ]]; then
  raise deny
fi

clean=$(sed -E 's/[0-9]*>&[0-9-]+//g; s/[0-9]*>>?[[:space:]]*\/dev\/null//g' <<<"$cmd")
if [[ $clean == *'>'* || $clean == *'<('* || $clean == *'$('* || $clean == *'`'* ]]; then
  raise ask
fi

while IFS= read -r seg; do
  classify_segment "$seg"
done < <(sed -E 's/&&|\|\||[;|&]/\n/g' <<<"$clean")

echo "$verdict"
case "$verdict" in
  allow) exit 0 ;;
  ask) exit 1 ;;
  *) exit 2 ;;
esac
