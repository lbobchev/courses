# Shell course status

Target: the Linux command line that coding agents use (bash 5.2, GNU tools, POSIX awk). Test command in each folder: `make test`.
Date of this status: 2026-12-16. The main session ran a full sweep on the host: 10 code modules, 166 checks that passed in the `solution/` folders, and 0 modules with problems.
In each module, the starter builds and its tests fail, as designed. The test folders of `project/` and `solution/` are the same.

## Modules

Done = `README.md`, `project/`, and `solution/` are present, the solution passes all tests, and the starter fails its tests.

| Module | State | solution make test | starter make test | Python 3.15 |
|--------|-------|--------------------|-------------------|-------------|
| 01-shell-basics-for-automation | Done | 12 passed, 0 failed | 1 passed, 11 failed (exit 2, expected) | n/a |
| 02-reading-files | Done | 20 passed, 0 failed | 0 passed, 20 failed (exit 2, expected) | n/a |
| 03-searching-code | Done | 17 passed, 0 failed | 0 passed, 17 failed (exit 2, expected) | n/a |
| 04-editing-files-safely | Done | 21 passed, 0 failed | 2 passed, 19 failed (exit 2, expected) | n/a |
| 05-text-processing | Done | 24 passed, 0 failed | 0 passed, 24 failed (exit 2, expected) | n/a |
| 06-git-for-agents | Done | 13 passed, 0 failed | 0 passed, 13 failed (exit 2, expected) | n/a |
| 07-processes-and-jobs | Done | 13 passed, 0 failed | 0 passed, 13 failed (exit 2, expected) | n/a |
| 08-networking-and-apis | Done | 15 passed, 0 failed | 0 passed, 15 failed (exit 2, expected) | n/a |
| 09-environment-and-packages | Done | 14 passed, 0 failed | 0 passed, 14 failed (exit 2, expected) | n/a |
| 10-safety-and-guardrails | Done | 17 passed, 0 failed | 0 passed, 17 failed (exit 2, expected) | n/a |

The starter column shows the numbers of the sweep. The exit code 2 of a failing starter is expected. On Python 3.15 the sweep ran the `solution/` folders in Docker with `--network none`. "n/a" means that the sweep did not run that module on Python 3.15.

## Not run

These checks need a tool or an account that the build machine does not have. The modules mark them as NOT RUN.

- Tools that are not installed:
  - `file --mime-encoding`, `column`, `ed`, `gawk`, `fd`, `tree`, BSD sed (mentioned as optional; no test uses them).
  - `shellcheck`, `lsof`, `strace` (not used).
  - `cargo`: the Rust section of module 09 is untested.
- Python 3.15:
  - Modules 07 and 09 use `python3`; the scripts use only the Python 3.13 command line. The sweep did not run the shell modules on Python 3.15.
- Network, root, and a registry:
  - A real network call, a real `git push`, `sudo`, and `pip install` from a registry: not run. The tests are offline.
- Not tested:
  - Module 10: the bypass examples and the race condition are described, not tested.

## Not confirmed

The writers could not check these facts on an official page. The module READMEs mark them "not confirmed".

- 01 to 10: the GNU manuals (bash, coreutils, sed, grep, gawk at www.gnu.org) could not be read (time-out or HTTP 429). The READMEs mark these facts "not confirmed against the page". The facts were checked with the tools, POSIX, man7.org, and other sources.
- 03: that `rg --sort` forces one thread comes from `rg --help` text, not from a web page.
- 04 and 05: the BSD sed manual and perldoc were not read.
- 06 and 07: the bash manual pages for startup files, job control, and builtins were not read.
- 08: curl exit code 7 (the codes 22 and 28 are tested; the `--retry` text was checked with `curl --manual`).
- 10: the freedesktop trash specification URL returned 404.

## Open points

README length (the limit is 300 to 450 lines, from the sweep):

- `shell/06-git-for-agents`: 456 lines (over 450).

- `awk` on the build machine is mawk 1.3.4. The lessons use POSIX awk only, and the CSV idea that needs gawk `FPAT` was replaced with the Python `csv` module.
- Exit code 127 for an unbound variable depends on the bash version, so no test prints it.

Next steps for the owner:

1. Check the bash, coreutils, sed, and grep facts against the GNU manuals when the site is reachable.
2. Run modules 07 and 09 on Python 3.15.
3. Run a style pass for Simplified Technical English; the writers applied it by hand.
4. Shorten the README of module 06 (over 450 lines).

## Tools on the build machine

- Present: gcc 14.2 (supports `-std=c23`), GNU binutils (`as`, `ld`, `objdump`, `readelf`), GNU Make 4.4, Go 1.24.4, Python 3.13.5 (with `sqlite3`, `ssl`, PyYAML 6.0.3), Node.js 24.17 and npm 11.13, bash 5.2, git 2.47, `jq` 1.7, `rg` 14, `curl` 8.14, OpenSSL 3.5.4, `ss`, Docker 29.4. `awk` is mawk 1.3.4.
- Not present: clang, cmake, gdb, valgrind, rustc and cargo, nasm, shellcheck, bats, strace, the `sqlite3` command, `yq`, `tree`, `fd`, `kubectl`, `helm`, `terraform`, `nc`, `dig`, `tshark`.
- Docker images on the machine: `golang:1.27`, `rust:1.100`, `python:3.15-slim`, `node:24-slim`, `node:26-slim`, `gcc:15`, and `python:3.13-slim` (pulled by one writer). The `python:3.15-slim` image has no `make` and no C compiler; the writers ran `python3 tests/run_tests.py` in it.
