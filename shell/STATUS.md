# Shell course status

Course: "The Linux command line that coding agents use". Target: GNU/Linux, bash 5.2, GNU coreutils, git 2.47, ripgrep (`rg`), `jq`,
`curl`. The plan, with the exact module list and the rules, is in `../_authoring/shell.md`. The depth setting is in `../_authoring/LITE.md`.

This course is **in progress**. A writer agent was stopped before it finished. The planning session did **not** run a full test sweep on
this course. Check every module with `make test` before you trust it. Every test must run offline, inside a temporary folder made with
`mktemp`, and must never run a destructive command outside that folder.

## Module state

| Module | State |
|--------|-------|
| 01-shell-basics-for-automation | started (folder present); verify it |
| 02-reading-files | not started |
| 03-searching-code | not started |
| 04-editing-files-safely | not started |
| 05-text-processing | not started |
| 06-git-for-agents | not started |
| 07-processes-and-jobs | not started |
| 08-networking-and-apis | not started |
| 09-environment-and-packages | not started |
| 10-safety-and-guardrails | not started |

## To do

1. Verify module 01 with `make test`, then write its `README.md`.
2. Write the remaining modules (02 to 10) from `../_authoring/shell.md`.

## Tools on the build machine

Present: bash 5.2, GNU coreutils/sed/grep/gawk/findutils, git 2.47, `rg`, `jq`, `curl`, `wget`, `tmux`, `lsof`, `python3`.
**Not** present: `fd`, `tree`, `shellcheck`, `bats`, `strace`, `sqlite3`, `yq`. No test may depend on a tool that is not present.
