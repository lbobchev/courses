# Containers and Images: Build Them Small, Safe, and Traceable

> **Level:** Intermediate · **Time:** 4-5 hours · **Tested with:** Python 3.13 (standard library only; the code also targets Python 3.15); OCI image-spec v1.1.1, runtime-spec v1.3.0, distribution-spec v1.1.1; Docker Build documentation (BuildKit) read on 2026-12-16. The optional image build is NOT RUN.

## What you will build

You build a linter for a `Dockerfile`. The linter is a Python package named `dflint`. It parses the file, applies 10 rules, and reports each finding with a rule id, a severity, and a line number. It returns an exit code that a pipeline can use.

Then you use the linter on a bad `Dockerfile`. You rewrite the file so that the linter reports no finding. The rewrite shows you the practices of this module in a real file: pinned base images, a non-root user, multi-stage builds, cache mounts, and exec-form commands.

The tests need no Docker and no network access.

## What you will learn

- Describe the three OCI specifications and what each one defines.
- Explain image layers and the build cache, and order a `Dockerfile` to use the cache well.
- Write a multi-stage build with a small final image.
- Choose a base image: full, slim, distroless, or `scratch`.
- Run a process as a non-root user, and pin a base image by digest.
- Use BuildKit cache mounts and secret mounts.
- Put the OCI annotations (labels) on an image.
- Explain SBOM and provenance attestations, and image signatures, at overview level.
- Write a parser and a rule engine for a line-based file format.

## Before you start

Prerequisites (skills):

- You can read a `Dockerfile` (the instructions `FROM`, `RUN`, `COPY`, `CMD`).
- You can write Python functions, dataclasses, and regular expressions.
- You know what a Linux user id and a process are.
- You can run `make` in a terminal.

Setup:

1. Install Python 3.13 or newer and `make`.
2. Open a terminal in `project` (your starter) or `solution` (the reference).
3. Run the tests:

```sh
cd project           # or: cd solution
make test            # last line: N passed, M failed
make clean
```

4. Run the linter on a file:

```sh
python3 -m dflint samples/bad.Dockerfile
python3 -m dflint --strict exercise/Dockerfile
```

5. Docker is optional. It is only for the "Going further" steps.

## 1. What an image is: the OCI specifications

The Open Container Initiative (OCI) keeps three specifications. The release page on 2026-12-16 showed these versions:

| Specification | Version | What it defines |
|---|---|---|
| Image specification | v1.1.1 | The format of an image: a manifest, a configuration, and a list of layers. |
| Runtime specification | v1.3.0 | How a runtime creates and runs a container from a filesystem bundle. |
| Distribution specification | v1.1.1 | The HTTP API of a registry: how to push and pull. |

An image has these parts:

- A **layer** is an archive of file changes. Layers stack, and a later layer can add or hide files.
- The **configuration** holds the default command, the environment, the user, and the history.
- The **manifest** lists the configuration and the layers by their digests.
- An **image index** lists many manifests, one for each platform (for example `linux/amd64` and `linux/arm64`).

A **digest** is a hash of the content, written as `sha256:<64 hex characters>`. The same content always has the same digest. A **tag** (for example `3.13-slim`) is a name that can point to different content at different times. This difference is the base of the "pin by digest" practice in section 6.

Because the specifications are open, you can build an image with one tool and run it with another runtime.

### Coming from another language

A language package (a JAR, a wheel, an npm package) holds code. An image holds code and its runtime and the operating-system files that it needs. The image is the unit that you deploy, whatever the language is.

## 2. Layers and the build cache

Each instruction that changes the filesystem (`RUN`, `COPY`, `ADD`) makes a layer. The builder keeps a cache. It reuses a layer when the instruction and its inputs did not change. A change of one layer invalidates all layers after it.

The Docker documentation says to put the steps that change rarely near the top, and the steps that change often near the bottom. The standard pattern for a Python service:

```dockerfile
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app/ app/
```

If only the code changes, the builder reuses the layer of the `pip install`. If you write `COPY . .` first, each code change invalidates the install layer.

Other facts about layers:

- A deleted file still takes space in the layer that created it. Remove temporary files in the same `RUN` that created them.
- `apt-get update` and `apt-get install` must be in the same `RUN`. A cached `update` layer on its own gives an old package list. The Docker best practices page says this. Rule `DF005` of the linter checks it.
- A secret that you copy into a layer stays in the image history. Section 8 shows the right way.

### The `.dockerignore` file

The `.dockerignore` file lists paths that the builder does not send to the build context. It uses `.gitignore`-style patterns. It makes the context smaller and avoids needless cache invalidation. A typical file:

```text
.git
**/__pycache__
.venv
node_modules
*.md
.env
```

Keep `.env` and key files out of the context. A `COPY . .` would add them to the image.

## 3. Multi-stage builds

A multi-stage build uses many `FROM` lines in one file. Each `FROM` starts a new stage. You build in the first stages, where the compilers and tools are. You copy only the results into the last stage.

```dockerfile
FROM golang:1.27 AS build
WORKDIR /src
COPY . .
RUN CGO_ENABLED=0 go build -o /out/server ./cmd/server

FROM gcr.io/distroless/static-debian13:nonroot
COPY --from=build /out/server /server
ENTRYPOINT ["/server"]
```

Facts from the Docker documentation:

- `AS <name>` gives a stage a name. `COPY --from=<name>` copies from that stage. A name keeps the file correct when you reorder stages.
- `docker build --target <stage>` builds only up to that stage. This is useful for a debug stage.
- BuildKit builds only the stages that the target needs. It can build independent stages in parallel.
- `COPY --from=<image>` can copy from an external image.

The result is a final image with no compiler, no package manager, and no source code. It is smaller, and it has a smaller attack surface.

## 4. Choosing a base image

| Base | Contents | Size | Notes |
|---|---|---|---|
| Full distribution image (for example `debian`) | shell, package manager, many tools | large | Easy to debug. Many packages to patch. |
| `-slim` variants | a reduced set of files | medium | A good default for interpreted languages. |
| Distroless | the application and its runtime only | small | No shell and no package manager. |
| `scratch` | nothing | smallest | For a static binary. |

About distroless, from the project page: the images "do not contain package managers, shells or any other programs you would expect to find in a standard Linux distribution". The images exist for static binaries, C, Java, Node.js, and Python 3. They are based on Debian 13 at the time of the check. The `debug` tags add a busybox shell. The page says that all images are signed with cosign using keyless signing. The page does not mention SBOMs.

Rules that follow from the missing shell:

- Use the exec form of `ENTRYPOINT` and `CMD`. There is no `/bin/sh` to parse a shell form.
- Debug with a `debug` tag or with an ephemeral debug container in your cluster. Do not add a shell to the production image.

How to choose:

1. Can you build a static binary? Use `scratch` or a distroless `static` image.
2. Do you need a language runtime? Use the distroless image or the `-slim` image of that runtime.
3. Do you need OS packages at runtime? Use `-slim`, and keep the package list short.

Smaller does not always mean safer. A small image has fewer packages to patch, but you must still rebuild it often.

## 5. Run as a non-root user

A process in a container runs as root by default. Root in a container is not root on the host, but it has many rights, and an escape is more dangerous. Run the service as a user that has no rights.

The Docker best practices page says: if a service can run without privileges, create a user and a group and switch with `USER`. It advises an explicit user id for deterministic results. It also says to avoid `sudo`.

```dockerfile
RUN groupadd --system --gid 10001 app \
 && useradd --system --uid 10001 --gid app --no-create-home app
USER 10001:10001
```

Why a numeric id: a Kubernetes check for `runAsNonRoot` can verify a number but not a name from the image. A numeric `USER` also needs no lookup in `/etc/passwd`.

Further points:

- Make application files readable but not writable for the service user.
- Use a read-only root filesystem at run time when the application allows it.
- A port below 1024 needs a privilege on many systems. Listen on a high port, such as 8080.

Rule `DF003` checks the final stage. A `USER` in an early build stage does not count, because only the last stage is the runtime image.

## 6. Pin the base image by digest

A tag such as `python:3.13-slim` moves when the maintainers publish a new build. A tag such as `python:latest` moves to a new major version. A build that you ran last week can give a different image today.

A digest does not move. The Docker documentation shows a pinned form:

```dockerfile
FROM alpine:3.21@sha256:<digest>
```

Keep the tag for people to read. The builder uses the digest. The cost: you lose automatic security fixes. The documentation advises you to use an update bot. It names GitHub Dependabot with `package-ecosystem: "docker"`. The bot opens a pull request when a new digest exists.

Policy that the linter implements:

| Rule | Severity | Meaning |
|---|---|---|
| `DF001` | error | the tag is `latest`, or there is no tag and no digest |
| `DF002` | warning | the image has no `@sha256:` digest |

The linter does not check a name that comes from a build argument (`FROM ${BASE}`). It does not check `scratch`. It does not check a stage name that an earlier stage defined.

The sample files use a digest of 64 zeros. It is a placeholder that no registry has. Use the real digest of your image: `docker buildx imagetools inspect <image>` shows it.

## 7. BuildKit features: cache mounts and bind mounts

BuildKit is the build engine of current Docker. It adds mounts for a `RUN` step.

**Cache mount.** A cache mount gives a package manager a directory that lasts between builds. The files do not become part of a layer.

```dockerfile
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install -r requirements.txt
```

The Docker documentation shows the same idea for npm. It says that each tool needs its own target path. For `apt`, use `sharing=locked` so that parallel builds do not damage the cache.

**Bind mount.** A bind mount makes files from the build context available for one `RUN`, read-only by default. The files are not saved in the layer or the cache.

```dockerfile
RUN --mount=type=bind,target=/src \
    make -C /src OUT=/out
```

Rule `DF008` accepts a `pip install` that has `--no-cache-dir` or a cache mount. It reports a `pip install` that has neither, because the pip cache then goes into the layer.

## 8. Secrets in builds

A build argument or an environment variable is not a place for a secret. The Docker documentation says that build arguments and environment variables "are inappropriate for passing secrets" because they persist in the final image.

Use a **secret mount**:

```sh
docker build --secret id=pypi,src=$HOME/.pypi-token -t orders:dev .
```

```dockerfile
RUN --mount=type=secret,id=pypi \
    PIP_INDEX_URL="https://__token__:$(cat /run/secrets/pypi)@pypi.example.com/simple" \
    pip install -r requirements.txt
```

Facts:

- The secret is a file at `/run/secrets/<id>`. You can change the path with `target=`. You can also expose it as an environment variable with `env=` for the `RUN` step only.
- The secret exists only while that `RUN` step runs. It does not go in a layer.
- You can take the value from a file (`src=`) or from an environment variable (`env=`).

Rule `DF006` reports an `ENV` or `ARG` whose name contains `PASSWORD`, `PASSWD`, `SECRET`, `TOKEN`, `APIKEY`, `API_KEY`, `PRIVATEKEY`, or `PRIVATE_KEY`. The check is by name. It cannot find a secret in a value.

Rule `DF007` reports a download that is piped into a shell (`curl ... | sh`). Such a command runs code that you did not check, and the build is not repeatable. Download to a file. Check a checksum. Then run it.

## 9. Reproducible builds

A build is reproducible when the same inputs give the same image digest. Three groups of inputs must not change:

1. **The base image.** Pin it by digest.
2. **The packages.** Pin versions and use a lock file.
3. **The timestamps.** File times and the image creation time change at each build.

BuildKit supports the standard variable `SOURCE_DATE_EPOCH`. The Docker documentation says that it sets the timestamps in the image index, the configuration, and the file metadata to a Unix time that you give. A value of `0` gives a fixed time. You can also use the time of the Git commit.

```sh
SOURCE_DATE_EPOCH=$(git log -1 --pretty=%ct) \
  docker buildx build --build-arg SOURCE_DATE_EPOCH=$SOURCE_DATE_EPOCH -t orders:1.4.2 .
```

The Docker page that this module read does not describe all the caveats. Read the BuildKit reproducible-builds document (`docs/build-repro.md` in the `moby/buildkit` repository) before you promise identical results. This module did not read that file.

## 10. Image labels: the OCI annotations

Labels (annotations) tell people and tools what an image is. The OCI image specification defines pre-defined keys with the prefix `org.opencontainers.image.`. All keys and values are strings.

| Key | Meaning | Format rule |
|---|---|---|
| `org.opencontainers.image.created` | when the image was built | RFC 3339 date and time |
| `org.opencontainers.image.version` | the version of the packaged software | may be a SemVer string |
| `org.opencontainers.image.revision` | the source control revision | a revision id |
| `org.opencontainers.image.source` | a URL to the source code | a URL string |
| `org.opencontainers.image.licenses` | the license | an SPDX license expression |

The specification has more keys (for example `title`, `description`, `url`, `authors`, `vendor`, `base.name`, `base.digest`). This module read the five keys of the table.

```dockerfile
LABEL org.opencontainers.image.source="https://example.com/acme/orders"
```

Set the dynamic keys (`created`, `revision`, `version`) from your pipeline with build arguments or with the `--label` flag. Rule `DF010` (severity info) checks that the final stage has the `source` label. That label lets tools (for example dependency bots) link an image to its repository.

## 11. SBOM, provenance, and signatures

Three kinds of evidence make an image trustworthy.

**SBOM (software bill of materials).** A list of the components in the image. BuildKit can attach it at build time with `--sbom=true`.

**Provenance.** A record of how the image was built: the source, the builder, and the parameters. BuildKit adds provenance with `mode=min` by default. You ask for more with `--provenance=mode=max`.

```sh
docker buildx build --sbom=true --provenance=mode=max -t registry.example.com/orders:1.4.2 --push .
```

Facts from the Docker attestations page:

- The attestations use the in-toto JSON format. The SBOM example uses the SPDX document type. The provenance uses the SLSA provenance type.
- They attach to the image index as separate manifests, one for each platform. You can read them in a registry without a pull of the image.
- The default `docker` driver needs the containerd image store to build attestations. The classic store has no image indexes.
- The `local` and `tar` exporters write the attestations as JSON files, because they cannot store them in a manifest.

**Signatures (overview).** An attestation says something about an image. A signature proves who said it. The distroless project signs its images with cosign and keyless signing (short-lived certificates tied to an OIDC identity). Its page shows how to verify an image before use. Your pipeline can do the same for your own images, and your cluster can reject images without a valid signature. This module only gives the overview. It did not read the Sigstore documentation.

## 12. The dflint design

The linter has four small parts. This separation follows the Pipeline pattern: parse, check, report.

```text
dflint/parser.py   text -> Dockerfile (list of Instruction with line numbers)
dflint/model.py    Instruction, Stage, Finding, Dockerfile.stages()
dflint/rules.py    ten rule functions and the RULES table
dflint/lint.py     lint(), format_finding(), exit_code()
dflint/__main__.py the command line
```

A rule is a function from a `Dockerfile` to a list of `Finding` objects. A `Rule` record holds the id, the severity, a title, and the function. To add a rule, write one function and add one line to `RULES`. No other code changes. This is the Strategy pattern in a simple form.

The ten rules:

| Id | Severity | Finds |
|---|---|---|
| `DF001` | error | a base image with the tag `latest` or without a tag |
| `DF002` | warning | a base image without a digest |
| `DF003` | error | a final stage that runs as root (no `USER`, or `root` or `0`) |
| `DF004` | warning | `ADD` for a local file (use `COPY`) |
| `DF005` | error | `apt-get update` in a `RUN` without `install` |
| `DF006` | error | a secret-like name in `ENV` or `ARG` |
| `DF007` | error | `curl` or `wget` piped into a shell |
| `DF008` | warning | `pip install` without `--no-cache-dir` or a cache mount |
| `DF009` | warning | `CMD` or `ENTRYPOINT` in shell form |
| `DF010` | info | no `org.opencontainers.image.source` label in the final stage |

Why `DF009` matters: with the shell form, the shell is process 1. A shell does not pass `SIGTERM` to its child process by default. The container then waits for `SIGKILL` after the grace period.

Parser rules in short:

- A line that starts with `#` is a comment. A blank line is skipped.
- A line that ends with `\` continues on the next line. A comment line inside a continuation is dropped.
- The instruction keyword is case-insensitive. The parser makes it upper case.
- `Instruction.line` is the first line. `Instruction.end_line` is the last line.
- The parser does not support here-documents (`RUN <<EOF`) and the `# escape=` directive.

The exit code: 0 when there is no error. With `--strict`, a warning also gives 1. The exit code 2 means a usage error.

## Project tasks

1. **TODO(1) Parser** (`dflint/parser.py`). Implement `parse`. Skip comments and blank lines. Join continuation lines. Upper-case the keyword. Record `line` and `end_line` (1-based). The tests cover continuation, comments inside a continuation, stages, flags, and the JSON form.
2. **TODO(2) Base image and user rules** (`dflint/rules.py`). Implement `check_df001`, `check_df002`, and `check_df003`. Use `_checkable_stages` and `_split_image`. Take care with a registry port, as in `localhost:5000/team/app`. The colon there is not a tag.
3. **TODO(3) ADD and apt rules.** Implement `check_df004` and `check_df005`. `ADD` is fine for a URL and for an archive file name (`.tar`, `.tar.gz`, `.tgz`, `.tar.xz`, `.txz`, `.tar.bz2`, `.tbz2`).
4. **TODO(4) Secret and pipe rules.** Implement `check_df006` and `check_df007`. Handle both `ENV A=1 B=2` and the old form `ENV A 1`.
5. **TODO(5) Pip, CMD, and label rules.** Implement `check_df008`, `check_df009`, and `check_df010`. The label must be in the final stage.
6. **TODO(6) Output and exit code** (`dflint/lint.py`). Implement `format_finding` as `<path>:<line>: <severity> <rule> <message>`. Implement `exit_code` with the `strict` flag.
7. **TODO(7) Fix the Dockerfile** (`exercise/Dockerfile`). Rewrite the file until `python3 -m dflint --strict exercise/Dockerfile` reports `0 finding(s)`. Keep both stages, the `tini` package, and `EXPOSE 8080`. The test also checks that you did not delete the `COPY --from=build` lines. Hint: remove the `curl | bash` line, join the two `apt-get` lines, pin the base image, add a `USER`, and change `CMD` to the exec form.

## Run the tests

```sh
cd solution && make test
```

Expected last line for `solution`: `47 passed, 0 failed`. In `project` before your work: `12 passed, 35 failed`. The test files in the two folders are the same.

The tests read `samples/good.Dockerfile` (no finding), `samples/bad.Dockerfile` (all ten rules fire, 11 findings), and `exercise/Dockerfile`.

## Common mistakes

- Pinning only the tag. A tag can move. Pin the digest.
- Running `apt-get update` in its own `RUN`. The cache gives an old package list.
- Setting `USER` in the build stage only. The runtime stage runs as root.
- Passing a secret with `ARG`. It stays in the image history.
- Copying everything with `COPY . .` before the dependency install. Each code change rebuilds the dependencies.
- Using a name as the `USER` when a platform check needs a number.
- Treating a signature or an SBOM as a guarantee that the image has no weakness. They tell you what and who. They do not tell you that it is safe.

## Going further

- Add a rule: a `HEALTHCHECK` is missing (decide whether it is useful when Kubernetes probes exist).
- Add a rule for `RUN apt-get install` without `--no-install-recommends`.
- Build the fixed image with Docker. Run `docker buildx build --sbom=true --provenance=mode=max`. Inspect the attestations. This needs Docker and a real base image digest.
- Print the findings as JSON with `--format json`.

## Verification status

- `make test` in `solution/` ran with Python 3.13.5: `47 passed, 0 failed`.
- `make test` in `project/` ran with Python 3.13.5: `12 passed, 35 failed`. The package imports and the tests fail until the tasks are done.
- `diff -r project/tests solution/tests`: no difference.
- `make clean` ran in both folders. No `__pycache__` folder is left.
- NOT RUN: Python 3.15 (only 3.13.5 is on the machine).
- NOT RUN: `docker build` of the exercise image (the sample digest is a placeholder of 64 zeros, so no registry can serve it).
- NOT RUN: SBOM and provenance attestation of a real build.
- NOT CONFIRMED: the full BuildKit reproducible-build guidance (`moby/buildkit` `docs/build-repro.md`), the Sigstore documentation, the OCI keys other than the five in section 10.

## Sources

- https://opencontainers.org/release-notices/overview/ - versions: runtime-spec v1.3.0, image-spec v1.1.1, distribution-spec v1.1.1 (checked 2026-12-16)
- https://github.com/opencontainers/image-spec/blob/main/annotations.md - the pre-defined `org.opencontainers.image.*` keys, RFC 3339 for `created`, SPDX expression for `licenses`, string values (checked 2026-12-16)
- https://docs.docker.com/build/building/best-practices/ - multi-stage builds, pin digests, `.dockerignore`, non-root `USER`, `apt-get update` with `install`, `COPY` and `ADD`, Dependabot for digests (checked 2026-12-16)
- https://docs.docker.com/build/building/multi-stage/ - named stages, `COPY --from`, `--target`, external images as a stage (checked 2026-12-16)
- https://docs.docker.com/build/cache/optimize/ - layer order, cache mounts, bind mounts, `.dockerignore` (checked 2026-12-16)
- https://docs.docker.com/build/building/secrets/ - secret mounts, `/run/secrets/<id>`, the warning about `ARG` and `ENV` (checked 2026-12-16)
- https://docs.docker.com/build/metadata/attestations/ - SBOM and provenance attestations, flags, in-toto format, storage in the image index (checked 2026-12-16)
- https://docs.docker.com/build/ci/github-actions/reproducible-builds/ - `SOURCE_DATE_EPOCH` and the commit timestamp (checked 2026-12-16)
- https://github.com/GoogleContainerTools/distroless - what distroless images contain, the tags, keyless cosign signing (checked 2026-12-16)

Content without a source is the author's own design. The ten lint rules and their severities are the author's design. The base of each rule is the practice on the pages above.
