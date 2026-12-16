# Cloud course status

Target: cloud native software development with open standards (Kubernetes 1.38, OCI, OpenTelemetry, SLSA, CloudEvents, FOCUS). Test command in each folder: `make test`.
Date of this status: 2026-12-16. The main session ran a full sweep on the host: 11 code modules and 1 reading module, 406 checks that passed in the `solution/` folders, and 0 modules with problems.
In each module, the starter builds and its tests fail, as designed. The test folders of `project/` and `solution/` are the same.

## Modules

Done = `README.md`, `project/`, and `solution/` are present, the solution passes all tests, and the starter fails its tests.

| Module | State | solution make test | starter make test | Python 3.15 |
|--------|-------|--------------------|-------------------|-------------|
| 00-foundations-and-standards | Done (reading) | n/a | n/a | n/a |
| 01-twelve-factor-service | Done | 36 passed, 0 failed | 5 passed, 31 failed (exit 2, expected) | pass, 36 passed, 0 failed |
| 02-containers-and-images | Done | 47 passed, 0 failed | 12 passed, 35 failed (exit 2, expected) | pass, 47 passed, 0 failed |
| 03-kubernetes-workloads | Done | 53 passed, 0 failed | 14 passed, 39 failed (exit 2, expected) | pass, 53 passed, 0 failed |
| 04-configuration-and-secrets | Done | 44 passed, 0 failed | 6 passed, 38 failed (exit 2, expected) | pass, 44 passed, 0 failed |
| 05-observability | Done | 57 passed, 0 failed | 21 passed, 36 failed (exit 2, expected) | pass, 57 passed, 0 failed |
| 06-resilience | Done | 50 passed, 0 failed | 15 passed, 35 failed (exit 2, expected) | pass, 50 passed, 0 failed |
| 07-ci-cd-and-gitops | Done | 52 passed, 0 failed | 4 passed, 48 failed (exit 2, expected) | pass, 52 passed, 0 failed |
| 08-infrastructure-as-code | Done | 13 passed, 0 failed | 3 passed, 10 failed (exit 2, expected) | pass, 13 passed, 0 failed |
| 09-supply-chain-security | Done | 16 passed, 0 failed | 3 passed, 13 failed (exit 2, expected) | pass, 16 passed, 0 failed |
| 10-data-and-messaging | Done | 18 passed, 0 failed | 0 passed, 18 failed (exit 2, expected) | pass, 18 passed, 0 failed |
| 11-cost-and-sustainability | Done | 20 passed, 0 failed | 0 passed, 20 failed (exit 2, expected) | pass, 20 passed, 0 failed |

The starter column shows the numbers of the sweep. The exit code 2 of a failing starter is expected. On Python 3.15 the sweep ran the `solution/` folders in Docker with `--network none`. "n/a" means that the sweep did not run that module on Python 3.15.

## Not run

These checks need a tool or an account that the build machine does not have. The modules mark them as NOT RUN.

- Docker builds:
  - Module 02: the optional image build, and the SBOM and provenance of a real image (the sample digest is 64 zeros).
- Kubernetes:
  - A cluster, `kubectl`, the Secrets Store CSI driver, the External Secrets Operator, a KMS plugin, and SPIRE (modules 03 and 04).
- Observability and delivery services:
  - The OpenTelemetry SDK and Collector, Prometheus, and Alertmanager (module 05).
  - A fault injection tool and real HTTP load (module 06).
  - A real GitHub Actions run, Argo CD, Flux, Argo Rollouts, and Flagger (module 07).
- Infrastructure and supply chain tools:
  - `terraform`, `tofu`, and OPA (module 08); `cosign` and `scorecard` (module 09).
- Data and feature flags:
  - A message broker and a real FOCUS export (modules 10 and 11). The OpenFeature SDK (module 04).
- Python 3.15 with the PyYAML C extension:
  - The sweep ran module 07 on Python 3.15 with the pure Python PyYAML 6.0.3 mounted from the host, because `pip install` failed behind the proxy. The C extension and `pip install` of the pin on 3.15 were not run.

## Not confirmed

The writers could not check these facts on an official page. The module READMEs mark them "not confirmed".

- 03: probe defaults, rolling update defaults, the termination sequence, and the restricted Pod Security controls (the long Kubernetes pages were cut).
- 04: the Secret `immutable` field, the 1 MiB limit, the volume update delay, bound token details, and OpenFeature reason and error code names.
- 05: the Collector agent and gateway patterns, the OTel propagator specification, and the HTTP metric conventions.
- 06: the leaky bucket text, `429` with `Retry-After` practice, and the Azure and Google well-architected pages.
- 07: the `id-token: write` setting, the permissions list, Flux CNCF status, and the DORA report year and tiers.
- 08: the latest Terraform version, the OpenTofu license text, and Rego v1 default status.
- 09: OpenVEX status labels, the CycloneDX required fields, OpenSSF Scorecard (TLS error; the GitHub page was used), and the ISO/IEC 21031 number.
- 10: CAP and PACELC, and the CloudEvents release date (module 00 has no year; the writer of module 10 reports 5 February 2022).
- 00: the AWS pillar list (the AWS page returned 404), NIST SP 800-145, the in-toto and Sigstore versions, and the SRE book editions.
- 11: KEDA, VPA, and node autoscalers.

## Open points

README length (the limit is 300 to 450 lines, from the sweep):

- `cloud/03-kubernetes-workloads`: 555 lines (over 450).

- Module 03 needs PyYAML. The Makefile uses `PYTHON ?= python3`; the README shows `make test PYTHON=<venv python>`.
- FOCUS: module 00 names FOCUS 1.5; module 11 uses the columns of specification 1.2. `cloud/README.md` names 1.5.
- CycloneDX: module 00 names 1.7; module 09 uses 1.6 JSON fixtures.
- The 40-hex commit hashes and the sha256 digest in module 07 fixtures are placeholders.

Next steps for the owner:

1. Run the lessons with real Docker, `kubectl`, Terraform or OpenTofu, and a cluster, and remove the NOT RUN marks.
2. Re-read the Kubernetes pages that were cut, and replace every NOT CONFIRMED probe and rollout fact.
3. Align the FOCUS, CycloneDX, and CloudEvents statements between modules.
4. Shorten module 03 (555 lines) to the limit of 450 lines.
5. Run a style pass for Simplified Technical English.

## Tools on the build machine

- Present: gcc 14.2 (supports `-std=c23`), GNU binutils (`as`, `ld`, `objdump`, `readelf`), GNU Make 4.4, Go 1.24.4, Python 3.13.5 (with `sqlite3`, `ssl`, PyYAML 6.0.3), Node.js 24.17 and npm 11.13, bash 5.2, git 2.47, `jq` 1.7, `rg` 14, `curl` 8.14, OpenSSL 3.5.4, `ss`, Docker 29.4. `awk` is mawk 1.3.4.
- Not present: clang, cmake, gdb, valgrind, rustc and cargo, nasm, shellcheck, bats, strace, the `sqlite3` command, `yq`, `tree`, `fd`, `kubectl`, `helm`, `terraform`, `nc`, `dig`, `tshark`.
- Docker images on the machine: `golang:1.27`, `rust:1.100`, `python:3.15-slim`, `node:24-slim`, `node:26-slim`, `gcc:15`, and `python:3.13-slim` (pulled by one writer). The `python:3.15-slim` image has no `make` and no C compiler; the writers ran `python3 tests/run_tests.py` in it.
