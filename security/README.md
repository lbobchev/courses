# Security for Developers: Learn-by-Doing Course

A project-based security course for developers. It covers threat modeling, web application security, programming language security, and operating system security, based on the latest OWASP and other industry standards.

In most modules you get a small program with planted weaknesses and attack tests. You fix each weakness until the attack tests and the normal-use tests both pass. Other modules build a defensive tool.

All attack tests run only against the lab programs that the module ships.

Tested with: Python 3.13.5 and Python 3.15.3 (standard library only); GCC 14.2 and GCC 15.3 with `-std=c23`; Node.js 24.17 and 26.15; Go 1.24.4 and Go 1.27.5; PyYAML 6.0.3 for the container module; Linux 6.18.

## What you need

- Experience in one programming language. Most modules use Python; the language parts also use C, JavaScript, and Go.
- Python 3.13 or newer and GNU Make. Some modules need GCC (memory safety, process isolation), Node.js 24 (module 04 of part 3), or Go 1.24 (module 05 of part 3).
- No root access is needed. A module skips a check that the kernel or the container does not allow, and prints a skip note.

## How each module works

```
module-name/
├── README.md      # Theory, tasks, tests, common mistakes, sources
├── project/       # Starter code with TODO(n) tasks; it builds, its tests fail
└── solution/      # Complete reference code; all tests pass
```

1. Read the `README.md` of the module.
2. Open `project/` and finish the `TODO(n)` tasks one by one.
3. Run `make test` in `project/`. The last result line is `N passed, M failed`.
4. Compare with `solution/` when you are stuck, or to check your work.

Reading modules (the number 00 in some courses) have no `project/` and no `solution/`. You can buy and use each module alone.

## Part 0: Foundations (1 module)

| Module | Level | Time | What you build |
|--------|-------|------|----------------|
| [Threat Modeling and Security Standards: STRIDE, CVSS 4.0, OWASP, NIST](00-foundations/01-threat-modeling-and-standards/) | Beginner | 4-5 hours | `cvss4.py`, which validates a CVSS 4.0 vector string, and `threatcheck.py`, which checks a threat model for all six STRIDE categories. |

## Part 1: Web security (8 modules)

| Module | Level | Time | What you build |
|--------|-------|------|----------------|
| [Broken Access Control: Authorization, CSRF, SSRF, and Path Traversal](01-web-security/01-broken-access-control/) | Intermediate | 5-6 hours | A fix for seven weak functions in a notes service: ownership, roles, CSRF, cookies, file paths, and server-side requests. |
| [Security Misconfiguration: Secure Defaults, Headers, Cookies, CORS, and Errors](01-web-security/02-security-misconfiguration/) | Intermediate | 4-5 hours | `auditor.py`, which reports weak settings in an HTTP response, and a sample server that you harden until the auditor finds nothing. |
| [Injection: SQL, OS Commands, XSS, Templates, Headers, and Logs (OWASP A05:2025)](01-web-security/03-injection/) | Intermediate | 4-6 hours | Nine fixes for SQL, OS command, XSS, template, header, and log injection in a notes library. |
| [Authentication and Sessions: Passwords, MFA, Sessions, and OAuth (OWASP A07:2025)](01-web-security/04-authentication-and-sessions/) | Intermediate | 5-7 hours | The core of a login service: password storage, a password policy, MFA, sessions, and OAuth checks. |
| [Cryptographic Failures: What to Use Today, and How to Use It (OWASP A04:2025)](01-web-security/05-cryptographic-failures/) | Intermediate | 5-7 hours | A signed token library, HKDF built from scratch, a configuration auditor with ten rules, and a safe TLS client context. |
| [Software Supply Chain Security: Lockfiles, SBOMs, and Trusted Builds](01-web-security/06-software-supply-chain/) | Intermediate | 4-5 hours | `audit.py`, which checks lockfiles and an SBOM for unpinned entries, typosquats, and install-time code. |
| [Insecure Design, Integrity, Logging, and Error Handling](01-web-security/07-design-integrity-logging-errors/) | Intermediate | 5-6 hours | Five fixes in an order service, including a safe JSON decoder in place of a `pickle` decoder. |
| [API Security: The OWASP API Top 10, Safe JWTs, and Rate Limits](01-web-security/08-api-security/) | Intermediate | 5-6 hours | Six fixes for a JSON API: a strict JWT validator, a token bucket, paging limits, and object-level and function-level checks. |

## Part 2: Language security (6 modules)

| Module | Level | Time | What you build |
|--------|-------|------|----------------|
| [Memory Safety in C: Find, Test, and Fix the Five Classic Weaknesses](02-language-security/01-memory-safety/) | Intermediate | 4-6 hours | Five fixes for the classic memory weaknesses in a C library, tested under ASan and UBSan, and hardened build flags. |
| [Input Handling in Python: Validate, Join Paths, Extract Archives, Parse Safely](02-language-security/02-input-handling/) | Intermediate | 4-6 hours | `safeupload`, a library with eight checks: file names, paths, size limits, archives, XML, JSON, and user names. |
| [Secure Python: Safe Processes, Safe Data, Random Secrets, and Static Checks](02-language-security/03-secure-python/) | Intermediate | 4-6 hours | `pychecker`, a static checker with six rules, and a fixed sample program. |
| [Secure JavaScript on Node.js: Prototype Pollution, DOM XSS, Paths, and npm Habits](02-language-security/04-secure-javascript-typescript/) | Intermediate | 5-6 hours | Five fixed helpers: deep merge, HTML template tag, link filter, path guard, and label check. |
| [Secure Go and Rust: Races, Paths, Tokens, Integers, and `unsafe`](02-language-security/05-secure-go-and-rust/) | Intermediate | 5-6 hours | Five fixes in a Go file service library: path traversal, a data race, tokens, integers, and `unsafe`. |
| [Secrets Management: Find Leaks, Redact Logs, and Handle Secrets in Python](02-language-security/06-secrets-management/) | Intermediate | 5-6 hours | `secretscan`, a secret scanner, a log redaction filter, and safe secret handling in Python. |

## Part 3: OS security (6 modules)

| Module | Level | Time | What you build |
|--------|-------|------|----------------|
| [Linux permissions and least privilege: mode bits, umask, setuid, ACLs, capabilities and sudo](03-os-security/01-linux-permissions/) | Intermediate | 4-6 hours | `permaudit.py`, a permission auditor for a directory tree. |
| [Process isolation on Linux: capabilities, namespaces, cgroups, seccomp and Landlock](03-os-security/02-process-isolation/) | Advanced | 6-8 hours | `sandbox`, a C helper that applies restrictions to a command, and `isolation.py`, which checks capabilities and seccomp profiles. |
| [Linux host hardening: CIS and STIG baselines, OpenSSH, sysctl, systemd sandboxing and audit](03-os-security/03-host-hardening/) | Intermediate | 5-7 hours | `hardaudit.py`, an auditor for an OpenSSH server file, kernel settings, and a systemd unit. |
| [Container and Kubernetes security: image hygiene, Pod Security Standards and a policy checker](03-os-security/04-container-and-kubernetes-security/) | Intermediate | 5-7 hours | `policycheck`, a tool that checks a `Dockerfile` and Kubernetes Pods against the Pod Security Standards. |
| [Windows and macOS security: built-in protections and a baseline diff tool](03-os-security/05-windows-and-macos-security/) | Intermediate | 4-6 hours | `baselinediff`, a tool that compares a settings baseline with the export of one device. |
| [Detection and response on a host: logs, MITRE ATT&CK and a log detector](03-os-security/06-detection-and-response/) | Intermediate | 5-7 hours | `logwatch`, a log detector with four detectors and MITRE ATT&CK technique ids. |

## Course layout

```
security/
├── 00-foundations/01-threat-modeling-and-standards/
├── 01-web-security/01-broken-access-control/
├── 01-web-security/02-security-misconfiguration/
├── 01-web-security/03-injection/
├── 01-web-security/04-authentication-and-sessions/
├── 01-web-security/05-cryptographic-failures/
├── 01-web-security/06-software-supply-chain/
├── 01-web-security/07-design-integrity-logging-errors/
├── 01-web-security/08-api-security/
├── 02-language-security/01-memory-safety/
├── 02-language-security/02-input-handling/
├── 02-language-security/03-secure-python/
├── 02-language-security/04-secure-javascript-typescript/
├── 02-language-security/05-secure-go-and-rust/
├── 02-language-security/06-secrets-management/
├── 03-os-security/01-linux-permissions/
├── 03-os-security/02-process-isolation/
├── 03-os-security/03-host-hardening/
├── 03-os-security/04-container-and-kubernetes-security/
├── 03-os-security/05-windows-and-macos-security/
├── 03-os-security/06-detection-and-response/
├── README.md      # This catalog
└── STATUS.md      # State, checks not run, open points
```

## Standards and sources

- OWASP Top 10:2025 and OWASP ASVS 5.0.0 (ASVS 5.0 in some modules).
- OWASP API Security Top 10 2023 and the OWASP Cheat Sheet Series.
- CWE Top 25 (2026 edition in the foundations module; see `STATUS.md`) and CVSS 4.0.
- NIST SP 800-218 (SSDF) version 1.1, NIST SP 800-63B-4, NIST SP 800-190, and NIST SP 800-61 Rev. 3 (April 2025).
- SLSA v1.2 and CycloneDX 1.7 (the module text says 1.4 to 1.7).
- RFC 9700 (OAuth 2.0 security) and RFC 8725 (JWT best practices).
- Kubernetes Pod Security Standards (Kubernetes v1.38 documentation) and CIS Docker Benchmark v1.9.1.
- OpenSSH 10.6p2 notes, systemd 257, MITRE ATT&CK, and the Windows 11 and Apple platform security guides.

Each module lists its sources in its own `Sources` section, with the date of the check.

## Lab rules

The labs are defensive and local. Each module with a vulnerable program has the notice "This lab is for authorized, local use only." at the top of its `README.md`. Attack tests run only against the lab programs that the module ships, on `127.0.0.1`. Do not use the techniques against a system that you do not own.

## Course status

`STATUS.md` lists the state of every module, the checks that were not run, and the open points.
