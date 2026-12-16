# Kubernetes Workloads: Run Services Safely

> **Level:** Intermediate · **Time:** 5-6 hours · **Tested with:** Kubernetes 1.38 documentation (the current minor version on 2026-12-16); Gateway API v1.7.0; Python 3.13 with PyYAML 6.0.3 (the code also targets Python 3.15). No cluster is needed.

## What you will build

You build a policy checker for Kubernetes manifests. The checker is a Python package named `kcheck`. It reads YAML files with PyYAML and applies 10 rules. The rules cover probes, resource requests and limits, image tags, the security context, a PodDisruptionBudget for services with more than one replica, and the recommended labels.

Then you use the checker on a set of manifests that has many faults. You correct them so that the checker reports no finding, in strict mode.

The tests need no cluster, no `kubectl`, and no network access.

## What you will learn

- Explain the Kubernetes control loop: desired state, observed state, and reconciliation.
- Describe Pods, Deployments, and Services, and how labels connect them.
- Write liveness, readiness, and startup probes, and choose the right one for each question.
- Set resource requests and limits. Name the quality of service (QoS) class that results.
- Configure a rolling update, a PodDisruptionBudget, a HorizontalPodAutoscaler, and a topology spread constraint.
- Harden a pod with a security context and the Pod Security Standards.
- Use the recommended `app.kubernetes.io/*` labels.
- Explain why the Gateway API replaces Ingress for new work, and what happened to `ingress-nginx`.
- Use namespaces, resource quotas, and limit ranges to share a cluster.
- Parse multi-document YAML safely and write rules over nested data.

## Before you start

Prerequisites (skills):

- You can read YAML (mappings, lists, multi-document files).
- You know what a container image is.
- You can write Python functions and dataclasses.
- You can run `make` in a terminal.

Setup:

1. Install Python 3.13 or newer and `make`.
2. Install PyYAML. Use a virtual environment outside the repository folder:

```sh
python3 -m venv ~/.venvs/kcheck
~/.venvs/kcheck/bin/pip install -r requirements.txt
```

3. Run the tests. Use the Python of the virtual environment, or a system Python that has PyYAML 6.0.3:

```sh
cd project           # or: cd solution
make test PYTHON=~/.venvs/kcheck/bin/python
make clean
```

4. Run the checker:

```sh
python3 -m kcheck samples/bad
python3 -m kcheck --strict exercise
```

Kubernetes was at minor version 1.38 on 2026-12-16 (released that day). Three minor versions have release branches: 1.38, 1.37, and 1.36. The page also still lists patches for 1.35 (end of life 2027-02-28). The manifests in this module use only stable APIs: `v1`, `apps/v1`, `policy/v1`, and `autoscaling/v2`.

## 1. The control loop model

Kubernetes is a set of control loops. You write the **desired state** as an object in the API. A **controller** watches the object and the real world. It compares the two and acts to make them equal. This is **reconciliation**. It runs again and again, not once.

Consequences:

- You declare. You do not give commands. "Three replicas" is a state, not a step.
- If a pod dies, a controller makes a new pod. No human acts.
- Objects have a `spec` (desired) and a `status` (observed). A controller writes the status. You write the spec.
- Controllers use **labels** and **selectors** to find the objects that they own. A wrong label makes an object invisible to its controller.
- The API is the only interface. `kubectl`, a GitOps controller, and a CI job all call the same API.

This model explains most failures. When something is wrong, ask: what is the desired state, what is the observed state, and which controller must close the gap?

## 2. Pods, Deployments, Services

**Pod.** The smallest unit that you deploy. A pod holds one or more containers that share a network address and volumes. Pods are mortal: a pod does not come back. A controller makes a new one with a new name and a new address.

**Deployment.** A Deployment manages stateless pods through ReplicaSets. You write a pod template and a replica count. The Deployment makes a ReplicaSet for each version of the template. It scales the new ReplicaSet up and the old one down during an update. Use a Deployment for a service that has no stable identity. (A StatefulSet is for stable names and storage. A DaemonSet runs one pod on each node. A Job runs a task to completion. A CronJob runs a Job on a schedule.)

**Service.** A Service gives a stable address and a name to a set of pods. It selects the pods by label. Traffic goes only to pods that are ready.

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: orders
  labels:
    app.kubernetes.io/name: orders
spec:
  replicas: 3
  selector:
    matchLabels:
      app.kubernetes.io/name: orders
  template:
    metadata:
      labels:
        app.kubernetes.io/name: orders
    spec:
      containers:
        - name: orders
          image: registry.example.com/shop/orders:1.4.2
---
apiVersion: v1
kind: Service
metadata:
  name: orders
spec:
  selector:
    app.kubernetes.io/name: orders
  ports:
    - name: http
      port: 80
      targetPort: http
```

Rules of thumb:

- The `selector` of a Deployment must match the labels in the pod template. The API rejects a Deployment where they do not match.
- Use a named port (`name: http`). The Service can then use `targetPort: http` and the container can change its port number later.
- Never run a bare Pod for a service. Nothing replaces it when its node fails.

## 3. Probes

A probe is a check that the kubelet (the agent on each node) runs against a container. Kubernetes has three kinds. Their questions and results differ.

| Probe | Question | Result of a failure |
|---|---|---|
| `livenessProbe` | Is the container stuck so that only a restart helps? | The container restarts. |
| `readinessProbe` | Can the container take traffic now? | The pod leaves the Service endpoints. No restart. |
| `startupProbe` | Did the application finish its start? | Other probes wait. After too many failures, the container restarts. |

The mechanisms are `httpGet`, `tcpSocket`, `exec`, and `grpc`. An `httpGet` probe passes on a status from 200 to 399.

```yaml
startupProbe:
  httpGet: {path: /healthz, port: http}
  periodSeconds: 2
  failureThreshold: 30
readinessProbe:
  httpGet: {path: /readyz, port: http}
  periodSeconds: 5
livenessProbe:
  httpGet: {path: /healthz, port: http}
  periodSeconds: 10
```

The budget of the startup probe above is 30 times 2 seconds: 60 seconds.

Design rules:

1. A liveness probe checks the process only. A check of the database in liveness can restart all pods when the database is down.
2. A readiness probe checks what the pod needs to serve requests. It must also fail during shutdown.
3. Use a startup probe for a slow start. Do not make the liveness probe slow for it.
4. The checker (rules `K001` and `K002`) needs `readinessProbe` and `livenessProbe` for each container of a long-running workload. A Job and a CronJob are exempt, because they end.

The default probe values (not confirmed on the page in this check): `periodSeconds` 10, `timeoutSeconds` 1, `failureThreshold` 3, `successThreshold` 1, `initialDelaySeconds` 0.

## 4. Resource requests and limits

Each container can declare how much CPU and memory it needs.

- A **request** is the amount that the scheduler reserves. The scheduler puts a pod only on a node that has this much free.
- A **limit** is the maximum. A container that goes over its memory limit is killed (out of memory). A container that goes over its CPU limit is slowed (throttled).

CPU is in cores or millicores (`250m` is a quarter of a core). Memory is in bytes with a suffix (`256Mi`).

```yaml
resources:
  requests:
    cpu: 250m
    memory: 256Mi
  limits:
    memory: 256Mi
```

The pattern in the example: set a CPU request, set a memory request, and set the memory limit equal to the memory request. The example sets no CPU limit. A CPU limit can throttle a container that has idle CPU on its node. Many teams leave it out on purpose and use the request for scheduling and for the autoscaler. This is a design choice that the checker follows. Rule `K004` needs a memory limit. It does not need a CPU limit. The choice is the author's design, and you can change it for your policy.

Requests also matter for autoscaling. The HorizontalPodAutoscaler computes CPU use as a percentage of the request. If a pod has no request, the autoscaler takes no action for that metric.

Rules `K003` (error) and `K004` (error) check this.

### Quality of service classes

Kubernetes puts each pod in one QoS class. The pod QoS page defines them:

| Class | Condition |
|---|---|
| Guaranteed | every container has a CPU limit and request, and a memory limit and request, and in each pair the two values are equal |
| Burstable | not Guaranteed, and at least one container has a request or a limit for CPU or memory |
| BestEffort | no container has any CPU or memory request or limit |

Under node pressure, the kubelet evicts BestEffort pods first, then Burstable pods that use more than their request, then Guaranteed pods. The pod in the example above is Burstable, because it has no CPU limit. A BestEffort pod is a risk in production. Rule `K003` prevents it.

## 5. Rolling updates

The default strategy of a Deployment is `RollingUpdate`. It replaces pods in steps. Two settings control the steps:

- `maxSurge`: how many pods above the desired number may exist during the update.
- `maxUnavailable`: how many pods may be unavailable.

The defaults are 25% for both (not confirmed on the page in this check; the page text was cut off). They cannot both be 0. The other strategy is `Recreate`: it stops all old pods before it starts new ones, and it causes downtime.

```yaml
strategy:
  type: RollingUpdate
  rollingUpdate:
    maxSurge: 1
    maxUnavailable: 0
```

With `maxUnavailable: 0` and `maxSurge: 1`, the Deployment starts a new pod, waits until it is ready, and only then stops an old pod. This is where the readiness probe protects you. Without a readiness probe, a new pod counts as ready at once, and a broken version can replace all pods.

Related fields: `minReadySeconds` (how long a pod must be ready before it counts), `progressDeadlineSeconds` (the time after which the Deployment reports a stuck rollout), and `revisionHistoryLimit` (how many old ReplicaSets stay for rollback). Use `kubectl rollout undo` to go back to an older revision.

## 6. PodDisruptionBudget

A PodDisruptionBudget (PDB) limits how many pods of an application can be down at one time because of **voluntary** disruptions. Examples: a node drain, a node upgrade, or a scale-down by an autoscaler. A PDB does not protect against involuntary disruptions such as a hardware failure.

```yaml
apiVersion: policy/v1
kind: PodDisruptionBudget
metadata:
  name: orders
spec:
  maxUnavailable: 1
  selector:
    matchLabels:
      app.kubernetes.io/name: orders
```

Facts from the Kubernetes documentation:

- You can set `minAvailable` or `maxUnavailable`, not both.
- Both accept a number or a percentage. Percentages round up.
- The PDB applies to eviction through the API. The selector should match the selector of the workload.
- PDB is stable since Kubernetes 1.21.
- A single-instance application with `maxUnavailable: 0` blocks voluntary eviction until you remove the budget.

Rule `K008` (error): a Deployment or StatefulSet with more than one replica needs a PDB in the same namespace whose `matchLabels` selects the pod labels. The checker supports `matchLabels` only. A PDB with an empty selector or with `matchExpressions` does not count. The checker treats a missing `replicas` as 1.

A PDB can block a node drain when `minAvailable` equals the replica count. Choose a budget that lets at least one pod go.

## 7. HorizontalPodAutoscaler

The HorizontalPodAutoscaler (HPA) changes the number of replicas to match the load. The controller runs about every 15 seconds. It uses this formula:

```text
desiredReplicas = ceil[ currentReplicas * ( currentMetricValue / desiredMetricValue ) ]
```

```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: orders
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: orders
  minReplicas: 3
  maxReplicas: 12
  metrics:
    - type: Resource
      resource:
        name: cpu
        target:
          type: Utilization
          averageUtilization: 60
  behavior:
    scaleDown:
      stabilizationWindowSeconds: 300
```

Facts:

- The target is a percentage of the CPU **request**. No request means no scaling on that metric. This is another reason for rule `K003`.
- The `behavior` field controls the speed. A stabilization window makes the controller use the most careful recommendation, so the count does not flap.
- If you use an HPA, remove `replicas` from the Deployment in Git. Otherwise each apply resets the count.
- An HPA does not apply to DaemonSets.

## 8. Topology spread and availability

Many replicas on one node or in one zone do not give high availability. A **topology spread constraint** tells the scheduler to spread the pods over failure domains.

```yaml
topologySpreadConstraints:
  - maxSkew: 1
    topologyKey: topology.kubernetes.io/zone
    whenUnsatisfiable: ScheduleAnyway
    labelSelector:
      matchLabels:
        app.kubernetes.io/name: orders
```

- `topologyKey` names a node label. Nodes with the same value form one domain. Common keys: `topology.kubernetes.io/zone` and `kubernetes.io/hostname`.
- `maxSkew` is the allowed difference in pod counts between domains.
- `whenUnsatisfiable: DoNotSchedule` keeps the pod pending. `ScheduleAnyway` schedules it and only prefers a better place.
- `minDomains` works with `DoNotSchedule` only.

With three replicas and three zones, a skew of 1 puts one pod in each zone. A zone failure then removes one pod of three, and the PDB and the other two pods keep the service up.

## 9. Security context and Pod Security Standards

A **security context** sets the privileges of a pod and its containers. The **Pod Security Standards** define three profiles:

| Profile | Meaning |
|---|---|
| Privileged | no limits; for trusted system workloads |
| Baseline | prevents known privilege escalations; allows the default pod configuration |
| Restricted | follows current pod hardening practice |

The baseline profile does not allow host namespaces (`hostNetwork`, `hostPID`, `hostIPC`), privileged containers, `hostPath` volumes, and most added capabilities. The restricted profile adds these controls (from the specification as the page summarizes it; the page text was cut off before this section, so check the list in the documentation):

- `allowPrivilegeEscalation: false`,
- `runAsNonRoot: true`,
- `capabilities.drop: ["ALL"]` (only `NET_BIND_SERVICE` may be added back),
- `seccompProfile.type` set to `RuntimeDefault` or `Localhost`,
- only safe volume types (`configMap`, `csi`, `downwardAPI`, `emptyDir`, `ephemeral`, `persistentVolumeClaim`, `projected`, `secret`).

```yaml
spec:
  securityContext:
    runAsNonRoot: true
    seccompProfile:
      type: RuntimeDefault
  containers:
    - name: orders
      securityContext:
        allowPrivilegeEscalation: false
        readOnlyRootFilesystem: true
        capabilities:
          drop: ["ALL"]
```

The Pod Security Admission controller enforces a profile for a namespace with labels:

```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: orders
  labels:
    pod-security.kubernetes.io/enforce: restricted
    pod-security.kubernetes.io/warn: restricted
```

The checker's rules for this group:

| Rule | Severity | Checks |
|---|---|---|
| `K006` | error | `runAsNonRoot` is true (the container value overrides the pod value) |
| `K007` | warning | `allowPrivilegeEscalation` is false |
| `K010` | warning | `seccompProfile.type` is `RuntimeDefault` or `Localhost` |

Note that `runAsNonRoot: true` makes the kubelet refuse to start a container whose image runs as root, if the image `USER` is a name and not a number. Use a numeric `USER` in the image.

## 10. Labels

Labels are key-value pairs on objects. Selectors use them. Kubernetes recommends a common set with the prefix `app.kubernetes.io`. The documentation says that you should apply them to every resource.

| Key | Meaning | Example |
|---|---|---|
| `app.kubernetes.io/name` | the name of the application | `mysql` |
| `app.kubernetes.io/instance` | a unique name for this instance | `mysql-abcxyz` |
| `app.kubernetes.io/version` | the current version | `5.7.21` |
| `app.kubernetes.io/component` | the role in the architecture | `database` |
| `app.kubernetes.io/part-of` | the higher-level application | `wordpress` |
| `app.kubernetes.io/managed-by` | the tool that manages it | `Helm` |

Two sites of the same application have the same `name` and different `instance` values.

Rule `K009` (warning) requires `name`, `instance`, and `version` on the metadata of each workload. The choice of these three is the author's design.

Tip: never put a changing value such as the version in a **selector**. A selector of a Deployment cannot change after creation. Put the version only in metadata labels.

## 11. The Gateway API and Ingress

To bring outside traffic into a cluster, Kubernetes had the **Ingress** API. The Kubernetes documentation now says: the project recommends the Gateway API instead of Ingress. The Ingress API is **frozen**. It is stable (GA since 1.19) and has no plan for removal, but it receives no more development.

On the retirement of `ingress-nginx`: in November 2025 the Kubernetes project announced it, and on 2026-01-29 the Steering and Security Response Committees published a statement. Per a summary of that statement, best-effort maintenance continues until March 2026. After that, there are no more releases, bug fixes, or security fixes. The statement recommends the Gateway API or another ingress controller. Running instances continue to work but get no updates. (This module read a search summary of the statement, not the full page. Read the full page: see Sources.)

The Gateway API (v1.7.0 on 2026-12-16) splits the work between roles:

| Resource | Owner | Purpose |
|---|---|---|
| `GatewayClass` | infrastructure provider | a kind of gateway implementation |
| `Gateway` | cluster operator | a listener: address, port, protocol, TLS |
| `HTTPRoute` | application developer | routing rules to Services |
| `ReferenceGrant` | owner of the target namespace | allows a reference across namespaces |

The guide lists `GatewayClass`, `Gateway`, `HTTPRoute`, and `ReferenceGrant` as resources of the standard channel. The roles in the table are the model of the project, as the author summarizes it.

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: orders
spec:
  parentRefs:
    - name: public
  hostnames: ["orders.example.com"]
  rules:
    - matches:
        - path: {type: PathPrefix, value: /}
      backendRefs:
        - name: orders
          port: 80
```

Why it is better than Ingress (author's summary): the API has typed fields where Ingress needed controller-specific annotations, the roles are separate, and many implementations follow the same conformance tests.

Migration steps:

1. List your Ingress objects and the controller annotations that they use.
2. Choose a Gateway API implementation.
3. Make a `Gateway` and one `HTTPRoute` for each host.
4. Test with a second hostname. Then switch the DNS.
5. Remove the old Ingress objects and the old controller.

## 12. Namespaces and quotas

A **namespace** is a scope for names and for policy. Use namespaces for teams, environments, or applications. They are not a strong security boundary on their own. Combine them with RBAC, network policies, and the Pod Security labels.

A **ResourceQuota** limits the total resource use in a namespace. It can cap the sum of requests and limits and the number of objects. If a request would exceed the quota, the API server rejects it. If a quota covers CPU or memory, each new pod must declare a request or limit for it. Otherwise the pod is not admitted. A Deployment may then exist while its pods never start.

A **LimitRange** sets default requests and limits and minimum and maximum values for a namespace. Together they let a team use quotas without setting resources in every manifest. A default is not a good practice for production workloads. Rule `K003` wants explicit values.

```yaml
apiVersion: v1
kind: ResourceQuota
metadata:
  name: team-a
  namespace: team-a
spec:
  hard:
    requests.cpu: "10"
    requests.memory: 20Gi
    limits.memory: 40Gi
    pods: "100"
```

## 13. The kcheck design

```text
kcheck/loader.py   YAML text or a path -> list of Manifest      (TODO 1)
kcheck/podspec.py  find containers, labels, replicas              (TODO 2)
kcheck/rules.py    ten rule functions and the RULES table       (TODO 3, 4, 5)
kcheck/check.py    check(), format_finding(), exit_code()         (TODO 6)
kcheck/__main__.py the command line
```

A rule is a function from the list of all manifests to a list of `Finding` objects. A rule gets the whole list because `K008` must compare a Deployment with a PDB. This is a simple form of the Specification pattern: each rule is a named predicate over the set of objects.

Key parts of the code:

```python
documents = list(yaml.safe_load_all(text))
```

- Use `yaml.safe_load_all`. The plain `yaml.load` can build Python objects from a tag such as `!!python/object/apply:os.getcwd`. A test checks that `safe_load_all` gives an error for this input.
- A file can hold many documents. Empty documents (`---` with nothing) are `None`. Skip them.
- `Manifest.namespace` defaults to `default`. A PDB counts for a Deployment only in the same namespace.
- PyYAML keeps no line numbers. A finding therefore has a path (for example `containers[web]`) and not a line number.
- `podspec.pod_template` hides where each kind keeps its pod template: the object itself for a Pod, `spec.template` for Deployment, StatefulSet, DaemonSet, and Job, and `spec.jobTemplate.spec.template` for a CronJob.

The ten rules:

| Id | Severity | Finds |
|---|---|---|
| `K001` | error | a container without `readinessProbe` (not for Job and CronJob) |
| `K002` | warning | a container without `livenessProbe` (not for Job and CronJob) |
| `K003` | error | `resources.requests` without `cpu` or `memory` |
| `K004` | error | no `resources.limits.memory` |
| `K005` | error | an image tag `latest`, or no tag and no digest |
| `K006` | error | `runAsNonRoot` is not true |
| `K007` | warning | `allowPrivilegeEscalation` is not false |
| `K008` | error | more than one replica and no matching PodDisruptionBudget |
| `K009` | warning | a recommended label is missing |
| `K010` | warning | no `RuntimeDefault` or `Localhost` seccomp profile |

Init containers are checked by `K003` to `K007` and `K010`. They are not checked by the probe rules. The exit code is 0 when there is no error. With `--strict`, a warning also gives 1. The code 2 means a usage or input error.

## Project tasks

1. **TODO(1) Loader** (`kcheck/loader.py`). Implement `load_text`. Parse with `yaml.safe_load_all`. Skip empty documents. Return a `Manifest` for each object. Raise `ManifestError` for invalid YAML and for a document without `kind`. The error text must name the source.
2. **TODO(2) Pod spec helpers** (`kcheck/podspec.py`). Implement `pod_template`, `containers`, and `replicas`. `containers` returns `(path, container)` pairs: init containers first. The path looks like `containers[web]`.
3. **TODO(3) Probe and resource rules** (`kcheck/rules.py`). Implement `check_k001` to `check_k004`. Skip Job and CronJob for the probe rules. Name the missing resource in the `K003` message.
4. **TODO(4) Image and security rules.** Implement `check_k005`, `check_k006`, `check_k007`, and `check_k010`. A registry with a port (`registry:5000/web`) has no tag. A digest makes the tag unnecessary. A container value overrides a pod value.
5. **TODO(5) Availability and label rules.** Implement `check_k008` and `check_k009`. A PDB must be in the same namespace and must have a non-empty `matchLabels` that is a subset of the pod labels.
6. **TODO(6) Output and exit code** (`kcheck/check.py`). Implement `format_finding` as `<severity> <rule> <manifest> <path>: <message>`. Implement `exit_code` with the `strict` flag.
7. **TODO(7) Correct the manifests** (`exercise/`). Change `deployment.yaml` and add `pdb.yaml` until `python3 -m kcheck --strict exercise` reports `0 finding(s)`. Keep the Deployment at 2 or more replicas, and keep the Service and the PDB. The test fails if you delete them.

## Run the tests

```sh
cd solution && make test PYTHON=~/.venvs/kcheck/bin/python
```

Expected last line for `solution`: `53 passed, 0 failed`. In `project` before your work: `14 passed, 39 failed`. The test files in the two folders are the same.

The tests read `samples/good` (no finding), `samples/bad` (all ten rules fire), and `exercise`.

## Common mistakes

- Making a selector that does not match the pod template labels.
- Setting no resource requests. The pod is BestEffort, and the HPA cannot scale.
- Using the same endpoint for liveness and readiness, and checking the database in it.
- Using `latest` as an image tag. A rollout cannot be repeated, and a rollback goes to an unknown image.
- Setting `minAvailable` equal to the replica count. Node drains then block.
- Keeping `replicas` in Git when an HPA manages the count.
- Putting a version label in a Deployment selector.
- Using `yaml.load` in a tool that reads files from other people.
- Starting a new project on Ingress, and `ingress-nginx` in particular, after its retirement.

## Going further

- Add a rule: a Deployment has no `topologySpreadConstraints` when it has 3 or more replicas.
- Add a rule: an HPA targets a Deployment whose containers have no CPU request.
- Make `K008` also count an HPA with `minReplicas` above 1.
- Support `matchExpressions` in the PDB selector.
- With a test cluster: run `kubectl apply --dry-run=server -f exercise` and `kubectl rollout status`. This needs `kubectl` and a cluster, and it is not part of the tests.

## Verification status

- `make test` in `solution/` ran with Python 3.13.5 and PyYAML 6.0.3: `53 passed, 0 failed`.
- `make test` in `project/` ran with Python 3.13.5 and PyYAML 6.0.3: `14 passed, 39 failed`. The package imports and the tests fail until the tasks are done.
- `diff -r project/tests solution/tests`: no difference.
- `make clean` ran in both folders. No `__pycache__` folder is left.
- NOT RUN: Python 3.15.
- NOT RUN: `kubectl apply` or any cluster test (no `kubectl`, no cluster).
- NOT CONFIRMED on the official page in this check, because the page text was cut off: probe field defaults, rolling update defaults (25% and 25%), `revisionHistoryLimit`, `progressDeadlineSeconds`, the HPA default scale-down window, the full list of restricted controls, the `unhealthyPodEvictionPolicy` field. The values in this module come from the author's knowledge for these points.
- NOT CONFIRMED: the full text of the `ingress-nginx` statement (a search summary was read).

## Sources

- https://kubernetes.io/releases/ - Kubernetes 1.38 is the latest minor version (released 2026-12-16); support table and end-of-life dates (checked 2026-12-16)
- https://kubernetes.io/docs/concepts/workloads/pods/pod-qos/ - the definitions of Guaranteed, Burstable, and BestEffort, and the eviction order (checked 2026-12-16)
- https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/ - probe types and the purpose of liveness probes; partly cut off (checked 2026-12-16)
- https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/ - probe defaults and termination; cut off, values NOT CONFIRMED (checked 2026-12-16)
- https://kubernetes.io/docs/concepts/workloads/controllers/deployment/ - strategy types and rollout fields; cut off, defaults NOT CONFIRMED (checked 2026-12-16)
- https://kubernetes.io/docs/tasks/run-application/configure-pdb/ - PodDisruptionBudget fields, rounding, voluntary and involuntary disruptions, stable since 1.21 (checked 2026-12-16)
- https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/ - the HPA algorithm, `autoscaling/v2`, request-based utilization, the `behavior` field (checked 2026-12-16)
- https://kubernetes.io/docs/concepts/scheduling-eviction/topology-spread-constraints/ - `maxSkew`, `topologyKey`, `whenUnsatisfiable`, `minDomains` (checked 2026-12-16)
- https://kubernetes.io/docs/concepts/security/pod-security-standards/ - the three profiles, the baseline controls, enforcement by namespace labels (checked 2026-12-16)
- https://kubernetes.io/docs/concepts/overview/working-with-objects/common-labels/ - the recommended `app.kubernetes.io/*` labels (checked 2026-12-16)
- https://kubernetes.io/docs/concepts/services-networking/ingress/ - the Ingress API is GA since 1.19 and frozen; the project recommends the Gateway API (checked 2026-12-16)
- https://www.kubernetes.io/blog/2026/01/29/ingress-nginx-statement/ - the statement of the Steering and Security Response Committees about `ingress-nginx` (read as a search result summary only) (checked 2026-12-16)
- https://gateway-api.sigs.k8s.io/guides/ - the guide installs Gateway API v1.7.0; standard resources `GatewayClass`, `Gateway`, `HTTPRoute`, `ReferenceGrant` (checked 2026-12-16)
- https://github.com/kubernetes-sigs/gateway-api/releases - v1.7.0 is the latest release (checked 2026-12-16)
- https://kubernetes.io/docs/concepts/policy/resource-quotas/ - ResourceQuota, the rule about CPU and memory requests under a quota, LimitRange defaults (checked 2026-12-16)

Content without a source is the author's own design. The ten rules and their severities, the choice to not require a CPU limit, and the three required labels are the author's design.
