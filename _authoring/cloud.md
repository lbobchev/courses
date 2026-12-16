# Course spec: cloud native software development (NEW folder `cloud/`)

Read `WAVE-2026-12.md` first, then `STANDARD.md` and `README-WRITER.md`.

Audience: general software developers who build services. Each module is sold alone. The course is vendor-neutral: it teaches the
open standards and shows AWS, Azure, and Google Cloud only as examples in a short box.

The base of the course is the current industry standards and best practices. Check each one on its official page and use the newest
final version: the CNCF cloud native definition, the Twelve-Factor App (the open-source edition at 12factor.net), the OCI image /
runtime / distribution specifications, the Kubernetes documentation (state the current minor version from kubernetes.io/releases),
the Gateway API, the Kubernetes Pod Security Standards, OpenTelemetry (specification, OTLP, semantic conventions), W3C Trace Context,
the Prometheus / OpenMetrics exposition format, the Google SRE books (SLO, error budget), the DORA metrics, the OpenGitOps principles,
SLSA, in-toto, Sigstore, SPDX and CycloneDX, CloudEvents, the FinOps Framework and the FOCUS specification, the Green Software
Foundation SCI (ISO/IEC 21031), the well-architected frameworks of AWS, Azure, and Google Cloud.

Code: Python standard library only (runs on Python 3.13 and 3.15). PyYAML is permitted in the modules that parse YAML (pin it in
`requirements.txt`; the local version is 6.0.3). Tests: `make test`, offline, `127.0.0.1`, port 0, no root, no Docker, no cluster.
Docker is on the build machine, but kubectl, helm, and terraform are not. A step that needs Docker or a cluster is an optional
"Going further" step and is `NOT RUN` unless you ran it.

Modules (folder names exact):

00-foundations-and-standards: reading module, no code. What "cloud native" means (the CNCF definition), the service models, the shared
   responsibility model, the CNCF landscape and project maturity levels, the standards above in one table (what, who owns it, current
   version, when you need it), the well-architected pillars, platform engineering in overview.
01-twelve-factor-service: the twelve factors with today's reading of each; configuration from the environment, stateless processes,
   port binding, logs as an event stream, disposability, `SIGTERM` and graceful shutdown, health endpoints (liveness, readiness,
   startup), dev/prod parity.
   Project: a small HTTP service (`http.server`): typed configuration from environment variables with validation, JSON logs on
   stdout, `/healthz` and `/readyz`, graceful shutdown that finishes in-flight requests after `SIGTERM`.
02-containers-and-images: the OCI specifications, layers and caches, multi-stage builds, minimal and distroless base images, non-root
   user, pinned digests, `.dockerignore`, BuildKit features (cache mounts, secret mounts), reproducible builds, image labels (the OCI
   annotations), SBOM and provenance attestations at build time, image signature in overview.
   Project: (a) a `Dockerfile` linter with 10 rules (ids, severity, line numbers); (b) the learner rewrites a bad `Dockerfile` so that
   the linter passes. Optional: build the image with Docker.
03-kubernetes-workloads: the control loop model, Pods, Deployments, Services, probes, resource requests and limits, quality of service
   classes, rolling updates, PodDisruptionBudget, HorizontalPodAutoscaler, topology spread, security context, labels (the recommended
   `app.kubernetes.io/*` labels), the Gateway API as the successor of Ingress (read the official statement about ingress-nginx),
   namespaces and quotas.
   Project: a manifest policy checker (PyYAML): probes present, requests and limits set, no `latest` tag, `runAsNonRoot`, more than one
   replica with a PodDisruptionBudget, recommended labels. The learner also corrects a set of manifests so that the checker passes.
04-configuration-and-secrets: ConfigMaps and Secrets (what base64 is not), external secret stores, the Secrets Store CSI driver and the
   External Secrets Operator in overview, workload identity (OIDC federation; SPIFFE), envelope encryption with a key management
   service, configuration layers and precedence, reload with no restart, feature flags (OpenFeature).
   Project: a configuration library: layers (defaults, file, environment), a schema with types, secret values that never print
   (`repr` and logs show a mask), reload when the file changes, and a flag evaluator with percentage rollout that is stable per user.
05-observability: logs, metrics, traces, and profiles; OpenTelemetry architecture (API, SDK, Collector, OTLP); semantic conventions;
   W3C Trace Context (`traceparent`, `tracestate`); context propagation; RED and USE methods; cardinality; SLI, SLO, error budget,
   burn-rate alerts.
   Project (standard library only): parse and create `traceparent`, propagate the context through an HTTP client and server, write
   JSON logs with `trace_id` and `span_id`, expose request metrics in the Prometheus text format, and compute an error-budget burn rate.
06-resilience: timeouts and deadlines, retries and retry storms, token bucket and leaky bucket rate limits, load shedding,
   bulkheads, circuit breaker, backpressure, idempotency keys, graceful degradation, chaos experiments (the Principles of Chaos
   Engineering), the reliability pillar guidance.
   Project (server side): a token bucket limiter with an injected clock, an idempotency-key store for a POST handler, a bulkhead
   (bounded concurrency) and a load-shedding rule; tests with many threads.
07-ci-cd-and-gitops: trunk-based development, the pipeline stages, artifacts that are built one time, the DORA metrics (read the
   newest DORA report for the current metric set), the OpenGitOps principles, pull-based delivery (Argo CD, Flux) in overview,
   progressive delivery (canary, blue-green), the hardening of GitHub Actions workflows (pin actions to a commit SHA, least-privilege
   `permissions`, OIDC in place of long-lived cloud keys, no untrusted input in `run`; read the GitHub security hardening guide).
   Project: a workflow auditor for GitHub Actions YAML (PyYAML) with those 4 rule groups, plus a canary analysis function (compare
   error rate and latency of two sets of samples; decide promote / hold / roll back).
08-infrastructure-as-code: declarative infrastructure, state and drift, plan and apply, modules, Terraform and OpenTofu (state the
   license and governance facts from the official pages), Kubernetes-native options (Crossplane) in overview, policy as code (OPA /
   Rego, Kyverno, the Kubernetes ValidatingAdmissionPolicy with CEL), secrets in state, tests for infrastructure code.
   Project: a policy checker for a plan in JSON (the `terraform show -json` format; ship fixture plans): public storage buckets,
   security groups open to `0.0.0.0/0` on admin ports, missing required tags, unencrypted volumes, and resources that the plan destroys.
09-supply-chain-security: build integrity; SLSA (the current version, tracks and levels), in-toto attestations, provenance, Sigstore
   (keyless signatures, the transparency log) in overview, SBOM formats, VEX, OpenSSF Scorecard, admission checks for signatures, the
   EU Cyber Resilience Act timeline (read the official EU page).
   Project: verify a provenance statement fixture (in-toto Statement with the SLSA provenance predicate) against a policy: expected
   builder id, source repository, subject digest equals the artifact SHA-256; plus an SBOM diff between two CycloneDX files.
10-data-and-messaging: state in a stateless world, managed databases, consistency models (CAP and PACELC in overview), events and
   commands, CloudEvents 1.0, delivery guarantees, idempotent consumers, the transactional outbox, sagas, dead-letter queues, schema
   evolution and compatibility.
   Project (`sqlite3` module): a transactional outbox with a relay, an idempotent consumer with a processed-id table, and a
   CloudEvents envelope validator (required attributes, types).
11-cost-and-sustainability: FinOps (the current Framework: principles, phases, domains), the FOCUS billing data specification (state
   the current version), cost allocation with tags and labels, unit economics, rightsizing, autoscaling (HPA, VPA, KEDA, node
   autoscalers) in overview, commitment and spot capacity, carbon awareness and the Software Carbon Intensity score.
   Project: analyze a FOCUS-format CSV fixture: cost by tag with an "unallocated" bucket, unit cost for each 1000 requests, a
   rightsizing recommendation from CPU and memory percentile samples, and an SCI calculation.

Split: agent `cloud-a` = 00 to 03; agent `cloud-b` = 04 to 07; agent `cloud-c` = 08 to 11.
