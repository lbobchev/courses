# Cloud Native Foundations and Standards

> **Level:** Beginner · **Time:** 3-4 hours (reading and exercises) · **Tested with:** reading module, no code. Facts checked against the official pages on 2026-12-16 (Kubernetes 1.38, Gateway API v1.7.0, OCI runtime-spec 1.3.0, SLSA 1.2, FOCUS 1.5)

## What you will build

This module has no code. You build three documents:

- a one-page decision table for your own system that shows which standard you need now and which standard you need later,
- a map of the shared responsibility for one workload that you know,
- a short architecture review of that workload against the well-architected pillars.

You also get a reference table of the open standards that cloud native software uses. Each row has the owner, the current version, and the moment when you need the standard.

## What you will learn

- Explain the definition of "cloud native" from the Cloud Native Computing Foundation (CNCF).
- Tell the service models apart (IaaS, PaaS, CaaS, FaaS, SaaS), and say who runs what in each model.
- Draw the line of the shared responsibility model for a given service.
- Read the CNCF project maturity levels (sandbox, incubating, graduated) and use them to judge a tool.
- Name the open standard for each part of a cloud native system, and its current version.
- Use the pillars of the well-architected frameworks as a review checklist.
- Describe what platform engineering is and what a platform must offer to its users.

## Before you start

Prerequisites (skills):

- You know what a web service is, and what an HTTP request is.
- You know what a virtual machine is, and what a process is.
- You can read a short technical document in English.

Setup:

1. Make a folder for your notes. Make three empty files: `decision-table.md`, `responsibility-map.md`, `review.md`.
2. Choose one workload that you know well. It can be a service from your work or a small project. Use it for all exercises.
3. Open the Sources section at the end. Each version in this module has a source and a check date.

A short note about versions: standards change. This module gives the version that the official page showed on 2026-12-16. Check the page again before you write a version into a contract or a policy.

## 1. What "cloud native" means

The CNCF publishes a definition of cloud native. The text is in the `cncf/toc` repository on GitHub. The current text is version 1.1.

In your own words, the definition says this:

- Cloud native practices help an organization build and run scalable workloads in public, private, and hybrid clouds.
- The systems are loosely coupled. They are secure, resilient, manageable, sustainable, and observable.
- With strong automation, these systems let teams make frequent, predictable changes that have a high impact and need little manual work (the definition calls this work "toil").

The definition names these technologies as examples: containers, service meshes, multi-tenancy, microservices, immutable infrastructure, serverless, and declarative APIs. The list is not complete. The definition does not say that you must use Kubernetes.

Three points that people often miss:

1. "Cloud native" describes how you build and run software. It does not describe where the servers are.
2. A system that runs in a cloud but needs a manual change for each release is "cloud hosted". It is not cloud native.
3. The word "sustainable" is part of the current definition. Energy and cost are design inputs, not an afterthought.

### A short test

Ask these five questions about your workload. Each "no" shows a gap.

| Question | What it checks |
|---|---|
| Can a new version go to production with no manual step? | automation |
| Can you add an instance and remove an instance with no outage? | scalability and resilience |
| Can you see why a request failed, from outside the process? | observability |
| Is the whole desired state in files in version control? | declarative APIs, immutable infrastructure |
| Do you know what each part costs and what energy it uses? | the sustainability part of the definition |

## 2. Service models and deployment models

A cloud provider offers computing at different levels. A higher level means that the provider runs more, and you control less.

| Model | You manage | The provider manages | Example products |
|---|---|---|---|
| IaaS (infrastructure as a service) | guest OS, runtime, application, data | hardware, network, virtualization | virtual machines, block storage |
| CaaS (containers as a service) | container images, workloads, configuration | cluster control plane, often the nodes | managed Kubernetes services |
| PaaS (platform as a service) | application code, data, configuration | OS, runtime, scaling | application platforms |
| FaaS (function as a service, a form of serverless) | function code, triggers | everything else, including scaling to zero | function runtimes |
| SaaS (software as a service) | your data and your users | the whole application | hosted business software |

Notes:

- CaaS is not a formal term in every vendor list. The table uses it to show the step between IaaS and PaaS.
- "Serverless" means that you do not manage servers and that you pay for use. It does not mean that no server exists.
- The classic definition of the cloud service models is NIST SP 800-145. This module did not check that document. The table above is the author's summary.

The deployment models are public cloud, private cloud, hybrid cloud (a mix of both), and multi-cloud (more than one provider). The CNCF definition names public, private, and hybrid clouds.

### Coming from another language

Each language runtime ships with a build tool and a package manager. In the cloud, the "runtime" is the platform. You package your program in a container image. The platform runs it. Java, Python, JavaScript, Go, and C# programs all use the same packaging and the same operations model.

## 3. The shared responsibility model

Every large cloud provider publishes a shared responsibility model. The idea is the same for all of them: the provider secures the cloud, and the customer secures what the customer puts in the cloud.

The AWS page states the split this way: AWS handles security "of" the cloud (hardware, software, network, and facilities). The customer handles security "in" the cloud. The size of the customer part depends on the services that the customer uses.

The AWS page also shows three kinds of control:

- **Inherited controls.** The provider gives them fully. Physical security is an example.
- **Shared controls.** The provider sets the rules for its part. The customer applies them to the customer part. Patching and staff training are examples.
- **Customer-specific controls.** Only the customer is responsible. An example is the zone where data is routed inside the customer environment.

How the split moves with the service model:

| Task | IaaS | CaaS | PaaS | SaaS |
|---|---|---|---|---|
| Physical security | provider | provider | provider | provider |
| Guest OS patches | customer | customer or provider (depends on the node type) | provider | provider |
| Container image content | customer | customer | customer | provider |
| Application code | customer | customer | customer | provider |
| Identity and access | customer | customer | customer | customer |
| Data classification and backup choice | customer | customer | customer | customer |

Two rules help in practice:

1. The customer is always responsible for identity, access, and data. No service model changes this.
2. Read the provider page for each service that you use. The exact split can differ between two services of the same provider.

Example box (names only, not a recommendation): AWS, Microsoft Azure, and Google Cloud each publish a shared responsibility page for their services. The wording differs. The principle does not.

## 4. The CNCF and its landscape

The CNCF is part of the Linux Foundation. It hosts open-source projects of the cloud native ecosystem. Its mission is to grow the adoption of the cloud native paradigm with a vendor-neutral, open-source ecosystem.

### Maturity levels

Each CNCF project has one of three levels. The CNCF project metrics page describes them:

| Level | Meaning |
|---|---|
| Sandbox | experimental; not yet widely tested in production |
| Incubating | used successfully in production by a small number of users; a healthy pool of contributors |
| Graduated | stable, widely adopted, and ready for production |

To move up a level, a project must show to the Technical Oversight Committee (TOC) that it is sustainable. The TOC looks at adoption, the rate of change, and committers from more than one organization.

How to use the levels:

- Do not treat "sandbox" as "bad". Treat it as "check the risk yourself".
- A graduated project still can stop. Check the date of the last release and the number of maintainers.
- A CNCF level is not a security audit. Read the security documents of the project.

### The landscape

The CNCF Landscape (`landscape.cncf.io`) lists projects and products in groups: provisioning, runtime, orchestration and management, app definition and development, observability and analysis, and platform. Use the landscape to find options. Do not use it to choose. A choice needs your requirements, your skills, and a test.

### A lesson from the ingress-nginx retirement

In November 2025, the Kubernetes project announced the retirement of the `ingress-nginx` controller. On 2026-01-29, the Kubernetes Steering Committee and the Security Response Committee published a statement. The statement said that best-effort maintenance continues until March 2026. After that date, the project gives no more releases, no bug fixes, and no security fixes. The recommended path is the Gateway API, or another ingress controller. Existing deployments continue to run, but they get no updates.

The lesson: a popular open-source component can lose its maintainers. Write down for each critical dependency who maintains it, and what your exit path is.

## 5. The standards map

This table is the core of the module. It lists the open standards that cloud native software uses. The version is the one that the official page showed on 2026-12-16. "Not checked" means that this module did not read the page.

| Area | Standard or specification | Owner | Current version (checked) | You need it when |
|---|---|---|---|---|
| Definition | Cloud Native Definition | CNCF | v1.1 | you explain or measure "cloud native" |
| Application design | The Twelve-Factor App | the twelve-factor project | the text on 12factor.net says "last updated 2017"; an updated text is in progress in a GitHub repository (CC BY 4.0) | you design any service |
| Images and runtimes | OCI Runtime Specification | Open Container Initiative (OCI) | v1.3.0 | you build or choose a container runtime |
| | OCI Image Specification | OCI | v1.1.1 | you build images or read manifests |
| | OCI Distribution Specification | OCI | v1.1.1 | you run or use a registry |
| Orchestration | Kubernetes | Kubernetes project (CNCF) | 1.38 (released 2026-12-16); 1.37 and 1.36 also supported | you run workloads on a cluster |
| Ingress | Gateway API | Kubernetes SIG Network | v1.7.0 | you route traffic into a cluster |
| Pod security | Pod Security Standards | Kubernetes | three profiles: privileged, baseline, restricted | you harden workloads |
| Telemetry | OpenTelemetry specification | CNCF | latest release listed: v1.63.0 (23 November; the page shows no year) | you collect logs, metrics, and traces |
| Trace headers | W3C Trace Context | W3C | Recommendation, Level 1 (23 November 2021) | services call each other |
| Metrics format | Prometheus text format and OpenMetrics | Prometheus project | text format 0.0.4; OpenMetrics 1.0 (2.0 is a draft) | you expose metrics |
| Reliability | Google SRE books (SLO, error budget) | Google | no version (books) | you set reliability targets |
| Delivery metrics | DORA software delivery metrics | DORA (Google Cloud) | five metrics: change lead time, deployment frequency, failed deployment recovery time, change fail rate, deployment rework rate | you measure delivery |
| Delivery model | OpenGitOps principles | OpenGitOps (CNCF) | v1.0.0 | you deploy from Git |
| Supply chain | SLSA | OpenSSF | v1.2 (build track and source track) | you must prove how an artifact was built |
| | in-toto | CNCF | not checked | you sign statements about build steps |
| | Sigstore | OpenSSF | not checked | you sign artifacts without long-lived keys |
| | SPDX | Linux Foundation | 3.0 (ISO/IEC 5962:2021 is the identifier on the page) | you must publish a bill of materials |
| | CycloneDX | OWASP / Ecma | 1.7 (Ecma-424) | you must publish a bill of materials |
| Events | CloudEvents | CNCF | latest spec release: v1.0.2 (5 February 2022) | services exchange events |
| Cost | FinOps Framework | FinOps Foundation | current material dated March 2026 (poster v3) | you manage cloud spend |
| Billing data | FOCUS | FinOps Foundation | v1.5 | you compare bills from many providers |
| Carbon | Software Carbon Intensity (SCI) | Green Software Foundation | ISO/IEC 21031:2024 (the foundation specification page describes v1.1.0) | you report software carbon |

How to read the table:

1. A standard is not a product. Many products implement one standard.
2. A "current version" can be newer in a month. The table shows a date to remind you.
3. You do not need every row on day one. The "You need it when" column is the trigger.

### The twelve factors

The Twelve-Factor App has twelve factors: codebase, dependencies, config, backing services, build-release-run, processes, port binding, concurrency, disposability, dev/prod parity, logs, and admin processes. The 12factor.net text says "Last updated 2017". The GitHub repository `twelve-factor/twelve-factor` says that an updated text will replace the current version. The repository does not name new factors in the page that this module read. Use the twelve factors as a checklist, and read the new text when the project publishes it.

### The OCI specifications

Three OCI specifications cover the life of a container:

- The **image specification** defines the format of an image: a manifest, a configuration, and layers.
- The **runtime specification** defines how a runtime starts a container from an unpacked image.
- The **distribution specification** defines the HTTP API of a registry (push and pull).

These specifications are the reason that an image built by one tool runs in another runtime.

### Kubernetes versions

The Kubernetes releases page shows the support window. On 2026-12-16 the page listed:

| Minor version | Latest patch (date) | End of life |
|---|---|---|
| 1.38 | 1.38.0 (2026-12-16) | 2028-02-28 |
| 1.37 | 1.37.4 (2026-12-08) | 2027-10-28 |
| 1.36 | 1.36.8 (2026-12-08) | 2027-06-28 |
| 1.35 | 1.35.12 (2026-12-08) | 2027-02-28 |

The page says that the project maintains release branches for the three newest minor versions. It still lists patches for 1.35. Plan your cluster upgrades before the end-of-life date of your minor version.

## 6. The well-architected frameworks

The three large cloud providers each publish a "well-architected" framework. It is a set of questions and best practices that you use to review a workload. The frameworks are vendor documents. Their ideas apply to any cloud.

| Framework | Pillars |
|---|---|
| Azure Well-Architected Framework (5 pillars) | Reliability, Security, Cost Optimization, Operational Excellence, Performance Efficiency |
| Google Cloud Well-Architected Framework (6 pillars) | Operational excellence, Security (privacy and compliance), Reliability, Cost optimization, Performance optimization, Sustainability |
| AWS Well-Architected Framework (6 pillars) | Operational excellence, Security, Reliability, Performance efficiency, Cost optimization, Sustainability |

The AWS pillar list in this table is not confirmed. The AWS page was reachable (last updated 2026-11-16), but its pillar page returned an error in this check. The AWS landing page describes a framework for secure, reliable, efficient, cost-effective, and sustainable workloads, which agrees with the list.

Common ground of all three:

- Reliability: the workload works when parts fail, and recovers.
- Security: the workload protects data and resists attack.
- Cost: you pay for what gives value.
- Operations: you can deploy, observe, and change the workload safely.
- Performance: the workload meets its latency and throughput goals with the right resources.
- Sustainability: the workload uses energy and resources with care (two of the three frameworks have it as a pillar).

How to run a review:

1. Choose one pillar for the session.
2. Write the questions of the pillar as a list.
3. Answer each question with a fact, not an opinion. For example, "The last restore test was on 2026-10-02 and took 41 minutes".
4. Mark each answer as a risk or not a risk.
5. Make a ticket for each risk. Give it an owner.

The AWS page says that a review is a "constructive conversation", not an audit. It also advises that architecture capability should move to the teams that build the workloads. Teams then need shared standards and automatic checks (guardrails). This idea leads to platform engineering.

### Trade-offs

The pillars pull against each other. More replicas improve reliability and raise cost. Stronger isolation improves security and can reduce performance. The Azure site has a "tradeoffs" page for each pillar. Write each trade-off down as a decision, with the reason and the date.

## 7. Platform engineering in overview

When every team builds its own pipeline, cluster setup, and monitoring, the same work is done many times. Platform engineering builds a shared layer for this work.

The CNCF Platforms White Paper describes a platform for cloud native computing as an integrated collection of capabilities. These capabilities are defined and presented according to the needs of the users of the platform. The key attributes are:

- **Platform as a product.** The platform team treats developers as customers.
- **User experience.** The platform has consistent interfaces: web portal, command line, and API.
- **Documentation and onboarding.** The platform has guides, examples, and "golden paths" (ready workflows for common tasks).
- **Self-service.** Users get capabilities without a ticket.
- **Reduced cognitive load.** The platform hides the details that a product team does not need to know.
- **Optional and composable.** Teams use the parts that they need.
- **Secure by default.** The platform builds in compliance and checks.

A simple platform for a small company can be:

1. a template repository with a `Dockerfile`, a pipeline, and Kubernetes manifests,
2. a policy checker in the pipeline (for example a linter for manifests),
3. one shared observability stack,
4. a short document with the golden path.

Warning signs of a bad platform: a mandatory ticket for each change, no documentation, no owner, and no way to opt out.

## 8. How the standards connect

One request through a cloud native system touches many standards:

1. A developer pushes code. The pipeline builds an image (OCI image specification). The build step records its provenance (SLSA) and a bill of materials (SPDX or CycloneDX).
2. The image goes to a registry (OCI distribution specification).
3. A Git repository holds the desired state. A controller applies it to the cluster (OpenGitOps).
4. Kubernetes runs the pods. Pod Security Standards limit what the pods can do.
5. A client sends a request. The Gateway API routes it to a Service.
6. Each service passes a `traceparent` header on (W3C Trace Context). Each service sends telemetry with OpenTelemetry.
7. Services publish events in the CloudEvents format.
8. The bill arrives in a FOCUS-format file. The team reads cost and carbon per unit of work.

You can learn each part alone.

## Project tasks

These are reading exercises. Write the answers in your three files.

1. **Definition check.** Answer the five questions of the short test in section 1 for your workload. For each "no", write one action and the standard from the table that helps.
2. **Decision table.** Copy the table of section 5 into `decision-table.md`. Delete the rows that you do not need. For each row that remains, write "now", "next year", or "never", and the reason in one sentence.
3. **Responsibility map.** In `responsibility-map.md`, list ten security tasks of your workload (for example "patch the base image"). For each task, write who does it: provider, customer, or both. Name the service model.
4. **Maturity check.** Choose three open-source tools that your workload uses. Find each tool on `landscape.cncf.io` or the CNCF project page. Write the maturity level and the date of the last release. Write your exit path for each tool.
5. **Pillar review.** In `review.md`, review your workload against one pillar of one framework. Write five questions, five factual answers, and the risks.
6. **Version audit.** Find the version of Kubernetes that your cluster runs. Find its end-of-life date in the table of section 5 or on the official releases page. Write the date by which you must upgrade.
7. **Platform sketch.** Write one page that lists what a golden path for a new service in your company must include. Mark each item as "exists", "partly", or "missing".

## Run the tests

This module has no code and no tests. Use this check instead: each answer in your three files has a fact, a date, or a link as evidence, not only an opinion.

## Common mistakes

- Calling a workload "cloud native" because it runs in a cloud. Check the five questions.
- Using the maturity level as a quality mark. It describes adoption and project health, not your fit.
- Reading the shared responsibility model as "the provider does security". The customer always owns identity, access, and data.
- Copying a version number from a blog. Read the official page, and write the date of the check.
- Adopting every standard at once. Use the "You need it when" column.
- Treating Ingress and the Gateway API as the same. They are two different APIs. The Ingress API is frozen. The Gateway API is the project recommendation.

## Going further

- Read the full CNCF Platforms White Paper and list which attributes your company platform has.
- Read the AWS, Azure, and Google Cloud shared responsibility pages for one service type (for example object storage). Compare them in a table.
- Read one well-architected pillar in full and write a ten-line checklist for your team.
- Subscribe to the Kubernetes release announcements. Write down the date of each end of life for your cluster version.

## Verification status

- This module has no code. No tests ran.
- Facts were read from the official pages on 2026-12-16. See Sources.
- NOT CONFIRMED: the AWS pillar list (the pillar page returned HTTP 404 in this check; the list is from the author's knowledge).
- NOT CHECKED: NIST SP 800-145, in-toto version, Sigstore version, Google SRE book editions, OTLP version.
- The OpenTelemetry specification release and the CloudEvents release show a day and month only. The year is not confirmed.

## Sources

- https://github.com/cncf/toc/blob/main/DEFINITION.md - the Cloud Native Definition v1.1 and the technologies that it names (checked 2026-12-16)
- https://12factor.net/ - the twelve factors by name; the text says "Last updated 2017" (checked 2026-12-16)
- https://github.com/twelve-factor/twelve-factor - an updated text will replace the current one; CC BY 4.0; changes on the "next" branch (checked 2026-12-16)
- https://opencontainers.org/release-notices/overview/ - runtime-spec v1.3.0, image-spec v1.1.1, distribution-spec v1.1.1 (checked 2026-12-16)
- https://kubernetes.io/releases/ - Kubernetes 1.38 and the support table (checked 2026-12-16)
- https://gateway-api.sigs.k8s.io/guides/ - the Gateway API guide installs v1.7.0 (checked 2026-12-16)
- https://github.com/kubernetes-sigs/gateway-api/releases - v1.7.0 is marked as the latest release (checked 2026-12-16)
- https://kubernetes.io/docs/concepts/services-networking/ingress/ - the Ingress API is frozen and the project recommends the Gateway API (checked 2026-12-16)
- https://www.kubernetes.io/blog/2026/01/29/ingress-nginx-statement/ - the statement about the retirement of ingress-nginx; read as a search result summary, not the full page (checked 2026-12-16)
- https://kubernetes.io/docs/concepts/security/pod-security-standards/ - the three profiles (checked 2026-12-16)
- https://github.com/open-telemetry/opentelemetry-specification/releases - latest release v1.63.0 (checked 2026-12-16)
- https://www.w3.org/TR/trace-context/ - W3C Recommendation, Level 1, 23 November 2021 (checked 2026-12-16)
- https://prometheus.io/docs/instrumenting/exposition_formats/ - text format 0.0.4; OpenMetrics 1.0 and the 2.0 draft (checked 2026-12-16)
- https://dora.dev/guides/dora-metrics/ - the five software delivery metrics (checked 2026-12-16)
- https://opengitops.dev/ - OpenGitOps v1.0.0 and the four principles (checked 2026-12-16)
- https://slsa.dev/spec/ - SLSA v1.2 with a build track and a source track (checked 2026-12-16)
- https://spdx.dev/use/specifications/ - SPDX 3.0 (updated 2025-08-05) and ISO/IEC 5962:2021 (checked 2026-12-16)
- https://cyclonedx.org/specification/overview/ - CycloneDX 1.7 and Ecma-424 (checked 2026-12-16)
- https://github.com/cloudevents/spec/releases - latest spec release v1.0.2 (checked 2026-12-16)
- https://cloudevents.io/ - the release date of v1.0.2: 5 February 2022 (checked 2026-12-16)
- https://www.finops.org/framework/ - FinOps Framework principles, domains, phases, March 2026 material (checked 2026-12-16)
- https://focus.finops.org/focus-specification/ - FOCUS v1.5 (checked 2026-12-16)
- https://sci.greensoftware.foundation/ - the SCI formula and version 1.1.0 (checked 2026-12-16)
- https://www.iso.org/standard/86612.html - ISO/IEC 21031:2024 (found by web search; the page itself was not read) (checked 2026-12-16)
- https://www.cncf.io/project-metrics/ - the three project maturity levels (checked 2026-12-16)
- https://aws.amazon.com/compliance/shared-responsibility-model/ - security "of" and "in" the cloud; inherited, shared, and customer-specific controls (checked 2026-12-16)
- https://docs.aws.amazon.com/wellarchitected/latest/framework/welcome.html - the framework description, last updated 2026-11-16; the review is not an audit (checked 2026-12-16)
- https://learn.microsoft.com/en-us/azure/well-architected/pillars - the five Azure pillars (checked 2026-12-16)
- https://docs.cloud.google.com/architecture/framework - the six Google Cloud pillars (checked 2026-12-16)
- https://tag-app-delivery.cncf.io/whitepapers/platforms/ - the platform attributes (checked 2026-12-16)

Content without a source is the author's own design.
