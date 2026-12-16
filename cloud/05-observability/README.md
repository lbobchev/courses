# Observability: Logs, Metrics, Traces, and SLOs

> **Level:** Intermediate · **Time:** 5-6 hours · **Tested with:** Python 3.13.5 and 3.15.3 (standard library only), OpenTelemetry specification 1.63.0, OTLP 1.12.0, semantic conventions 1.46.0, W3C Trace Context Recommendation (23 November 2021)

## What you will build

You build the core of an observability toolkit (`obskit`) with the Python standard library only. The toolkit shows how the open standards work inside.

- A parser and a writer for the W3C `traceparent` and `tracestate` headers.
- Context propagation through an HTTP client and an HTTP server, in the same process and across the network.
- JSON logs that carry `trace_id` and `span_id`.
- Request metrics in the Prometheus text format, with a `/metrics` endpoint.
- Error budget math: the burn rate, and the multiwindow alert rules of the Google SRE Workbook.

In production, you use the OpenTelemetry SDK for these jobs. You build the parts by hand to learn what the SDK does and what goes on the wire.

## What you will learn

- Name the signals (logs, metrics, traces, and profiles) and say which question each signal answers.
- Describe the OpenTelemetry architecture: the API, the SDK, the Collector, and the OpenTelemetry Protocol (OTLP).
- Use the semantic conventions for HTTP attributes and span names.
- Parse and write `traceparent` and `tracestate` by the rules of W3C Trace Context.
- Propagate a trace context in a process and between services.
- Write the Prometheus text format, and control the cardinality of labels.
- Apply the RED and USE methods.
- Define an SLI, an SLO, and an error budget, and compute a burn rate for an alert.

## Before you start

Prerequisites (skills):

- You can write Python functions and classes, and use `threading`.
- You can read an HTTP request with its headers and a status code.
- You know what a JSON object is.
- You can run `make` targets in a terminal.

Setup:

1. Install Python 3.13 or newer, and GNU Make.
2. Open a terminal in the module folder. Use `project/` for the exercise and `solution/` for the reference.
3. Run the tests.

```sh
cd project           # or: cd solution
make test            # runs 57 tests
make clean
```

The tests start an HTTP server on `127.0.0.1` with port 0 (the kernel picks a free port). They need no other network access, no Docker, and no cluster.

## 1. The signals

Observability is the ability to ask new questions about a running system from the data that it emits. You do not need a new deploy to ask a new question.

| Signal | What it is | Good for | Cost |
|---|---|---|---|
| Logs | timestamped events | the detail of one event | high volume |
| Metrics | numbers that are aggregated over time | trends, alerts, and SLOs | low and fixed |
| Traces | the path of one request through many services | where the time went, which service failed | medium, and sampling helps |
| Profiles | where the CPU and memory go inside a process | the cause of a slow code path | medium |

The OpenTelemetry specification (version 1.63.0 on the day of this check) has sections for traces, metrics, and logs, each with an API, an SDK, and a data model. It also has a section for profiles. That section maps profiles to the protocol, and the page lists no API or SDK for them.
In OTLP 1.12.0, traces, metrics, and logs are stable. Profiles are in development.

The signals are most useful when you can join them. A metric shows that errors rose. A trace shows which call failed. A log line of that trace shows why. The join key is the trace ID. Sections 4 to 6 build this join.

## 2. OpenTelemetry architecture

OpenTelemetry (OTel) is a vendor-neutral set of APIs, SDKs, tools, and a protocol for telemetry. It is not a storage or a dashboard.

| Part | Job |
|---|---|
| API | the interface that code calls to create spans, metrics, and logs. A library depends only on the API, and it does nothing without an SDK. |
| SDK | the implementation of the API: sampling, batching, resource data, and exporters |
| Collector | a separate process that receives, processes, and exports telemetry |
| OTLP | the wire protocol between SDK, Collector, and back ends |
| Semantic conventions | agreed names and meanings for attributes |

The Collector has five kinds of component: receivers, processors, exporters, connectors, and extensions. It reads open formats such as Prometheus and Jaeger, and it can send data to one or more back ends.
The OpenTelemetry documentation recommends a Collector next to your services. The services then send data quickly, and the Collector handles retries, batching, encryption, and the removal of sensitive data. For a small test, a direct connection is enough.
The Collector status is "mixed", because each component has its own stability level. Read the README of a component before you depend on it.

OTLP has two transports:

- OTLP/gRPC, default port 4317.
- OTLP/HTTP with a protobuf body (binary or JSON), default port 4318, with the paths `/v1/traces`, `/v1/metrics`, and `/v1/logs`.

A server must support gzip and no compression. The content types are `application/x-protobuf` and `application/json`.

Every piece of telemetry comes from a **resource**: the service name, the version, the host, and the Pod. The module writes `service.name` in each log record for this reason.

## 3. Semantic conventions

A semantic convention is an agreement about the name and the meaning of an attribute. With agreed names, a dashboard works for all services, in all languages.

The conventions (version 1.46.0) define the attribute names, types, meanings, and valid values. The HTTP span conventions are stable. Some parts are still in development, for example `url.template` and the span status rules.

These are the attributes for an HTTP server span:

| Attribute | Requirement | Example |
|---|---|---|
| `http.request.method` | required | `GET` |
| `url.path` | required | `/orders/17` |
| `url.scheme` | required | `https` |
| `http.route` | when available | `/orders/{id}` |
| `http.response.status_code` | when there is a response | `200` |
| `error.type` | when the request ends in an error | `timeout` |
| `server.address` | recommended | `shop.example` |

The rules for spans:

- The span name is `{method} {target}`. For a server span the target is `http.route`, a low-cardinality template. Never use the raw URI path in a span name.
- A server span has the kind `SERVER`, and a client span has the kind `CLIENT`.
- Server span status: leave it unset for 1xx to 4xx. Set it to `Error` for 5xx. A 404 is the client's mistake, not a failure of the server.
- Client span status: set it to `Error` for 4xx and 5xx.
- Set `error.type` when an error happens.

The module uses the same idea for metric labels. The label `route` holds the matched route or the word `unmatched`. It never holds the raw path. Section 7 explains why.

## 4. W3C Trace Context

W3C Trace Context is a Recommendation (23 November 2021). It defines two HTTP headers that let a trace cross a service boundary, even when the services use different tools.

### The traceparent header

```text
traceparent: 00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01
             ^^ ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ ^^^^^^^^^^^^^^^^ ^^
             |  trace-id (32 hex)                 parent-id (16 hex) trace-flags
             version
```

The rules:

- All hex digits are lower case.
- The version is two hex digits. Version `00` is current. Version `ff` is not allowed.
- The trace ID is 16 bytes (32 hex digits). All zeros is invalid.
- The parent ID is 8 bytes (16 hex digits). It identifies the caller's span. All zeros is invalid.
- The flags are one byte. In version `00` only the lowest bit is defined: `sampled`. The other bits are reserved. Read the flags with a bit mask, not as a number.
- If the trace ID or the parent ID is invalid, ignore the whole header and start a new trace.
- For a higher version, a receiver reads the first four fields, and it needs a header that is at least 55 characters long. It must not assume anything about the extra fields. It sends a `traceparent` of version `00`.

```python
def parse_traceparent(header):
    if not isinstance(header, str):
        return None
    parts = header.strip().split("-")
    if len(parts) < 4:
        return None
    version, trace_id, span_id, flags = parts[:4]
    if not _is_hex(version, 2) or version == "ff":
        return None
    if not (_is_hex(trace_id, 32) and _is_hex(span_id, 16) and _is_hex(flags, 2)):
        return None
    if trace_id == "0" * 32 or span_id == "0" * 16:
        return None
    if version == "00" and len(parts) != 4:
        return None
    return TraceContext(trace_id, span_id, bool(int(flags, 16) & 1))
```

`_is_hex(value, length)` checks the length and that each character is in `0123456789abcdef`. Python `int(x, 16)` is too loose: it accepts upper case, spaces, and a sign.

The sampled flag is a recommendation. It means that the caller may have recorded data for this trace. A service can still decide its own sampling.

### The tracestate header

`tracestate` carries vendor data next to `traceparent`. It is a comma-separated list of `key=value` members.

- A list has at most 32 members.
- A simple key uses lower-case letters, digits, `_`, `-`, `*`, and `/`, up to 256 characters. A multi-tenant key has the form `tenant@system`.
- A value has up to 256 printable ASCII characters, and it has no comma and no `=`.
- A key appears one time. A vendor that changes its entry moves it to the front.
- If `traceparent` is invalid, do not parse `tracestate`.

The module makes one design choice. If any member is invalid, or the list has a duplicate or more than 32 members, it discards the whole `tracestate`. The trace itself continues. This choice is the author's, and it is simple and safe.

## 5. Context propagation

A trace is a tree of spans. Each span has a span ID. A child span has the same trace ID and a new span ID. The `traceparent` that a service sends carries its own span ID, so the next service knows its parent.

Propagation has two parts.

**In process.** The code that runs for one request must find the current span with no extra function argument. Python has `contextvars` for this. A context variable has one value for each thread and for each asynchronous task.

```python
current_context = ContextVar("current_context", default=None)

token = current_context.set(span)
try:
    handle_request()
finally:
    current_context.reset(token)
```

Always reset the variable in `finally`. A request that leaks its context into the next request on the same thread gives wrong traces.

**Between processes.** The client injects the headers. The server extracts them.

```python
def inject(headers, context):
    headers["traceparent"] = format_traceparent(context)
    if context.tracestate:
        headers["tracestate"] = context.tracestate
    return headers
```

On the server side, `extract(headers)` looks up the header names with no regard to case (HTTP header names are case-insensitive). It returns `None` when the header is missing or invalid.

The server handler follows this flow:

1. Extract the parent. If there is a parent, make a child span. If not, make a new root span.
2. Set the span as the current context.
3. Handle the request.
4. Log the request, count it, and measure the time. These steps run inside the span.
5. Reset the context.

The client does the same in reverse: it makes a child of the current span, injects it, sends the request, and logs the result.

OpenTelemetry calls the code that does this a propagator. The module does not read the propagator part of the specification. Check it before you use the SDK.

## 6. Logs that join to traces

A log line without a trace ID is hard to use in a system with many services. Write logs as JSON, one object for each line, and add the trace and span IDs.

The OpenTelemetry log data model defines these fields. It is marked stable.

| Field | Meaning |
|---|---|
| `Timestamp` | when the event happened, in nanoseconds since the Unix epoch |
| `TraceId`, `SpanId`, `TraceFlags` | the link to the trace. If `SpanId` is present, `TraceId` should be present. |
| `SeverityText` | the original level name, such as `INFO` |
| `SeverityNumber` | a number from 1 to 24: TRACE 1-4, DEBUG 5-8, INFO 9-12, WARN 13-16, ERROR 17-20, FATAL 21-24 |
| `Body` | the message or structured data |
| `Attributes` | extra data of this event |
| `Resource` | the source of the log |

The module writes a record in this shape, with the field names in lower case with underscores:

```json
{"attributes":{"http_method":"GET","http_route":"/hello","http_status_code":200},
 "body":"request handled","service.name":"server","severity_number":9,
 "severity_text":"INFO","span_id":"00f067aa0ba902b7","time_unix_nano":1700000000000000000,
 "trace_flags":"01","trace_id":"4bf92f3577b34da6a3ce929d0e0e4736"}
```

Rules for good logs:

- One line, one JSON object. Do not log a multi-line text. Put a stack trace in one field.
- The same field names in all services.
- The trace fields only when a span exists. A log at start-up has no trace.
- Never log secrets or personal data. A log is often kept for a long time.
- Log to standard output, and let the platform collect the lines.

## 7. Metrics and the Prometheus format

A metric is a number that you aggregate over time. Prometheus is the common open source system for metrics. It pulls (scrapes) a text page from each service.

### The text format, version 0.0.4

The response has the content type `text/plain; version=0.0.4`. It is UTF-8 with `\n` line ends. The last line must end with a line feed.

```text
# HELP http_server_requests_total Requests handled.
# TYPE http_server_requests_total counter
http_server_requests_total{method="GET",route="/hello",status_code="200"} 2
# HELP http_server_request_duration_seconds Request duration.
# TYPE http_server_request_duration_seconds histogram
http_server_request_duration_seconds_bucket{method="GET",route="/hello",le="0.5"} 2
http_server_request_duration_seconds_bucket{method="GET",route="/hello",le="+Inf"} 2
http_server_request_duration_seconds_sum{method="GET",route="/hello"} 0.5
http_server_request_duration_seconds_count{method="GET",route="/hello"} 2
```

The rules:

- `# HELP` has one docstring for each metric. `# TYPE` comes before the first sample.
- In a label value, escape the backslash, the double quote, and the line feed as `\\`, `\"`, and `\n`.
- A histogram has `_bucket` samples with an `le` label, plus `_sum` and `_count`. The `le="+Inf"` bucket is required and equals `_count`. A bucket counts all values less than or equal to its bound.
- A summary uses a `quantile` label. Prefer a histogram, because you can add histograms from many instances.

The newer OpenMetrics format builds on this text format. It uses the content type `application/openmetrics-text` and ends with `# EOF`. Prometheus can read it since version 2.5.0.
Since Prometheus 3.0, a scrape fails when the `Content-Type` header is missing, cannot be parsed, or is not supported. The module sets the header, and a test checks it.

### Naming rules

- Use base units: seconds, bytes, meters. A duration metric ends in `_seconds`.
- A counter ends in `_total`. The `Counter` class of the module refuses other names.
- One name means one unit and one quantity. Do not mix seconds and milliseconds.
- Start with a short prefix for the domain, such as `http_`.
- A ratio uses the range 0 to 1, with a name such as `disk_usage_ratio`.

### Cardinality

Each unique combination of label values makes a new time series. Each series costs memory and storage. The Prometheus documentation warns against labels such as user IDs and email addresses.

Count the series: `methods x routes x status codes`. If you add the raw path to a label, a scanner that requests 100000 different paths makes 100000 new series. The server could run out of memory, and the monitoring too.
This is why the module maps an unknown path to the route `unmatched`. A test sends three different unknown paths and checks that only one series exists.

Rules: label values come from a small, fixed set. Put unbounded values (user ID, request ID, trace ID) in logs and traces. The trace ID is a good way to find one request.

## 8. RED, USE, and the golden signals

Three small methods tell you what to measure.

| Method | For | Measures |
|---|---|---|
| RED (Tom Wilkie, 2015) | each request-driven service | **R**ate (requests for each second), **E**rrors (failed requests), **D**uration (latency) |
| USE (Brendan Gregg) | each resource, such as a CPU, a disk, or a pool | **U**tilization, **S**aturation, **E**rrors |
| Four golden signals (Google SRE) | a user-facing system | latency, traffic, errors, saturation |

The four golden signals are RED with saturation added. Use RED to see how users feel the service. Use USE to see the health of the machines and the pools under it.

For latency, use percentiles, not the average. An average hides the slow tail. The SRE book recommends the 50th percentile for the typical case and a high percentile (such as the 99th) for the worst plausible case. It also warns not to assume a normal distribution.
Measure the latency of successful requests and failed requests apart. A fast error can make the latency look good.

In the module, the counter `http_server_requests_total` gives rate and errors (the label `status_code`). The histogram gives duration. You get a full RED dashboard from two metrics.

## 9. SLI, SLO, and the error budget

- A **service level indicator (SLI)** is a measure of one aspect of the service level, such as the share of requests that succeed, or the latency.
- A **service level objective (SLO)** is a target for an SLI, for example "99.9 percent of requests succeed over 30 days".
- A **service level agreement (SLA)** is a contract with consequences, often financial. If a commitment has no consequence, it is really an SLO.
- The **error budget** is the allowed failure: `1 - SLO`. For 99.9 percent, the budget is 0.1 percent of requests.

A 100 percent target slows innovation, and users do not notice the difference past a point. The error budget makes the trade-off visible. If you have budget left, you can ship faster. If you used it, you slow down and fix reliability.

Advice from the SRE book:

- Choose a few indicators that represent the user. A serving system uses availability, latency, and throughput. A storage system uses latency, availability, and durability.
- Keep the number of SLOs small and defensible.
- Start with a loose target and tighten it later. Do not start with a target that you must relax.

The module computes an availability SLI as `error_ratio(bad, total)`, with 0.0 for no traffic.

## 10. Burn rate and alerts

The **burn rate** says how fast the service uses the error budget, relative to the SLO. A burn rate of 1 uses exactly the whole budget at the end of the SLO window. A burn rate of 14.4 uses it 14.4 times faster.

```python
def burn_rate(ratio, slo_target):
    return ratio / round(1.0 - slo_target, 12)
```

The `round` call keeps a float error out of the result. Without it, `0.001 / (1 - 0.999)` is a little below 1.

The budget that an alert has used when it fires is `burn rate x alert window / SLO period`. The module has this as `budget_consumed`.

The Google SRE Workbook recommends alerts on several windows and several burn rates. For a 99.9 percent SLO over 30 days:

| Severity | Long window | Short window | Burn rate | Budget used |
|---|---|---|---|---|
| Page | 1 hour | 5 minutes | 14.4 | 2 percent |
| Page | 6 hours | 30 minutes | 6 | 5 percent |
| Ticket | 3 days | 6 hours | 1 | 10 percent |

Check the first row: `14.4 x 1 hour / 720 hours = 2 percent`. A 30-day period has 720 hours.

An alert fires only when **both** windows are at or over the threshold. The long window shows that the problem is large enough. The short window shows that it is still happening. The short window also makes the alert stop soon after the errors stop.

```python
def firing_alerts(slo_target, ratios, rules=DEFAULT_RULES):
    fired = []
    for rule in rules:
        long_rate = burn_rate(ratios[rule.long_minutes], slo_target)
        short_rate = burn_rate(ratios[rule.short_minutes], slo_target)
        if long_rate >= rule.burn_rate and short_rate >= rule.burn_rate:
            fired.append(rule.name)
    return fired
```

The input `ratios` maps a window in minutes to the error ratio in that window. In production, Prometheus computes these ratios with recording rules, and Alertmanager sends the notification. The module has the decision logic, and you can test it with no Prometheus.

Why not a simple alert on "error rate above 1 percent for 5 minutes"? It pages for tiny spikes that use no real budget. It also misses a slow burn that is just under the threshold and lasts for days.

## Project tasks

Each task matches a `TODO(n)` comment in `project/`.

1. **Parse traceparent** (`parse_traceparent` in `obskit/traceparent.py`). Follow the rules of section 4. Return `None` for bad input.
2. **Format and child** (`format_traceparent`, `child_context`). Write version `00` with the sampled bit. A child keeps trace ID, flags, and `tracestate`, and gets a new span ID.
3. **Tracestate** (`parse_tracestate`, `tracestate_set`). Validate members, discard an invalid header, and keep at most 32 members. A set operation puts the key first and removes the old entry.
4. **Inject and extract** (`obskit/propagation.py`). Look up header names with no regard to case. A bad `tracestate` becomes an empty string. A bad `traceparent` gives `None`.
5. **JSON log trace fields** (`JsonLogger.log`). Add `trace_id`, `span_id`, and `trace_flags` when a context exists.
6. **Counter and label escaping** (`escape_label_value`, `Counter.render`). Write the text format with sorted label sets.
7. **Histogram** (`Histogram.observe`, `Histogram.render`). Write the cumulative buckets, `+Inf`, `_sum`, and `_count`.
8. **Server instrumentation** (`make_server` in `obskit/app.py`). Extract the parent, make the span, log the request, count it, and observe the duration.
9. **Client injection** (`traced_get`). Send the span in the `traceparent` header.
10. **Burn rate and alerts** (`burn_rate`, `firing_alerts` in `obskit/slo.py`). Both windows must be at or over the threshold.

Hints:

- Do tasks 1 and 2 first. The log and the server tests need valid IDs.
- For task 7, a value that is equal to a bound counts in that bucket.
- For task 8, always reset the context variable in a `finally` block.

## Run the tests

```sh
cd solution
make test
```

Expected result for `solution/`: `57 passed, 0 failed`. In `project/` at the start, `21 passed, 36 failed`.
The last line of the test output has the form `N passed, M failed`. The exit code is not 0 when a test fails.

## Common mistakes

- Trusting a `traceparent` that you did not validate. Upper-case hex, a zero ID, and a short header must start a new trace.
- Using a raw URL path as a span name or as a metric label. This makes unlimited cardinality.
- Not resetting the context variable. The next request on the thread gets the wrong parent.
- Putting a user ID, an email, or a request ID in a metric label.
- Using an average latency for an SLO. Use a percentile or a threshold ratio.
- Alerting on a short, simple error rate. Use burn rates with two windows.

## Going further

- Add a response header that returns the trace ID to the caller, and write a test.
- Replace `JsonLogger` with the `logging` module and a JSON formatter. Keep the same field names.
- Add the `tracestate` rules for a `tenant@system` key, and test a header with 33 members.
- Optional and NOT RUN here: send a span to an OpenTelemetry Collector over OTLP/HTTP on port 4318. This needs the Collector and the SDK.
- Optional and NOT RUN here: scrape `/metrics` with a Prometheus server, and write the three burn rate rules in PromQL.

## Verification status

- `make test` in `solution/` with Python 3.13.5: `57 passed, 0 failed`. PASSED.
- `make test` in `project/` with Python 3.13.5: `21 passed, 36 failed`. As expected for the starter.
- `python3 tests/run_tests.py` in `solution/` and `project/` with Python 3.15.3 in the Docker image `python:3.15-slim` (option `--network none`): `57 passed, 0 failed` and `21 passed, 36 failed`.
- `diff -r` of the `tests/` folders of `project/` and `solution/`: no difference.
- NOT RUN: the OpenTelemetry SDK, the Collector, a Prometheus server, Alertmanager, and a PromQL check of the alert rules. The tools are not on the machine.

## Sources

- https://opentelemetry.io/docs/specs/otel/ - the specification version 1.63.0, the four signals, and the profiles section without an API or SDK. (checked 2026-12-16)
- https://opentelemetry.io/docs/specs/otlp/ - OTLP 1.12.0, the stability of the signals, the transports, the ports 4317 and 4318, the paths, the content types, and the compression. (checked 2026-12-16)
- https://opentelemetry.io/docs/specs/semconv/ - the semantic conventions version 1.46.0. (checked 2026-12-16)
- https://opentelemetry.io/docs/specs/semconv/http/http-spans/ - the stable HTTP span conventions, the attribute lists, the span names, the span kinds, and the span status rules. (checked 2026-12-16)
- https://opentelemetry.io/docs/specs/otel/logs/data-model/ - the log record fields, the severity number ranges, and the trace correlation. (checked 2026-12-16)
- https://opentelemetry.io/docs/collector/ - the Collector components, the advice to run a Collector, and the mixed stability. The agent and gateway patterns are NOT confirmed (the page names them but does not explain them). (checked 2026-12-16)
- https://www.w3.org/TR/trace-context/ - the Recommendation of 23 November 2021, the `traceparent` and `tracestate` rules, and the handling of higher versions. (checked 2026-12-16)
- https://prometheus.io/docs/instrumenting/exposition_formats/ - the text format 0.0.4, the HELP and TYPE lines, the escaping, the histogram rules, OpenMetrics, and the Content-Type rule of Prometheus 3.0. (checked 2026-12-16)
- https://prometheus.io/docs/practices/naming/ - the naming rules, the base units, `_total`, and the cardinality warning. (checked 2026-12-16)
- https://sre.google/sre-book/service-level-objectives/ - the definitions of SLI, SLO, and SLA, error budgets, percentiles, and the advice to keep SLOs few. (checked 2026-12-16)
- https://sre.google/workbook/alerting-on-slos/ - the burn rate definition and the multiwindow alert table. The detection time formula was garbled on the page and is NOT used. (checked 2026-12-16)
- https://www.brendangregg.com/usemethod.html - the USE method. (checked 2026-12-16)
- https://grafana.com/blog/the-red-method-how-to-instrument-your-services/ - the RED method, its relation to USE, and the four golden signals. (checked 2026-12-16)

Content without a source is the author's own design. This includes the `obskit` library, the `tracestate` discard rule, the JSON field names, the tasks, and the tests.
