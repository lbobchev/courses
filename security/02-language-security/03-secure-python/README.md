# Secure Python: Safe Processes, Safe Data, Random Secrets, and Static Checks

> **Level:** Intermediate · **Time:** 4-6 hours · **Tested with:** Python 3.13.5 and Python 3.15.3 (standard library only)

**This lab is for authorized, local use only.** The starter code has six risky code patterns. You find them with a checker that you write, and you fix them. The module has no exploit code. The tests do not run attacker code.

## What you will build

You build `pychecker`, a small static checker. It reads Python source with the `ast` module and reports six risky patterns. Each report has a rule id, a line, and the matching CWE, Bandit, and Ruff identifiers.

Then you fix a sample program, `sample/app.py`. It has one example of each pattern. The checker must report no finding for the fixed program, and the program must still work.

## What you will learn

- Run a program without a shell, and see why `shell=True` is risky.
- Replace `eval`, `pickle`, and string-built SQL with safe designs.
- Use `secrets` for tokens, and `secrets.compare_digest` for secret comparison.
- Create temporary files without a race.
- Use an abstract syntax tree (AST) to find code patterns, with import aliases handled.
- Use Bandit, Ruff security rules, and CodeQL, and know what a rule can and cannot find.
- Keep the dependencies and the virtual environment clean.

## Before you start

Prerequisites (skills):

- You can write Python functions and classes.
- You can use `subprocess`, `sqlite3`, and `hashlib` at a basic level.
- You can run `python3 -m unittest`.

Setup:

1. Install Python 3.13 or later. The module uses only the standard library.
2. Go to the `project` folder (or the `solution` folder).
3. Run the tests.

```sh
cd project           # or: cd solution
make test            # runs tools/run_tests.py
make clean
python3 src/pychecker.py sample/app.py    # run the checker
```

The last line of the test output is `N passed, M failed`.

## 1. Run programs without a shell

The `subprocess` module does not start a shell by default. The documentation says that this lets shell characters in arguments pass to the program as plain data. With `shell=True`, the string goes to `/bin/sh`. The program then must quote every special character itself. The risk is OS command injection (CWE-78, rank 9 in the CWE Top 25 of 2025).

```python
subprocess.run(f"wc -l {path}", shell=True)        # unsafe: path can add commands
subprocess.run(["wc", "-l", "--", path])           # safe: path is one argument
```

Rules:

1. Use a list of arguments. Do not build a command string.
2. Put `--` before a value that a user controls, if the program supports it. A name that starts with `-` is then not an option.
3. Use the full path of a program when you can. A search path in the environment can be changed.
4. Pass only the environment that the child needs (`env=`).
5. Add `timeout=` and `check=True`.
6. If you must use a shell, quote each value with `shlex.quote`. The documentation says that `shlex.quote` can help on some platforms. Treat this as the last choice.

The OWASP OS Command Injection Defense Cheat Sheet gives the same order: avoid OS commands when a library function exists; then use a structure that separates the command from the data; then validate against an allowlist; and run with the lowest privilege.

Other calls that start a shell: `os.system` and `os.popen`. The Bandit rules B602, B605, and B603 and the Ruff rules S602, S605, and S603 cover them.

## 2. Do not run text as code

`eval` and `exec` run text as Python code. If the text comes from outside, this is code injection (CWE-94, rank 10; also CWE-95 for `eval`). Bandit reports `eval` as B307 and `exec` as B102. Ruff reports them as S307 and S102.

For data, use `ast.literal_eval`. It accepts only Python literals. It is not a sandbox for hostile input of any size, so limit the input size. For a calculator, write a small evaluator with an allowlist of AST node types:

```python
def walk(node):
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPERATORS:
        return _OPERATORS[type(node.op)](walk(node.left), walk(node.right))
    raise ValueError("expression not allowed")
```

Note the check `type(node.value) in (int, float)`. A `bool` is an `int` subclass, so the test excludes `True`. The solution has no `**`, because `9 ** 9 ** 9` uses a large amount of time and memory. A limit on the length of the text is a second defense.

## 3. Deserialize data, not objects

Deserialization of untrusted data is CWE-502 (rank 15 in 2025). The Python `pickle` documentation says that unpickling can execute arbitrary code. It recommends `hmac` signatures to detect changes, and `json` for untrusted data. The OWASP Deserialization Cheat Sheet adds three rules: avoid native formats, authenticate data before you deserialize, and do not let the data pick the type.

| Format | Risk | Use |
|---|---|---|
| `pickle`, `marshal`, `shelve` | Runs code or builds any object | Trusted, signed data only |
| `yaml.load` with the default loader | Can build any object | Use `yaml.safe_load` |
| `json` | Data only | Check the shape after you parse |

A `find_class` allowlist for `pickle` is defense in depth. It is not a full fix. Bandit B301 and B506 and Ruff S301 and S506 report `pickle` and unsafe YAML loads.

## 4. SQL: pass values as parameters

SQL injection is CWE-89 (rank 2 in 2025). It happens when the program builds SQL text from values. The fix is a query with parameters. The driver sends the values apart from the SQL text, so a quote in a value stays data.

```python
conn.execute(f"SELECT id, name FROM users WHERE name = '{name}'")        # unsafe
conn.execute("SELECT id, name FROM users WHERE name = ?", (name,))       # safe
```

A parameter can replace a value only. It cannot replace a table name or a column name. For a name, check the value against an allowlist of known names. Bandit reports string-built SQL as B608. Ruff reports it as S608.

## 5. Random values for secrets

The `random` module is a pseudo-random generator for simulation. It is not for security. A seed or some outputs let an attacker predict the next values. The `secrets` module uses the best source of the operating system.

```python
import secrets

secrets.token_urlsafe(32)    # a URL-safe text token
secrets.token_hex(32)        # 64 hex characters
secrets.token_bytes(32)      # raw bytes
```

Facts from the documentation:

- The functions use `secrets.DEFAULT_ENTROPY` when you pass no length. The default can change, so pass the length when you need a fixed size. The documentation said in 2015 that 32 bytes (256 bits) is enough.
- `secrets.choice` replaces `random.choice` for passwords and codes.
- `secrets.compare_digest(a, b)` compares in constant time. Use it for tokens and message authentication codes. Do not use `==`.

Never store a password in a form that you can read back. Salt it and hash it with a slow function such as `hashlib.scrypt`. Do not use `md5` or `sha1` for security (Bandit B324, Ruff S324). Since Python 3.9 you can write `hashlib.md5(data, usedforsecurity=False)` for a non-security use, for example a cache key. The checker in this module accepts this form.

## 6. Temporary files

A temporary file name that another user can guess is a risk. `tempfile.mktemp()` returns a name but does not create the file. Another process can create a file or a link with that name before you do. The documentation says that `mktemp` may introduce a security hole and recommends `mkstemp` or `NamedTemporaryFile`.

```python
import tempfile

with tempfile.TemporaryDirectory() as folder:
    ...                                  # folder is private to the current user

with tempfile.NamedTemporaryFile("w", delete=True) as handle:
    handle.write("data")
```

The documentation says that `mkstemp` creates a file that only the creating user can read and write, and `mkdtemp` creates a directory that only that user can search. Do not write to a fixed name in `/tmp` (Bandit B108). Bandit reports `mktemp` as B306, and Ruff reports it as S306.

## 7. Audit hooks, in overview

`sys.audit` raises named events when the interpreter does a sensitive action, for example `open`, `socket.connect`, `import`, or `os.system`. A hook that you add with `sys.addaudithook` receives the event name and its arguments. A hook can log the event or raise an exception to stop it.

```python
import sys

def hook(event, args):
    if event == "os.system":
        print("audit:", event, args, file=sys.stderr)

sys.addaudithook(hook)
```

The Python documentation says that hooks are for collecting information. They are not a sandbox, because code in the same process can bypass them. Use them for logging and for tests. For isolation, use an operating system feature (a container or a separate user).

## 8. Dependencies and the virtual environment

Most Python programs run mostly third-party code. Keep the supply chain small and known:

- Use one virtual environment for each project (`python3 -m venv .venv`). Do not install into the system Python.
- Pin the versions in a file. For stronger control, pin the hashes and install with `pip install --require-hashes -r requirements.txt`.
- Install from a trusted index only. Be careful with extra index URLs, because a package of the same name on another index can win.
- Check a package name for typing errors before you install it.
- Scan dependencies with a tool such as `pip-audit`, and update on a regular basis.
- Do not run `pip install` as root.
- Keep `.venv` out of version control and out of container image layers that you ship.

## 9. Static analysis tools

A static analysis tool reads code and reports patterns without running it. Three tools matter for Python:

| Tool | What it does | Rule ids |
|---|---|---|
| Bandit | A security linter that works on the AST | `B1xx` to `B7xx`, for example B102, B108, B324, B506, B602, B603, B605, B608 |
| Ruff | A fast linter. The `S` rules are a port of Bandit | `S101`, `S102`, `S105`, `S113`, `S301`, `S306`, `S307`, `S324`, `S506`, `S602`, `S605`, `S608` |
| CodeQL | A query engine that follows data flow from a source to a sink | Query packs for Python |

Use them like this:

```sh
bandit -r src
ruff check --select S src
```

Limits:

- Pattern rules cannot see data flow. `subprocess.run(cmd, shell=True)` with a constant `cmd` is safe, and the rule still reports it. Ruff and Bandit report such cases, and a developer must judge them.
- A pattern rule has false negatives, for example code that calls a function through a variable.
- Data-flow tools such as CodeQL find more, and they cost more time to run.
- Suppress a finding on one line, with a reason, and never turn off a rule for the whole project without a decision.
- Ruff `S101` reports `assert`. Python removes `assert` when it runs with `-O`. Never use `assert` for a security check.

## 10. How the checker works

`pychecker` parses source with `ast.parse`. A visitor (`ast.NodeVisitor`) walks the tree. The rules look at `ast.Call` nodes.

The first problem is the name of the called function. The code `sp.run(...)` can mean `subprocess.run`. These forms must give the same result:

```python
import subprocess
import subprocess as sp
from subprocess import run
from subprocess import run as r
```

The checker builds a table of local names to full names from the `Import` and `ImportFrom` nodes. It then resolves the callee: `Name` and `Attribute` chains become a dotted name, for example `subprocess.run`. A callee that is not a name chain, such as `f()(1)`, gives `None`.

The six rules:

| Id | Pattern | CWE | Bandit | Ruff |
|---|---|---|---|---|
| PY001 | `eval(...)`, `exec(...)` | CWE-95, CWE-94 | B307, B102 | S307, S102 |
| PY002 | `os.system`, `os.popen`, `subprocess.*(..., shell=True)` | CWE-78 | B602, B605 | S602, S605 |
| PY003 | `pickle`, `marshal`, `yaml.unsafe_load`, `yaml.load` without a safe loader | CWE-502 | B301, B506 | S301, S506 |
| PY004 | `execute(...)` with an f-string, `%`, `+`, or `.format` text | CWE-89 | B608 | S608 |
| PY005 | `hashlib.md5`, `hashlib.sha1`, without `usedforsecurity=False` | CWE-328 | B324 | S324 |
| PY006 | `random.*` inside an assignment or function with a name such as `token`, `password`, or `key` | CWE-338 | B311 | S311 |

Rule PY006 is narrower than the Bandit rule B311. B311 reports all uses of `random`. PY006 reports only uses where the name shows a secret. This reduces false findings and shows how a heuristic works. The cost is false negatives for a secret with a neutral name.

A line can suppress findings with a comment: `# secure: ignore PY001, PY002`. Use the comment only with a reason in the review.

The command-line function returns `0` for no findings, `1` for findings, and `2` for a usage error or a file that it cannot parse. A pipeline can use these codes.

## 11. Standards map

| Item | Name | Where this module covers it |
|---|---|---|
| CWE-78 | OS Command Injection (Top 25 2025, rank 9) | Section 1; PY002; `run_report` |
| CWE-94 | Code Injection (rank 10) | Section 2; PY001; `calc` |
| CWE-502 | Deserialization of Untrusted Data (rank 15) | Section 3; PY003; `load_settings` |
| CWE-89 | SQL Injection (rank 2) | Section 4; PY004; `find_user` |
| CWE-328 / CWE-338 | Weak hash; weak pseudo-random generator | Sections 5 and 10; PY005, PY006 |
| CWE-377 | Insecure Temporary File | Section 6 (not in the checker) |
| OWASP OS Command Injection Defense Cheat Sheet | Defense order | Section 1 |
| OWASP Deserialization Cheat Sheet | Avoid native formats; sign data | Section 3 |
| Bandit and Ruff `S` rules | Rule ids in the table of section 10 | Sections 9 and 10 |
| Python documentation | `subprocess`, `secrets`, `tempfile`, `pickle`, `sys.addaudithook` | Sections 1 to 7 |

## Project tasks

Work in `project/src/pychecker.py` and `project/sample/app.py`.

1. **TODO(1), names.** Write `collect_imports` and `resolve_call_name`. Handle the four import forms of section 10.
2. **TODO(2), PY001 and PY002.** Fill `check_eval` and `check_shell`. Use the helper `keyword_value` for `shell=True`.
3. **TODO(3), PY003 and PY004.** Fill `check_deserialization` and `check_sql`. A `yaml.load` call with `SafeLoader` is clean. A query with only constant text is clean.
4. **TODO(4), PY005 and PY006.** Fill `check_weak_hash` and `check_random`. The visitor already keeps the names of the enclosing function and assignment in `self.context`.
5. **TODO(5), suppression.** Write `suppressed_rules`. Use `SUPPRESS_PATTERN`.
6. **TODO(6), the sample program.** Fix the six functions of `sample/app.py`: `calc` (6a), `run_report` (6b), `load_settings` (6c), `find_user` (6d), `fingerprint` (6e), and `make_token` (6f). The checker must report nothing, and the behavior tests must pass.

Do the tasks in order. The tests for the sample program also need a working checker, because one test runs the checker on the sample.

## Run the tests

```sh
cd solution
make test
```

The last line of the output for the solution:

```text
57 passed, 0 failed
```

The starter code in `project/` prints a line with `failed` greater than 0 and exits with a non-zero code. The tests of the sample program use a temporary folder and a file name with shell characters. The tests do not run attacker code.

## Common mistakes

- You search the source text with a regular expression. A comment or a string can look like a call. Use the AST.
- You miss `import subprocess as sp` and `from subprocess import run`. A rule that sees only the name `subprocess` has false negatives.
- You flag `shell=False` as an error. Check that the value is the constant `True`.
- You keep `shell=True` and add `shlex.quote` for every value. One missed value breaks the defense.
- You use `random` for a token and set a seed to "make it random". A seed makes it predictable.
- You compare secrets with `==`. Use `secrets.compare_digest`.
- You turn a static analysis finding off for the whole project to make the build pass.

## Going further

- Add rule PY007 for `tempfile.mktemp` (CWE-377). Add a test and a sample fix.
- Add a rule for `requests.get(url)` with no `timeout` (Ruff S113).
- Output the findings in SARIF format, so that a code host can show them.
- Run Bandit and Ruff `S` rules on `sample/app.py` in a virtual environment, and compare the results with `pychecker`.

## Verification status

Checked on 2026-12-16.

- `make test` in `solution/` with Python 3.13.5: `57 passed, 0 failed`.
- `make test` in `solution/` with Python 3.15.3 (Docker `python:3.15-slim`, no network): `57 passed, 0 failed`.
- `make test` in `project/`: `26 passed, 31 failed` (the starter code fails on purpose; `make` then reports an error).
- The files in `tests/` and `tools/` are the same in `project/` and `solution/`.
- NOT RUN: Bandit, Ruff, and CodeQL. They are not installed here, and the module tests do not need them. The rule ids in the tables come from the documentation pages in the Sources section.

## Sources

- https://docs.python.org/3/library/subprocess.html - `subprocess` starts no shell by default; `shell=True` needs quoting; `shlex.quote` on some platforms; the list form is safer (checked 2026-12-16).
- https://docs.python.org/3/library/secrets.html - `secrets` versus `random`, `DEFAULT_ENTROPY`, `compare_digest`, advice on password storage (checked 2026-12-16).
- https://docs.python.org/3/library/pickle.html - the warning that unpickling can run code, `hmac` and `json` advice (checked 2026-12-16).
- https://docs.python.org/3/library/tempfile.html - `mktemp` may introduce a security hole; `mkstemp` and `mkdtemp` permissions (checked 2026-12-16).
- https://docs.python.org/3/library/sys.html#sys.addaudithook - audit hooks collect information and are not a sandbox (checked 2026-12-16).
- https://cheatsheetseries.owasp.org/cheatsheets/OS_Command_Injection_Defense_Cheat_Sheet.html - the order of defenses (checked 2026-12-16).
- https://cheatsheetseries.owasp.org/cheatsheets/Deserialization_Cheat_Sheet.html - avoid native formats, sign data, `yaml.safe_load` (checked 2026-12-16).
- https://docs.astral.sh/ruff/rules/#flake8-bandit-s - Ruff rule ids S102, S105, S113, S301, S306, S307, S324, S506, S602, S604 (checked 2026-12-16). The page was read up to 100000 characters. Ids S311, S603, S605, S608: not confirmed on the page.
- https://bandit.readthedocs.io/en/latest/plugins/index.html - Bandit ids B102, B108, B324, B506, B602, B603, B605, B608 (checked 2026-12-16). Ids B301, B306, B307, B311: not confirmed on the page.
- https://cwe.mitre.org/top25/archive/2025/2025_top25_list.html - ranks of CWE-89, CWE-78, CWE-94, CWE-502 in the 2025 list (checked 2026-12-16). Not confirmed: the ranks in the 2026 list.
- https://cwe.mitre.org/data/definitions/377.html, https://cwe.mitre.org/data/definitions/328.html, https://cwe.mitre.org/data/definitions/338.html - names of CWE-377, CWE-328, CWE-338 (not confirmed: the pages were not read for this module).

Content without a source is the author's own design.
