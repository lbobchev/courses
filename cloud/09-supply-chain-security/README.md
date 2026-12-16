# Software Supply Chain Security: SLSA, Attestations, SBOM, and Signatures

> **Level:** Intermediate · **Time:** 5-6 hours · **Tested with:** Python 3.13 (standard library only); SLSA v1.2; in-toto Statement v1; CycloneDX 1.6 JSON fixtures

## What you will build

You build two tools. The first tool checks a **provenance statement**. This is a signed-style record of how a build produced an artifact. The tool compares the statement with a policy. It checks the builder, the source repository, and the artifact hash.

The second tool compares two software bills of materials (SBOMs) in CycloneDX format. It lists the components that were added, removed, or changed in version.

Tests need no network, no signing key, and no build service. The statements and SBOMs are JSON files in the documented formats.

## What you will learn

- Name the main attack points in a software supply chain.
- Describe the SLSA build track and its levels.
- Read an in-toto Statement and a SLSA provenance predicate.
- Explain how Sigstore keyless signing works.
- Compare SBOM formats and describe VEX.
- Use OpenSSF Scorecard to judge a dependency.
- State the key dates of the EU Cyber Resilience Act.

## Before you start

Prerequisites (skills):

- You can read JSON and write Python functions that use dictionaries and lists.
- You know what a hash (for example SHA-256) is.
- You know what a package dependency is.

Setup:

1. Install Python 3.13 or newer and `make`.
2. Open a terminal in the `project` folder.
3. Run the tests.

```sh
cd project
make test
make clean
```

## 1. Why the supply chain matters

Your software is code that you wrote and code that you took from others. An attacker can change the code at many points between the source and the running system.

The attack points:

1. **Source.** An attacker pushes a bad commit, or takes over an account.
2. **Dependencies.** An attacker publishes a bad version of a library that you use, or a package with a name that is close to a real name.
3. **Build.** An attacker changes the build script or the build machine. The artifact then differs from the source.
4. **Distribution.** An attacker replaces the artifact in a registry or on a mirror.
5. **Deployment.** A system runs an artifact that nobody approved.

A scanner that looks for known bad libraries does not cover points 3, 4, and 5. You need **integrity** (the artifact is the one that the build made) and **provenance** (where and how it was made). The standards in this module give you both.

## 2. SLSA

Supply-chain Levels for Software Artifacts (SLSA) is a specification. It is a set of levels that tell how much you can trust an artifact. The current version at the check date is **SLSA v1.2**. The site shows tracks:

- **Build track.** Covers how you produce, distribute, and verify artifacts and their provenance.
- **Source track.** Covers how you produce and verify source, and how you assess source control systems.

The levels of the Build track:

| Level | Meaning |
|---|---|
| Build L1 | The producer follows a consistent build process. The platform generates provenance that names who built the package, how, and from which top-level input. |
| Build L2 | The build runs on a hosted platform. The platform generates and signs the provenance. Consumers validate it. |
| Build L3 | The build runs on a hardened platform. Runs cannot influence each other. Signing secrets stay away from the user-defined build steps. |

Higher levels protect against more threats: a mistake, a change after the build, and a change during the build. A level is a statement about the **build platform** and the **process**. It is not a statement about the quality of the code.

The Build track page of version 1.1 is retired. Use the v1.2 pages. The provenance format `https://slsa.dev/provenance/v1` stays the same across the minor versions.

Make a plan to reach a level step by step. Many teams reach L2 with a hosted build service that creates the provenance, and they reach L3 with a platform that isolates builds.

## 3. in-toto attestations

An **attestation** is an authenticated statement about software. The in-toto project defines a format with three layers:

1. **Statement.** The claim: which artifacts (subjects) it is about, and which kind of predicate it carries.
2. **Predicate.** The details of the claim. The predicate type is a URI. For SLSA provenance it is `https://slsa.dev/provenance/v1`.
3. **Envelope.** The signature around the statement.

This module works on the Statement layer. The Statement v1 has these fields:

| Field | Required | Meaning |
|---|---|---|
| `_type` | yes | Always `https://in-toto.io/Statement/v1` |
| `subject` | yes | A list of artifacts. Each element must have `digest`. `name` is optional. |
| `predicateType` | yes | A URI for the kind of predicate |
| `predicate` | no | The details. It may be absent when the type alone says everything. |

The `digest` is a map from an algorithm name to a hex value, for example `{"sha256": "..."}`.

A verifier must not trust a statement because it exists. It must (1) verify the signature on the envelope, (2) check the subject digest against the artifact that it has, and (3) check the predicate against a policy. This module trains steps 2 and 3. Section 5 covers step 1.

## 4. SLSA provenance

The provenance predicate describes how a build produced the subjects. This is an example, with placeholder values:

```json
{
  "_type": "https://in-toto.io/Statement/v1",
  "subject": [{"name": "example-app.tar.gz", "digest": {"sha256": "<artifact-sha256>"}}],
  "predicateType": "https://slsa.dev/provenance/v1",
  "predicate": {
    "buildDefinition": {
      "buildType": "https://example.com/build-types/workflow/v1",
      "externalParameters": {
        "repository": "https://github.com/example-org/example-repo",
        "ref": "refs/heads/main"
      },
      "resolvedDependencies": [
        {"uri": "git+https://github.com/example-org/example-repo@refs/heads/main",
         "digest": {"gitCommit": "<commit-sha>"}}
      ]
    },
    "runDetails": {
      "builder": {"id": "https://example.com/builders/hosted-runner"},
      "metadata": {"invocationId": "https://example.com/runs/123456"}
    }
  }
}
```

The important fields:

- `buildDefinition.buildType` is a URI. It names the template of the build. It should point to a document that a person can read.
- `buildDefinition.externalParameters` holds the inputs that come from outside the build platform. The consumer must verify them.
- `buildDefinition.resolvedDependencies` lists the artifacts that the build needed, for example the exact git commit.
- `runDetails.builder.id` names the trusted build platform. This value mostly decides the build level.
- `runDetails.metadata` holds data about the run, for example `invocationId`, `startedOn`, and `finishedOn`.

### What a consumer checks

A verifier needs an **expected policy**. Without a policy, a verifier has only a record and no decision. A useful policy has at least:

1. The statement type and predicate type are the expected ones.
2. A subject digest equals the SHA-256 of the artifact that you hold.
3. The builder ID is on your list of trusted builders.
4. The source repository (an external parameter) is the repository that you expect.

Add more checks over time: the `ref` (for example a protected branch), the `buildType`, and the commit.

A wrong check order leaks trust. Check the shape first. Do not read nested fields before you know that they exist.

## 5. Sigstore

Signing is the step that makes provenance hard to forge. Managing long-lived private keys is hard. Sigstore removes the key management with **keyless signing**.

The components, from the Sigstore overview page:

- **Cosign** is the client that signs and verifies artifacts.
- **Fulcio** is a certificate authority. It issues short-lived certificates that bind an identity to a key.
- **Rekor** is a transparency log. It records signing events in an append-only ledger that anyone can audit.

The keyless flow:

1. Cosign makes a temporary key pair.
2. Cosign sends the public key and an OpenID Connect (OIDC) identity token to Fulcio. The token proves who you are, for example a build workflow.
3. Fulcio checks the token and issues a short-lived certificate for the key.
4. Cosign signs the artifact and discards the private key.
5. The digest, the signature, and the certificate go to Rekor.

To verify, a client checks four things: the signature matches the key in the certificate, the identity in the certificate is the expected identity, the certificate chains to the Sigstore root of trust, and Rekor has a record.

Note the shift in thinking. You do not ask "is this the right key?". You ask "did the right identity sign this?". The identity is, for example, the workflow of a repository.

This module does not run Cosign. A fixture has no real signature. The policy in the project is the check that you run after the signature check.

## 6. Admission checks for signatures

A signature that nobody checks has no value. Check at the point where the artifact enters your system. In a Kubernetes cluster, an **admission controller** can refuse to start a container image that has no valid signature or no valid provenance. You write the rule as a policy: "images from this registry must have a signature from this identity".

Rules for a good admission check:

- Refer to the image by **digest**, not by tag. A tag can move.
- Start in a mode that only reports, then change to a mode that denies.
- Keep a documented way to bypass the check in an emergency, with an audit trail.
- Verify the identity of the signer, not only that a signature exists.

## 7. SBOM

A software bill of materials (SBOM) is a list of the components in a piece of software. It lets you answer "do we use library X, and in which version?" when a new vulnerability appears.

Two formats are in wide use:

| Format | Owner | Current version at the check date |
|---|---|---|
| CycloneDX | OWASP Foundation; standardized as ECMA-424 | 1.7 (released 2025-10-21) |
| SPDX | Linux Foundation project | 3.0 |

The CycloneDX page lists ECMA-424 with the publication date 2025-12-10. The SPDX page cites ISO/IEC 5962:2021 for the SPDX standard. It does not say whether version 3.0 is part of that ISO standard.

The fixtures of this module use CycloneDX JSON with `"specVersion": "1.6"`. The fields that the project reads are `bomFormat`, `components`, and for each component `name`, `version`, `group`, and `purl`.

A **package URL** (purl) is a standard string that names a package, for example `pkg:pypi/requests@2.32.3`. It has a type, a name, and an optional version after `@`. The purl without the version is a good key to compare components across two SBOMs.

Good SBOM practice:

1. Generate the SBOM **at build time** from the real build, not from a guess afterward.
2. Store the SBOM next to the artifact. Link it with the artifact digest.
3. Include transitive dependencies.
4. Sign the SBOM, or attach it as an attestation.
5. Compare SBOMs between releases. An unexpected new component is a review item.

## 8. VEX

A scanner reports many vulnerabilities that do not apply to your product. For example, the vulnerable function is never called. **Vulnerability Exploitability eXchange (VEX)** is a document that complements an SBOM. It states whether a vulnerability really affects a product. A consumer then suppresses the false alerts.

OpenVEX is one VEX format. The OpenVEX page that this module checked does not list the status labels. It links to the specification file. Read that file for the full list. CycloneDX can also carry VEX data. This module did not confirm the details.

Rules:

- A VEX statement from the supplier of the product is the best source.
- Keep a VEX statement tied to a version of the product.
- A "not affected" claim needs a reason that someone can check.

## 9. OpenSSF Scorecard

OpenSSF Scorecard is an automated tool of the Open Source Security Foundation. It measures the security practices of an open source project. It runs checks and gives each check a score from 0 to 10. It also gives a weighted aggregate score. Riskier checks have more weight.

Example checks from the project page: `Binary-Artifacts`, `Branch-Protection`, `Code-Review`, `Dependency-Update-Tool`, `Fuzzing`, `Security-Policy`, `Signed-Releases`, and `Vulnerabilities`.

The checks are heuristics. They can be wrong in both directions. Use a Scorecard result as one input when you choose a dependency. A low score is a reason to look closer. It is not a verdict.

You can also use the same checks on your own repositories. They show weak points, such as a missing branch protection.

## 10. The EU Cyber Resilience Act

The Cyber Resilience Act (CRA) is an EU regulation on the cybersecurity of products with digital elements. The official page of the European Commission lists these dates:

| Date | What happens |
|---|---|
| 10 December 2024 | The regulation enters into force. |
| 11 September 2026 | The reporting obligations apply. Manufacturers must report actively exploited vulnerabilities and incidents. |
| 11 December 2027 | The main obligations apply. |

The page also advises you to check the dates against the legal text before you plan for compliance. This module is not legal advice.

For a developer, the practical result is clear. You need to know your components (an SBOM), handle vulnerabilities in a process, and show how you build. The tools in this module support these needs. The CRA text does not name SLSA or a specific SBOM format in the pages that this module checked.

## 11. The project code

The verifier is a list of small checks. Each check returns a list of problem messages. An empty list means success.

```python
def verify_provenance(statement, artifact_path, policy):
    problems = check_statement(statement)
    if problems:
        return problems
    problems += check_subject(statement, sha256_file(artifact_path))
    problems += check_builder(statement, policy)
    problems += check_source(statement, policy)
    return problems
```

Design points:

- **Shape first.** `check_statement` runs alone. The other checks read nested fields and need a correct shape.
- **Hash in blocks.** `sha256_file` reads 64 KiB at a time, so a large artifact does not fill memory.
- **Collect, do not stop.** After the shape check, all policy problems appear in one report. The reader fixes them in one round.
- **Match on exact strings.** Compare the builder ID and the repository with `==`. A prefix match lets `https://github.com/example-org/example-repo-evil` pass.

## Coming from another language

- **Java and C#:** think of each check as a validator that returns errors. The policy is a configuration object.
- **Go:** each check is a function that returns a slice of errors. `verify_provenance` is the same as joining them.
- **JavaScript:** `hashlib` is like the `crypto.createHash('sha256')` API in Node.js.

## Project tasks

Open `project/supplychain.py`. Run `make test` after each task.

1. **`sha256_file`.** Return the lowercase hex SHA-256 of a file. Read in 64 KiB blocks.
2. **`check_statement`.** Return `"wrong _type"`, `"wrong predicateType"`, `"no subject"`, and `"no predicate"` for each failed check, in this order.
3. **`check_subject`.** Pass when any subject has the expected `sha256`. Otherwise return the message from the `TODO`.
4. **`check_builder`.** Compare `runDetails.builder.id` with the policy.
5. **`check_source`.** Compare `externalParameters.repository` with the policy.
6. **`component_key`.** Return the purl without the version. With no purl, return `group/name`.
7. **`diff_sboms`.** Raise `ValueError` for a document that is not CycloneDX. Return the sorted lists `added`, `removed`, and `changed`.

## Run the tests

```sh
cd solution
make test
```

The expected last line for `solution` is `16 passed, 0 failed`. The starter in `project` prints `3 passed, 13 failed` before you start.

## Common mistakes

- **Trust a statement with no signature check.** A JSON file proves nothing by itself. Verify the envelope first.
- **Compare a tag, not a digest.** A tag can point to other content later.
- **Match the builder with a prefix.** Use an exact match, or a strict allow list.
- **Take the first subject only.** A statement can list many subjects.
- **Compare components by name only.** Two ecosystems can use the same name. Use the purl.
- **Treat an SBOM as a one-time file.** Generate it for each build.

## Going further

1. Add a check for `ref`: the build must come from `refs/heads/main`.
2. Add a check that a `resolvedDependencies` entry has a `gitCommit` of 40 hex characters.
3. Sign a provenance file with Cosign and verify it. This step needs Cosign and network access to Sigstore. It is NOT RUN here.
4. Run OpenSSF Scorecard on a repository that you use. This step needs the `scorecard` program and network access. It is NOT RUN here.
5. Extend `diff_sboms` to report a change of license.

## Verification status

- `make test` in `solution`: `16 passed, 0 failed` (Python 3.13.5).
- `make test` in `project`: `3 passed, 13 failed`; the exit code is not 0.
- The test folders of `project` and `solution` are identical.
- NOT RUN: needs Cosign and access to Sigstore. No signature was made or verified.
- NOT RUN: needs a SLSA-capable build service. The provenance fixture is hand-written in the documented format.
- Python 3.15: NOT RUN here. The code uses only the standard library.

## Sources

- https://slsa.dev/spec/ — SLSA v1.2 is current; the Build track and the Source track (checked 2026-12-16).
- https://slsa.dev/spec/v1.2/build-track-basics — the meaning of Build L1, L2, and L3 (checked 2026-12-16).
- https://slsa.dev/spec/v1.1/provenance — predicate type `https://slsa.dev/provenance/v1`; the fields `buildDefinition`, `externalParameters`, `resolvedDependencies`, `runDetails.builder.id`; v1.1 is retired and the type stays the same in minor versions (checked 2026-12-16).
- https://github.com/in-toto/attestation/blob/main/spec/v1/statement.md — Statement v1 fields `_type`, `subject`, `predicateType`, `predicate` and which are required (checked 2026-12-16).
- https://docs.sigstore.dev/about/overview/ — Cosign, Fulcio, Rekor, and the keyless flow (checked 2026-12-16).
- https://cyclonedx.org/specification/overview/ — CycloneDX 1.7 (2025-10-21); ECMA-424 published 2025-12-10 (checked 2026-12-16).
- https://spdx.dev/use/specifications/ — SPDX 3.0 is the current version; ISO/IEC 5962:2021 (checked 2026-12-16).
- https://github.com/openvex/spec — the definition of VEX; the status labels are not listed on the page (checked 2026-12-16).
- https://github.com/ossf/scorecard — what Scorecard checks, the 0 to 10 scores, and the weights (checked 2026-12-16).
- https://digital-strategy.ec.europa.eu/en/policies/cyber-resilience-act — the CRA dates: 10 December 2024, 11 September 2026, 11 December 2027 (checked 2026-12-16).
- The CycloneDX required fields and the purl specification: not confirmed on the official page. The fixtures use the common fields.

Content without a source is the author's own design.
