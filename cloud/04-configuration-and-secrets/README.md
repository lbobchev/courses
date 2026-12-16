# Configuration and Secrets for Cloud Native Services

> **Level:** Intermediate · **Time:** 4-5 hours · **Tested with:** Python 3.13.5 and 3.15.3 (standard library only), Kubernetes documentation for version 1.38, OpenFeature concepts

## What you will build

You build a small configuration library (`cfgkit`) in Python. It reads settings in layers: defaults, a TOML file, and environment variables.
It checks the settings against a typed schema and fails fast with a list of all errors.

Secret values never print. The `repr`, the `str`, and the log output show a mask. The library reloads the file when it changes, and it keeps the old values when the new file is bad.
The library also has a feature flag evaluator with a percentage rollout. The decision stays the same for each user.

## What you will learn

- Separate configuration from code, and explain the rule in the Twelve-Factor App.
- Build configuration layers with a clear order of precedence, and validate them against a typed schema.
- Explain why a Kubernetes Secret is not encrypted by default, and what base64 does not do.
- Describe encryption at rest, envelope encryption, and a key management service (KMS).
- Compare the Secrets Store CSI driver and the External Secrets Operator.
- Explain workload identity: bound service account tokens, OIDC federation, and SPIFFE.
- Keep secret values out of `repr`, logs, and error messages.
- Reload configuration with no restart, and keep the last good values when a reload fails.
- Evaluate a feature flag with a stable percentage rollout, using the concepts of OpenFeature.

## Before you start

Prerequisites (skills):

- You can write a Python class and a function that takes a dictionary.
- You can read a TOML file and set an environment variable in a shell.
- You know what an HTTP service is, and what a container is.
- You can run `make` targets in a terminal.

Setup:

1. Install Python 3.13 or newer, and GNU Make.
2. Open a terminal in the module folder. Use `project/` for the exercise and `solution/` for the reference.
3. Run the tests.

```sh
cd project           # or: cd solution
make test            # runs 44 tests
make clean           # removes __pycache__ folders
```

The tests need no network, no Docker, and no cluster. The module has no third-party package.
All secret values in the tests are fake values such as `example-not-a-real-secret`.

## 1. What configuration is

Configuration is everything that changes between deploys of the same code. Examples are the address of a database, the credentials for a service, and the number of worker threads.

The Twelve-Factor App states the rule in factor III: store deploy-specific configuration in the environment, and keep it separate from code.
The site gives one test. If you can open-source the code base at any moment and expose no credential, then you separated the configuration well.

Settings that do not change between deploys stay in code. Examples are the wiring of modules and the routes of an application.

The Twelve-Factor text prefers one environment variable for each setting. It warns against named groups such as "staging" and "production", because the number of groups grows with each deploy.

Modern services also use a file that a platform mounts. Keep these rules: one source of truth for each value in each deploy, no secret in code or in an image, and a typed and validated result that you can print without its secrets.

## 2. Layers and precedence

A layered configuration merges several sources. Each source is a layer. A later layer wins over an earlier layer.

| Layer | Example source | Typical content |
|---|---|---|
| 1. Defaults | the code | safe values that work on a laptop |
| 2. File | a TOML file that the platform mounts | settings of the deploy |
| 3. Environment | `APP_PORT=9000` | overrides for one process or one container |
| 4. Command line | `--port 9000` | one-time overrides (not in this module) |

The precedence is the most important design choice. Write it in the documentation, and test it.

The module flattens every layer into one dictionary with dotted keys. A TOML table `[db]` with `host = "h"` becomes the key `db.host`.
The flat form makes the merge simple: a later layer overwrites the keys of an earlier layer.

```python
def flatten(nested, prefix=""):
    flat = {}
    for key, value in nested.items():
        path = f"{prefix}{key}"
        if isinstance(value, dict):
            flat.update(flatten(value, f"{path}."))
        else:
            flat[path] = value
    return flat


def merge_layers(*layers):
    merged = {}
    for layer in layers:
        merged.update(layer)
    return merged
```

The environment layer maps variable names to keys. The prefix `APP_` selects the variables of the application.
A double underscore (`__`) marks a nesting level. A single underscore stays in the name.

With this rule, `APP_DB__HOST=db.internal` sets `db.host`, and `APP_LOG_LEVEL=debug` sets `log_level`.
The environment gives only text. The schema in the next section converts the text to the right type.

## 3. A typed schema and fail fast

A service must refuse to start with a wrong configuration. The error must be easy to read.
A typo that shows up at 3 o'clock at night, in a rarely used code path, is a bad failure.

A schema lists each key, its type, its default, and its limits.

```python
schema = Schema({
    "port": Field("int", default=8080, minimum=1, maximum=65535),
    "log_level": Field("str", default="info", choices=("debug", "info", "warn")),
    "db.host": Field("str", default="localhost"),
    "db.password": Field("secret"),
})
```

The `validate` method does four things:

1. It converts the text of each key to its type (`int`, `float`, `bool`, `list`, `secret`, `str`).
2. It applies the default when no layer sets a key.
3. It reports a key that the schema does not know. This catches typos such as `APP_PROT`.
4. It collects all errors, and raises one `ConfigError`. The operator then fixes all problems in one step.

The error text names the key and the reason, for example `port: must be at most 65535`.
The error text never contains the value of a secret. A test checks this rule.

Treat a boolean with care. The text `"false"` is a non-empty string, and Python treats it as true.
The conversion function accepts the words `1`, `true`, `yes`, and `on` for true, and `0`, `false`, `no`, and `off` for false. It rejects all other words.

## 4. ConfigMaps and Secrets in Kubernetes

Kubernetes has two objects for configuration. A ConfigMap holds non-secret data. A Secret holds a small amount of sensitive data, such as a password, a token, or a key.
Both can reach a Pod as environment variables (`secretKeyRef`) or as files in a volume (`secret.secretName`).

The documentation for Kubernetes 1.38 makes these points about a Secret:

- The values in the `data` field are base64 text. Base64 is an encoding, not encryption. Anyone who can read the object can decode the value.
- By default, the API server stores Secrets unencrypted in `etcd`, the data store of the cluster.
- Anyone who can create a Pod in a namespace can read every Secret in that namespace. This includes a person who creates a Deployment.
- The documentation lists these good practices: enable encryption at rest, use RBAC (role-based access control) with least privilege, restrict access to some containers, and think about an external secret store.

You can see the base64 effect in a terminal:

```sh
echo -n 'my-password' | base64        # bXktcGFzc3dvcmQ=
echo 'bXktcGFzc3dvcmQ=' | base64 -d   # my-password
```

Two more facts are common knowledge in the Kubernetes community. This module did not confirm them on the page that it read, so check them in your version:

- A Secret has a size limit of 1 MiB.
- A Secret with `immutable: true` cannot change. You must create a new Secret with a new name. This reduces the load on the kubelet.

A Secret has types such as `Opaque`, `kubernetes.io/tls`, and `kubernetes.io/dockerconfigjson`. A type gives the expected keys.

Prefer files for secrets. A process environment leaks easily (crash dumps, child processes, debug pages), and only a file can change with no restart (section 9).

## 5. Keep secrets out of output

Most secret leaks do not come from an attacker who breaks encryption. They come from `print(config)`, a log line, a stack trace, or an error page.

The solution is a wrapper type. The wrapper holds the value, and all the usual ways to print the value show a mask.

```python
MASK = "********"

class Secret:
    __slots__ = ("_value",)

    def __init__(self, value):
        self._value = str(value)

    def reveal(self):
        return self._value

    def __repr__(self):
        return f"Secret({MASK})"

    def __str__(self):
        return MASK

    def __format__(self, spec):
        return format(MASK, spec)

    def __reduce__(self):
        raise TypeError("Secret cannot be pickled")
```

Rules for this type:

- `repr` matters as much as `str`. A dictionary or a list that contains a `Secret` prints the `repr` of the item.
- `__format__` covers f-strings. `f"{secret:>12}"` must not show the value.
- Pickling raises an error, so the value does not reach a cache or a queue by accident.
- Only the code that really needs the value calls `reveal()`. A search for `reveal(` in a review shows all the places.
- The class has no `__hash__`, because a hash of a secret can leak information.

A mask in the type does not catch a secret that was copied into a plain string. For that case, add a second line of defence: redact known secret values in log output.

The function `mask_text(text, secrets)` replaces each secret value in a text with the mask.

The function replaces the longest value first. If it replaced a short value first, it could leave the end of a longer value in the text.
The function ignores empty values. An empty value would match everywhere.

A `logging.Filter` applies the function to every log record. The filter formats the message first, and then clears the arguments.
GitHub does the same thing in its logs: it replaces known secret values with asterisks. It also states the limit. The match must be exact, so a changed form of the secret (for example a base64 form) is not hidden.

The deeper rule is: do not log values that you do not need. Redaction is the last defence, not the first.

## 6. Encryption at rest, envelope encryption, and the KMS

By default, the API server writes Secrets to `etcd` as plain text. The setting `--encryption-provider-config` points to an `EncryptionConfiguration` file that turns on encryption.
If the flag is missing, or the first provider is `identity`, the data is not encrypted.

```yaml
apiVersion: apiserver.config.k8s.io/v1
kind: EncryptionConfiguration
resources:
  - resources:
      - secrets
    providers:
      - kms:
          apiVersion: v2
          name: myKmsPlugin
          endpoint: unix:///var/run/kmsplugin/socket.sock
          timeout: 3s
      - identity: {}
```

The API server tries the providers in order. It writes with the first one. It can read with any of them.
The `identity: {}` entry at the end lets the server still read old data that was written before encryption was on.

There are two kinds of provider:

| Kind | Providers | Where the key lives |
|---|---|---|
| Local | `aescbc`, `aesgcm`, `secretbox` | in the configuration file on the control plane host |
| KMS | `kms` (version v2) | in an external key management service |

A local key sits next to the data it protects. A person who steals a backup of the control plane host gets both.

### Envelope encryption

Envelope encryption uses two kinds of key:

1. A data encryption key (DEK) encrypts the data. It is used very often, and it stays close to the data.
2. A key encryption key (KEK) encrypts the DEKs. It stays in the key management service (KMS). The KMS does not release it.

A KMS plugin runs on the control plane host. It talks to the API server over a Unix domain socket, and to the remote KMS over the network.
KMS version 2 is stable since Kubernetes 1.29. In version 2, the API server derives a new DEK for each encryption from a seed. The seed changes when the KEK rotates.
KMS version 1 is deprecated, and it is off by default since 1.29.

The pattern is not only for Kubernetes. A cloud database, an object store, and a backup tool all use envelope encryption. The benefit is simple. You rotate the KEK, and you do not re-encrypt all the data.
Cloud key services (for example AWS KMS, Azure Key Vault, and Google Cloud KMS) implement the KEK role.

Encryption at rest in the API server protects the stored resources. It does not protect data that a Pod reads from a mounted volume. It also does not protect against a person with API access.
Combine it with RBAC and audit logs.

## 7. External secret stores

A Secret in the cluster is still a copy. A different design keeps the source of truth in an external secret store and brings the value to the Pod. Two open source projects do this.

| Property | Secrets Store CSI driver | External Secrets Operator (ESO) |
|---|---|---|
| Main idea | a CSI volume that mounts secrets as files | a controller that copies external values into Kubernetes Secrets |
| Main resource | `SecretProviderClass` | `ExternalSecret`, `SecretStore`, `ClusterSecretStore` |
| Value goes to | a file in the Pod; a Kubernetes Secret only if you ask for a sync | a normal Kubernetes Secret |
| Providers (from the pages read) | Akeyless, AWS, Azure, Conjur, GCP, OpenBao, Vault | AWS, Azure Key Vault, Google Cloud Secret Manager, Vault, 1Password, and many others |

The documentation of the CSI driver that this module read lists "auto rotation" and "sync as Kubernetes Secret" as alpha features. Check the current page before you rely on them.

Choose with these questions:

- Do you want the value to stay out of etcd? Then use the CSI driver and mount files, and do not sync.
- Does your software only read Kubernetes Secrets (for example a Helm chart)? Then ESO is easier.
- Does a person or a pipeline need a value in more than one cluster? ESO with a refresh interval is a good fit.

Both tools need a credential to reach the external store. That leads to the next topic.

## 8. Workload identity: no stored credential

The best secret is one that does not exist. A workload identity proves who a process is, with no password that a person stores.

### Bound service account tokens

A Pod gets a ServiceAccount. Since Kubernetes 1.20, the Pod gets a bound token in a projected volume (`serviceAccountToken` with `audience` and `expirationSeconds`).
The token expires and the kubelet rotates it. It has an audience (`aud`) that names the service that may accept it. It stops to be valid when the Pod is deleted.
These details come from general Kubernetes knowledge. The page that this module read did not show that part, so check them for your version.

### OIDC federation

The API server can publish an OpenID Connect (OIDC) discovery document and the public keys. An external system, such as a cloud identity service, reads them.
It verifies the signature of a Pod token and exchanges it for a short-lived cloud credential. No long-lived cloud key must be stored in the cluster.
Cloud providers name this feature differently, but the open standard under it is the same.

### SPIFFE

SPIFFE (Secure Production Identity Framework for Everyone) is an open standard for workload identity.

- A SPIFFE ID is a URI: `spiffe://<trust domain>/<workload identifier>`, for example `spiffe://acme.com/billing/payments`.
- The trust domain is the trust root. Staging and production normally use different trust domains.
- An SVID (SPIFFE Verifiable Identity Document) proves the ID. It is an X.509 certificate or a JWT.
- The Workload API gives the workload its ID, a short-lived key and certificate, and the trust bundle. The workload needs no secret to ask for them.

The SPIFFE documentation advises X.509-SVIDs whenever possible, because a token can be replayed. SPIRE is the reference implementation of SPIFFE. This module did not read its documentation.

Use the identity for mutual TLS between services, and to log in to a secret store.

## 9. Reload with no restart

A change of a secret or a setting should not need a restart of all Pods. A restart drops connections and warms the caches again.

Facts about Kubernetes:

- A file from a ConfigMap or a Secret volume is updated by the kubelet after a delay.
- An environment variable is fixed at the start of the container. Only a restart changes it.

The library polls the file. It computes a SHA-256 digest of the content, not the modification time. A digest finds a change that keeps the same size and timestamp, and it ignores a `touch`.

Rules for a safe reload:

1. Build the new values completely before you use them.
2. Validate them with the same schema as the start.
3. Swap them in one step. A reader sees the old dictionary or the new dictionary, and never a mix.
4. If the new file is bad (a typo, a broken TOML), keep the old values. Report the error in a log and in a metric. Do not crash a running service.
5. Say which settings reload and which need a restart. A listening port does not reload.

Call `reload_if_changed()` from a timer thread, or from a signal handler for `SIGHUP`. A timer needs no extra tool, so it is the simpler choice.

## 10. Feature flags and OpenFeature

A feature flag is a setting that turns code on or off at run time, with no deploy. Flags support trunk-based development, canary releases, and quick rollback.
A flag is a different object than a setting. A setting is the same for all users of a deploy. A flag can give a different answer to each user.

OpenFeature is an open specification for feature flag evaluation. It does not replace a flag service. It gives one API that works with many flag providers. Its main ideas:

- A **provider** connects the API to the flag service, or to a file.
- A **client** asks for a flag value, for example a boolean.
- The **evaluation context** is the data about the request. It can be set globally, on the client, and for one evaluation. The levels are merged.
- The **targeting key** is an optional string that identifies the subject, such as a user ID. It is the base of a stable percentage rollout.
- A **hook** runs code before or after an evaluation. A hook can remove personal data from the context.
- An evaluation returns a value and details: a **reason** and, for a failure, an error code.

The OpenFeature page that this module read did not state the version number of the specification. It marks parts of the specification as experimental, hardening, or stable.
Common reasons are `STATIC`, `DEFAULT`, `TARGETING_MATCH`, `SPLIT`, `DISABLED`, and `ERROR`. Common error codes are `FLAG_NOT_FOUND` and `TARGETING_KEY_MISSING`. The reason and error code names are from the specification.
This module did not confirm them on the pages that it read, so check them in the specification before you rely on them.

### A stable percentage rollout

The rule: map each user to a number from 0 to 9999 and compare it with the rollout.

```python
def bucket(flag_key, targeting_key):
    digest = hashlib.sha256(f"{flag_key}:{targeting_key}".encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big") % 10000

value = bucket(flag_key, targeting_key) < int(rollout * 10000 / 100)
```

Why this design is right:

- **Stable.** The hash of the same flag and user gives the same number in every process and on every machine. Do not use Python `hash()`: it changes for each process.
- **Monotonic.** If you raise the rollout from 20 to 40 percent, all users in the first group stay in. No user flips on and off.
- **Independent between flags.** The flag key is part of the input. The same 10 percent of users do not get every new feature.
- **Even.** SHA-256 spreads users evenly. The test checks that 30 percent gives about 3000 of 10000 users.

The evaluator also follows these rules:

| Case | Result | Reason |
|---|---|---|
| Unknown flag | the default | `ERROR` with `FLAG_NOT_FOUND` |
| Flag is off | the default | `DISABLED` |
| The user is on the allow list | `True` | `TARGETING_MATCH` |
| Rollout 100 or 0 | `True` or `False` | `STATIC` |
| Partial rollout without targeting key | the default | `ERROR` with `TARGETING_KEY_MISSING` |
| Partial rollout with targeting key | by bucket | `SPLIT` |

Never let a flag service failure break a request. Return the default value and log the reason.
Remove flags that finished their job. Old flags are technical debt.

## Project tasks

Each task matches a `TODO(n)` comment in `project/`. The tests in `tests/` check the result.

1. **Secret masking** (`cfgkit/secret.py`). Make `__repr__`, `__str__`, and `__format__` show `MASK`, never the value.
2. **Text redaction** (`mask_text`). Replace every secret value with `MASK`. Replace the longest value first. Skip empty values.
3. **Type conversion** (`coerce` in `cfgkit/schema.py`). Convert text to `int`, `float`, `bool`, `list`, and `secret`. Check minimum, maximum, and choices. Raise `ValueError` with a clear text.
4. **Schema validation** (`Schema.validate`). Apply defaults. Report unknown keys. Raise one `ConfigError` that lists all problems. The texts are `<key>: required`, `<key>: unknown key`, and `<key>: <reason>`.
5. **Flatten and merge** (`flatten` and `merge_layers` in `cfgkit/layers.py`). A later layer wins. The input dictionaries do not change.
6. **Environment layer** (`env_layer`). Keep the names with the prefix. Remove the prefix. Use lower case. Map `__` to `.`.
7. **Reload** (`Config.reload_if_changed`). Compare the SHA-256 digest. Swap in the new values. Keep the old values and set `last_error` when the file is missing, broken, or invalid.
8. **Flag bucket** (`bucket` in `cfgkit/flags.py`). Use SHA-256 of `flag_key:targeting_key`, the first 8 bytes as a big-endian integer, and modulo 10000. The tests check fixed values.
9. **Flag evaluation** (`FlagEvaluator.evaluate_bool`). Follow the table in section 10.

Hint: in task 3, check `bool` before `int`, because `True` is an `int` in Python. In task 9, check the allow list before the rollout.

## Run the tests

```sh
cd solution
make test
```

Expected result for `solution/`: `44 passed, 0 failed`. In `project/` at the start, most tests fail. When you finish all tasks, the result is the same as in `solution/`.
The last line of the output has the form `N passed, M failed`. The exit code is not 0 when a test fails.

## Common mistakes

- Treating base64 as protection. A Secret value in a Git repository is a leaked secret, even when it is base64 text.
- Printing the configuration at start for "debug". Print the masked form, and test that the mask works.
- Reading the environment in many places of the code. Read it once, in the configuration layer, and pass a typed object.
- Using a modification time to find a change in a file. A mounted file can change with the same time stamp.
- Crashing when a reload fails. A bad file in production must keep the old values and raise an alarm.
- Using `hash()` or a random number for a rollout. The user then flips between the two experiences.
- Storing a long-lived cloud key in the cluster to reach a secret store, when workload identity is available.
- Putting a secret in an image layer or in a build argument. Anyone who gets the image gets the secret.

## Going further

- Add a `duration` type (`30s`, `5m`) to the schema, with tests.
- Add a metric `config_reload_total` with the labels `result="ok"` and `result="error"`.
- Optional and NOT RUN here: mount a Secret in a Pod on a cluster, and watch the file change. This needs a cluster.

## Verification status

- `make test` in `solution/` with Python 3.13.5: `44 passed, 0 failed`. PASSED.
- `make test` in `project/` with Python 3.13.5: `6 passed, 38 failed`. As expected for the starter.
- `python3 tests/run_tests.py` in `solution/` and in `project/` with Python 3.15.3 in the Docker image `python:3.15-slim` (option `--network none`): `44 passed, 0 failed` and `6 passed, 38 failed`.
- `diff -r` of the `tests/` folders of `project/` and `solution/`: no difference.
- NOT RUN: any step with a Kubernetes cluster, the Secrets Store CSI driver, the External Secrets Operator, a KMS plugin, SPIRE, or the OpenFeature SDK. The tools are not on the machine.

## Sources

- https://12factor.net/config - factor III: configuration in the environment, strict separation from code, the open-source litmus test, and the warning about named environments. (checked 2026-12-16)
- https://kubernetes.io/docs/concepts/configuration/secret/ - base64 is encoding, Secrets are unencrypted in etcd by default, the Pod-creation access risk, the good practices, the Secret types, and the use as environment variables and volume files. The immutable field, the 1 MiB limit, and the volume update delay are NOT confirmed (the page was cut). (checked 2026-12-16)
- https://kubernetes.io/docs/tasks/administer-cluster/encrypt-data/ - `EncryptionConfiguration`, the `--encryption-provider-config` flag, the provider order, `identity`, and the local providers `aescbc`, `aesgcm`, and `secretbox`. (checked 2026-12-16)
- https://kubernetes.io/docs/tasks/administer-cluster/kms-provider/ - KMS v2 is stable since v1.29, v1 is deprecated, the DEK and KEK roles, the new DEK for each encryption, and the plugin socket. (checked 2026-12-16)
- https://kubernetes.io/releases/ - the current minor version 1.38 (released 2026-12-16). (checked 2026-12-16)
- https://kubernetes.io/docs/concepts/security/service-accounts/ - ServiceAccount and RBAC facts. The bound token details and the OIDC discovery flags are from general knowledge and are NOT confirmed on the part of the page that was read. (checked 2026-12-16)
- https://spiffe.io/docs/latest/spiffe-about/spiffe-concepts/ - the SPIFFE ID format, trust domain, SVID types, the Workload API, the trust bundle, and the advice for X.509-SVIDs. (checked 2026-12-16)
- https://secrets-store-csi-driver.sigs.k8s.io/ - the CSI driver, `SecretProviderClass`, the supported providers, and the alpha status of rotation and sync. (checked 2026-12-16)
- https://external-secrets.io/latest/ - the External Secrets Operator, `ExternalSecret`, `SecretStore`, `ClusterSecretStore`, and the provider list. The refresh interval and the CNCF status are NOT confirmed. (checked 2026-12-16)
- https://openfeature.dev/docs/reference/concepts/evaluation-context - the evaluation context, the targeting key, the context merge levels, and the hooks for personal data. (checked 2026-12-16)
- https://openfeature.dev/specification/ - the conformance rules and the document statuses (experimental, hardening, stable). The reason and error code names are NOT confirmed on this page. (checked 2026-12-16)
- https://docs.github.com/en/actions/security-for-github-actions/security-guides/security-hardening-for-github-actions - exact-match secret redaction in logs and its limits. (checked 2026-12-16)

Content without a source is the author's own design. This includes the `cfgkit` library, the bucket algorithm, the reload rules, the tasks, and the tests.
