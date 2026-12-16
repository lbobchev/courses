# Cloud Native Software Development: Learn-by-Doing Course

A project-based course on how to build, ship, and run cloud native services with open standards. You write small checkers and libraries that show how the standards work inside.

The course is for developers and platform engineers. It covers the twelve-factor method, containers, Kubernetes, configuration and secrets, observability, resilience, CI/CD and GitOps, infrastructure as code, supply chain security, data and messaging, and cost.

The tests need no cluster, no cloud account, and no network.

Tested with: Python 3.13.5 and Python 3.15.3 (standard library; PyYAML 6.0.3 for the modules that read YAML); Kubernetes 1.38 documentation; SQLite through `sqlite3`.

## What you need

- Experience in one programming language. The code is Python.
- Python 3.13 or newer and GNU Make. Modules 03 and 07 use PyYAML (pinned in `requirements.txt` where the module needs it).
- No Docker, `kubectl`, Terraform, or cloud account is needed for the tests. The lessons show real tools as examples; these examples were not run (see `STATUS.md`).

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

## Modules (12 modules)

| Module | Level | Time | What you build |
|--------|-------|------|----------------|
| [Cloud Native Foundations and Standards](00-foundations-and-standards/) | Beginner | 3-4 hours (reading and exercises) | A reading module with three documents: a standards decision table, a shared-responsibility map, and a one-page summary for your own system. |
| [The Twelve-Factor Service](01-twelve-factor-service/) | Intermediate | 4-5 hours | A small HTTP service with typed configuration from the environment, JSON logs, `/healthz` and `/readyz` endpoints, and graceful shutdown. |
| [Containers and Images: Build Them Small, Safe, and Traceable](02-containers-and-images/) | Intermediate | 4-5 hours | `dflint`, a `Dockerfile` linter with 10 rules, and a bad `Dockerfile` that you rewrite until the linter reports nothing. |
| [Kubernetes Workloads: Run Services Safely](03-kubernetes-workloads/) | Intermediate | 5-6 hours | `kcheck`, a policy checker for Kubernetes manifests with 10 rules, and a set of faulty manifests that you correct. |
| [Configuration and Secrets for Cloud Native Services](04-configuration-and-secrets/) | Intermediate | 4-5 hours | `cfgkit`, a layered configuration library with a typed schema, masked secrets, and safe reload. |
| [Observability: Logs, Metrics, Traces, and SLOs](05-observability/) | Intermediate | 5-6 hours | `obskit`: W3C `traceparent` and `tracestate` handling, context propagation, JSON logs with trace ids, Prometheus metrics, and error budget math. |
| [Resilience Patterns for Cloud Services](06-resilience/) | Intermediate | 5-6 hours | A token bucket, full-jitter backoff, a retry budget, an idempotency-key store, a bulkhead, and a load shedder, tested with many threads. |
| [CI/CD, GitOps, and Safe Delivery](07-ci-cd-and-gitops/) | Intermediate | 5-6 hours | `pipekit`, an auditor for GitHub Actions workflows, and a canary analysis function that promotes, holds, or rolls back. |
| [Infrastructure as Code: Plans, State, and Policy as Code](08-infrastructure-as-code/) | Intermediate | 5-6 hours | A policy checker for infrastructure plans in the JSON format of `terraform show -json`. |
| [Software Supply Chain Security: SLSA, Attestations, SBOM, and Signatures](09-supply-chain-security/) | Intermediate | 5-6 hours | A provenance statement checker and a CycloneDX SBOM comparison tool. |
| [Data and Messaging for Cloud Native Services: Outbox, Idempotency, and CloudEvents](10-data-and-messaging/) | Intermediate | 5-6 hours | The data layer of an order service with a transactional outbox, an idempotent consumer, a CloudEvents validator, and a dead-letter list. |
| [Cost and Sustainability for Cloud Native Systems: FinOps, FOCUS, and SCI](11-cost-and-sustainability/) | Intermediate | 5-6 hours | A cost analyzer for billing files in the FOCUS format, with tag allocation, unit cost, and a carbon intensity score. |

## Course layout

```
cloud/
├── 00-foundations-and-standards/
├── 01-twelve-factor-service/
├── 02-containers-and-images/
├── 03-kubernetes-workloads/
├── 04-configuration-and-secrets/
├── 05-observability/
├── 06-resilience/
├── 07-ci-cd-and-gitops/
├── 08-infrastructure-as-code/
├── 09-supply-chain-security/
├── 10-data-and-messaging/
├── 11-cost-and-sustainability/
├── README.md      # This catalog
└── STATUS.md      # State, checks not run, open points
```

## Standards and sources

- Kubernetes 1.38 documentation (current minor version on 2026-12-16); Gateway API v1.7.0.
- Open Container Initiative: image-spec v1.1.1, runtime-spec v1.3.0, distribution-spec v1.1.1.
- The Twelve-Factor App (12factor.net, last updated 2017) and OpenGitOps v1.0.0.
- OpenTelemetry specification 1.63.0, OTLP 1.12.0, semantic conventions 1.46.0, W3C Trace Context (2021).
- SLSA v1.2, in-toto Statement v1, CycloneDX 1.7 (module 09 uses 1.6 fixtures), SPDX 3.0.
- CloudEvents 1.0 (release 1.0.2).
- FOCUS 1.5 and the FinOps Framework; Software Carbon Intensity (SCI, ISO/IEC 21031:2024).
- DORA metrics for delivery performance.

Each module lists its sources in its own `Sources` section, with the date of the check.

## Course status

`STATUS.md` lists the state of every module, the checks that were not run, and the open points.
