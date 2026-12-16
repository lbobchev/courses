# Infrastructure as Code: Plans, State, and Policy as Code

> **Level:** Intermediate · **Time:** 5-6 hours · **Tested with:** Python 3.13 (standard library only); Terraform plan JSON `format_version` 1.0; OpenTofu 1.13.0 (documented, not run)

## What you will build

You build a policy checker for infrastructure plans. The input is a plan in JSON, in the format that the command `terraform show -json` writes. The checker reads the plan before anyone applies it. It reports five kinds of problem:

- a storage bucket with a public access control list (ACL),
- a security group that opens SSH or RDP to the whole internet,
- a resource without the required tags,
- a disk volume without encryption,
- a resource that the plan deletes.

The module ships two fixture plans, one good and one bad. You need no cloud account, no Terraform binary, and no network.

## What you will learn

- Explain what declarative infrastructure is and why a plan comes before an apply.
- Describe state, drift, and the risk of secrets in state.
- Compare Terraform and OpenTofu, with the license and governance facts.
- Read the plan JSON format and find the data that a policy needs.
- Write policy as code, and explain how OPA, Kyverno, and the Kubernetes ValidatingAdmissionPolicy differ.
- Test infrastructure code at several levels.

## Before you start

Prerequisites (skills):

- You can read JSON and write a Python function that walks a nested dictionary.
- You know what a cloud resource is (a virtual machine, a bucket, a network rule).
- You can run `make` in a terminal.

Setup:

1. Install Python 3.13 or newer and `make`.
2. Open a terminal in the `project` folder (or in `solution` to see the finished code).
3. Run the tests.

```sh
cd project
make test      # the last line: N passed, M failed
make clean
```

## 1. Declarative infrastructure

A script that creates a server runs commands in a fixed order. This style is **imperative**. If the script fails in the middle, the state of the system is unknown. If you run it two times, you may get two servers.

A **declarative** description says what the end result must be. A tool compares the description with the real world. The tool then finds the difference and changes only what it must change. Terraform, OpenTofu, Kubernetes manifests, and Crossplane all use this idea.

Declarative infrastructure gives you four benefits:

1. **Review.** A person reads the change in a pull request before the change happens.
2. **Repeat.** You build the same environment many times, for example for test and for production.
3. **History.** The version control system records who changed what and when.
4. **Recovery.** You rebuild a lost environment from the files.

The main loop has three steps: write the description, compute a **plan** (the list of changes), and **apply** the plan. A policy check fits between the plan and the apply. This module trains that one step.

## 2. State and drift

The tool must know which real resource matches which block of your code. It keeps this link in **state**. State is a data file. It stores resource IDs and the attribute values that the provider read last.

State has three practical rules:

- Store state in a **remote backend** that supports locking. Two people must not apply at the same time.
- Do not edit state by hand. Use the commands of the tool, for example `terraform state mv` and `terraform import`.
- Treat state as a secret. Section 8 explains why.

**Drift** is a difference between the real world and the code. A person who changes a setting in a web console causes drift. The plan shows drift: the tool reads the real values, compares them with the code, and proposes to change them back. Run a plan on a schedule to find drift early. A drift that nobody expected is a security signal.

## 3. Plan and apply

A plan lists every resource instance with an action. The actions are `create`, `update`, `delete`, `read`, and `no-op`. A **replace** is two actions: delete and create. The order of the two actions in the array shows which comes first.

A good pipeline follows these rules:

1. Run `plan` on every pull request. Save the plan as a file.
2. Show the plan to the reviewer.
3. Run the policy checks on the saved plan.
4. Apply **the saved plan file**, not a new plan. Then the change that you reviewed is the change that happens.

```sh
terraform plan -out=tfplan
terraform show -json tfplan > plan.json
terraform apply tfplan
```

OpenTofu uses the same commands with the program name `tofu`.

## 4. Modules

A **module** is a folder of configuration that you call with inputs and that gives outputs. Modules give you reuse and a stable interface. Use these rules:

- Keep a module small and focused on one purpose, for example "a private network".
- Give each input a type, a description, and a validation rule where it makes sense.
- Pin the version of every module and every provider. A floating version changes your plan with no change in your code.
- Put your safe defaults in the module. A secure default is the cheapest policy.

Policy checks still matter. A module can have a safe default, and a caller can override it.

## 5. Terraform and OpenTofu

Terraform is a product of HashiCorp. Its source repository shows the license **Business Source License 1.1** (BUSL). BUSL is a "source available" license. It is not an open source license in the sense of the Open Source Definition. Read the license text before you build a competing product on it.

OpenTofu is a fork of Terraform. The OpenTofu home page says that the Linux Foundation oversees the project. The footer calls it "a Series of LF Projects, LLC". The home page names version 1.13.0 as the current release. The home page does not name the OpenTofu license. Read the `LICENSE` file in the repository for the exact text. That file is not part of this module's checked sources.

What this means for you:

| Question | Terraform | OpenTofu |
|---|---|---|
| License of the main repository | Business Source License 1.1 | Read the repository `LICENSE` file |
| Governance | HashiCorp | Linux Foundation project |
| Program name | `terraform` | `tofu` |
| Plan JSON format | `format_version` 1.0 documented | Same document structure; check its documentation |
| Current version checked | Not confirmed | 1.13.0 |

Both tools read the HashiCorp Configuration Language (HCL). Most code works with both tools today. The tools can diverge in later versions. Run the plan with the tool that your team chose, and pin its version.

The cost of a wrong choice is low for a small team, if the code stays in plain HCL and uses the common providers. The policy checker in this module reads the plan JSON. It does not care which tool wrote the plan.

## 6. Kubernetes-native options

Terraform and OpenTofu run as a command. Another model runs the control loop inside a cluster. A tool such as **Crossplane** lets you describe cloud resources as Kubernetes objects. A controller in the cluster then creates and repairs the real resources all the time.

The trade-offs:

- A controller fixes drift all the time. A command fixes drift only when someone runs it.
- You need a cluster before you create your first resource.
- The Kubernetes API, its access control, and its audit log protect the infrastructure objects too.

This module does not teach Crossplane. The facts in this section about Crossplane come from general knowledge and are not confirmed on the official page. Read the Crossplane documentation before you decide.

## 7. The plan JSON format

The command `terraform show -json` writes the plan as one JSON object. The documentation sets `format_version` to `"1.0"`. The documentation also says that a consumer must ignore properties that it does not know, because a minor version can add fields.

The checker needs only one array: `resource_changes`. It has one entry for each resource instance.

```json
{
  "format_version": "1.0",
  "resource_changes": [
    {
      "address": "aws_ebs_volume.scratch",
      "mode": "managed",
      "type": "aws_ebs_volume",
      "name": "scratch",
      "change": {
        "actions": ["create"],
        "before": null,
        "after": {"size": 10, "encrypted": false, "tags": null}
      }
    }
  ]
}
```

The fields that you use:

- `address` is the full address of the instance. Use it in each report.
- `mode` is `managed` (a resource) or `data` (a data source). Policy checks apply to `managed` resources.
- `type` is the resource type, for example `aws_s3_bucket`.
- `change.actions` is an array, for example `["update"]` or `["delete", "create"]`.
- `change.before` is the value before the action. It has no value for a `create`.
- `change.after` is the value after the action. It has no value for a `delete`.

Replace forms are two-element arrays. Scan for the string `"delete"` in the array to find all deletions. A check such as `actions == ["delete"]` misses the replace.

A value in `after` can be `null`. The code `change.get("after") or {}` handles it. A tag map can also be `null`. Treat a `null` map as an empty map.

A value that the provider computes at apply time is not in `after`. The plan lists the name of that value in `after_unknown`. A policy on such an attribute needs a rule for "unknown". This module does not cover that case.

## 8. Secrets in state

State holds the attribute values of each resource. A database resource can store its admin password in state, in clear text. A resource that outputs a secret stores it in state too. Marking a variable as `sensitive` hides the value in the terminal output. It does not remove the value from state or from the plan file.

Rules:

1. Treat the state file and the plan file as secrets. Encrypt the backend. Restrict who can read it.
2. Do not put long-lived keys in code or in variables. Use short-lived credentials, for example OpenID Connect (OIDC) federation from your pipeline.
3. Prefer a design where the secret value never passes through the tool. Let the database service create and rotate the password in a secret manager. Give the application only the reference to the secret.
4. Check recent versions of your tool for write-only attributes and ephemeral values. These features keep a value out of state. This module did not confirm their status. Read the documentation of your tool and version.
5. Never commit a state file or a plan file to version control.

## 9. Policy as code

A **policy** is a rule that a machine can check. **Policy as code** means that you write the rule in a file, review it, test it, and version it like other code. The same rule then runs for every change, in the same way.

Policy can run at three points:

| Point | Example | What it stops |
|---|---|---|
| Before commit or in a pull request | lint, a plan check | a bad change before review |
| Between plan and apply | the checker in this module | a bad change before it reaches the cloud |
| At the control plane | admission control, cloud guardrails | a bad change that skipped the earlier points |

Use all three. A check in a pull request is fast, but a person can skip it. An admission check at the API is the last line.

### Open Policy Agent and Rego

Open Policy Agent (OPA) is a general policy engine. You write rules in the language **Rego**. You give OPA an input (JSON) and it returns a decision. Rego rule heads use the keywords `if` and `contains`. This is the shape of a rule that collects messages:

```rego
package plan.s3

deny contains msg if {
    some rc in input.resource_changes
    rc.type == "aws_s3_bucket"
    rc.change.after.acl == "public-read"
    msg := sprintf("%s has a public ACL", [rc.address])
}
```

The OPA page that this module checked shows the keywords `if` and `contains` in its examples. It does not state that they are required. Check the page "Policy Language" for the syntax of your OPA version. The plan JSON from this module is a good OPA input. The Rego rule above is the same logic as `check_public_bucket`.

### Kyverno

Kyverno is a policy engine for Kubernetes. It writes policies as Kubernetes resources in YAML. The details of Kyverno are not confirmed in this module. Read its official documentation if you choose it.

### ValidatingAdmissionPolicy

The Kubernetes API server has a built-in way to validate objects with the Common Expression Language (CEL). The resource kind is `ValidatingAdmissionPolicy` in the API group `admissionregistration.k8s.io/v1`. It is stable since Kubernetes v1.30. It runs in the API server, so it needs no webhook.

A policy has a matching **binding**. The policy holds the rule. The binding says where the rule applies and what happens on a failure. The binding field `validationActions` takes `Deny`, `Warn`, and `Audit`. The documentation advises you not to combine `Deny` and `Warn`.

```yaml
apiVersion: admissionregistration.k8s.io/v1
kind: ValidatingAdmissionPolicy
metadata:
  name: "demo-policy.example.com"
spec:
  failurePolicy: Fail
  matchConstraints:
    resourceRules:
    - apiGroups:   ["apps"]
      apiVersions: ["v1"]
      operations:  ["CREATE", "UPDATE"]
      resources:   ["deployments"]
  validations:
    - expression: "object.spec.replicas <= 5"
```

```yaml
apiVersion: admissionregistration.k8s.io/v1
kind: ValidatingAdmissionPolicyBinding
metadata:
  name: "demo-binding-test.example.com"
spec:
  policyName: "demo-policy.example.com"
  validationActions: [Deny]
  matchResources:
    namespaceSelector:
      matchLabels:
        environment: test
```

This example comes from the Kubernetes documentation. The current Kubernetes minor version on kubernetes.io/releases at the check date is 1.38.

### How to choose

| Need | Good fit |
|---|---|
| Check Terraform or OpenTofu plans | OPA with Rego, or code like this module |
| Check Kubernetes objects with no extra component | ValidatingAdmissionPolicy |
| Write Kubernetes policy as YAML, with many ready policies | Kyverno |
| One language for plans, APIs, and Kubernetes | OPA |

A small rule set in plain code is also a valid choice. The language matters less than three habits: write the rule down, test it, and run it on every change.

## 10. Tests for infrastructure code

Infrastructure code needs tests like other code. Use several levels, from fast to slow:

1. **Static checks.** Format the code and validate its syntax. This level is free and instant.
2. **Policy tests on a plan.** Feed fixture plans to your policy. This is what you do in this module.
3. **Unit-style tests of modules.** Newer versions of Terraform and OpenTofu include a native test command. Read the documentation of your tool and version.
4. **Integration tests.** Create real resources in a throwaway account, test them, and destroy them. This level is slow and costs money.
5. **Drift detection.** Run a scheduled plan in production and alert when it is not empty.

Test a policy with two fixtures at least: a plan that must pass and a plan that must fail. Add a fixture for each bug that you find later.

## 11. The checker in this module

The checker has one function for each rule and one function that combines them.

```python
def check_plan(plan, required_tags=("owner", "cost-center")):
    violations = []
    for change in plan.get("resource_changes", []):
        if change.get("mode") != "managed":
            continue
        violations += check_destroy(change)
        if change["change"]["actions"] in (["delete"], ["no-op"]):
            continue
        violations += check_public_bucket(change)
        ...
    return sorted(violations)
```

Design points:

- **Small pure functions.** Each rule takes one resource change and returns a list of `Violation` values. A rule is easy to test alone.
- **A named tuple for the result.** `Violation(rule, address, message)` sorts in a stable order. The output is the same in each run.
- **A deleted resource gets only the destroy rule.** A tag check on a resource that is going away is noise.
- **Data sources are skipped.** A read does not change the infrastructure.

This design is the Specification pattern in a simple form: each rule is a predicate that you can combine. A larger system can turn the rules into objects with a name, a severity, and an exception list. The informal shape is enough for five rules.

## Coming from another language

- **Java and C#:** think of each rule as a small validator, like a bean validation constraint, that runs over a list of objects.
- **Python:** the rules use `NamedTuple` and plain dictionaries. No third-party package is needed.
- **JavaScript:** the plan is a plain object. `change.get("after") or {}` is the same idea as `change.after ?? {}`.

## Project tasks

Open `project/policycheck.py`. Each `TODO(n)` is one task. Run `make test` after each task.

1. **`load_plan`.** Read the JSON file. Raise `ValueError` when the major part of `format_version` is not `1`. The tests check a valid file and a file with `"2.0"`.
2. **`check_public_bucket`.** For `aws_s3_bucket`, report an ACL that is in `PUBLIC_ACLS`. Use the rule name `public-bucket`.
3. **`check_open_admin_port`.** For `aws_security_group`, look at each ingress rule. If an open CIDR is present (IPv4 or IPv6), report each admin port inside `from_port` to `to_port`. A rule on port 443 is allowed. A rule on port 22 for `10.0.0.0/8` is allowed.
4. **`check_required_tags`.** Skip a resource with no `tags` key. Treat a `null` value as an empty map. List the missing keys in the order of `required`.
5. **`check_unencrypted_volume`.** For `aws_ebs_volume`, report a value of `encrypted` that is not `True`.
6. **`check_destroy`.** Report a change whose `actions` contain `"delete"`. This includes a replace.

## Run the tests

```sh
cd solution
make test
```

The expected last line for `solution` is `13 passed, 0 failed`. The starter in `project` prints `3 passed, 10 failed` before you start.

## Common mistakes

- **Compare actions with `== ["delete"]`.** This misses `["delete", "create"]`. Use `"delete" in actions`.
- **Read `after` on a delete.** The value is `null`. Use `or {}`.
- **Trust a `null` tag map.** `tags: null` means no tags. Do not call `.get` on it.
- **Check data sources.** They are not resources that you create.
- **Apply a new plan after the review.** Apply the saved plan file.
- **Believe that `sensitive` removes a secret from state.** It only hides the value in the output.

## Going further

1. Add a rule for a security group egress. Add a fixture for it.
2. Write the same five rules in Rego. Run them with the `opa` program (`opa eval`) on the fixtures. This step needs OPA. It is NOT RUN here.
3. Add a `severity` field and a way to waive a rule for one address, with an expiry date.
4. Write a `ValidatingAdmissionPolicy` that requires the label `owner` on every Deployment. This step needs a cluster. It is NOT RUN here.
5. Add handling of `after_unknown` for the `encrypted` attribute.

## Verification status

- `make test` in `solution`: `13 passed, 0 failed` (Python 3.13.5).
- `make test` in `project`: `3 passed, 10 failed`; the exit code is not 0.
- The test folders of `project` and `solution` are identical.
- NOT RUN: needs terraform. No real plan was produced. The fixtures follow the documented format.
- NOT RUN: needs `tofu`. OpenTofu behavior is not tested.
- NOT RUN: needs OPA, a Kubernetes cluster. The Rego and YAML examples were not executed.
- Python 3.15: NOT RUN here. The code uses only the standard library.

## Sources

- https://opentofu.org/ — OpenTofu 1.13.0 is the current version on the page; the Linux Foundation oversees the project; the page does not state the license (checked 2026-12-16).
- https://github.com/hashicorp/terraform — the Terraform repository license is Business Source License 1.1; the latest version number was not shown (checked 2026-12-16).
- https://developer.hashicorp.com/terraform/internals/json-format — plan JSON `format_version` "1.0", the fields `resource_changes`, `address`, `mode`, `type`, `change.actions`, `before`, `after`, and the replace forms (checked 2026-12-16).
- https://kubernetes.io/docs/reference/access-authn-authz/validating-admission-policy/ — `ValidatingAdmissionPolicy` is stable since v1.30 in `admissionregistration.k8s.io/v1`; CEL; bindings; `validationActions`; the example (checked 2026-12-16).
- https://kubernetes.io/releases/ — the latest minor version is 1.38 (checked 2026-12-16).
- https://www.openpolicyagent.org/docs/policy-language — Rego uses `if` and `contains` in rule heads; the page does not say they are required (checked 2026-12-16).
- Crossplane, Kyverno, write-only attributes, and the native test command of Terraform: not confirmed on an official page. The text says so.

Content without a source is the author's own design.
