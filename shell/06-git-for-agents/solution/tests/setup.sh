#!/usr/bin/env bash
set -euo pipefail

commit() {
  local when=$1 msg=$2
  GIT_AUTHOR_DATE="$when" GIT_COMMITTER_DATE="$when" git commit -q -m "$msg"
}

git init -q -b main repo
cd repo

printf 'def greet(name):\n    return "helo " + name\n' > app.py
printf '# Demo\n\nNotes for the demo project.\n' > README.md
git add app.py README.md
commit "2026-01-05T10:00:00Z" "Add app and readme"

printf 'def shout(text):\n    return text.upper()\n\ndef whisper(text):\n    return text.lower()\n' > util.py
git add util.py
commit "2026-01-06T10:00:00Z" "Add util helpers"

printf 'def greet(name):\n    return "hello " + name\n' > app.py
git add app.py
commit "2026-01-07T10:00:00Z" "Fix typo in greeting"

printf 'debug=false\nretries=3\n' > config.txt
git add config.txt
commit "2026-01-08T10:00:00Z" "Add config file"

git switch -q -c feature/login
printf 'def login(user):\n    return user == "admin"\n' > login.py
git add login.py
commit "2026-01-09T10:00:00Z" "Add login check"
git switch -q main

printf 'def greet(name):\n    return "hello, " + name + "!"\n' > app.py
printf 'draft notes\n' > notes.txt
git add notes.txt
printf 'scratch output\n' > scratch.log
