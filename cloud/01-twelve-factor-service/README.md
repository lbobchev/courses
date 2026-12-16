# The Twelve-Factor Service

> **Level:** Intermediate · **Time:** 4-5 hours · **Tested with:** Python 3.13 (standard library only; the code also targets Python 3.15); the Twelve-Factor text on 12factor.net ("Last updated 2017"); Kubernetes 1.38 documentation for the probe and shutdown facts

## What you will build

You complete a small HTTP service. The service follows the twelve-factor method and the rules of a container platform. It has these parts:

- typed configuration from environment variables, with validation that reports all errors at one time,
- logs in JSON on standard output, one object on each line,
- the endpoints `/healthz` (liveness) and `/readyz` (readiness),
- a graceful shutdown: after `SIGTERM` the service stops to be ready, finishes the requests in progress, and exits with code 0.

The tests start real servers on `127.0.0.1` with port 0. One test starts the service as a child process and sends it `SIGTERM`. No Docker and no cluster are needed.

## What you will learn

- Explain each of the twelve factors and say how it applies today.
- Read configuration from the environment, convert the types, and fail at start for a bad value.
- Write logs as an event stream on standard output in a machine-readable format.
- Keep a process stateless, and treat databases and queues as attached resources.
- Handle `SIGTERM` so that no request in progress is lost.
- Design liveness, readiness, and startup checks that do not cause outages.
- Explain the order of events when Kubernetes stops a pod.

## Before you start

Prerequisites (skills):

- You can write a Python class and a function with type hints.
- You know what an HTTP request and a status code are.
- You know what a process, a thread, and a signal are.
- You can run a command in a terminal and read its exit code.

Setup:

1. Install Python 3.13 or newer. Make sure that `make` is available.
2. Open a terminal in the `project` folder (your starter) or in the `solution` folder (the reference).
3. Run the tests. In `project` some tests fail until you finish the tasks.

```sh
cd project           # or: cd solution
make test            # last line: N passed, M failed
make clean           # remove __pycache__ folders
```

4. To run the service by hand, use these commands in the `solution` folder. Use a second terminal for `curl`.

```sh
APP_PORT=8080 python3 -m app
curl -s http://127.0.0.1:8080/readyz
curl -s "http://127.0.0.1:8080/slow?ms=3000" &
kill -TERM <pid-of-the-service>      # the slow request still finishes
```

## 1. The twelve factors, and how to read them today

The Twelve-Factor App is a method for software-as-a-service applications. The text on 12factor.net lists these twelve factors. The page says "Last updated 2017". A project on GitHub (`twelve-factor/twelve-factor`) works on an updated text. It uses the CC BY 4.0 license. The repository says that the updated text will replace the current one. Treat the twelve factors below as a stable checklist, and watch the repository.

| # | Factor | Reading today |
|---|---|---|
| 1 | Codebase | One repository for each deployable service. Many deploys (dev, staging, prod) come from one codebase. |
| 2 | Dependencies | Declare every dependency in a manifest and lock the versions. Do not rely on a tool that "is on the server". |
| 3 | Config | Keep config that changes between deploys in the environment. Never put it in the code or the image. |
| 4 | Backing services | A database, a queue, or a cache is an attached resource, reached by a URL from config. |
| 5 | Build, release, run | Build one image. Combine it with config to make a release. Run the release. Never change code on a running system. |
| 6 | Processes | Run the app as stateless processes. Store state in a backing service. |
| 7 | Port binding | The app is self-contained. It listens on a port that config sets. |
| 8 | Concurrency | Scale out with more processes. Do not make one process bigger and bigger. |
| 9 | Disposability | Start fast. Stop on `SIGTERM` with no lost work. |
| 10 | Dev/prod parity | Keep development and production as similar as you can: the same backing services, the same image. |
| 11 | Logs | Treat logs as a stream of events. Write them to standard output. The platform collects them. |
| 12 | Admin processes | Run one-off tasks (migrations, scripts) as separate processes from the same release. |

Where a modern platform adds to the text:

- The unit of a release is a container image. Factors 2 and 5 become "build one image and promote it".
- The platform (for example Kubernetes) does the scaling in factor 8. It starts more replicas when you ask.
- Observability is more than logs. Metrics and traces also leave the process through a standard path.
- Factor 12 becomes a Kubernetes `Job` that uses the same image as the service.

The rest of this module takes the factors that most often fail in practice: config, processes, port binding, logs, disposability, and health.

## 2. Factor 3: configuration from the environment

Config is everything that changes between deploys: addresses of backing services, credentials, feature switches, and timeouts. The test of the method is this: could you open-source the code now, with no credential in it?

Rules:

1. Read config from environment variables. The names are the interface of your service. Give them a common prefix (this project uses `APP_`).
2. Read all config in one place, at start. Convert the strings into typed values there. The rest of the code receives a `Config` object, and never calls `os.environ`.
3. Give each variable a default only when a safe default exists. A missing database URL is an error, not a default.
4. Validate. Check the type, the range, and the allowed values.
5. Report all errors together. The operator then fixes the deploy in one try, not in ten.
6. Fail fast: a service with bad config must exit at start with a clear message and a non-zero code. A running service that fails later is harder to debug.
7. Do not group config into named environments such as `config/production.yml`. The number of environments grows. Each deploy sets its own variables.
8. Never log a secret. Environment variables are visible to every process of the same user and to some debug tools. For secrets, prefer a mounted file or a secret manager when the platform offers one.

The project reads these variables:

| Variable | Type and range | Default |
|---|---|---|
| `APP_SERVICE_NAME` | non-empty text | `demo` |
| `APP_HOST` | non-empty text | `127.0.0.1` |
| `APP_PORT` | integer 0 to 65535 | `8080` |
| `APP_LOG_LEVEL` | `DEBUG`, `INFO`, `WARNING`, `ERROR` (case-insensitive) | `INFO` |
| `APP_SHUTDOWN_GRACE_SECONDS` | number from 0.1 to 300 | `10` |
| `APP_DRAIN_DELAY_SECONDS` | number from 0 to 60 | `0` |

The pattern in code:

```python
@dataclass(frozen=True)
class Config:
    port: int
    log_level: str

    @classmethod
    def from_env(cls, env: Mapping[str, str]) -> "Config":
        errors: list[str] = []
        port = _read_int(env, "APP_PORT", "8080", 0, 65535, errors)
        level = env.get("APP_LOG_LEVEL", "INFO").strip().upper()
        if level not in LOG_LEVELS:
            errors.append(f"APP_LOG_LEVEL: must be one of {', '.join(LOG_LEVELS)}")
        if errors:
            raise ConfigError(errors)
        return cls(port, level)
```

Design notes:

- `from_env` takes a mapping, not `os.environ`. A test passes a plain dictionary. This is the Value Object pattern with a factory method: the object is immutable and always valid.
- `frozen=True` makes the object immutable. No code can change the port while the service runs.
- The port value 0 is valid. It asks the operating system for a free port. Tests use it.
- `float("nan")` and `float("inf")` parse without an error. The range check `low <= value <= high` rejects both, because every comparison with `nan` is false.

## 3. Factors 4, 6, 8: backing services, processes, concurrency

**Stateless processes.** A process keeps no data between requests that the next request needs. Memory and the local disk are a cache for one process at most. The platform can kill a process at any time. A second replica must give the same answer as the first one.

Examples of hidden state:

- a session store in a Python dictionary,
- a file that a user uploaded to the local disk,
- a counter in a global variable that a report reads,
- a scheduled job that runs in each replica and so runs many times.

Move this state to a backing service: a database, an object store, or a cache.

**Backing services.** The code reaches a database, a queue, or an SMTP server with a URL from config. A replacement (a local database for a managed database) needs a change of config only. It needs no code change.

**Concurrency.** Scale out with the process model: run more copies. A process can use threads inside. The project uses `ThreadingHTTPServer`: one thread for each connection. Do not design a service that must run as exactly one copy, unless it needs a leader election.

## 4. Factor 7: port binding

A twelve-factor app exports HTTP by binding a port. It does not need a web server that is injected into the runtime. The platform routes traffic to the port.

In the project, `http.server` from the standard library gives the listener. This choice keeps the module free of dependencies. It is the author's choice for teaching. For a production service, use a server that is built for load.

Rules for the listener:

- Bind to the address and the port from config. Inside a container, the host is usually `0.0.0.0`. On a developer machine, use `127.0.0.1`.
- Print the real port after binding. With port 0 the port is not known before the bind. The project logs a `listening` event with the port.
- Use HTTP/1.0 behavior or set timeouts, so that an idle connection cannot hold a thread for ever.

## 5. Factor 11: logs as an event stream

A twelve-factor app never manages its log files. Each process writes events, one by one, to standard output. The execution environment collects the streams and sends them to a log system.

Why JSON lines:

- A machine can parse each line with no regular expression.
- A field has a name and a type. You can search `status >= 500`.
- A multi-line stack trace stays in one event if it is a string field.

The required fields of the project:

| Field | Meaning |
|---|---|
| `time` | UTC time in ISO 8601 with milliseconds and `Z` |
| `level` | `DEBUG`, `INFO`, `WARNING`, `ERROR`, or `CRITICAL` |
| `logger` | the logger name |
| `message` | the text of the event |
| other keys | the fields that the caller passes with `extra=` |
| `exception` | the formatted stack trace (only when present) |

The formatter in code:

```python
class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "time": ...,
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        for key, value in record.__dict__.items():
            if key not in _RESERVED:
                payload[key] = value
        return json.dumps(payload, default=str, separators=(",", ":"))
```

Points to know:

- `_RESERVED` is the set of attribute names that every `LogRecord` has. A name in `extra=` that is not in this set is a user field.
- `default=str` keeps the logger alive when a value cannot be serialized. A logger must never raise.
- The handler writes to `sys.stdout`. Do not configure a file handler in the app.
- Log the event, not the story. One request gives one `request` event with `method`, `path`, `status`, and `duration_ms`.
- A trace identifier belongs in each event when you have one. Add it as a field with `extra=`.

## 6. Factor 9: disposability and graceful shutdown

Processes are disposable. They start fast and stop on a signal. The platform may stop a process for a deploy, a scale-down, a node drain, or a failed node.

### What Kubernetes does when it stops a pod

The Kubernetes documentation describes the sequence. This module checked the page for the pod lifecycle. The page text was cut off before the termination section in this check. The steps below follow the documented design and the author's knowledge. Check them in the documentation for your version.

1. A deletion is requested. The pod gets a deletion time and the grace period starts. The default of `terminationGracePeriodSeconds` is 30 seconds.
2. In parallel, the pod is removed from the endpoints of its Services. The routing rules on each node need some time to change. Some traffic can still arrive for a short time.
3. If the pod has a `preStop` hook, the kubelet runs it. Its time counts in the grace period.
4. The kubelet sends `SIGTERM` to the main process of each container.
5. When the grace period ends, the kubelet sends `SIGKILL`.

Two results for your design:

- Your process must handle `SIGTERM`. The main process of a container is process 1. A process 1 that has no handler for `SIGTERM` can ignore the signal on Linux, and then waits for `SIGKILL`.
- The routing change and the signal are not in sequence. For a short time after `SIGTERM`, new requests can still arrive. The project has a setting for this: `APP_DRAIN_DELAY_SECONDS`. In the delay, the service is not ready but still accepts requests.

### The shutdown order of the project

1. A signal handler only sets a flag (`request_stop`). It does no real work. A signal handler in Python runs in the main thread, between two instructions of the main code.
2. The main flow wakes up and calls `shutdown()`.
3. `shutdown()` marks the service as not ready. `/readyz` now answers 503.
4. It waits for the drain delay. The platform removes the pod from the routing.
5. It stops the accept loop. `serve_forever` exits. No new connection is accepted.
6. It waits for the requests in progress, up to the grace period.
7. It closes the listening socket, logs `shutdown complete`, and returns. The process exits with code 0 when all requests finished, and with code 1 when the grace period ended first.

```python
def shutdown(self) -> bool:
    self._ready.clear()
    if self.config.drain_delay_seconds > 0:
        time.sleep(self.config.drain_delay_seconds)
    if self._thread is not None:
        self._httpd.shutdown()
        self._thread.join()
    drained = self.inflight.wait_idle(self.config.shutdown_grace_seconds)
    self._httpd.server_close()
    return drained
```

### Why the handler does not call `shutdown()` itself

`socketserver.BaseServer.shutdown()` waits until the `serve_forever` loop exits. If the loop runs in the thread that also handles the signal, the call waits for itself. The program freezes. The fix is the pattern of the project: the server loop runs in its own thread, and the main thread waits on an event.

### Counting requests in progress

A small class counts the requests. It uses a `threading.Condition`.

```python
class InflightTracker:
    def enter(self) -> None:
        with self._condition:
            self._count += 1

    def leave(self) -> None:
        with self._condition:
            self._count -= 1
            if self._count == 0:
                self._condition.notify_all()

    def wait_idle(self, timeout: float) -> bool:
        with self._condition:
            return self._condition.wait_for(lambda: self._count == 0, timeout)
```

`wait_for` returns the value of the predicate when the time ends. The result is `True` when the count is 0 and `False` when the timeout comes first. The `leave` call is in a `finally` block, so an exception cannot leave the count too high.

### The grace period

Choose the grace period from data. It must be longer than your slowest normal request and the drain delay. It must be shorter than `terminationGracePeriodSeconds` of the pod. If the application waits longer than the platform does, `SIGKILL` ends the process and the work is lost.

## 7. Health endpoints

A platform needs to ask a process three questions. Kubernetes has one probe for each.

| Probe | Question | If it fails |
|---|---|---|
| Liveness | Is the process stuck so that only a restart helps? | The kubelet restarts the container. |
| Readiness | Can this instance take traffic now? | The pod is removed from the Service endpoints. It is not restarted. |
| Startup | Has the application finished its start? | Liveness and readiness checks wait. If it fails too often, the container restarts. |

The probe mechanisms are `httpGet`, `tcpSocket`, `exec`, and `grpc`. The `httpGet` probe counts a status from 200 to 399 as success (confirmed in the probe documentation summary; the page text was cut off for the other sections).

The default values of the probe fields are: `initialDelaySeconds` 0, `periodSeconds` 10, `timeoutSeconds` 1, `successThreshold` 1, `failureThreshold` 3. This module did not confirm them on the page in this check. Confirm them in the Pod API reference.

Design rules:

1. **Liveness checks the process only.** It must not call the database. If the database stops, a restart of every replica does not help. It creates a restart storm.
2. **Readiness checks what this instance needs to serve.** A failed dependency that makes every request fail can make the instance not ready. Take care: if all replicas depend on the same service and all go not ready, the whole service is down. Decide for each dependency.
3. **Readiness must say "no" during shutdown.** This is how the load balancer learns to stop. The project does this.
4. **Use a startup probe for a slow start.** The budget is `failureThreshold` times `periodSeconds`. A slow start then does not force you to make the liveness probe slow.
5. **Keep the endpoints cheap and without authentication.** Do not run heavy work in a probe.
6. **Do not use one endpoint for all three probes.** The questions are different.

The handlers in the project:

```python
def health_response(self) -> tuple[int, dict]:
    return 200, {"status": "ok"}

def ready_response(self) -> tuple[int, dict]:
    if self.is_ready():
        return 200, {"status": "ready"}
    return 503, {"status": "shutting_down"}
```

An example pod section that matches the service:

```yaml
containers:
  - name: orders
    image: registry.example.com/shop/orders:1.4.2
    ports:
      - name: http
        containerPort: 8080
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
terminationGracePeriodSeconds: 30
```

## 8. Factors 1, 2, 5, 10, 12: build, release, run, parity, admin tasks

- **One codebase, many deploys.** A branch is not a deploy. A deploy is a running copy.
- **Dependencies.** Pin versions. This project uses only the standard library, which is the extreme case.
- **Build, release, run.** The build step makes an artifact (an image). The release step joins the artifact with config. The run step starts the process. Each release has an identifier and can be rolled back. A code change on a running system breaks the method.
- **Dev/prod parity.** The old text lists three gaps: time, people, and tools. Close them with fast deploys, with developers who help to run the service, and with the same kind of backing service in each place. Running the same image in development gives the best parity.
- **Admin processes.** A database migration is a one-off process. Run it from the same release, with the same config.

## 9. How the project is organized

```text
app/config.py        typed configuration (TODO 1)
app/logs.py          JSON log formatter (TODO 2)
app/server.py        readiness (TODO 3), in-flight counter (TODO 4),
                     shutdown (TODO 5), signal handlers (TODO 6)
app/__main__.py      process entry point: exit 2 for bad config
tests/               unit tests and one child-process test
```

The pattern for the entry point: load config, configure logging, build the service, install handlers, run, and map the result to an exit code (0 drained, 1 not drained, 2 bad config).

## Project tasks

Each task matches a `TODO(n)` in `project/`.

1. **TODO(1) Typed config** (`app/config.py`). Implement `Config.from_env`. Use the defaults and ranges of the table in section 2. Collect all errors in a list. Raise `ConfigError(errors)` when the list is not empty. The error text is `NAME: must be ...`. The helpers `_read_int` and `_read_float` exist. The tests check defaults, conversions, range errors, `nan` and `inf`, and the combined error list.
2. **TODO(2) JSON logs** (`app/logs.py`). Implement `JsonFormatter.format`. Return one line of compact JSON with `time`, `level`, `logger`, `message`, the extra fields, and `exception` when there is one. Hint: use `_RESERVED` to find the extra fields. The tests parse each line with `json.loads`.
3. **TODO(3) Readiness** (`app/server.py`). Implement `Service.ready_response`. Return `200` with `{"status": "ready"}` while the service is ready. Return `503` with `{"status": "shutting_down"}` after that.
4. **TODO(4) Idle wait** (`app/server.py`). Implement `InflightTracker.wait_idle`. Use `Condition.wait_for`. The tests check the cases: empty, busy, and woken up by `leave`.
5. **TODO(5) Graceful shutdown** (`app/server.py`). Implement `Service.shutdown` in the order of section 6. Return `True` when all requests finished. Make sure the call does not hang when `start()` was never called. The tests check readiness during the drain delay, a slow request that finishes, refused new connections, and a short grace period.
6. **TODO(6) Signal handlers** (`app/server.py`). Implement `install_signal_handlers`. For each signal, call `service.request_stop()`. Do not stop the server in the handler. One test sends `SIGTERM` to a child process and checks that its slow request finishes and that its exit code is 0.

## Run the tests

```sh
cd solution && make test
```

Expected last line for `solution`: `36 passed, 0 failed`. In `project` before your work, the last line shows failures: `5 passed, 31 failed`. The test files in `project/tests` and `solution/tests` are the same.

The tests use `127.0.0.1` and port 0. They need no root, no Docker, and no network access. The process test needs about 2 seconds.

## Common mistakes

- Reading `os.environ` in many places. Read it once.
- Using a default for a required value. A wrong default hides a missing config.
- Checking the database in the liveness probe. A database outage then restarts every pod.
- Calling `server.shutdown()` from the signal handler. The program freezes.
- A grace period that is longer than `terminationGracePeriodSeconds`. The platform sends `SIGKILL` first.
- Running the app through a shell form `CMD`. The shell is process 1 and may not pass `SIGTERM` to the app. Use the exec form.
- Printing logs as free text. A log system cannot filter them well.
- Keeping state in memory and calling the service "stateless".

## Going further

- Add the header `traceparent` to the request log event.
- Add a startup phase: the service answers `/healthz` at once but `/readyz` with 503 for 3 seconds. Test it with a fake slow initialization.
- Add a `/metrics` endpoint with a counter of requests in the Prometheus text format.
- Build a container image for the service with a non-root user. Run it with `docker run` and send `docker stop` to see the graceful shutdown. This step needs Docker and is not part of the tests.

## Verification status

- `make test` in `solution/` ran with Python 3.13.5: `36 passed, 0 failed`.
- `make test` in `project/` ran with Python 3.13.5: `5 passed, 31 failed`. The project builds and its tests fail until the tasks are done.
- `diff -r project/tests solution/tests`: no difference.
- `make clean` ran in both folders. No `__pycache__` folder is left.
- NOT RUN: Python 3.15 (the local machine has Python 3.13.5 only; the code uses no feature that is new in 3.14 or 3.15).
- NOT RUN: a real Kubernetes cluster and a Docker run of the service.
- NOT CONFIRMED on the official page in this check: the three gaps of the dev/prod parity factor (time, people, tools), the default values of the probe fields, the termination sequence details, and the behavior of process 1 on Linux.

## Sources

- https://12factor.net/ - the names of the twelve factors; the page says "Last updated 2017" (checked 2026-12-16)
- https://github.com/twelve-factor/twelve-factor - the updated text that will replace the current one; CC BY 4.0 (checked 2026-12-16)
- https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/ - the probe types (exec, httpGet, tcpSocket, grpc) and the purpose of the probes; the page text was cut off before readiness and startup sections (checked 2026-12-16)
- https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/ - the pod termination and probe field defaults; the page text was cut off before these sections, so the values in this module are NOT CONFIRMED (checked 2026-12-16)
- https://kubernetes.io/releases/ - the current Kubernetes minor version is 1.38 (checked 2026-12-16)

Content without a source is the author's own design.
