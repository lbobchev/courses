# Threat Modeling and Security Standards: STRIDE, CVSS 4.0, OWASP, NIST

> **Level:** Beginner · **Time:** 4-5 hours · **Tested with:** Python 3.13 and 3.15 (standard library only); OWASP Top 10:2025; OWASP ASVS 5.0.0; CVSS 4.0; CWE Top 25 (2026 edition); NIST SP 800-218 version 1.1

## What you will build

You build two small command-line tools in Python.

1. `cvss4.py` reads a CVSS 4.0 vector string (the text code that describes a vulnerability). It checks the vector, rejects a wrong vector, and lists every metric. It does not compute a score.
2. `threatcheck.py` reads a threat model in a JSON file. It makes sure that each data flow in the model has an entry for each of the six STRIDE threat categories.

Both tools run offline. Their tests run with `make test`.

## What you will learn

- Name the assets, the trust boundaries, and the data flows of a system.
- Ask the four questions of the Threat Modeling Manifesto and write down the answers.
- Find threats with the six STRIDE categories and pick a response for each threat.
- Read a CVE record, a CWE identifier, a CVSS 4.0 vector, an EPSS score, and a CISA KEV entry.
- Choose the right standard for a task: OWASP Top 10, ASVS, Cheat Sheets, CWE Top 25, NIST SSDF, and OWASP SAMM.
- Place security work in each phase of the development lifecycle.

## Before you start

Prerequisites (skills):

- You can write a Python function and read a JSON file.
- You can read a command line and an exit code.
- You know what a web application, a database, and a network request are.

Setup:

1. Install Python 3.13 or newer and `make`.
2. Open a terminal in the `solution` folder (or in the `project` folder).
3. Run the tests with `make test`. In `solution` all tests pass. In `project` many tests fail until you finish the tasks.
4. Try the tools:

```sh
python3 cvss4.py "CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:H/VI:H/VA:H/SC:N/SI:N/SA:N"
python3 threatcheck.py data/shop.json
```

5. Run `make clean` when you finish.

## 1. Why you build a threat model

A **threat model** is a structured way to think about what can go wrong in a system before an attacker shows you. A **threat** is a possible event that harms an asset. A **vulnerability** is a weakness that makes a threat possible. A **risk** is the combination of how likely a threat is and how much damage it causes.

You make a threat model early. A design change is cheap in the design phase. The same change is expensive after release.

A threat model is not a one-time document. Update it when the design changes. Update it when a new data flow, a new dependency, or a new user group appears.

Three facts shape the rest of this module:

1. You cannot protect what you did not name. List your assets first.
2. An attacker uses the weakest part of the system. Look at every data flow, not only the one that you like.
3. A control that you did not test is a hope, not a control. Each mitigation needs a check.

## 2. Assets, trust boundaries, and data flow diagrams

An **asset** is anything that has value to you or to an attacker. Examples are customer records, a signing key, the availability of a payment service, and the reputation of the company.

An **actor** is a person or a system that uses your system. A **trust boundary** is a line where the level of trust changes. Data that crosses a trust boundary needs checks.

Common trust boundaries:

- Between the internet and your web server.
- Between a web tier and a database tier.
- Between your code and a third-party library or service.
- Between a normal user and an administrator.
- Between a container and its host.

A **data flow diagram** (DFD) shows the system with four kinds of element:

| Element | Meaning | Example |
|---|---|---|
| External entity | An actor outside your control | A customer in a browser |
| Process | Code that runs | The web application |
| Data store | Data at rest | The orders database |
| Data flow | Data that moves between elements | The browser sends a login request |

Draw the elements, draw the flows as arrows, and draw each trust boundary as a dashed line. Then label each arrow with the data and the protocol.

Here is a text version of a small shop:

```
[Customer] --f1: HTTPS order--> (Web app) --f2: SQL--> [[Orders DB]]
                                    |
                                    +--f3: HTTPS--> [Payment provider]
 ==== trust boundary: internet | company network ====
```

The JSON model that `threatcheck.py` reads has the same parts. It has `elements`, `flows`, and `threats`. See `data/shop.json`.

## 3. The four questions

The Threat Modeling Manifesto is a public statement by many practitioners. It names four questions. Use them as the frame of every session:

1. What are we working on?
2. What can go wrong?
3. What are we going to do about it?
4. Did we do a good enough job?

Question 1 gives you the diagram and the asset list. Question 2 gives you the list of threats (use STRIDE). Question 3 gives you a response for each threat. Question 4 gives you a review: check that you covered each flow, and check that each mitigation has a test.

The Manifesto also lists values. Two of them guide the work: a culture of finding and fixing design issues, and many small threat models over time instead of one big model.

## 4. STRIDE: six threat categories

STRIDE is a mnemonic from Microsoft. Each letter is a category of threat. Each category breaks one security property.

| Letter | Threat | Property that breaks | Example | Typical control |
|---|---|---|---|---|
| S | Spoofing | Authenticity | An attacker uses a stolen session cookie | Strong authentication, token binding |
| T | Tampering | Integrity | An attacker changes the price in a request | Server-side checks, signatures, TLS |
| R | Repudiation | Non-repudiation | A user denies a transfer | Audit log with a trusted time |
| I | Information disclosure | Confidentiality | An error page shows a stack trace | Access control, encryption, generic errors |
| D | Denial of service | Availability | A client sends millions of requests | Rate limits, quotas, timeouts |
| E | Elevation of privilege | Authorization | A normal user calls an admin function | Deny by default, role checks on the server |

How to use STRIDE on a diagram:

1. Take one element or one data flow.
2. Ask the six questions in order: can someone fake it, change it, deny it, read it, stop it, or gain rights through it?
3. Write one threat entry for each real answer.
4. For each threat, write a response: **mitigate** (add a control), **eliminate** (remove the feature), **transfer** (for example, insurance or a provider), or **accept** (write down a reason and an owner).

Not every category applies to every element. For example, a read-only public data store has little to fear from information disclosure. The rule of this module is: write an explicit entry for each category and each flow. If a category does not apply, write `not_applicable` and give the reason. A missing entry is different from a reviewed entry.

Some categories fit some elements better. External entities face spoofing and repudiation. Data stores face tampering, information disclosure, and denial of service. Data flows face tampering, information disclosure, and denial of service. Processes face all six.

Other methods exist. PASTA is risk-centric. LINDDUN is for privacy threats. Attack trees show the steps of one attacker goal. STRIDE is the best first method because it is simple and complete.

## 5. Rate the risk

You cannot fix everything at once. Rate each threat, and fix the high ones first.

A simple method uses two scales of 1 to 3 (low, medium, high):

- **Likelihood**: how easy is the attack, and how many attackers can do it?
- **Impact**: how much harm does it cause to the assets?

Risk is likelihood times impact. A result of 6 or 9 is high. Write the numbers in the model so that a reviewer can discuss them.

Larger organizations use a formal method such as the OWASP Risk Rating Methodology, or the CVSS score for a known vulnerability (see section 6). The method matters less than the habit: use the same scale every time, and write down why.

Remember the four common responses from section 4. A decision to accept a risk needs a named owner and a review date.

## 6. CVE, CWE, CVSS, EPSS, and KEV

When you find a flaw in code that you ship, or in a library that you use, five public systems help you describe and rank it.

| Name | Full name | What it is | Example form |
|---|---|---|---|
| CVE | Common Vulnerabilities and Exposures | A unique id for one known vulnerability in a product | `CVE-2025-12345` (format only) |
| CWE | Common Weakness Enumeration | A catalog of weakness types | `CWE-862` Missing Authorization |
| CVSS | Common Vulnerability Scoring System | A score from 0.0 to 10.0 for severity | `CVSS:4.0/AV:N/...` |
| EPSS | Exploit Prediction Scoring System | A probability that a CVE is exploited soon | `0.04` |
| KEV | Known Exploited Vulnerabilities catalog | A CISA list of CVEs with proof of exploitation | A yes or no |

How they differ:

- A **CVE** names one vulnerability in one product. A **CWE** names a class of mistake. Many CVEs share one CWE.
- **CVSS** measures how bad the flaw is in theory. **EPSS** and **KEV** show how likely or how real the attack is. Use all three to set a fix order.
- EPSS is a probability from 0 to 1. It estimates the chance that a published CVE is exploited in the wild in the next 30 days. The model publishes a new score every day.
- The KEV catalog is maintained by CISA, the US cyber agency. The page calls it the authoritative source of vulnerabilities that attackers exploited in the wild. A KEV entry has the CVE id, a related CWE, the date added, and a due date for US federal agencies. Everyone can use it as a priority input.

A simple fix order for a library flaw:

1. The CVE is in KEV: fix now.
2. EPSS is high, or the vulnerable code is reachable from the internet: fix in days.
3. CVSS is high, and nothing else raises the urgency: fix in the next release.
4. Otherwise: fix with normal updates.

### The CWE Top 25

The CWE Top 25 is a yearly list of the most dangerous software weakness types. The 2026 edition is the newest one. The page says that it is the first edition to include exploit-related metrics in the scoring, next to prevalence and severity. The top ten entries are:

| Rank | CWE | Name |
|---|---|---|
| 1 | CWE-79 | Improper Neutralization of Input During Web Page Generation |
| 2 | CWE-78 | Improper Neutralization of Special Elements used in an OS Command |
| 3 | CWE-89 | Improper Neutralization of Special Elements used in an SQL Command |
| 4 | CWE-306 | Missing Authentication for Critical Functionality |
| 5 | CWE-284 | Improper Access Control |
| 6 | CWE-94 | Improper Control of Generation of Code |
| 7 | CWE-22 | Improper Limitation of a Pathname to a Restricted Directory |
| 8 | CWE-502 | Deserialization of Untrusted Data |
| 9 | CWE-416 | Use After Free |
| 10 | CWE-862 | Missing Authorization |

Use the CWE ids in your threat model, in code review notes, and in bug reports. A shared id lets scanners, trainers, and developers talk about the same weakness.

## 7. CVSS 4.0 vector strings

CVSS 4.0 is the version 4 of the scoring system of FIRST (the Forum of Incident Response and Security Teams). A **vector string** is a compact text form of all the metrics. This module teaches the format. Use the FIRST calculator for the score.

A vector has a prefix and a list of `NAME:VALUE` pairs, separated by `/`:

```
CVSS:4.0/AV:N/AC:L/AT:N/PR:H/UI:N/VC:L/VI:L/VA:N/SC:N/SI:N/SA:N/E:A
```

Rules of the format:

1. The text starts with `CVSS:4.0/`.
2. The metrics follow in a fixed order.
3. Each metric appears one time.
4. All 11 base metrics are mandatory.
5. The threat, environmental, and supplemental metrics are optional. An omitted metric has the value `X` (Not Defined).
6. Names and values use the exact case that the table shows.

The base metrics describe the flaw itself:

| Metric | Name | Values |
|---|---|---|
| AV | Attack Vector | N (network), A (adjacent), L (local), P (physical) |
| AC | Attack Complexity | L (low), H (high) |
| AT | Attack Requirements | N (none), P (present) |
| PR | Privileges Required | N, L, H |
| UI | User Interaction | N (none), P (passive), A (active) |
| VC, VI, VA | Impact on the vulnerable system: confidentiality, integrity, availability | H, L, N |
| SC, SI, SA | Impact on a subsequent system: confidentiality, integrity, availability | H, L, N |

The other groups:

| Group | Metrics | Purpose |
|---|---|---|
| Threat | E (Exploit Maturity: X, A, P, U) | Is an exploit known? |
| Environmental | CR, IR, AR (X, H, M, L); MAV, MAC, MAT, MPR, MUI, MVC, MVI, MVA, MSC, MSI, MSA | Your own system: how important is the asset, and what controls exist |
| Supplemental | S, AU, R, V, RE, U | Extra context that does not change the score |

Two details that the tests check:

- `MSI` and `MSA` accept the extra value `S` (Safety). The other modified impact metrics do not.
- The supplemental metric `U` (Provider Urgency) uses words: `X`, `Clear`, `Green`, `Amber`, `Red`.

Version 3.1 vectors start with `CVSS:3.1/`. A tool for version 4.0 must reject them.

## 8. The standards that you need to know

Many standards exist. Each one answers a different question. The table shows when to use each one.

| Standard | Kind | Use it to |
|---|---|---|
| OWASP Top 10:2025 | Awareness list of 10 risk categories | Train a team and talk about the main web risks |
| OWASP ASVS 5.0.0 | A list of testable requirements, by chapter | Write security requirements and a test plan |
| OWASP Cheat Sheet Series | Short how-to guides for one topic | Find the correct implementation of a control |
| OWASP API Security Top 10 (2023) | Awareness list for APIs | Review an API |
| CWE Top 25 | List of weakness types | Pick weaknesses for static analysis and code review |
| NIST SP 800-218 (SSDF) | Practices for the whole lifecycle | Build a secure development process, answer customer questions |
| OWASP SAMM | A maturity model | Measure and plan the growth of a security program |
| CVSS 4.0, EPSS, KEV | Rating and priority of a known flaw | Triage vulnerabilities |
| MITRE ATT&CK | A catalog of attacker behavior | Plan detection and response |

OWASP Top 10:2025 is the newest edition. Its ten categories are:

| Id | Name |
|---|---|
| A01:2025 | Broken Access Control |
| A02:2025 | Security Misconfiguration |
| A03:2025 | Software Supply Chain Failures |
| A04:2025 | Cryptographic Failures |
| A05:2025 | Injection |
| A06:2025 | Insecure Design |
| A07:2025 | Authentication Failures |
| A08:2025 | Software or Data Integrity Failures |
| A09:2025 | Security Logging and Alerting Failures |
| A10:2025 | Mishandling of Exceptional Conditions |

The Top 10 is an awareness document. It is not a complete checklist. For a full list of requirements, use the ASVS.

ASVS version 5.0.0 is the stable release. It was published on 30 May 2025. The ASVS groups its requirements in chapters. For example, chapter 1 is "Encoding and Sanitization". Choose a verification level that matches the risk of your application, and test against the requirements of that level.

A good habit: put the standard item ids into your tickets, tests, and threat model. For example, "TM entry for flow f1, category E: mitigated by an authorization check (A01:2025, CWE-862)".

### Standards map

| Item id | Item name | Where this module covers it |
|---|---|---|
| A01:2025 | Broken Access Control | Section 4 (Elevation of privilege), section 6 (CWE-862, CWE-284) |
| A06:2025 | Insecure Design | Sections 1 to 5: a threat model finds design flaws |
| ASVS 5.0.0 | Application Security Verification Standard | Section 8: when and how to use it |
| CWE Top 25 (2026) | Most dangerous weakness types | Section 6: the top ten list |
| CVSS 4.0 | Scoring system, vector format | Section 7, and the `cvss4.py` project |
| EPSS | Exploit prediction | Section 6 |
| KEV | Known exploited vulnerabilities | Section 6 |
| NIST SP 800-218 | SSDF version 1.1 | Section 9 |
| OWASP SAMM | Software Assurance Maturity Model | Section 9 |

## 9. Secure development lifecycle: NIST SSDF and OWASP SAMM

A **secure software development lifecycle** puts security activities into each phase of the work. Two frameworks help you plan them.

### NIST SSDF (SP 800-218)

The Secure Software Development Framework (SSDF), version 1.1, is a set of practices. Its four groups are:

| Group | Id | Goal |
|---|---|---|
| Prepare the Organization | PO | People, process, and tools are ready |
| Protect the Software | PS | All components are safe from tampering and unauthorized access |
| Produce Well-Secured Software | PW | Releases have few vulnerabilities |
| Respond to Vulnerabilities | RV | You find residual flaws, respond, and prevent a repeat |

Where threat modeling fits: the practice to design software to meet security requirements and to reduce risks (in group PW) expects a risk model of the design. Where the standards of this module fit: the PO group asks you to define security requirements, and you use the ASVS for that. The RV group asks you to analyze each vulnerability for its root cause, and you use CWE for that.

SSDF describes outcomes. It does not tell you how to reach them. Customers, and many government buyers, ask a vendor to attest to the practices of the SSDF. The practice ids in group names are stable. Check the task ids on the NIST page for the exact wording.

### OWASP SAMM

The Software Assurance Maturity Model (SAMM) is an OWASP project. It gives a way to measure and improve the security posture of an organization. You assess where you are, you set a target, and you plan the steps. It is free (CC BY-SA 4.0). Use it when you need a roadmap and not a list of controls.

SSDF and SAMM work together. SSDF says what a secure process achieves. SAMM measures how mature your process is.

A lifecycle in short form:

| Phase | Security activity |
|---|---|
| Requirements | Choose ASVS requirements; list abuse cases |
| Design | Make a threat model (sections 2 to 5) |
| Code | Follow the Cheat Sheets; review with CWE in mind; scan for secrets |
| Test | Write tests for each security requirement; static and dynamic analysis |
| Release | Check dependencies; sign artifacts |
| Operate | Log, monitor, and rate new vulnerabilities (section 6) |

## 10. Worked example: one flow

Look at flow `f1`, the order request from the customer to the web application. The model lists one entry for each category:

| STRIDE | Threat | Response |
|---|---|---|
| S | Stolen session cookie | Mitigate: short sessions, cookie flags |
| T | Request changed on the way | Mitigate: TLS |
| R | Customer denies an order | Mitigate: audit log |
| I | Another customer reads an order | Mitigate: object-level access check |
| D | Order flood | Mitigate: rate limit |
| E | Customer calls an admin function | Mitigate: role check on the server |

The entry for I and E maps to A01:2025 (Broken Access Control) and to CWE-862 (Missing Authorization). Now you have a test target: write a test that a customer cannot read the order of another customer.

## Project tasks

Work in the `project` folder. Each `TODO(n)` in the code matches the task number.

1. **TODO(1) Prefix check.** In `parse_vector`, raise `VectorError` when the input is not a string or does not start with `CVSS:4.0/`. Reject the lowercase prefix and the prefix `CVSS:3.1/`.
2. **TODO(2) Segments and values.** Split the rest at `/`. Reject a segment without a name or a value, an unknown metric name, and a value that the `METRICS` table does not allow. Reject whitespace and a trailing slash.
3. **TODO(3) Order, duplicates, and base metrics.** Reject a repeated metric and a metric out of the `METRICS` order. Make sure that all 11 base metrics exist. Return a dictionary that keeps the input order.
4. **TODO(4) Metric table.** Write `metric_table`. For each entry of `METRICS` it returns `(group, abbreviation, name, value)`. A metric that is not in the vector gets the value `X`.
5. **TODO(5) Load a model.** In `threatcheck.py`, write `load_model`. It raises `ModelError` for a missing file, bad JSON, a wrong top-level type, a missing list, an item that is not an object, and an id that is not text.
6. **TODO(6) Model structure.** In `check_model`, report `TM006` for a duplicate id and `TM001` for a flow whose `from` or `to` is not an element.
7. **TODO(7) STRIDE coverage.** Report `TM002` for each STRIDE letter that a flow lacks. Report `TM003` (threat for an unknown flow), `TM004` (invalid STRIDE letter), and `TM005` (a `mitigated` entry without `mitigation`, an `accepted` or `not_applicable` entry without `reason`, or an invalid status). Return the findings sorted.
8. **TODO(8) Command line.** Print one line per finding: `CODE message`. Exit 0 for a clean model, 1 when there are findings, and 2 for unreadable input or a missing argument.

The finding codes:

| Code | Meaning |
|---|---|
| TM001 | A flow has an unknown element at one end |
| TM002 | A flow has no entry for a STRIDE category |
| TM003 | A threat refers to an unknown flow |
| TM004 | A threat has an invalid STRIDE letter |
| TM005 | A threat has an incomplete or invalid status |
| TM006 | An element id or a flow id is not unique |

Hints:

- Build a dictionary from the `METRICS` table (name to allowed values, name to position) one time at the top of the module.
- Use `str.partition(":")` to split a segment.
- Use a `set` for each flow to track the STRIDE letters that you found.

## Run the tests

```sh
cd project
make test
```

At the start, most tests fail. The last line looks like `6 passed, 56 failed`. Finish the tasks until it reads `62 passed, 0 failed`. The `solution` folder shows a complete answer. Its last line is `62 passed, 0 failed`.

After that, run `python3 threatcheck.py data/shop.json` and fix the sample model `data/shop.json` until the tool prints nothing and exits with 0.

## Common mistakes

- Threat modeling only the "happy path". Attackers use the other paths.
- Drawing the diagram without trust boundaries. Without a boundary, you do not know where to check data.
- Writing a threat list and never changing the design. A model that changes nothing was not useful.
- Treating a CVSS score as a risk. The score measures the flaw. Your risk also depends on exposure, data, and the existence of an exploit.
- Using the Top 10 as a complete checklist. It is an awareness list.
- Accepting a risk with no reason, no owner, and no date.
- Accepting a CVSS vector with wrong order or case. A tool that parses vectors must be strict.

## Going further

- Add a numeric risk field (likelihood times impact) to the JSON model, and make `threatcheck.py` print the highest risks first.
- Add a check: a flow that crosses a trust boundary needs an `I` entry and a `T` entry that are not `not_applicable`.
- Read the scoring section of the CVSS 4.0 specification. Then use the FIRST calculator on three vectors, and compare how the metrics change the score.
- Do a threat model of a small program that you wrote. Limit the time to 60 minutes.

## Verification status

- `make test` in `solution`: `62 passed, 0 failed` (Python 3.13.5).
- `make test` in `project`: builds, `6 passed, 56 failed`.
- The test folders of `project` and `solution` have no difference (`diff -r`).
- NOT RUN: the tests on Python 3.15 (the image `python:3.15-slim` was not used for this module; the code uses only standard library features that exist in 3.13).
- NOT RUN: the CVSS 4.0 score. The module does not compute scores.

## Sources

- https://top10.owasp.org/2025 : the ten category ids and names of OWASP Top 10:2025 (checked 2026-12-16). The old address `https://owasp.org/Top10/2025/` redirects here.
- https://top10.owasp.org/2025/A01_2025-Broken_Access_Control : A01:2025 maps CWE-862, CWE-863, CWE-918 (SSRF), CWE-22, CWE-352, and others (checked 2026-12-16).
- https://asvs.owasp.org/ : ASVS 5.0.0 is the stable release, published 30 May 2025; chapter 1 is "Encoding and Sanitization" (checked 2026-12-16). The full chapter list was not read: not confirmed.
- https://cheatsheetseries.owasp.org/ : the Cheat Sheet Series as the source of implementation guides (checked 2026-12-16, used in the other sections of this part of the course).
- https://cwe.mitre.org/top25/archive/2026/2026_cwe_top25.html : the top ten of the 2026 CWE Top 25, with ids and names (checked 2026-12-16). The page shows "Page Last Updated: December 15, 2026".
- https://cwe.mitre.org/top25/index.html : the 2026 edition adds exploit-related metrics to the scoring (checked 2026-12-16).
- https://www.first.org/cvss/v4-0/specification-document : the vector prefix `CVSS:4.0/`, the metric order, the allowed values, and the rule that base metrics are mandatory (checked 2026-12-16). The long metric names in `cvss4.py` follow the specification and were not each re-read: not confirmed.
- https://www.first.org/epss/ : EPSS estimates the probability that a published CVE is exploited in the next 30 days; score from 0 to 1, published daily (checked 2026-12-16).
- https://www.cisa.gov/known-exploited-vulnerabilities-catalog : the KEV catalog, its fields, and its role in prioritization (checked 2026-12-16).
- https://www.threatmodelingmanifesto.org/ : the four questions of threat modeling (checked 2026-12-16). The two values that this module names are from the author's memory of the Manifesto: not confirmed.
- https://csrc.nist.gov/pubs/sp/800/218/final : NIST SP 800-218, SSDF version 1.1, published February 2022 (checked 2026-12-16).
- https://csrc.nist.gov/projects/ssdf : the four SSDF groups PO, PS, PW, RV (checked 2026-12-16). The page does not mention a Revision 1 of SP 800-218.
- https://owaspsamm.org/ : SAMM is an OWASP project under CC BY-SA 4.0 that measures security posture (checked 2026-12-16). The business functions were not listed on the page: not confirmed.
- STRIDE, DFD elements, PASTA, LINDDUN, the OWASP Risk Rating Methodology, the OWASP API Security Top 10 (2023), MITRE ATT&CK: named from the author's knowledge. Not confirmed on an official page for this module.

Content without a source is the author's own design.
