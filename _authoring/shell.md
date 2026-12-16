# Course spec: "The Linux command line that coding agents use" (NEW folder /home/lbobc/dev/courses/shell)
Read STANDARD.md, then LITE.md (LITE overrides: ~300 lines theory per NOTES.md, NO web reads, sources listed but not re-read).
Audience: developers who use or build AI coding agents (harnesses such as Claude Code, Codex CLI, Aider, Cursor agents), and anyone who wants to
work in a terminal the way those agents do: non-interactive, scriptable commands whose output is read by a program or a model.
Each module is sold alone (no cross-module references). Do not claim exact internal behavior of a named product; describe the general pattern
("an agent harness typically runs each command in a fresh non-interactive bash", and so on) and mark product-specific claims "not confirmed".
Target: GNU/Linux, bash 5.2, GNU coreutils/sed/grep/gawk/findutils, git 2.47, ripgrep (rg), jq, curl. NOT installed: fd, tree, shellcheck, bats,
strace, sqlite3, yq — mention them as optional and never make a test depend on them.
Each module: project/ (a task script `tasks.sh` or several `task_N.sh` files with TODO(n) stubs, plus fixture files) and solution/, identical
`tests/run.sh` (pure bash test runner: runs each task in a temp dir built from fixtures, compares stdout/exit code; prints "N passed, M failed"; exit != 0 on failure).
Test command: `make test` (Makefile with test/clean). Tests are offline: curl tasks use a local `python3 -m http.server` on 127.0.0.1 started and killed by run.sh,
or file:// URLs. All scripts start with `set -euo pipefail` where it fits; teach when it does not fit.

Modules (folder names exact):
01-shell-basics-for-automation: how a harness runs a command (non-interactive shell, no TTY, exit codes, stdout vs stderr, 2>&1, timeouts with `timeout`,
   cwd and env that do or do not persist between calls, quoting rules, here-docs). Project: wrapper script that runs a command with a timeout and reports exit code + last lines.
02-reading-files: cat -n, head/tail (-n, -c, -f), sed -n 'a,bp', wc, file, less is interactive (avoid), reading big files in ranges, binary detection, encodings.
   Project: a `peek` script that prints a line range with line numbers and refuses binaries.
03-searching-code: grep -rnE, rg (globs, -t, -l, -c, --json, -A/-B/-C, fixed strings, multiline), find (-name, -path, -prune, -newer, -size, -exec, -print0) + xargs -0,
   .gitignore-aware search. Project: answer 8 search questions about a fixture repo with one-line commands.
04-editing-files-safely: sed -i (GNU vs BSD), exact-string replace vs regex, here-doc writes, diff -u and patch, ed/perl -pi as alternatives, atomic writes (temp + mv),
   making sure an edit matched exactly once. Project: a `replace_once` script (fails when the match count is not 1) + patch apply tasks.
05-text-processing: sort/uniq/cut/tr/paste/column, awk fields and aggregates, jq for JSON (filters, select, map, -r, --arg), CSV caveats.
   Project: log and JSON report pipelines.
06-git-for-agents: status --short/--porcelain, diff (--stat, --name-only, ranges), log --oneline/-p/-S, blame, show, branch/switch, stash, worktree, commit with
   messages from here-docs, safe vs destructive commands (reset --hard, push --force, clean -fdx) and how to confirm before them. Project: tasks on a fixture repo created by run.sh.
07-processes-and-jobs: ps/pgrep/pkill (by PID, not by name), background jobs (&, nohup, setsid), wait, kill signals, timeout, lsof/ss for ports, logs to files,
   stopping only what you started. Project: start a local server in the background, wait for the port, hit it, stop it by PID.
08-networking-and-apis: curl (-sS, -f, -o, -w '%{http_code}', -H, --data, --form-string vs -F, retries, timeouts), wget, jq on responses, not leaking secrets
   in command lines (env vars, history). Project: against a local python http.server and fixture JSON files.
09-environment-and-packages: PATH, env vars, which/command -v/type, shells and profiles (.bashrc vs non-interactive), language package managers (pip/venv, npm, cargo) in
   project-local dirs, permissions (chmod, umask), sudo risks, scratch/temp dirs (mktemp). Project: a `doctor` script that reports tool availability and versions.
10-safety-and-guardrails: what makes a command dangerous (rm -rf, globs on empty vars, curl | sh, dd, chmod -R, force pushes), set -u, dry runs, trash vs rm,
   allowlists/denylists used by agent permission systems (general pattern), reading untrusted files as data, prompt-injection in file contents (concept only).
   Project: a `safe_rm` and a command classifier script (read-only vs mutating) with tests.
Report file: /tmp/claude-1000/s/219490398957/scratchpad/reports/shell.md
