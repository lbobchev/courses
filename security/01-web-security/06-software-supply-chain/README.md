# Software Supply Chain Security: Lockfiles, SBOMs, and Trusted Builds

> **Level:** Intermediate · **Time:** 4-5 hours · **Tested with:** Python 3.13 and 3.15 (standard library only); npm lockfile version 3; CycloneDX 1.4 to 1.7; OWASP Top 10:2025; SLSA v1.2

## What you will build

You build a command-line tool, `audit.py`, that checks the files that describe your dependencies. It reads a `requirements.txt` file with hashes and a `package-lock.json` file. It reports entries that are not pinned, have no hash, come from an unusual source, or run code at install time.

The tool also finds package names that look like popular names (typosquats). It checks a CycloneDX JSON Software Bill of Materials (SBOM) against a deny list. It applies a release cooldown. It writes a JSON report and sets an exit code, so a pipeline can stop on a bad result.

All package names in the fixtures are invented. A finding means "look at this entry". It never proves that a package is malicious.

## What you will learn

- Explain OWASP A03:2025 Software Supply Chain Failures and name the attacks that it covers.
- Pin dependencies with exact versions and content hashes, and explain what each pin protects.
- Detect typosquatting with an edit distance and a list of popular names.
- Describe how install scripts, stolen tokens, and a worm spread a malicious release.
- Read and check a CycloneDX SBOM, and explain the role of the Vulnerability Exploitability eXchange (VEX).
- Name the levels of the Supply-chain Levels for Software Artifacts (SLSA) Build track and the parts of Sigstore.
- Set a release cooldown and use trusted publishing to lower the risk.

## Before you start

Prerequisites (skills):

- You can read and write Python functions, dictionaries, and `unittest` tests.
- You know what a package manager does (`pip` or `npm`).
- You can read JSON.

Setup:

1. Install Python 3.13 or newer and `make`. No other package is needed.
2. Open a terminal in the `project` folder. The tests fail until you finish the tasks.
3. Run the tests: `make test`.
4. For the finished code, open the `solution` folder and run `make test`. All tests pass.
5. Run the tool on the fixtures: `python3 audit.py --requirements tests/fixtures/requirements-bad.txt`.

## 1. What a supply chain failure is

Your software is mostly code that other people wrote. It comes from package registries, base images, build tools, and plug-ins. An attacker who controls one of these parts controls your program. That is a supply chain attack.

OWASP Top 10:2025 lists this risk as A03:2025 Software Supply Chain Failures. The category is wider than the old "vulnerable and outdated components". It covers the whole path from the developer to production: dependencies, build systems, developer tools, and the way you ship updates.

OWASP lists these ways that you are exposed:

- You do not know the versions of your components, including nested ones (transitive dependencies).
- You use software that is out of date or no longer supported.
- You do not scan for vulnerabilities on a regular basis.
- Nobody controls changes to your build tools, repositories, and registries.
- One person can push code to production without a check.

Three sources of trust matter. You trust the code of the dependency. You trust the account of the maintainer. You trust the build that made the package. An attack goes after one of the three.

## 2. Standards map

| Item | Name | Where this module covers it |
|---|---|---|
| A03:2025 | Software Supply Chain Failures | Whole module; the auditor checks pins, hashes, sources, and the SBOM |
| A08:2025 | Software or Data Integrity Failures | Sections 4 and 9: hashes, signatures, provenance |
| CWE-1104 | Use of Unmaintained Third Party Components | Section 8 (SBOM and scanning) |
| CWE-1357 | Reliance on Insufficiently Trustworthy Component | Sections 5, 6, and 7 |
| CWE-1395 | Dependency on Vulnerable Third-Party Component | Section 8 |
| SLSA v1.2 | Build track levels 1 to 3 | Section 9 |
| CycloneDX 1.7 (ECMA-424) | SBOM and VEX format | Section 8, task 5 |
| SPDX 3.0 | SBOM format | Section 8 |
| OpenSSF Scorecard | Automatic project checks | Section 10 |

OWASP lists the CWE ids above for A03:2025. Read the full list on the category page.

## 3. Real incidents

Read the official reports. They show how the attacks work.

**Shai-Hulud worm (npm, 2025).** CISA published an alert on 2025-09-23. A self-replicating worm entered the npm registry. After it ran on a developer machine, it searched for secrets, for example GitHub personal access tokens and cloud API keys. It sent the secrets to an attacker endpoint and to a public repository. Then it used the stolen npm identity to put malicious code in other packages and publish them. CISA reported more than 500 affected packages. GitHub posted its response plan on 2025-09-22. In December 2025, GitHub described a second wave. That wave focused on build (CI) environments and published its packages with a higher version number, so they looked like normal updates.

**xz Utils backdoor (CVE-2024-3094).** CISA published an alert on 2024-03-29. Malicious code was in the releases 5.6.0 and 5.6.1 of the XZ Utils compression library. Linux distributions could ship this library. The code was inserted into the released files. The alert does not describe how the attacker got access (not confirmed here).

What the two incidents teach:

1. A package can be safe today and malicious after the next update. Control the update, not only the first install.
2. A stolen maintainer token is as strong as the maintainer. Short token lifetimes, phishing-resistant multi-factor authentication (MFA), and trusted publishing reduce the damage.
3. Install scripts run before a human reads the code. They are the common first step.
4. Self-spreading code turns one victim into many. Rotate secrets quickly after an incident.

## 4. Pinning, lockfiles, and hashes

A **version range** such as `tinyjson>=2.4` lets the resolver pick a new release on each install. If an attacker publishes a bad release, your next install gets it.

A **pin** names one exact version: `tinyjson==2.4.1`. A **lockfile** pins the whole tree, including nested dependencies. A **hash** pins the content of the file. A pin without a hash trusts the registry to keep serving the same bytes under the same version.

For Python, the `pip` hash-checking mode checks each downloaded file against hashes that you wrote in advance. It starts when you pass `--require-hashes`. It also starts when any requirement has a `--hash` option. The mode applies to the whole file. Each requirement must be pinned with `==` (or be a URL or a path), and each dependency needs a hash. A file that is only partly hashed is an error.

```text
tinyjson==2.4.1 \
    --hash=sha256:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef \
    --hash=sha256:fedcba9876543210fedcba9876543210fedcba9876543210fedcba9876543210
```

Write one `--hash` per allowed file. A package has several files (for example, one per platform). Use `sha256`. The `pip` documentation excludes weak algorithms such as `md5` and `sha1`.

For npm, the file `package-lock.json` has a `packages` map. Its keys are paths such as `node_modules/tinyjson`. Each entry has `version`, `resolved` (where the tarball comes from), and `integrity` (a Subresource Integrity string, `sha512-...`). An entry has `hasInstallScript: true` when the package defines a `preinstall`, `install`, or `postinstall` script. The value `lockfileVersion: 3` is the format for npm 9 and later.

Install from the lockfile. The command `npm ci` needs an existing lockfile. It stops with an error when the lockfile and `package.json` disagree. It never writes the lockfile. The command `npm install` can change the lockfile.

Rules for the auditor:

| Rule | Meaning |
|---|---|
| `unpinned` | The requirement is not an exact `==` pin |
| `missing-hash` | The requirement has no hash |
| `bad-hash` | A hash is not `sha256:` plus 64 hex digits |
| `direct-url` | The dependency comes from a URL |
| `missing-integrity`, `weak-integrity` | An npm entry has no integrity value, or uses `sha1` |
| `insecure-transport` | The tarball comes over plain `http` |
| `non-registry-source` | The tarball comes from a git URL or from a host other than the registry |

## 5. Names that trick you

Typosquatting uses a name that is almost the same as a popular name. The developer makes a typing error, or a tool suggests the wrong name, and the install runs attacker code. Other forms exist:

- **Dependency confusion.** A build asks for a private package name. The public registry has the same name with a higher version. The resolver prefers the public one. The defense is to configure each private name to come from the private registry only.
- **Combosquatting.** The attacker adds a word to a known name, such as a `-utils` suffix.
- **Separator tricks.** In Python, `Tiny_Json`, `tiny.json`, and `tiny-json` are the same name. The Python packaging specification says: lower-case the name, and replace each run of `.`, `-`, and `_` with one `-`.

To find lookalikes, use an **edit distance**: the number of single changes that turn one string into another. This module uses the *optimal string alignment* distance. The allowed changes are insert, delete, replace, and swap of two neighbor characters. A swap is a common typing error, so it counts as one change.

```python
def edit_distance(a, b):
    rows = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(len(a) + 1):
        rows[i][0] = i
    for j in range(len(b) + 1):
        rows[0][j] = j
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            rows[i][j] = min(rows[i - 1][j] + 1, rows[i][j - 1] + 1, rows[i - 1][j - 1] + cost)
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                rows[i][j] = min(rows[i][j], rows[i - 2][j - 2] + 1)
    return rows[len(a)][len(b)]
```

An edit distance has limits. Short names give many false matches, so the tool ignores popular names shorter than five characters. A scope or a different spelling can escape the check. Treat a lookalike finding as a reason to look at the package page, the publisher, and the download history.

You need a list of popular names as input. A registry or a ranking site can give you one. The tool reads it from a file.

## 6. Install scripts and the build step

Many package managers can run code when you install a package. npm runs lifecycle scripts such as `postinstall`. Python source distributions run build code. This code runs with your rights, on a developer machine or in CI, where secrets are near.

Ways to reduce the risk:

- Set `ignore-scripts=true` in the npm config. The npm documentation says that npm then skips the scripts in `package.json` files. Commands that run a script by name, such as `npm test`, still work.
- Run a script only for the packages that need one. Review each package that has `hasInstallScript`.
- Prefer wheels (built packages) in Python when you can. They do not run build code on install.
- Do installs in a container or a virtual machine without long-lived secrets.

The auditor reports `install-script` as a warning. A warning does not change the exit code, but it appears in the report.

## 7. Release cooldown

Most malicious releases are found within hours or days. A **release cooldown** is a rule: do not install a version that is newer than N days. Your build then skips the first days, in which most attacks are found and removed.

pnpm has this as a setting. `minimumReleaseAge` is a number of minutes. The default is 1440 minutes (one day). It applies to nested dependencies too. You list exceptions in `minimumReleaseAgeExclude`.

```yaml
minimumReleaseAge: 10080
```

The value above means seven days. For other tools, check the documentation of your version: not every package manager has such a setting. The auditor in this module checks a list of releases and their publish times. This works with any tool.

A cooldown has a cost. A security fix also waits. Use an exception list for urgent fixes. Apply the exception with a reviewer, not on your own.

## 8. SBOM, vulnerability scanning, and VEX

A **Software Bill of Materials (SBOM)** is a list of the components in your software, with versions and origins. A good SBOM lets you answer, within minutes, "do we use the affected version?" when a new advisory arrives. OWASP asks for an SBOM of direct and nested dependencies.

Two formats are common:

- **CycloneDX.** The current version is 1.7 (released 2025-10-21). It is the standard ECMA-424. It can describe software, hardware, services, and machine-learning models. It also has a section for vulnerabilities that you can use for VEX.
- **SPDX.** The current version is 3.0. It is an international standard (ISO/IEC 5962:2021 for the earlier line).

A minimal CycloneDX component looks like this:

```json
{
  "bomFormat": "CycloneDX",
  "specVersion": "1.6",
  "version": 1,
  "components": [
    {"type": "library", "name": "tinyjson", "version": "2.4.1", "purl": "pkg:pypi/tinyjson@2.4.1"}
  ]
}
```

The `purl` is a Package URL. It names the ecosystem, the package, and the version in one string. Use it as the key when you compare with a deny list or with an advisory database. Components can contain other components, so the code must walk the tree.

**Vulnerability scanning** compares the SBOM with advisory databases. Run it in CI and on a schedule, because new advisories appear after you ship.

A **Vulnerability Exploitability eXchange (VEX)** statement tells the user whether a known vulnerability in a component can be exploited in your product. For example: "affected component present, but the vulnerable function is not called". VEX cuts the noise from scanners. The CycloneDX specification supports VEX in its vulnerabilities section.

An SBOM is a statement, not a proof. Generate it from the build, not by hand, and store it with the release.

## 9. Signatures, provenance, and SLSA

A hash proves that the file did not change. It does not prove who made it. **Provenance** is signed data that says which source, which build, and which platform made an artifact.

**SLSA** (Supply-chain Levels for Software Artifacts) is a framework with levels. SLSA v1.2 is the current version. The Build track has these levels:

| Level | Name | What it gives |
|---|---|---|
| Build L1 | Provenance exists | The build creates provenance. It helps against mistakes. It is easy to forge. |
| Build L2 | Hosted build platform | A hosted platform creates and signs the provenance. Tampering after the build is visible. |
| Build L3 | Hardened builds | Runs are isolated, and user build steps cannot reach the signing secrets. Tampering during the build is harder. |

SLSA v1.2 adds a Source track. This module covers the Build track only.

**Sigstore** is an open project for signing. It has three main parts:

- **Cosign** signs and verifies artifacts such as container images.
- **Fulcio** is a certificate authority. It checks an OpenID Connect identity token and issues a short-lived certificate for a public key.
- **Rekor** is a public log. It records each signing event, and anyone can audit it.

In **keyless signing**, Cosign makes a temporary key pair. Fulcio issues a short-lived certificate for the signer identity. The private key is discarded after one use. You verify the identity and the log entry, not a stored key.

**Trusted publishing** removes the long-lived registry token. The build platform proves its identity to the registry with a short-lived OpenID Connect token. GitHub names trusted publishing as a practice for npm, PyPI, RubyGems, and NuGet. Other practices in the same GitHub post: branch protection, token expiry dates, phishing-resistant MFA, pinned CI dependencies, and checks of published artifacts against the source.

## 10. Score the projects you depend on

The **OpenSSF Scorecard** tool checks open-source projects for security habits. It gives each check a score from 0 to 10. The checks include `Pinned-Dependencies`, `Token-Permissions`, `Signed-Releases`, `Branch-Protection`, `Code-Review`, `Dangerous-Workflow`, `Maintained`, `Vulnerabilities`, and `Security-Policy`.

Use the score as one input when you choose a dependency. A low score is not proof of a bad package. A high score is not proof of a good one.

Use the score on your own project too. The checks list what an attacker and an auditor look at.

## 11. A policy you can apply today

1. Keep the number of dependencies small. Remove a dependency that you do not use.
2. Commit the lockfile. Install from it (`npm ci`, or `pip install --require-hashes -r requirements.txt`).
3. Pin with hashes. Review each change to the lockfile like code.
4. Review new packages: age, maintainers, download history, install scripts, and the Scorecard result.
5. Apply a cooldown to automatic updates.
6. Disable install scripts by default. Allow the few that you need.
7. Build in a clean CI environment, create provenance, and sign the artifacts.
8. Create an SBOM for each release. Scan it on a schedule. Write VEX statements for the findings that do not apply.
9. Give the CI the least rights. Use trusted publishing and short-lived tokens. Never keep a registry token in a developer shell.
10. Prepare the response: a way to list where a package version is used, to block it, and to rotate secrets.

## Project tasks

All tasks are in `project/audit.py`. Each `TODO(n)` matches one task. The `Finding` class, the parser `parse_requirements`, and the helper functions are given.

1. **`audit_requirements(text)`** Return one `Finding` for each problem. Use the rules `unpinned`, `missing-hash`, `bad-hash`, and `direct-url`, all with severity `error`. Use `parse_requirements`. A `==` pin with a `*` is not a pin. The subject is `name (line N)`.
2. **`audit_package_lock(lock, registry="registry.npmjs.org")`** Check the parsed JSON. Skip the root entry, the links, and the paths without `node_modules/`. Use the last `node_modules/` part of the key as the package name. Report `lockfile-version` (warning, when the value is not 3), `no-packages`, `insecure-transport`, `non-registry-source`, `missing-integrity`, `weak-integrity`, and `install-script` (warning). The subject is `name@version`.
3. **`normalize_name(name)` and `edit_distance(a, b)`** Write the Python name normalization and the optimal string alignment distance from section 5.
4. **`find_lookalikes(names, popular, max_distance=1, min_length=5)`** Normalize the names. Skip a name that equals a popular name. Skip popular names that are shorter than `min_length`. Report the nearest popular name in the `detail` text, with the rule `lookalike` and severity `warning`.
5. **`check_sbom(sbom, denylist)`** Check `bomFormat` and `specVersion` (1.4 to 1.7). Walk the nested components. Report `missing-name`, `missing-version`, `missing-purl` (warning), and `denied`. A deny entry has a `purl` without a version and a list `versions` (`"*"` means all). Compare the purl in lower case.
6. **`check_cooldown(entries, now, min_age_days)`** Parse the ISO 8601 `published` time (a `Z` suffix is UTC). Report `too-new` when the release is younger than the limit. Report `bad-date` when the value cannot be parsed or is in the future.
7. **`main(argv, out)`** Support `--requirements`, `--lock`, `--sbom`, `--denylist`, `--popular`, `--releases`, `--min-age-days` (default 7), and `--now`. Write a JSON report with `findings`, `errors`, and `warnings`. Return 1 when there is an error finding, 2 for a usage error or an unreadable file, and 0 otherwise.

## Run the tests

```sh
cd solution
make test      # last line: 44 passed, 0 failed
make clean
```

In `project/`, the same command shows failures until you finish the tasks. The test files in `project/tests` and `solution/tests` are the same.

Use the tool in a pipeline:

```sh
python3 audit.py --requirements requirements.txt --lock package-lock.json --popular popular.txt
echo $?
```

## Common mistakes

- Pinning versions but not hashes. The registry can then change the bytes behind a version.
- Hashing only the first file of a package. A platform that needs another file fails, and people turn off the check.
- Running `npm install` in CI. Use `npm ci`, so the build cannot change the lockfile.
- Trusting the output of a lookalike check as a verdict. It is a prompt for a human review.
- Setting a cooldown and then adding broad exceptions. The exception list becomes the default.
- Writing an SBOM once and never updating it.
- Keeping a long-lived registry token in CI when trusted publishing is available.

## Going further

- Add a check for dependency confusion: report a package from the public registry when its name matches a private-name list.
- Read the lockfile of a real project of your own and make a report. Do not publish the findings about third-party packages unless an official advisory exists.
- Write a VEX statement in CycloneDX JSON for one finding that does not apply to your product.
- Build a small project in a CI service, create provenance for the artifact, and compare it with the SLSA Build L2 and L3 requirements.

## Verification status

- `make test` in `solution/`: `44 passed, 0 failed` (Python 3.13.5).
- `make test` in `project/`: builds, `12 passed, 32 failed` (the starter returns placeholders).
- The folders `project/tests` and `solution/tests` have no difference.
- `make test` in `solution/` on Python 3.15 (image `python:3.15-slim`, `--network none`): `44 passed, 0 failed`.
- NOT RUN: a real `pip install --require-hashes` and `npm ci` (they need a network and a registry).
- The incident facts come from the sources below. The tool does not download anything.

## Sources

Content without a source is the author's own design.

- https://top10.owasp.org/2025/A03_2025-Software_Supply_Chain_Failures/ - the name and id of A03:2025, the exposure list, the prevention list, the CWE list (checked 2026-12-16)
- https://top10.owasp.org/2025/A08_2025-Software_or_Data_Integrity_Failures/ - A08:2025 name and the signature advice (checked 2026-12-16)
- https://www.cisa.gov/news-events/alerts/2025/09/23/widespread-supply-chain-compromise-impacting-npm-ecosystem - the Shai-Hulud worm: date, more than 500 packages, behavior, and mitigations (checked 2026-12-16)
- https://blog.github.com/security/supply-chain-security/our-plan-for-a-more-secure-npm-supply-chain/ - the GitHub plan of 2025-09-22: 2FA, token lifetimes, trusted publishing (checked 2026-12-16)
- https://blog.github.com/security/supply-chain-security/strengthening-supply-chain-security-preparing-for-the-next-malware-campaign/ - the second wave and the recommended practices (checked 2026-12-16)
- https://www.cisa.gov/news-events/alerts/2024/03/29/reported-supply-chain-compromise-affecting-xz-utils-data-compression-library-cve-2024-3094 - xz 5.6.0 and 5.6.1, CVE-2024-3094 (checked 2026-12-16)
- https://pip.pypa.io/en/stable/topics/secure-installs/ - hash-checking mode, `--require-hashes`, pin rule, sha256 (checked 2026-12-16)
- https://docs.npmjs.com/cli/v11/configuring-npm/package-lock-json - `lockfileVersion`, `packages`, `resolved`, `integrity`, `hasInstallScript`, `link` (checked 2026-12-16)
- https://docs.npmjs.com/cli/v11/commands/npm-ci - the behavior of `npm ci` (checked 2026-12-16)
- https://docs.npmjs.com/cli/v11/using-npm/config#ignore-scripts - `ignore-scripts` (checked 2026-12-16)
- https://packaging.python.org/en/latest/specifications/name-normalization/ - the Python name normalization rule (checked 2026-12-16)
- https://pnpm.io/settings/dependency-resolution - `minimumReleaseAge`: minutes, default 1440, exclude list (checked 2026-12-16)
- https://cyclonedx.org/specification/overview/ - CycloneDX 1.7, ECMA-424, VEX support (checked 2026-12-16)
- https://spdx.dev/use/specifications/ - SPDX 3.0 and ISO/IEC 5962:2021 (checked 2026-12-16)
- https://slsa.dev/spec/v1.2/build-track-basics - SLSA v1.2 Build levels 1 to 3 and the Source track (checked 2026-12-16)
- https://docs.sigstore.dev/about/overview/ - Cosign, Fulcio, Rekor, and keyless signing (checked 2026-12-16)
- https://github.com/ossf/scorecard - the Scorecard checks and the 0 to 10 score (checked 2026-12-16)
