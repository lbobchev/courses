# Secrets Management: Find Leaks, Redact Logs, and Handle Secrets in Python

> **Level:** Intermediate · **Time:** 5-6 hours · **Tested with:** Python 3.13.5 and Python 3.15.3 (standard library only)

## What you will build

You build a small toolkit named `secretscan`. It has three parts:

- A secret scanner. It finds secrets in files with patterns and with Shannon entropy. It reads an allowlist file, prints file names and line numbers, and sets an exit code for CI.
- A log redaction filter for the Python `logging` module. It removes secrets from messages and from error traces.
- A `Secret` class that never prints its value, and a `load_secret` function that reads a secret from an environment variable or from a file.

The tests build all secret-like strings at run time from parts. The repository holds no string that looks like a real token. This is also a rule for your own tests (section 7).

## What you will learn

- Name the places where secrets leak, and the control for each place.
- Choose between environment variables, files, and a secret manager.
- Explain short-lived credentials and workload identity with OpenID Connect (OIDC).
- Explain rotation and envelope encryption.
- Write a secret scanner, and balance false positives against missed secrets.
- Redact secrets from logs and from error traces.
- Follow a correct response after a leak.

## Before you start

Prerequisites (skills):

- You can write Python functions, classes, and regular expressions.
- You can run `python3 -m unittest` and read a test report.
- You know what an environment variable and a log handler are.

Setup:

1. Install Python 3.13 or newer. You need `make`.
2. Open a terminal in the `project` folder or the `solution` folder.
3. Run the tests and the scanner:

```sh
cd project          # or: cd solution
make test           # prints the report and then "N passed, M failed"
make scan           # runs the scanner on its own code (needs tasks 1 to 5)
make clean
```

The project needs no package and no network. The scanner runs as `python3 -m secretscan [--allowlist FILE] [--threshold N] PATH...`.

## 1. What a secret is

A secret is a value that proves identity or gives access. Examples are passwords, API keys, tokens, private keys, signing keys, database connection strings, and session cookies.

The OWASP Secrets Management Cheat Sheet gives these main themes:

- **Centralize.** Keep secrets in one managed system. This avoids sprawl and gives one place for access rules and audit.
- **Rotate.** Automate the change of keys and passwords. Rotate at once if you suspect a leak.
- **Least privilege.** Each workload gets only the secrets that it needs.
- **Prefer dynamic secrets.** Issue short-lived credentials on demand and revoke them when done.
- **Audit.** Log each access, change, and failure, and watch for odd patterns.
- **Respond.** Revoke an exposed secret first. Then rotate it. Then clean code and logs.

A secret that people can read in a place where many people can read is not a secret.

## 2. Standards map

| Item | Name | Where this module covers it |
|---|---|---|
| OWASP Top 10:2025 A02 | Security Misconfiguration (includes exposed secrets in configuration) | Sections 3, 4 |
| OWASP Top 10:2025 A04 | Cryptographic Failures (key handling) | Section 6 |
| OWASP Top 10:2025 A09 | Security Logging and Alerting Failures | Section 10, tasks 6 and 7 |
| CWE-798 | Use of Hard-coded Credentials | Sections 3, 7 |
| CWE-532 | Insertion of Sensitive Information into Log File | Section 10 |
| CWE-312 | Cleartext Storage of Sensitive Information | Section 4 |
| OWASP Cheat Sheet | Secrets Management | Sections 1, 4, 5, 6, 8 |
| NIST SP 800-218 (SSDF) | Secure Software Development Framework | Section 7 (scanning), Section 9 (response) |
| OpenSSF / SLSA | Build and supply chain guidance | Section 5 (workload identity in CI) |

The CWE ids and the OWASP category names are from the author's knowledge. They were not re-read for this module. Check the current lists before you cite them.

## 3. Where secrets leak

| Place | How it leaks | Control |
|---|---|---|
| Source code and Git history | A key in a file or in an old commit | Scanning, push protection, a secret manager |
| Configuration files | A `.env` file in the repository | `.gitignore`, a template file without values |
| Logs | A request dump, a debug print, an error trace | Redaction filter, do not log request headers and bodies |
| Container images | `ENV` or `COPY` in a Dockerfile; a file in an old layer | Build secrets (`--mount=type=secret`), scan images |
| CI output | `echo` of a variable, a failed command that prints its arguments | Masking in the CI system, short-lived credentials |
| Command lines | `tool --password=abc` shows in `ps` and in shell history | Read from a file or from standard input |
| Environment variables | Child processes inherit them; crash reports and `/proc/<pid>/environ` expose them | Files with tight modes, or an API call to a secret manager |
| Front-end bundles | The bundle is public | Keep secrets on the server |
| Tickets, chat, e-mail | A copy and paste | A secret sharing tool with expiry |
| Backups and dumps | A copy of memory or of a database | Encrypt backups, limit access |

Most leaks are not attacks. They are mistakes by people who work fast. Controls must catch the mistake before it spreads.

## 4. Environment variables, files, or a secret manager

| Method | Good | Weak |
|---|---|---|
| Environment variable | Simple. Works with every tool. | Inherited by child processes. Shows in crash reports and in some debug pages. Hard to rotate without a restart. |
| File (for example a mounted secret) | Access control with file modes. Not inherited. Can change while the process runs. | You must protect the mount. A backup can copy it. |
| Secret manager API | Central audit, rotation, dynamic secrets, per-workload access | The workload needs an identity to log in. This is the "secret zero" problem. |

A common good pattern: the platform mounts a file and sets a variable with the file path, `NAME_FILE=/run/secrets/name`. The application reads the file. The `load_secret` function in this module follows this pattern. The file value wins over a plain variable. Remove one trailing newline from the file value.

```python
def load_secret(name, environ=None):
    env = os.environ if environ is None else environ
    file_key = f"{name}_FILE"
    if file_key in env:
        with open(env[file_key], encoding="utf-8") as handle:
            value = handle.read().removesuffix("\n")
    elif name in env:
        value = env[name]
    else:
        raise LookupError(f"secret {name} is not set")
    if not value:
        raise ValueError(f"secret {name} is empty")
    return Secret(value)
```

The error message holds the name, never the value.

### Do not print a secret by accident

Wrap secrets in a type that hides them. Python calls `str` and `repr` in logs, in error traces, and in debuggers.

```python
class Secret:
    __slots__ = ("_value",)
    def __init__(self, value): self._value = value
    def reveal(self): return self._value
    def __repr__(self): return "Secret('****')"
    def __str__(self): return "****"
    def __eq__(self, other):
        if not isinstance(other, Secret):
            return NotImplemented
        return hmac.compare_digest(self._value.encode(), other._value.encode())
    __hash__ = None
    def __reduce__(self): raise TypeError("Secret cannot be pickled")
```

The call `reveal()` is easy to find with a search. The comparison uses `hmac.compare_digest`, so the time does not depend on the position of the first wrong byte. The class blocks `pickle`, so nobody writes the value to a cache by mistake.

### Task 8

Write `Secret` (the masked `__str__` and `__repr__`) and `load_secret` in `secretscan/secret.py`.

## 5. Short-lived credentials and workload identity

A long-lived secret is a target. It lives long, many copies exist, and nobody knows when it leaks. The better design removes the stored secret.

**Short-lived credentials.** A system issues a token that works for minutes or hours. A leaked token expires soon. A secret manager can create database users on demand and delete them after use (a dynamic secret).

**Workload identity.** The workload proves who it is with a signed token from its platform. It needs no stored password. This is OIDC federation:

1. The platform (for example a CI system or a cluster) issues a signed identity token to the job.
2. The job sends the token to the cloud provider.
3. The provider checks the signature and the claims against a trust rule that you configured.
4. The provider returns a short-lived access token.

GitHub documents this for Actions. You do not store cloud credentials as GitHub secrets. The cloud access token is valid only for the job. The identity token has claims. The `sub` claim names the origin, for example `repo:octo-org/octo-repo:environment:prod`. The cloud role trust rule compares the claims, such as `sub`, `repository`, and `ref`.

Rules for the trust rule:

- Match `sub` as narrowly as possible. A rule for a whole organization lets any repository in it use the role.
- Use one role per purpose, with the least privilege.
- On GitHub Actions, the job needs the permission `id-token: write` to request the identity token.

The same idea exists in other places: cloud instance roles, Kubernetes service account tokens with an audience, and SPIFFE identities. These are not covered in detail here.

The OWASP cheat sheet says the same: keep application runtime secrets out of pipelines where possible, use short-lived federated identity instead of stored keys, and limit pipeline credentials to the job that needs them.

## 6. Rotation and envelope encryption

### Rotation

Rotation replaces a secret with a new one. It limits the time that a leaked secret is useful. It also proves that you can replace the secret in an emergency.

The OWASP cheat sheet says to time rotation by risk and not only by the calendar. Rotate at once when you suspect a compromise.

A safe rotation has overlap:

1. Create the new secret. Do not remove the old one.
2. Deploy the consumers so that they use the new secret.
3. Check from the logs that no consumer uses the old secret.
4. Revoke the old secret.

Systems that accept two keys at once, with a key id, make this easy. A signing system can sign with the new key and verify with both.

### Envelope encryption

Encrypting a lot of data with one master key is slow and risky. Envelope encryption uses two levels of keys:

- A data encryption key (DEK) encrypts the data. A new DEK can be made for each object.
- A key encryption key (KEK) encrypts the DEK. The KEK stays in a key management service (KMS) or in a hardware security module (HSM).

You store the encrypted DEK next to the encrypted data. To read the data, you ask the KMS to decrypt the DEK, then you decrypt the data. Rotating the KEK needs a re-wrap of the small DEKs only, not a re-encryption of all data. Access to the KMS is logged.

## 7. Finding secrets: patterns, entropy, and allowlists

A scanner reads text and reports suspicious values. Two methods work together.

**Patterns.** Many secrets have a fixed shape. An AWS access key id starts with `AKIA` or `ASIA` and has 20 characters. A private key file starts with `-----BEGIN ... PRIVATE KEY-----`. Patterns have few false positives.

```python
Rule("aws-access-key-id", "AWS access key id", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"))
```

**Entropy.** Random secrets use many different characters. The Shannon entropy measures this in bits per character:

H = -sum(p * log2(p)), where p is the share of each character in the text.

```python
def shannon_entropy(text):
    if not text:
        return 0.0
    total = len(text)
    return -sum((n / total) * math.log2(n / total) for n in Counter(text).values())
```

The text `aaaa` has entropy 0. The text `abab` has 1 bit. The 16 hexadecimal digits `0123456789abcdef` have 4 bits. A random 40-character string from a 64-character alphabet has close to 5 bits.

The entropy method finds secrets that have no known shape. It also finds many harmless values. The solution uses these rules to cut false positives:

- A token has at least 20 characters from the set `A-Za-z0-9+/=_-`.
- The token mixes letters and digits. A long class name such as `SomeVeryLongDescriptiveClassName` has high entropy but no digit.
- A Git hash has about 3.7 bits per character. The default threshold of 4.0 skips it.
- A value that holds `example`, `changeme`, or `placeholder`, or that starts with `$`, `<`, `{`, or `%`, is a placeholder.

The trade-off is real. A low threshold gives noise, and people stop reading the report. A high threshold misses secrets. A password that a human chose has low entropy. Patterns and the "assigned to a name" rule find it.

**The report never shows the full secret.** The scanner prints the rule id, the line number, the first two characters, and the length. A report is a document that people share. It must not become a new leak.

### The allowlist

Each team has known false positives, for example test data. An allowlist file records them. It must be in version control and under review. The format of this module:

```text
# One rule per line. Prefixes: path:<glob>  rule:<rule-id>  text:<substring>
path:test_*.py
```

A line `secretscan:ignore` in a comment skips one line. Use it rarely. Prefer a narrow rule over a broad one. A rule such as `path:*` turns the scanner off.

### Exit codes

A scanner in CI must fail the build. The module uses these exit codes:

| Code | Meaning |
|---|---|
| 0 | No findings |
| 1 | At least one finding |
| 2 | Usage error, for example a bad allowlist |

### Push protection and platform scanning

Scan before the commit lands, not only after. Use both:

- **A pre-commit hook** that runs the scanner on the staged files.
- **Push protection** on the Git host. On GitHub, it blocks a push that holds a detected secret. It covers provider tokens, private keys, connection strings, and custom patterns that you add. The developer removes the secret and pushes again. Repository-level protection lets a person with write access bypass the block and give a reason. The reasons are "used in tests", "false positive", and "I'll fix it later". Each bypass goes to the audit log and sends e-mail to the administrators.
- **Secret scanning** on the host. GitHub scans the full Git history of all branches. It also scans issues, pull requests, discussions, and wikis. It rescans when new secret types appear. For partner providers, the provider can revoke the token. Validity checks show whether a secret is still active.

### Fixtures in your own tests

A test needs secret-like strings. A string in the exact format of a real token in your repository causes alerts and may block a push. Use one of these methods:

1. Use the example values that the provider documents, for example the AWS example key id.
2. Build the string at run time from parts, as this module does:

```python
def aws_key():
    return "AKIA" + "IOSFODNN7" + "EXAMPLE"

def github_token():
    return "ghp_" + "a1B2c3D4" * 4 + "e5F6"
```

The scanner finds neither function body as a secret, because the parts alone do not match a pattern.

## 8. Tasks 1 to 5: the scanner

Edit the files in `project/secretscan/`.

1. `entropy.py`: write `shannon_entropy(text)`.
2. `scanner.py`: write the pattern part of `scan_text`. Report each rule match with the path, the line number, and the rule id. Skip placeholders for `generic-assignment`. Skip lines that hold `secretscan:ignore`. Do not print the full secret.
3. `scanner.py`: add the entropy part of `scan_text`. Do not report a token that a rule already covers.
4. `scanner.py`: write `parse_allowlist` and `Allowlist.allows`.
5. `scanner.py`: write `scan_paths`. Use the given `iter_files` and `read_text_file`. They skip `.git`, binary files, links, and files of more than 1 MiB.

The tests check the line numbers, the sorted file order, the skipped files, and the exit codes of the command line.

## 9. What to do after a leak

The OWASP cheat sheet and the GitHub documentation agree on the order. Revoke first. Then clean.

1. **Revoke or disable the secret now.** Do not wait for the investigation. Rotate it so that services still work with the new value.
2. **Find the exposure.** Where did the secret go: a public repository, a log service, a chat, an image in a registry? Who and what could read it, and for how long?
3. **Check the audit logs** of the system that the secret protects. Look for use from unknown places, from the time of the leak to the revocation.
4. **Remove the secret from the place of the leak.** Delete the log lines, the image tag, the message.
5. **Git history.** Removing a secret from Git history is slow and often not needed after the secret is revoked. Copies and forks may exist. A revoked secret has no value. Rewrite history only for a good reason, for example to remove personal data.
6. **Fix the cause.** Add a scanner rule, add push protection, change the process that led to the mistake.
7. **Write down what happened,** with times. Learn from it without blame.

A common wrong order is "remove the commit, then think". The secret is already copied. Revoke first.

## 10. Redacting logs

Logs go to many systems and many readers. They live a long time. A secret in a log (CWE-532) leaks to all of them. The first defense is not to log it: do not log request headers, request bodies, or full connection strings. The second defense is redaction, because mistakes happen.

Redact in the logging pipeline. A `logging.Filter` that changes the record works. Attach the filter to the handler, not to a logger. A filter on a logger does not run for records from child loggers.

```python
class RedactingFilter(logging.Filter):
    def filter(self, record):
        record.msg = redact_text(record.getMessage())
        record.args = ()
        if record.exc_info:
            record.exc_text = redact_text("".join(traceback.format_exception(*record.exc_info)).rstrip("\n"))
        return True

handler.addFilter(RedactingFilter())
```

Three facts matter here:

- `record.getMessage()` applies the `%` arguments. The filter sees the final text, including the values.
- The filter clears `record.args`. Then no later step can apply the arguments again.
- The formatter writes `record.exc_text` when it is set. The filter sets it to the redacted trace. A secret in an exception message does not reach the log.

`redact_text` uses two kinds of rules. The rules of the scanner replace known token shapes. A second pattern replaces the value after a name such as `password`, `token`, or `api_key`, in the forms `name=value`, `name: value`, and `"name": "value"`. It keeps the name and the separator.

```python
LOG_VALUE = re.compile(
    r"""(?i)\b(password|passwd|pwd|secret|api[_-]?key|access[_-]?key|token|authorization)\b(["']?\s*[=:]\s*["']?)([^\s,;&"'}]+)"""
)
text = LOG_VALUE.sub(lambda m: m.group(1) + m.group(2) + "[REDACTED]", text)
```

Redaction cannot find a secret that has no known shape and no name next to it. It is a safety net. It does not replace the habit of not logging secrets.

### Tasks 6 and 7

6. `redact.py`: write `redact_text`. A repeated call must give the same result.
7. `redact.py`: write `RedactingFilter.filter`.

## 11. Putting it in a pipeline

| Stage | Control |
|---|---|
| Editor and commit | A pre-commit hook that runs `python3 -m secretscan` on changed files |
| Push | Push protection on the Git host |
| Pull request and CI | The scanner with the allowlist. The build fails on exit code 1. |
| Main branch | Scheduled full-history scanning by the Git host |
| Runtime | Workload identity, a secret manager, redaction in logs |
| Incident | The runbook of section 9 |

## Project tasks

1. `entropy.py`: Shannon entropy.
2. `scanner.py`: pattern findings with line numbers and a masked preview.
3. `scanner.py`: entropy findings with the false-positive rules.
4. `scanner.py`: allowlist parsing and matching.
5. `scanner.py`: `scan_paths`.
6. `redact.py`: `redact_text`.
7. `redact.py`: `RedactingFilter`.
8. `secret.py`: `Secret` and `load_secret`.

## Run the tests

```sh
cd solution
make test      # expected last line: 50 passed, 0 failed
make scan      # expected last line: 0 finding(s)
make clean
```

In `project`, the starter prints `10 passed, 40 failed`. The exit code is not 0 when a test fails. The script `tools/run_tests.py` runs `unittest` and prints the line `N passed, M failed`.

## Common mistakes

- You remove the commit but do not revoke the secret.
- You put a real-looking token in a test. The Git host blocks the push or sends an alert.
- You attach the redaction filter to one logger instead of to the handler.
- You allowlist a whole folder to silence the scanner.
- You compare secrets with `==`. Use `hmac.compare_digest`.
- You print the full secret in the scanner report.
- You keep one static cloud key in CI for years. Use workload identity.

## Going further

- Add a rule for JSON Web Tokens (three Base64URL parts that start with `eyJ`) and test it with a string that you build from parts.
- Add a `--baseline` file that stores the findings of today. The scanner then reports only new findings.
- Write a pre-commit hook script that scans `git diff --cached --name-only`.
- Add a `rotate` function that holds two keys with key ids, signs with the new key, and verifies with both.

## Verification status

- `make test` in `solution/` with Python 3.13.5: `50 passed, 0 failed`.
- `make test` in `project/` with Python 3.13.5: `10 passed, 40 failed`.
- `diff -r solution/tests project/tests`: no difference.
- `python3 -I tools/run_tests.py` on a copy of `solution/` in the `python:3.15-slim` image (Python 3.15.3): `50 passed, 0 failed`.
- `python3 -m secretscan --allowlist .secretscan-allow secretscan tests` in `solution/`: `0 finding(s)`, exit code 0.
- Push protection and secret scanning on a Git host: NOT RUN: needs a hosted repository. The section reports the documentation only.
- OIDC federation with a cloud provider: NOT RUN: needs a cloud account. The section reports the documentation only.

## Sources

- https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html : centralize, rotate, least privilege, dynamic secrets, CI/CD without stored keys, auditing, and the order "revoke, rotate, clean". (checked 2026-12-16)
- https://docs.github.com/en/code-security/secret-scanning/introduction/about-push-protection : push protection blocks a push, the covered secret types, the bypass reasons, the audit log, and the e-mail alerts. (checked 2026-12-16)
- https://docs.github.com/en/code-security/secret-scanning/introduction/about-secret-scanning : history scanning of all branches, rescans, partner program, validity checks, and "rotate first; history removal is often not needed". (checked 2026-12-16)
- https://docs.github.com/en/actions/concepts/security/openid-connect : workflows get short-lived cloud tokens through OIDC with no stored cloud secret; the `sub` claim and the trust rule. (checked 2026-12-16)
- https://docs.npmjs.com/generating-provenance-statements : a GitHub Actions job needs the permission `id-token: write` to request an identity token. (checked 2026-12-16)
- Not confirmed (author's knowledge, not re-read): the CWE ids and OWASP category names in the standards map, the format of the AWS access key id, the Git hash entropy value, the details of KEK and DEK designs, `--mount=type=secret` in Docker builds, SPIFFE, the behavior of `logging` filters on child loggers.

Content without a source is the author's own design.
