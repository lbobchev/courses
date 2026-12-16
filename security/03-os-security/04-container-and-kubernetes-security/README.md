# Container and Kubernetes security: image hygiene, Pod Security Standards and a policy checker
> **Level:** Intermediate · **Time:** 5-7 hours · **Tested with:** Python 3.13, PyYAML 6.0.3, Kubernetes Pod Security Standards (Kubernetes v1.38 documentation), NIST SP 800-190, CIS Docker Benchmark v1.9.1 (listed on the CIS site)

This module is defensive. It teaches you to find unsafe settings in files, before the files reach a build or a cluster. The tests need no Docker engine and no cluster.

## What you will build
You build `policycheck`, a small command-line tool and library. It reads two kinds of file. The first kind is a `Dockerfile`. The second kind is a Kubernetes manifest (YAML) for a Pod or for a workload that has a Pod template.

The tool checks a `Dockerfile` against seven image-hygiene rules (`DF001` to `DF007`). It checks a Pod against the controls of the Pod Security Standards. These are the "baseline" and "restricted" profiles. Each finding has a rule id, a severity, the official control name, a message, and a location. The tool prints a JSON report. The exit code tells a CI job (a continuous integration job) whether it must fail the build.

## What you will learn
- Name the five risk areas of NIST SP 800-190: image, registry, orchestrator, container, and host operating system.
- Write a `Dockerfile` that uses a minimal base image, a pinned digest, a non-root user, and no secret in a layer.
- Explain what Docker rootless mode changes and what it does not change.
- Name the three Pod Security Standards profiles and the controls of the "restricted" profile.
- Set a `securityContext` that satisfies the "restricted" profile.
- Use Pod Security Admission labels to warn, audit, and enforce.
- Explain what a network policy does and why a default-deny policy is the first step.
- Describe admission control, image scan, and image signature as controls in a delivery pipeline.
- Write a policy checker with tests, and map each rule to a standard.

## Before you start
### Prerequisites (skills)
- You can read a `Dockerfile` and you know the instructions `FROM`, `RUN`, `COPY`, `USER`, and `ENV`.
- You can read a Kubernetes manifest. You know the kinds `Pod` and `Deployment`.
- You can write Python functions, use lists and dictionaries, and run `python3 -m unittest`.
- Recap: a container is a normal Linux process. The kernel limits what it sees (namespaces), what it can use (control groups, or cgroups), and what it can do (capabilities and system call filters). A container image is a stack of read-only layers. Every instruction that changes the file system adds one layer.

### Setup
1. Make sure that you have Python 3.13 or newer and GNU Make.
2. Go to the `project/` folder and install the one dependency in a virtual environment:
```bash
cd project
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt     # PyYAML==6.0.3
```
3. If the system Python already has PyYAML, you can skip the virtual environment.
4. Run the tests. At the start, they fail. This is correct.
```bash
make test             # last line: N passed, M failed
make clean
```
5. The `solution/` folder holds the finished tool. Try it:
```bash
cd ../solution
python3 -m policycheck samples/Dockerfile.bad samples/pod-bad.yaml
python3 -m policycheck --fail-on high samples/Dockerfile.good samples/pod-restricted.yaml
```

## 1. The container threat model
- NIST SP 800-190 is the application container security guide. It was published in September 2017 and it is still the final edition.
- The guide splits the risk into five areas. Each area has its own threats and its own countermeasures.

| Area | What it covers | Example risk |
|------|----------------|--------------|
| Image | The files and metadata in the image | Known vulnerabilities, embedded secrets, untrusted base image |
| Registry | The store for images | Stale images, weak authentication, insecure connection |
| Orchestrator | The system that schedules containers (for example Kubernetes) | Unbounded administrative access, mixed trust levels on one node |
| Container | The running process | Escape to the host, too many privileges, no resource limits |
| Host operating system | The kernel and the services below the container | A shared kernel, a large attack surface, a bad file permission |

- A container is not a virtual machine. All containers on a node share one kernel. A kernel flaw can affect every container.
- For this reason, you reduce privileges first. A container that has no extra privileges has a smaller blast radius.
- This module covers image and container risks in detail. It covers orchestrator risks through the Pod Security Standards, network policies, and admission control.

## 2. What isolates a container
- Namespaces give a process its own view of process IDs, network, mount points, host name, and users.
- Control groups (cgroups) limit memory, CPU, and input and output. They stop one container from using all the resources of a node.
- Capabilities split the power of root into small parts. Docker gives a container a reduced default set. The best practice is to remove every capability that the program does not need.
- A seccomp profile filters system calls. The profile `RuntimeDefault` blocks a set of risky calls.
- A mandatory access control system (AppArmor or SELinux) adds a policy that the kernel enforces.
- Each layer limits what an attacker can do after a flaw in the application. No single layer is enough.
- Docker says that containers are secure by default, when the process runs as a non-privileged user. Extra hardening adds more layers.

## 3. Image hygiene
Every setting in this section maps to a rule of the tool.

### 3.1 A minimal base image
- A small image has fewer packages. Fewer packages mean fewer vulnerabilities and fewer tools for an attacker.
- Use a multi-stage build. The first stage has the compiler and the build tools. The last stage has only the program and its runtime files.
- Choose a trusted base. Docker recommends Docker Official Images, Verified Publisher images, and Docker-Sponsored Open Source images.
- Distroless images and `scratch` hold no shell and no package manager. They are a good fit for static programs (for example Go).

### 3.2 Pin the tag and the digest (`DF001`, `DF002`)
- A tag is a mutable pointer. The publisher can move `ubuntu:24.04` to a new image at any time.
- The tag `latest` is the worst case, because it changes without a signal. A `FROM` line with no tag means `latest`.
- A digest names the exact content of an image. The form is `image:tag@sha256:<64 hex characters>`.
- Pin the digest and keep the tag for people to read. A bot such as Dependabot can then open a pull request when a new digest appears.
- Rebuild on a schedule. A pinned image does not get security fixes until you update the digest.

```dockerfile
FROM golang:1.24@sha256:<digest> AS build
FROM gcr.io/distroless/static-debian12:nonroot@sha256:<digest>
```

### 3.3 Run as a non-root user (`DF003`)
- If a `Dockerfile` has no `USER` instruction, the process runs as root (user ID 0) inside the container.
- Root in a container is not the same as root on the host. It is still dangerous, because a kernel or runtime flaw can turn it into host root.
- Create a user with a fixed user ID and group ID. Then switch with `USER 10001:10001`. Avoid `sudo`.
- A numeric user ID lets Kubernetes check the value without reading `/etc/passwd`.
- Only the final stage counts. The build stage can run as root, because it does not ship.

### 3.4 No secret in a layer (`DF005`)
- Every layer stays in the image. Anyone who can pull the image can read `docker history` and the layer files.
- Values from `ENV` and `ARG` persist in the final image. Docker says this in its documentation on build secrets.
- A file that you add and later delete is still in the earlier layer.
- Use a build secret. It exists only during one `RUN` step.

```bash
docker build --secret id=npmrc,src=$HOME/.npmrc .
```
```dockerfile
RUN --mount=type=secret,id=npmrc,target=/root/.npmrc npm ci
```

- Pass runtime secrets at run time. Use a secret store or a mounted file, not the image.
- The tool flags `ENV` and `ARG` names that hold `PASSWORD`, `SECRET`, `TOKEN`, `API_KEY`, or `PRIVATE_KEY`. A name check finds only the obvious cases. A secret scanner is a second control.

### 3.5 Careful downloads (`DF004`, `DF006`, `DF007`)
- `ADD https://...` fetches a file that nobody checks. Docker advises `COPY` for local files. Use `ADD` for a remote file only with a checksum.
- `curl ... | sh` runs code that you did not read, and a broken download runs half a script. Download to a file, verify a checksum or a signature, then run it.
- `chmod 777` lets every process write the path. Use the least mode that works, for example `755` for a directory and `644` for a file.

### 3.6 Other habits
- Use `.dockerignore` to keep `.git`, `.env`, and key files out of the build context.
- Install only the packages that you need. Put `apt-get update` and `apt-get install` in the same `RUN` instruction.
- Add a `HEALTHCHECK` or a Kubernetes probe, so a broken process does not stay in service.

## 4. The Docker daemon and rootless mode
- The Docker daemon normally runs as root. Anyone who can use its socket (`/var/run/docker.sock`) can start a privileged container. This is root on the host.
- Add a user to the `docker` group only when you accept that this user is root on the host.
- Never expose the daemon API on the network without TLS. Docker does not permit plain HTTP for a remote API.
- Never mount the Docker socket into a container, unless the container is part of a trusted build system.
- Rootless mode runs the daemon and the containers as a non-root user, inside a user namespace. A flaw in the daemon or the runtime then gives the attacker only that user.
- Rootless mode avoids setuid and file-capability binaries, except `newuidmap` and `newgidmap`.
- Prerequisites: the `newuidmap` and `newgidmap` programs (usually the `uidmap` package) and at least 65,536 subordinate user IDs and group IDs for the user in `/etc/subuid` and `/etc/subgid`.
- Install with `dockerd-rootless-setuptool.sh install`, as a normal user. Then run `docker info` and check for the "rootless" context.
- If a system-wide daemon is still running, you still use rootful Docker. Stop it first.
- Rootless mode has limits (for example, some network and storage features differ). Read the current limits before you move a workload.
- User namespace remapping (`userns-remap`) is a related feature. It maps container root to an unprivileged host user, but the daemon still runs as root.

## 5. Benchmarks and baselines
- The CIS Benchmarks are consensus configuration guides. CIS publishes a Docker benchmark and several Kubernetes benchmarks. The Kubernetes ones include benchmarks for managed services such as GKE, EKS, and AKS.
- A benchmark item has an id, a rationale, an audit step, and a remediation step. Most have a profile level. Level 1 is the basic set that has a small effect on operations. Level 2 is for higher assurance.
- The Docker benchmark has sections for the host, the daemon, the daemon files, images, the container runtime, and operations. Examples: do not run containers as root, do not use privileged containers, restrict capabilities.
- The Kubernetes benchmarks cover the control plane, `etcd`, the control plane configuration, the worker nodes, and policies (RBAC, Pod security, network policy, secrets).
- Use a scanner that implements the benchmark (for example `kube-bench`, or a cloud service) to audit a cluster. A scanner reads the live system. The tool in this module reads files.
- A benchmark is a baseline. It does not replace a threat model.

## 6. The Pod Security Standards
The Kubernetes project defines three profiles. Each profile is cumulative.

| Profile | Meaning |
|---------|---------|
| `privileged` | No restrictions. It allows known privilege escalations. Use it only for trusted system workloads. |
| `baseline` | Minimal restrictions. It blocks known privilege escalations. It allows the default Pod configuration. |
| `restricted` | Strong restrictions. It follows current hardening practice. It includes every baseline control. |

### 6.1 Baseline controls
The controls below are the exact names in the Kubernetes documentation. The rule id is the id in this tool.

| Control | Forbidden or required value | Rule id |
|---------|-----------------------------|---------|
| HostProcess | `windowsOptions.hostProcess` must be unset or `false` | `PSS-B09` |
| Host Namespaces | `hostNetwork`, `hostPID`, `hostIPC`, `hostCgroupNamespace` unset or `false` | `PSS-B01` |
| Privileged Containers | `privileged` unset or `false` | `PSS-B02` |
| Capabilities | `capabilities.add` only from a short list (for example `CHOWN`, `KILL`, `NET_BIND_SERVICE`, `SETUID`) | covered by `PSS-R06` |
| HostPath Volumes | `hostPath` volumes are forbidden | `PSS-B03` |
| Host Ports | `hostPort` unset or `0` | `PSS-B04` |
| AppArmor | profile type unset, `RuntimeDefault`, or `Localhost` | `PSS-B08` |
| SELinux | type unset or one of `container_t`, `container_init_t`, `container_kvm_t`, `container_engine_t`; user and role unset | `PSS-B07` |
| `/proc` Mount Type | `procMount` unset or `Default` | `PSS-B05` |
| Seccomp | profile must not be `Unconfined` | covered by `PSS-R05` |
| Sysctls | only a safe list (for example `net.ipv4.ip_local_port_range`, `net.ipv4.tcp_syncookies`) | `PSS-B06` |

- Newer versions add a "Host Probes / Lifecycle Hooks" control. It forbids a `host` field in probes and hooks. This tool does not check it. Read the page for your Kubernetes version.
- The wildcard `[*]` in the field paths means "every element". If one container fails, the whole Pod fails.

### 6.2 Restricted controls
The `restricted` profile adds these controls.

| Control | Required value | Rule id |
|---------|----------------|---------|
| Volume Types | each volume is one of `configMap`, `csi`, `downwardAPI`, `emptyDir`, `ephemeral`, `persistentVolumeClaim`, `projected`, `secret` | `PSS-R01` |
| Privilege Escalation | `allowPrivilegeEscalation` is `false` | `PSS-R02` |
| Running as Non-root | `runAsNonRoot` is `true` (pod or container level) | `PSS-R03` |
| Running as Non-root user | `runAsUser` is not `0` (or unset) | `PSS-R04` |
| Seccomp | `seccompProfile.type` is `RuntimeDefault` or `Localhost`; absent is not allowed | `PSS-R05` |
| Capabilities | `drop` includes `ALL`; `add` is unset or only `NET_BIND_SERVICE` | `PSS-R06` |

- A newer alpha control, "Cgroup Options", is outside this module.
- `allowPrivilegeEscalation: false` sets the kernel flag `no_new_privs`. A setuid program cannot gain more privilege.
- Pod-level and container-level values both count. A container value overrides the pod value. Your checker must compute the effective value.

### 6.3 A compliant Pod

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: restricted-example
spec:
  securityContext:
    runAsNonRoot: true
    runAsUser: 1000
    seccompProfile:
      type: RuntimeDefault
  containers:
    - name: app
      image: registry.example.com/app:1.0@sha256:<digest>
      securityContext:
        allowPrivilegeEscalation: false
        capabilities:
          drop: ["ALL"]
```

- Add `readOnlyRootFilesystem: true` and a writable `emptyDir` volume for `/tmp`. This is not part of the standard, but it is good practice.
- Set resource requests and limits. Without limits, one Pod can use all the memory of a node.
- Set `automountServiceAccountToken: false` when the Pod does not call the Kubernetes API.

## 7. Pod Security Admission
- Pod Security Admission is a built-in admission controller. It is stable since Kubernetes v1.25. It applies the standards per namespace.
- You set it with namespace labels. The label form is `pod-security.kubernetes.io/<MODE>: <LEVEL>`.

| Mode | What happens on a violation |
|------|-----------------------------|
| `enforce` | The API server rejects the Pod. |
| `audit` | The API server allows the Pod and adds an audit annotation. |
| `warn` | The API server allows the Pod and sends a warning to the user. |

- A namespace can set the three modes with three different levels. An optional label `pod-security.kubernetes.io/<MODE>-version` pins the version of the standard (for example `v1.38`, or `latest`).

```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: my-app
  labels:
    pod-security.kubernetes.io/enforce: baseline
    pod-security.kubernetes.io/audit: restricted
    pod-security.kubernetes.io/warn: restricted
```

- Roll-out plan for an existing cluster: first set `warn` and `audit` to `restricted`. Read the warnings and fix the manifests. Then set `enforce`.
- `audit` and `warn` also check workload resources such as a `Deployment`. `enforce` checks only the Pod objects that the controller creates.
- Exemptions are static settings of the admission controller. They can name users, runtime classes, and namespaces. An exempt request is ignored completely.
- Do not exempt the service account of a controller. That exempts every user who can create the workload.
- Pod Security Admission checks only Pods. It cannot check image names or custom rules. Use a policy engine for those rules (section 9).

## 8. Network policies
- By default, every Pod can talk to every other Pod. A flat network lets an attacker move sideways.
- A `NetworkPolicy` selects Pods and lists the traffic that is allowed. A Pod that has a policy for a direction denies all other traffic in that direction.
- A `NetworkPolicy` object works only when the network plug-in (the CNI plug-in) enforces it. Without enforcement, the API server accepts the object and nothing happens.
- Policies are additive. The allowed set is the union of all policies that select the Pod. A connection needs the sender egress rule and the receiver ingress rule.
- Step one: a default-deny policy in each namespace.

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny-all
spec:
  podSelector: {}
  policyTypes:
    - Ingress
    - Egress
```

- Step two: add small allow rules. Remember DNS egress, or name resolution stops.
- Network policies work at layers 3 and 4. For identity-based rules and encryption between services, use a service mesh or a plug-in that has these functions.

## 9. Admission control, scan and signature
Controls work best at several points of the delivery path.

| Point | Control | Purpose |
|-------|---------|---------|
| Source | Linter for `Dockerfile` and manifests (this module) | Fail early, before a build |
| Build | Image scan for known vulnerabilities; software bill of materials (SBOM) | Find vulnerable packages |
| Build | Image signature | Prove who built the image |
| Registry | Access control, retention, scan on push | Keep images trusted |
| Admission | Pod Security Admission, policy engine | Stop a bad Pod from starting |
| Runtime | Seccomp, AppArmor or SELinux, read-only file system | Limit damage |

- An image scan compares the packages in the image with a database of known vulnerabilities. It finds only known issues. It reports false positives. Use the result to decide, not as a pass or fail alone.
- An image signature proves origin and integrity. With Sigstore `cosign` keyless signing, a short-lived certificate ties an ephemeral key to an identity (for example a CI workflow). A public log (Rekor) records the event. The private key is destroyed after use.
- A signature is useful only when something verifies it. Verify in the admission step, or in the deploy step.
- `ValidatingAdmissionPolicy` is built into the API server. It is stable since Kubernetes v1.30. It uses Common Expression Language (CEL) rules. A policy has an effect only after a `ValidatingAdmissionPolicyBinding` exists. A binding sets `validationActions`: `Deny`, `Warn`, or `Audit`.

```yaml
apiVersion: admissionregistration.k8s.io/v1
kind: ValidatingAdmissionPolicy
metadata:
  name: require-digest.example.com
spec:
  failurePolicy: Fail
  matchConstraints:
    resourceRules:
      - apiGroups: [""]
        apiVersions: ["v1"]
        operations: ["CREATE", "UPDATE"]
        resources: ["pods"]
  validations:
    - expression: "object.spec.containers.all(c, c.image.contains('@sha256:'))"
      message: "Every image must be pinned by digest."
```

## 10. The NSA and CISA Kubernetes Hardening Guide
- The NSA and CISA published the guide as a joint technical report. Version 1.2 is dated August 2022.
- Its main themes are: scan containers and Pods for vulnerabilities and misconfiguration; run containers and Pods with the least privilege; use network separation and firewalls; use strong authentication and authorization; use log auditing; update and upgrade regularly.
- The themes match the controls in this module. A restricted Pod is the "least privilege" theme. A default-deny policy is the "network separation" theme.
- The guide is older than the current Kubernetes releases. Use it for the structure of the problem. Use the Kubernetes documentation for exact field names and for current defaults.

## 11. Standards map

| Item id | Item name | Where this module covers it |
|---------|-----------|-----------------------------|
| NIST SP 800-190, 4.1 | Image countermeasures (vulnerabilities, secrets, trusted sources) | Sections 3 and 9; rules `DF001` to `DF007` |
| NIST SP 800-190, 4.2 | Registry countermeasures | Section 9 |
| NIST SP 800-190, 4.3 | Orchestrator countermeasures | Sections 6 to 8 |
| NIST SP 800-190, 4.4 | Container countermeasures | Sections 2, 3.3, and 6; rules `PSS-R02` to `PSS-R06` |
| NIST SP 800-190, 4.5 | Host OS countermeasures | Sections 2 and 4 |
| Kubernetes PSS | baseline profile | Section 6.1; rules `PSS-B01` to `PSS-B09` |
| Kubernetes PSS | restricted profile | Section 6.2; rules `PSS-R01` to `PSS-R06` |
| CIS Docker Benchmark | image and runtime settings | Sections 3, 4, and 5 |
| CIS Kubernetes Benchmark | policies section | Sections 5 to 8 |
| NSA and CISA Kubernetes Hardening Guide v1.2 | Pod hardening, network separation | Sections 6 to 8 and 10 |
| OWASP Docker and Kubernetes cheat sheets | Hardening checklists | Not read for this edition; see "Going further" |

- The section numbers of NIST SP 800-190 in the table follow the document structure from memory. They are not confirmed. Use the names.

## Project tasks
Open the `project/` folder. Each `TODO(n)` in the code matches the task `n`.
1. `TODO(1)`, `policycheck/dockerfile.py`: write `parse_instructions`. Return a list of `(line_number, KEYWORD, args)`. The line number is the first line of the instruction. Join lines that end with `\`. Skip comments and blank lines. Make the keyword upper case.
2. `TODO(2)`, `check_from`: for each external `FROM` image, report `DF001` (high) if there is no digest and the tag is missing or `latest`. Report `DF002` (low) if there is no digest. Ignore `scratch`, earlier stage names, and images with a `$` variable. A port in a registry name (`host:5000/app`) is not a tag.
3. `TODO(3)`, `check_user`: look only at the final stage. Report `DF003` (high) if there is no `USER`, or the last `USER` is `root` or `0` (also `0:0`).
4. `TODO(4)`, `policycheck/pods.py`: write `iter_pod_specs`. For a `Pod`, a `Deployment`, and a `CronJob` (and the other kinds in `POD_PATHS`), return `[(label, pod_spec)]`. The label is `Kind/name`. For other kinds, return an empty list.
5. `TODO(5)`: write `check_privilege_escalation`, `check_run_as_non_root`, and `check_run_as_user`. A container value overrides a pod value. A missing `allowPrivilegeEscalation` is a finding. Look in `containers`, `initContainers`, and `ephemeralContainers`.
6. `TODO(6)`: write `check_seccomp` and `check_capabilities`. An absent seccomp profile is a finding. The profile can be on the pod or on the container.
7. `TODO(7)`, `policycheck/report.py`: write `build_report` and `exit_code`. Sort findings by severity (highest first), then by rule id, then by location. Count the findings for each severity. `exit_code(findings, fail_on)` returns `1` if any finding has the severity `fail_on` or higher.

Rules for the work:
- Read the failing tests first. Each test name states one rule.
- Do not change the files in `tests/`.
- Do not add a rule that the tests do not ask for, until all tests pass.

## Run the tests
```bash
make test
```
- The last line has the form `N passed, M failed`. In `project/`, at the start, you see `9 passed, 47 failed`.
- In `solution/`, you see `56 passed, 0 failed`.
- `make check` runs the tool on the clean samples and returns exit code `0`.
- `make clean` removes the `__pycache__` folders.

## Common mistakes
- Pinning only a tag and not a digest. A tag can move.
- Putting a secret in `ARG` because "it is only for the build". It stays in the image history.
- Using `USER root` in the last stage after a package install. Switch back to a non-root user.
- Setting `runAsNonRoot: true` with an image that has no numeric user. The kubelet cannot verify the user. Set `runAsUser`.
- Reading only the container-level field. The pod-level `securityContext` also counts.
- Setting `drop: ["NET_RAW"]` and calling it done. The restricted profile needs `ALL` in the drop list.
- Creating a `NetworkPolicy` in a cluster whose network plug-in ignores it.
- Enabling `enforce` in a namespace before a `warn` period. The result is failed deployments.
- Exempting a controller service account from Pod Security Admission.
- Treating a clean linter run as proof of safety. The tool checks files. It does not see the running cluster.

## Going further
- Add the "Host Probes / Lifecycle Hooks" control and the AppArmor annotation form for your Kubernetes version.
- Add a rule for `imagePullPolicy` and for images without a digest in manifests.
- Add `readOnlyRootFilesystem`, resource limits, and `automountServiceAccountToken` as extra (non-standard) rules with a `--profile extra` flag.
- Read the Pod Security Standards page for your cluster version and update the allowed lists.
- Run the tool in CI on every pull request, with `--fail-on high`.
- Read the OWASP Docker Security and Kubernetes Security cheat sheets and map more rules.
- Try rootless Docker on a test machine and list what stops working.

## Verification status
- `make test` in `solution/`: `56 passed, 0 failed`.
- `make test` in `project/`: `9 passed, 47 failed` (the starter fails on purpose).
- `diff -r project/tests solution/tests`: no difference.
- `make check` in `solution/`: exit code 0.
- NOT RUN: a Docker build and a real cluster. The module does not need them. The rootless mode text comes from the Docker documentation and was not run on a machine.
- NOT RUN: the `ValidatingAdmissionPolicy` example against a cluster. It follows the form on the Kubernetes page. The `contains` rule is the author's own example.

## Sources
- https://csrc.nist.gov/pubs/sp/800/190/final - NIST SP 800-190 "Application Container Security Guide", published September 2017, final (checked 2026-12-16).
- https://kubernetes.io/docs/concepts/security/pod-security-standards/ - names, fields, and allowed values of the Privileged, Baseline, and Restricted controls; example restricted Pod (checked 2026-12-16).
- https://kubernetes.io/docs/concepts/security/pod-security-admission/ - modes `enforce`, `audit`, `warn`; label names; stable since v1.25; exemptions (checked 2026-12-16).
- https://kubernetes.io/docs/concepts/services-networking/network-policies/ - the policies are additive; a CNI plug-in must enforce them; default-deny manifests (checked 2026-12-16).
- https://kubernetes.io/docs/reference/access-authn-authz/validating-admission-policy/ - CEL policies, binding, `validationActions`, stable since v1.30 (checked 2026-12-16).
- https://media.defense.gov/2022/Aug/29/2003066362/1/1/0/CTR_KUBERNETES_HARDENING_GUIDANCE_1.2_20220829.PDF - NSA and CISA Kubernetes Hardening Guide, version 1.2, August 2022: title and version checked; the list of themes in section 10 is not confirmed against the PDF text (checked 2026-12-16).
- https://docs.docker.com/engine/security/rootless/ - what rootless mode is, prerequisites, install command, the `uidmap` programs, 65,536 subordinate IDs (checked 2026-12-16).
- https://docs.docker.com/engine/security/ - namespaces, cgroups, daemon attack surface, capabilities, TLS for the API (checked 2026-12-16).
- https://docs.docker.com/build/building/best-practices/ - pin digests, multi-stage builds, non-root `USER`, `COPY` over `ADD`, `.dockerignore` (checked 2026-12-16).
- https://docs.docker.com/build/building/secrets/ - why `ARG` and `ENV` leak secrets; `--secret` and `RUN --mount=type=secret` (checked 2026-12-16).
- https://docs.sigstore.dev/cosign/signing/overview/ - keyless signing, short-lived certificate, Rekor log (checked 2026-12-16).
- https://www.cisecurity.org/cis-benchmarks - CIS Docker benchmark and the Kubernetes benchmarks exist; the page lists Docker 1.9.1 (checked 2026-12-16). Profile levels and section names of the benchmarks are not confirmed on this page.
- Not read in this edition: the CIS Benchmark documents (they need a free registration) and the OWASP cheat sheets. The text about their content is the author's summary.

Content without a source is the author's own design.
