# Course spec: software security (NEW folder `security/`)

Read `WAVE-2026-12.md` first (section 5, rules 5 and 6 are important here), then `STANDARD.md` and `README-WRITER.md`.

Audience: general software developers. Each module is sold alone. The content is defensive: the learner finds a weakness in a small
local lab program and fixes it. The tests check the defense. Put the notice "This lab is for authorized, local use only." at the top
of each module that ships a vulnerable program.

The base of the course is the current industry standards. Check each one on its official page and use the newest final edition:
OWASP Top 10:2025, OWASP Application Security Verification Standard (ASVS) 5.0, OWASP API Security Top 10 (2023), OWASP Cheat Sheet
Series, the CWE Top 25 (newest year), NIST SP 800-218 (SSDF), NIST SP 800-63-4 (digital identity), NIST SP 800-190 (containers),
NIST SP 800-207 (zero trust), NIST SP 800-61 Rev. 3, CVSS 4.0 (FIRST), SLSA, the OpenSSF guides, the CIS Benchmarks, the CISA
guidance on memory safety and "Secure by Design", MITRE ATT&CK. Map every module to the standard items that it covers: add a table
"Standards map" (item id, item name, where the module covers it) as a theory section.

Code: Python standard library only, except where the module names another language. `http.server`, `sqlite3`, `hashlib`, `hmac`,
`secrets` are permitted. Tests: `make test`, offline, `127.0.0.1`, port 0, no root.

Folder layout: `security/<part>/<module>/` (like the `clang` course).

## 00-foundations

01-threat-modeling-and-standards: assets, trust boundaries, data flow diagrams, STRIDE, the four questions of the Threat Modeling
   Manifesto, risk rating, CVE / CWE / CVSS 4.0 / EPSS / the CISA KEV catalog, an overview of the standards above and when to use
   each, secure development lifecycle (NIST SSDF, OWASP SAMM).
   Project: a CVSS 4.0 vector tool: parse and validate a vector string, list the metrics, reject wrong vectors; plus a threat list
   checker that makes sure each data flow in a JSON model has a STRIDE entry. No score computation.

## 01-web-security (OWASP Top 10:2025 order is not required; cover all ten categories across the part)

01-broken-access-control: A01:2025. Authorization models, insecure direct object references, missing function-level checks, CSRF and
   the `SameSite` cookie attribute, SSRF (part of A01 in 2025), path traversal, deny by default, tests for access control.
   Project: fix a small notes API (`http.server` + `sqlite3`): object-level checks, role checks, a CSRF token, an SSRF-safe URL fetch
   (allowlist and resolved-address check).
02-security-misconfiguration: A02:2025. Secure defaults, security headers (Content-Security-Policy, HSTS, `X-Content-Type-Options`,
   `Referrer-Policy`, `Permissions-Policy`, frame controls), cookie attributes, CORS, error pages, debug modes, directory listings.
   Project: a header and cookie auditor for HTTP responses plus the hardening of a sample server so that the auditor passes.
03-injection: A05:2025. SQL injection and parameterized queries, OS command injection, cross-site scripting (context-aware output
   encoding, CSP, Trusted Types), template injection, header and log injection, the "data versus code" rule.
   Project: fix a search page and a report tool: parameterized SQL, `subprocess` with an argument list, an HTML escaping function for
   element and attribute context.
04-authentication-and-sessions: A07:2025. NIST SP 800-63B-4 password rules, password storage (the OWASP Password Storage Cheat Sheet:
   Argon2id, scrypt, PBKDF2 parameters), multi-factor authentication, passkeys (WebAuthn Level 3) in overview, session identifiers,
   session fixation, logout, rate limits, OAuth 2.0 Security Best Current Practice (RFC 9700), the state of OAuth 2.1, OpenID Connect.
   Project: a login service with `hashlib.scrypt` (parameters from the cheat sheet), constant-time compare, session rotation, lockout
   with backoff, and a TOTP check (RFC 6238) written by the learner.
05-cryptographic-failures: A04:2025. What to use today: AEAD (AES-GCM, ChaCha20-Poly1305), hashes, HMAC, key derivation (HKDF),
   random numbers, key management and rotation, envelope encryption, TLS configuration (the Mozilla guidelines), common mistakes
   (ECB, nonce reuse, home-made crypto, weak hashes), post-quantum standards (FIPS 203, 204, 205) and "harvest now, decrypt later".
   Project (standard library has no AEAD): signed tokens with HMAC-SHA-256, key ids and rotation, expiry, constant-time checks;
   HKDF (RFC 5869) by hand with the RFC test vectors; a detector for weak choices in a config file.
06-software-supply-chain: A03:2025. Dependency risk, lockfiles and hashes, pinning, typosquatting and dependency confusion,
   install scripts, recent registry incidents (cite the official incident reports), SBOM (CycloneDX, SPDX), vulnerability scanning,
   VEX, SLSA levels, signatures (Sigstore), OpenSSF Scorecard, release cooldowns.
   Project: a lockfile auditor (`requirements.txt` with hashes and `package-lock.json`): unpinned entries, missing hashes, names close to
   popular packages (edit distance), and a CycloneDX JSON SBOM check against a deny list.
07-design-integrity-logging-errors: A06:2025 Insecure Design, A08:2025 Software or Data Integrity Failures, A09:2025 Security
   Logging and Alerting Failures, A10:2025 Mishandling of Exceptional Conditions. Abuse cases, limits, fail closed, unsafe
   deserialization, signed updates, what to log (the OWASP Logging Cheat Sheet), log injection, secrets in logs, error handling.
   Project: fix an order service: fail-closed error handling, a safe deserializer (JSON with a schema check in place of `pickle`),
   structured security logs with redaction, and an integrity check for an update file (HMAC).
08-api-security: the OWASP API Security Top 10 (2023): broken object level authorization, broken authentication, broken object
   property level authorization, unrestricted resource consumption, and the other six. JWT pitfalls (RFC 8725), rate limits, pagination
   limits, mass assignment, API inventory.
   Project: fix a JSON API: property allowlists, a token bucket rate limit, pagination caps, and a strict JWT (HS256) validator
   written by the learner (algorithm allowlist, `exp`, `aud`, `iss`).

## 02-language-security

01-memory-safety: language C, local gcc 14.2 with `-std=c23`. Spatial and temporal memory errors, integer overflow, the CWE Top 25
   entries for memory, sanitizers (ASan, UBSan), hardening flags (the OpenSSF Compiler Options Hardening Guide), `_FORTIFY_SOURCE`,
   stack protector, PIE, RELRO, CET, memory-safe languages (the CISA / NSA guidance), bounds-safe interfaces.
   Project: fix 5 functions in a small C library (bounds, use after free, integer overflow before allocation, format string,
   unterminated string). `make test` builds with `-fsanitize=address,undefined` and runs a test driver.
02-input-handling: language Python. Validation versus sanitization, allowlists, canonicalization, path traversal, Unicode problems
   (normalization, confusables), regular expression denial of service, XML external entities, unsafe deserialization (`pickle`, YAML
   loaders), archive extraction (the `tarfile` filters), size limits.
   Project: a safe upload handler: file name rules, safe join, safe archive extraction with limits, a linear-time validator in place
   of a slow regular expression.
03-secure-python: `subprocess` and the shell, `eval` / `exec`, temporary files, `secrets` versus `random`, timing-safe compare,
   SQL parameters, the `sys.audit` hooks in overview, dependency and virtual environment hygiene, static analysis (Bandit, Ruff
   security rules, CodeQL), the Python security documentation.
   Project: a mini static checker with `ast` that reports 6 risky patterns, plus fixes for a sample program so that the checker is clean.
04-secure-javascript-typescript: language JavaScript on Node.js (local node 24; test with `node --test`, no npm packages).
   Prototype pollution, `eval` and `Function`, DOM cross-site scripting and Trusted Types, `innerHTML`, npm supply chain habits
   (`npm ci`, `--ignore-scripts`, provenance), the Node.js permission model, regular expression denial of service, secrets in bundles.
   Project: a safe deep-merge, a safe HTML template tag function, and a path guard; the tests include pollution attempts.
05-secure-go-and-rust: project language Go (local go 1.24.4; also run it in `golang:1.27`). Go: data races and the race detector,
   `crypto/rand`, `html/template`, `os.Root`, integer conversions, `unsafe`, `govulncheck`. Rust: what `unsafe` permits, integer overflow
   rules, `cargo audit` / `cargo deny`, the RustSec database; a reading section, no Rust code to build.
   Project: fix a small Go file service: a path traversal (`os.Root` or a checked join), a data race, a weak token generator.
   `make test` runs `go test -race ./...` and prints the `N passed, M failed` line from a small wrapper script.
06-secrets-management: where secrets leak (source, logs, images, CI output, command lines), environment variables versus files versus
   a secret manager, short-lived credentials and workload identity (OIDC federation), rotation, envelope encryption, secret scanning
   and push protection, what to do after a leak (the OWASP Secrets Management Cheat Sheet).
   Project: a secret scanner (patterns plus Shannon entropy, an allowlist file, line numbers, exit code) and a log redaction filter.
   Read `WAVE-2026-12.md` section 5 rule 5 before you write fixtures.

## 03-os-security

01-linux-permissions: users and groups, discretionary access control, the mode bits, `umask`, setuid / setgid / sticky, ACLs, file
   capabilities, `sudo` rules, least privilege, world-writable paths, `/tmp` races.
   Project: `permaudit.py`: walk a tree and report world-writable files, setuid files, private keys with wide modes, and unsafe
   `umask` results. The tests build the tree in a temporary folder.
02-process-isolation: namespaces, cgroups v2, capabilities, seccomp, `no_new_privs`, Landlock, mandatory access control (SELinux,
   AppArmor) in overview, how containers combine these.
   Project: (a) a C helper that sets `PR_SET_NO_NEW_PRIVS` and drops the capability bounding set where permitted, then runs a command;
   the test reads `/proc/self/status`; (b) a checker for an OCI seccomp profile (JSON): default action, dangerous system calls allowed.
   Everything must work with no root. If a kernel feature is absent, the test reports a skip, not a fail.
03-host-hardening: the CIS Benchmarks and DISA STIGs as baselines, OpenSSH server settings (read the current OpenSSH release notes:
   defaults and post-quantum key exchange), `sysctl` network and kernel settings, systemd unit sandbox directives
   (`systemd-analyze security`), automatic updates, disk encryption, Secure Boot in overview, audit rules.
   Project: an auditor for three fixture files (`sshd_config`, a `sysctl` dump, a systemd unit): rules with ids, severity, and a
   JSON report; then harden the fixtures so that the auditor passes.
04-container-and-kubernetes-security: image hygiene (minimal base, non-root, pinned digests, no secrets in layers), rootless mode,
   NIST SP 800-190, the CIS Docker and Kubernetes Benchmarks, the Kubernetes Pod Security Standards (privileged, baseline, restricted),
   the NSA / CISA Kubernetes Hardening Guide, network policies, admission control, image scan and signature.
   Project: a policy checker for a `Dockerfile` and for Pod manifests against the "restricted" Pod Security Standard. PyYAML is
   permitted here (pin it in `requirements.txt`; the local version is 6.0.3).
05-windows-and-macos-security: reading-heavy. Windows: tokens and integrity levels, User Account Control, Defender and attack surface
   reduction rules, App Control for Business, BitLocker, the Microsoft security baselines. macOS: System Integrity Protection,
   Gatekeeper and notarization, TCC, FileVault, the macOS Security Compliance Project. Device management baselines in overview.
   Project: a baseline diff tool: compare an exported settings file (JSON) with a baseline file, with severity and a report.
06-detection-and-response: what to log on a host (`journald`, `auditd`), runtime detection with eBPF in overview, MITRE ATT&CK as a
   map, indicators versus behavior, log integrity, time sync, incident response phases (NIST SP 800-61 Rev. 3), evidence handling.
   Project: a detector for fixture auth and audit logs: brute force, a new sudo user, a login at an unusual hour, a cleared log; each
   finding has an ATT&CK technique id in the report.

Split: `sec-a` = 00-foundations/01 and 01-web-security/01 to 02; `sec-b` = 01-web-security/03 to 05; `sec-c` = 01-web-security/06
to 08; `sec-d` = 02-language-security/01 to 03; `sec-e` = 02-language-security/04 to 06; `sec-f` = 03-os-security/01 to 03;
`sec-g` = 03-os-security/04 to 06.
