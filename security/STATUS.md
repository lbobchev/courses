# Security course status

Target: OWASP Top 10:2025, OWASP ASVS 5.0.0, and current NIST and CIS guidance, for web, language, and OS security. Test command in each folder: `make test`.
Date of this status: 2026-12-16. The main session ran a full sweep on the host: 21 code modules, 965 checks that passed in the `solution/` folders, and 0 modules with problems.
In each module, the starter builds and its tests fail, as designed. The test folders of `project/` and `solution/` are the same.

## Modules

Done = `README.md`, `project/`, and `solution/` are present, the solution passes all tests, and the starter fails its tests.

| Module | State | solution make test | starter make test | Python 3.15 |
|--------|-------|--------------------|-------------------|-------------|
| 00-foundations/01-threat-modeling-and-standards | Done | 62 passed, 0 failed | 6 passed, 56 failed (exit 2, expected) | pass, 62 passed, 0 failed |
| 01-web-security/01-broken-access-control | Done | 58 passed, 0 failed | 20 passed, 38 failed (exit 2, expected) | pass, 58 passed, 0 failed |
| 01-web-security/02-security-misconfiguration | Done | 67 passed, 0 failed | 25 passed, 42 failed (exit 2, expected) | pass, 67 passed, 0 failed |
| 01-web-security/03-injection | Done | 26 passed, 0 failed | 7 passed, 19 failed (exit 2, expected) | pass, 26 passed, 0 failed |
| 01-web-security/04-authentication-and-sessions | Done | 49 passed, 0 failed | 12 passed, 37 failed (exit 2, expected) | pass, 49 passed, 0 failed |
| 01-web-security/05-cryptographic-failures | Done | 41 passed, 0 failed | 6 passed, 35 failed (exit 2, expected) | pass, 41 passed, 0 failed |
| 01-web-security/06-software-supply-chain | Done | 44 passed, 0 failed | 12 passed, 32 failed (exit 2, expected) | pass, 44 passed, 0 failed |
| 01-web-security/07-design-integrity-logging-errors | Done | 40 passed, 0 failed | 4 passed, 36 failed (exit 2, expected) | pass, 40 passed, 0 failed |
| 01-web-security/08-api-security | Done | 57 passed, 0 failed | 16 passed, 41 failed (exit 2, expected) | pass, 57 passed, 0 failed |
| 02-language-security/01-memory-safety | Done | 18 passed, 0 failed | 5 passed, 13 failed (exit 2, expected) | n/a |
| 02-language-security/02-input-handling | Done | 52 passed, 0 failed | 8 passed, 44 failed (exit 2, expected) | pass, 52 passed, 0 failed |
| 02-language-security/03-secure-python | Done | 57 passed, 0 failed | 26 passed, 31 failed (exit 2, expected) | pass, 57 passed, 0 failed |
| 02-language-security/04-secure-javascript-typescript | Done | 31 passed, 0 failed | 10 passed, 21 failed (exit 2, expected) | n/a |
| 02-language-security/05-secure-go-and-rust | Done | 15 passed, 0 failed | 4 passed, 11 failed (exit 2, expected) | n/a |
| 02-language-security/06-secrets-management | Done | 50 passed, 0 failed | 10 passed, 40 failed (exit 2, expected) | pass, 50 passed, 0 failed |
| 03-os-security/01-linux-permissions | Done | 39 passed, 0 failed | 15 passed, 24 failed (exit 2, expected) | pass, 39 passed, 0 failed |
| 03-os-security/02-process-isolation | Done | 44 passed, 0 failed | 16 passed, 27 failed (exit 2, expected) | FAIL, 27 passed, 17 failed (see Open points) |
| 03-os-security/03-host-hardening | Done | 59 passed, 0 failed | 11 passed, 48 failed (exit 2, expected) | pass, 57 passed, 0 failed |
| 03-os-security/04-container-and-kubernetes-security | Done | 56 passed, 0 failed | 9 passed, 47 failed (exit 2, expected) | pass, 56 passed, 0 failed |
| 03-os-security/05-windows-and-macos-security | Done | 41 passed, 0 failed | 3 passed, 38 failed (exit 2, expected) | pass, 41 passed, 0 failed |
| 03-os-security/06-detection-and-response | Done | 59 passed, 0 failed | 8 passed, 51 failed (exit 2, expected) | pass, 59 passed, 0 failed |

The starter column shows the numbers of the sweep. The exit code 2 of a failing starter is expected. On Python 3.15 the sweep ran the `solution/` folders in Docker with `--network none`. "n/a" means that the sweep did not run that module on Python 3.15.

## Not run

These checks need a tool or an account that the build machine does not have. The modules mark them as NOT RUN.

- clang:
  - Module 02-language-security/01 accepts `CC=clang`; clang is not installed.
- Static analysis tools:
  - Bandit, Ruff, and CodeQL (rule ids come from the documentation pages), and `govulncheck`.
- Rust:
  - The Rust section of 02-language-security/05 is reading only; the snippets are not compiled (no `rustc`).
- Package registries and hosted services:
  - `pip install --require-hashes`, `npm ci`, `npm audit signatures`, and provenance publishing.
  - GitHub push protection and OIDC federation.
  - The README snippets in 01-web-security/05 that use the `cryptography` package (`pip install` failed behind the proxy).
- Kernel and host features:
  - Landlock calls, a real seccomp load, and cgroup writes; `sshd -t`, `auditctl`, `getfacl`, `setfacl`, and `setcap`.
- Clusters and other operating systems:
  - Docker build, rootless Docker, a Kubernetes cluster, and a ValidatingAdmissionPolicy.
  - Windows and macOS commands (`manage-bde`, `csrutil`, `spctl`, `fdesetup`) and the browser Trusted Types API.
- Live TLS:
  - 01-web-security/05 checks `SSLContext` settings only; it makes no live handshake.

## Not confirmed

The writers could not check these facts on an official page. The module READMEs mark them "not confirmed".

- 00-foundations: the CWE Top 25 2026 ranks. The 2026 list page returned 404; the READMEs of the other modules cite the 2025 list.
- 00-foundations: the ASVS chapter list and requirement ids, the A01 "SSRF merged" statement, and SSDF Rev. 1 status.
- 01-web-security/06: how the xz backdoor got access (the NVD page did not load; only the CISA alert was read).
- 01-web-security/06: the claim that most malicious releases are found within hours or days has no source.
- 01-web-security/05: NIST IR 8547 transition years, FIPS 206, and the HQC final status.
- 02-language-security: CWE pages 134, 170, 611, 1333, 377, 328, and 338 and the SEI CERT C pages were not read.
- 02-language-security: Bandit rules B301, B306, B307, and B311; `forbid(unsafe_code)`, `checkptr`, and `Element.setHTML` support.
- 03-os-security: the NSA and CISA Kubernetes Hardening Guide page returned 404 (only title and version are confirmed).
- 03-os-security/04: the section numbers 4.1 to 4.5 of NIST SP 800-190.
- 03-os-security/05: the Apple SIP page and the numeric ASR policy values.
- 03-os-security/06: the ATT&CK page for T1070.002 was empty; the relation to T1685.006 is not confirmed.
- 03-os-security/01 to 03: CIS levels, STIG CAT levels, and the NIST SP 800-53 ids.
- The CIS Benchmark documents and several OWASP Top 10:2025 category ids were not read in full.

## Open points

README length (the limit is 300 to 450 lines, from the sweep):

- `security/03-os-security/05-windows-and-macos-security`: 298 lines (under 300).

- `03-os-security/02-process-isolation` on Python 3.15 in Docker: the `python:3.15-slim` image has no C compiler, so the C helper does not build there and the sweep line shows failures (27 passed, 17 failed). On the host (gcc 14.2, Python 3.13.5) all 44 tests pass.
- CWE Top 25: the foundations module names the 2026 edition; other modules cite the 2025 list. Use the 2026 edition when the list page is reachable.
- CycloneDX: module 01-web-security/06 says versions 1.4 to 1.7; the cloud course uses 1.6 fixtures. `security/README.md` names 1.7.
- ASVS: most modules say 5.0.0; some say 5.0.
- Module 01-web-security/02 takes about 6 seconds because of the scrypt hash of the demo users.

Next steps for the owner:

1. Re-check the CWE Top 25 2026 list and make all modules cite one edition.
2. Install clang and run the memory safety module with `CC=clang`.
3. Run the container, Kubernetes, and host modules on a machine with root access and a cluster.
4. Read the OWASP Top 10:2025 category pages and the ASVS 5.0.0 chapters again, and replace every "not confirmed" id.
5. Run a style pass for Simplified Technical English.

## Tools on the build machine

- Present: gcc 14.2 (supports `-std=c23`), GNU binutils (`as`, `ld`, `objdump`, `readelf`), GNU Make 4.4, Go 1.24.4, Python 3.13.5 (with `sqlite3`, `ssl`, PyYAML 6.0.3), Node.js 24.17 and npm 11.13, bash 5.2, git 2.47, `jq` 1.7, `rg` 14, `curl` 8.14, OpenSSL 3.5.4, `ss`, Docker 29.4. `awk` is mawk 1.3.4.
- Not present: clang, cmake, gdb, valgrind, rustc and cargo, nasm, shellcheck, bats, strace, the `sqlite3` command, `yq`, `tree`, `fd`, `kubectl`, `helm`, `terraform`, `nc`, `dig`, `tshark`.
- Docker images on the machine: `golang:1.27`, `rust:1.100`, `python:3.15-slim`, `node:24-slim`, `node:26-slim`, `gcc:15`, and `python:3.13-slim` (pulled by one writer). The `python:3.15-slim` image has no `make` and no C compiler; the writers ran `python3 tests/run_tests.py` in it.
