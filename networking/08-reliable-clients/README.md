# Reliable Network Clients: Timeouts, Retries, and Circuit Breakers

> **Level:** Intermediate · **Time:** 5-7 hours · **Tested with:** Python 3.13.5 and Python 3.15.3 (standard library only), on Linux

## What you will build

You build `ResilientClient`, a wrapper for HTTP requests that survives a flaky server. The client has a total deadline and a time limit for each attempt. It retries only when a retry is safe. It waits with exponential backoff and full jitter. It obeys the `Retry-After` header. It limits the number of retries with a retry budget. It stops all traffic to a failing server with a circuit breaker.

You write the pieces one by one: the delay function, the `Retry-After` parser, the retry rule, the breaker, the budget, and the retry loop. The tests start a scripted server on `127.0.0.1` that answers `503`, `429`, slow, or fast on command. The tests use a fake clock and a fixed random source, so no test sleeps and no test is random.

## What you will learn

- Set a connect timeout, a read timeout, and a total deadline, and explain why you need all three.
- Compute exponential backoff with full jitter, and explain why jitter prevents a retry storm.
- Decide when a retry is safe: safe methods, idempotent methods, and idempotency keys.
- Read the `Retry-After` header in both of its forms.
- Limit the extra load from retries with a retry budget.
- Write a circuit breaker with closed, open, and half-open states.
- Explain how DNS, load balancers, Happy Eyeballs, and congestion control affect the behavior of a client.
- Inject a clock and a random source so that time-based code is easy to test.

## Before you start

### Prerequisites (skills)

- You can write Python functions and classes.
- You know what an HTTP request and a status code are.
- You know what a TCP connection is (a reliable byte stream between two programs).

### Setup

1. Install Python 3.13 or newer and `make`. No other package is needed.
2. Go to the project folder.

   ```
   cd project
   ```

3. Run the tests. They fail until you finish the tasks.

   ```
   make test
   ```

4. Remove the Python cache files when you finish.

   ```
   make clean
   ```

The tests use `127.0.0.1` only and need no Internet. The whole run takes less than one second.

## 1. Why a client needs a failure policy

1. A network call can fail in many ways. The name can fail to resolve. The connection can be refused or can time out. The server can accept the request and then never answer. The server can answer with an error.
2. A call with no time limit can wait forever. One stuck call holds a thread, a socket, and memory. Many stuck calls stop the whole program.
3. A client that retries at once and without limit makes the problem worse. If a server is slow because of load, many fast retries add more load. This is a retry storm.
4. A good client has five parts: time limits, a rule for what to retry, a delay between retries, a limit on the total retry load, and a way to stop when the server is clearly down.
5. These parts work together. The tests of this module check each part alone and then the full loop.

## 2. Timeouts: connect, read, and total

1. A connect timeout limits the time to open the TCP connection. A closed port gives an error at once ("connection refused"). A silent firewall gives no answer, so only a timeout stops the wait.
2. A read timeout limits the time to wait for the next bytes from the socket. The Python `socket` timeout is of this type. Each `recv` call has its own limit.
3. A read timeout is not a total limit. A server that sends one byte every second never triggers a read timeout of 5 seconds. The call can last for hours.
4. A total deadline is one point in time for the whole operation: DNS, connect, TLS, send, receive, and all retries. Before each step, compute the time that remains and use it as the limit of that step.

```python
deadline = clock.now() + total_timeout
remaining = deadline - clock.now()
timeout = min(attempt_timeout, remaining)
```

5. Use a monotonic clock (`time.monotonic()`) for deadlines. The wall clock can jump when an administrator or a time service changes it.
6. In `http.client`, the `timeout` argument of `HTTPConnection` sets the socket timeout. It applies to the connect and to each read. It is not a total limit. Your wrapper sets the total limit.
7. Pass a deadline down to every call and not a fixed number. A service that calls three other services must pass the remaining time, so that the caller stops at the same moment as the callee.
8. The `curl` tool has the same split: `--connect-timeout` for the connect phase and `--max-time` for the whole transfer.

## 3. Which requests are safe to retry

1. A retry can run an action twice. The first request can reach the server and change data, and only the answer can be lost. A retry then repeats the change.
2. RFC 9110 section 9.2.1 defines safe methods: `GET`, `HEAD`, `OPTIONS`, and `TRACE`. They do not ask for a change of state.
3. RFC 9110 section 9.2.2 defines idempotent methods. The effect of many identical requests is the same as the effect of one. The idempotent methods are `PUT`, `DELETE`, and all safe methods.
4. `POST` and `PATCH` are not idempotent by definition. A retry of `POST /payments` can charge a card twice.
5. An idempotency key makes a `POST` safe to retry. The client makes one unique value for each logical operation and sends it with every attempt. The server stores the result for the key and returns the same result for a repeat. The `Idempotency-Key` header is still an Internet-Draft (`draft-ietf-httpapi-idempotency-key-header`, revision 09 on 2026-11-21). It is not a standard. Many APIs use it with the same meaning, but check the documentation of your API.
6. Some failures are safe to retry for every method. A "connection refused" error means that the server never saw the request. Your wrapper in this module uses a simple rule: retry when the method is idempotent or when the request carries a key.

```python
IDEMPOTENT_METHODS = frozenset({"GET", "HEAD", "OPTIONS", "TRACE", "PUT", "DELETE"})

def should_retry(method, has_idempotency_key):
    return method.upper() in IDEMPOTENT_METHODS or has_idempotency_key
```

7. Retry only the errors that can pass. `502`, `503`, `504`, and `429` can pass. `400`, `401`, `403`, and `404` will not change with a retry. A `500` often shows a bug, so this module does not retry it.

## 4. Exponential backoff and jitter

1. Backoff means that the delay grows after each failure. In exponential backoff, the ceiling of the delay doubles: `base * 2**attempt`. A `cap` limits it.
2. Without jitter, all clients that failed at the same moment retry at the same moments. They hit the server in waves.
3. Jitter adds randomness. In the full jitter method, the client waits a random time between 0 and the ceiling. The AWS Architecture Blog article "Exponential Backoff And Jitter" compares the methods and shows that full jitter finishes the work with the least total load.
4. The formula for attempt number `n`, which starts at 0, is:

```python
def full_jitter_delay(attempt, base, cap, rand):
    ceiling = min(cap, base * (2 ** min(attempt, 62)))
    return rand() * ceiling
```

5. The `min(attempt, 62)` stops an overflow when the attempt number is very large. Python integers do not overflow, but the product with a float does at `2**1024`.
6. The function takes the random source `rand` as an argument. A test passes `lambda: 1.0` to get the ceiling, and `lambda: 0.0` to get zero. Production code passes `random.random`.
7. With `base=0.1` and `cap=2.0`, the ceilings are 0.1, 0.2, 0.4, 0.8, 1.6, 2.0, 2.0, and so on.
8. Other methods exist, for example equal jitter and decorrelated jitter. They have the same goal. Pick one, and keep it the same in all your clients.

## 5. The Retry-After header

1. A server uses `Retry-After` to tell the client when to try again. RFC 9110 section 10.2.3 defines it.
2. The value has one of two forms: a number of seconds (`Retry-After: 120`) or an HTTP date (`Retry-After: Fri, 31 Dec 1999 23:59:59 GMT`).
3. With a `503 Service Unavailable` response, it says how long the service is expected to be down. With a `3xx` response, it says how long to wait before the redirected request.
4. The `429 Too Many Requests` status code comes from RFC 6585 section 4. That RFC says that a `429` response can include `Retry-After`.
5. Rules for the client:
   - Wait at least the time that the header gives. Use `max(jitter_delay, retry_after)`.
   - Treat an invalid value as absent.
   - Treat a date in the past as zero.
   - If the wait is longer than the time that remains to the deadline, stop and return the response. Do not wait for a result that comes too late.
6. Parse an HTTP date with `email.utils.parsedate_to_datetime`. It raises `ValueError` for text that is not a date.

```python
def parse_retry_after(value, now_wall):
    if value is None:
        return None
    value = value.strip()
    if value.isascii() and value.isdigit():
        return float(int(value))
    try:
        when = parsedate_to_datetime(value)
    except (TypeError, ValueError):
        return None
    return max(0.0, when.timestamp() - now_wall)
```

7. The check `value.isascii()` is needed because `str.isdigit()` is also true for some other Unicode characters.
8. Rate-limit headers: many APIs also send fields with the quota that remains. A standard for them is in progress. The Internet-Draft `draft-ietf-httpapi-ratelimit-headers` (revision 12, 2026-11-20) defines the fields `RateLimit-Policy` and `RateLimit`. It is not an RFC yet, and the names can change. Do not build a hard dependency on it. Older field names such as `X-RateLimit-Remaining` are not standard.

## 6. Retry budgets

1. A limit on attempts for each request is not enough. If a server is down, every request makes N attempts, and the load is N times higher exactly when the server is weak.
2. A retry budget limits the retries for the whole client. The Google SRE book chapter "Handling Overload" describes a limit for each request (up to three attempts) and a limit for each client (retries must be under 10 percent of the requests).
3. With a ratio of 10 percent, the extra load stays near 1.1 times the normal load. Without the budget, it can reach 3 times.
4. The class in this module keeps two counters and one rule:

```python
class RetryBudget:
    def can_retry(self):
        return self.retries + 1 <= self.ratio * self.requests + self.min_retries
```

5. `min_retries` is a small fixed allowance. It lets a client with few requests retry at least a few times. Without it, a new client with 5 requests could never retry.
6. A real client keeps the counters over a sliding time window. This module keeps the counters from the start to stay simple. See "Going further".

## 7. Circuit breakers

1. A retry helps when a failure is short. If a server is down for minutes, retries only waste time and load. A circuit breaker stops the calls for a while.
2. The breaker has three states. The pattern is known from the article "CircuitBreaker" by Martin Fowler.
   - **closed**: calls pass. The breaker counts failures in a row.
   - **open**: calls fail at once, with no network use. The breaker stays open for `reset_timeout` seconds.
   - **half_open**: the breaker lets one probe call pass. If the probe works, the state goes to closed. If it fails, the state goes back to open, with a new timer.
3. What counts as a failure? A network error and a status of 500 or more. A `429` shows that the server is alive, so it is not a failure for the breaker.
4. A caller that gets `CircuitOpen` can use a cached value, show a degraded page, or return an error at once. Fast failure is the goal.
5. Keep one breaker for each destination (host and port), not one for the whole program. A failing payment service must not block calls to a healthy search service.
6. The breaker takes a clock as an argument. A test moves the fake clock by 30 seconds and does not wait.

```python
def allow(self):
    if self.state == "closed":
        return True
    if self.state == "open":
        if self.clock.now() - self.opened_at < self.reset_timeout:
            return False
        self.state = "half_open"
        self.probing = True
        return True
    if self.probing:
        return False
    self.probing = True
    return True
```

## 8. The retry loop

The loop joins all the parts. For each attempt:

1. If no time remains, raise `DeadlineExceeded`.
2. If the breaker says no, raise `CircuitOpen`.
3. Send the request with the timeout `min(attempt_timeout, remaining)`.
4. Tell the breaker about the result.
5. If the status is not retryable, return the response.
6. If the method is not safe to retry, or the attempts end, or the budget is empty, finish: return the last response, or raise the last network error.
7. Compute the delay: the full jitter delay, or `Retry-After` when it is longer.
8. If the delay is longer than the time that remains, finish. Do not sleep.
9. Count the retry in the budget, sleep, and go to step 1.

The caller sees one result for the whole operation. The `attempts` field of the `Response` tells how many tries it took. Log it. A high number of attempts is an early sign of trouble.

## 9. Connection pools and keep-alive

1. A new TCP connection costs a round trip, and a TLS handshake costs one more. A pool keeps connections open and reuses them.
2. A pool needs limits: the maximum number of connections for each host, the maximum idle time, and a wait limit to get a connection from the pool. The wait for a connection belongs to the total deadline.
3. A reused connection can be dead. The server or a middlebox can close an idle connection without notice. The first write then fails with a reset or a broken pipe. This is the main reason why a client must retry some failures, and why the retry must be safe.
4. Set the idle time of the client below the idle time of the server and of the load balancer.
5. The `http.client` class used in this module opens one connection for each attempt. This keeps the code short. Production clients use a pool, for example `urllib3` or the client of your framework.

## 10. DNS and load balancing

1. A client resolves a name to a list of addresses. A name with many `A` or `AAAA` records is a simple form of load balancing: a DNS round robin. The client picks an address, and a failed address needs a fallback to the next one.
2. A cache keeps a name for the TTL (time to live) of the record. A long cache holds a dead address. A very short TTL adds load to the resolver. Long-running programs must refresh the names.
3. A Layer 4 (L4) load balancer works with TCP or UDP connections. It does not read the HTTP data. It is fast and simple. It spreads connections, so a few long connections can load one backend more than the others.
4. A Layer 7 (L7) load balancer reads the HTTP messages. It can route by path or header, spread single requests over many backends, retry on its own, and check the health of backends.
5. Retries can happen at many layers: the client, a sidecar proxy, the L7 balancer, and the server library. If each layer makes 3 attempts, one request can become 27. Keep the retries at one or two layers, and tell the team which ones.
6. Health checks remove failing backends from the pool. They work together with the client breaker, not instead of it.

## 11. Happy Eyeballs: IPv4 and IPv6 together

1. A host name can have `AAAA` (IPv6) and `A` (IPv4) records. If the IPv6 path is broken, a client that tries IPv6 first and waits for a timeout is very slow.
2. RFC 8305, "Happy Eyeballs Version 2", describes the fix. The client sends the DNS queries at the same time, orders the addresses so that IPv6 and IPv4 alternate, and starts the connection attempts one after the other with a short delay (RFC 8305 gives 250 ms as the default Connection Attempt Delay). The first connection that succeeds wins, and the client closes the others.
3. RFC 8305 is the current published standard (Proposed Standard, December 2017). It obsoletes RFC 6555. As of 2026-12-16, a new version is an Internet-Draft: `draft-ietf-happy-happyeyeballs-v3`, revision 06, which is in working group last call. It adds support for `SVCB` and `HTTPS` records, so that a client can choose a protocol such as HTTP/3 during the race. It is not an RFC yet.
4. The Python function `socket.create_connection` tries the addresses one after the other. It does not run them at the same time. The `asyncio` function `loop.create_connection` has a `happy_eyeballs_delay` argument for the concurrent method.
5. Address selection (which address to try first) follows RFC 6724. A new RFC 10076 (November 2026) updates this policy for unique local IPv6 addresses.

## 12. Congestion control in overview

1. TCP slows down when the network is full. The sender keeps a congestion window: the amount of data that can be in flight. The window grows when the packets arrive and shrinks when a packet is lost.
2. CUBIC is the default algorithm in Linux. RFC 9438 (August 2023, Proposed Standard) describes it, and it obsoletes RFC 8312. CUBIC reacts to packet loss and grows the window with a cubic function of the time since the last loss.
3. BBR is a different design. It builds a model of the bandwidth and the round-trip time of the path, and it does not use loss as the main signal. BBR is described in the Internet-Draft `draft-ietf-ccwg-bbr` (revision 07, 2026-11-02). It is not an RFC and its intended status is Experimental.
4. Check or change the algorithm on Linux with `sysctl net.ipv4.tcp_congestion_control`. A change affects all connections of the host.
5. You do not code congestion control in an application. It matters for you in three ways. Many parallel connections take a larger share of a link. A slow start after an idle time lowers the speed of a pooled connection. Packet loss looks like slowness at the application layer.

## Project tasks

All code is in `project/resilient.py`. Each task has a `TODO(n)` in the file.

1. `full_jitter_delay(attempt, base, cap, rand)`: return `rand() * min(cap, base * 2**attempt)`. Limit the exponent to 62. The tests check the ceilings, the cap, and a huge attempt number.
2. `parse_retry_after(value, now_wall)`: return the seconds from a number or an HTTP date. Return `None` for `None`, text that is not valid, and negative numbers. Return `0.0` for a date in the past.
3. `should_retry(method, has_idempotency_key)`: return `True` for the idempotent methods in any letter case, or when a key exists.
4. `CircuitBreaker`: write `allow`, `record_success`, and `record_failure`. The tests check the threshold, the reset of the count, the single probe, and the new timer after a failed probe.
5. `RetryBudget.can_retry`: write the rule from section 6.
6. `ResilientClient.request`: write the loop from section 8. The tests use the scripted server for `503`, `429` with `Retry-After`, a slow answer, a refused connection, a `POST` with and without a key, and a deadline.

The scripted server in the tests answers from a list of steps. Each step has a status, headers, a body, and a delay. The server repeats the last step when the list ends. The fake clock moves its time when the code calls `sleep`, so the backoff takes no real time.

## Run the tests

```
cd solution
make test
```

The last line for `solution/` is `36 passed, 0 failed`. In `project/`, the first run shows `0 passed, 36 failed`. The number of passed tests grows with each task.

## Common mistakes

- **Only a read timeout.** A server that sends data slowly keeps the call open for a long time. Add a total deadline.
- **Retrying a `POST` with no key.** A timeout does not tell you that the server did nothing. Use an idempotency key or do not retry.
- **Backoff with no jitter.** All clients wake up at the same moment. Use full jitter.
- **Ignoring `Retry-After`.** The server tells you when it is ready. A retry before that time is wasted and can lead to a longer ban.
- **Sleeping past the deadline.** If the wait is longer than the time that remains, return at once.
- **Retries at every layer.** The attempts multiply. Decide which layer retries.
- **One breaker for all destinations.** A failure of one service stops the healthy ones.
- **Using the wall clock for timeouts.** A clock change breaks the deadline. Use `time.monotonic()`.

## Going further

1. Change `RetryBudget` to count in a sliding window of 10 seconds. Add tests with the fake clock.
2. Add a connection pool with a limit for each host and an idle timeout. Keep the total deadline in the wait for a connection.
3. Add the decorrelated jitter method as a second function. Compare the total sleep time of both methods in a simulation with 1000 clients.
4. Race an IPv6 and an IPv4 address with `asyncio.open_connection(..., happy_eyeballs_delay=0.25)` and a test server on `::1` and `127.0.0.1`.

## Verification status

- `make test` in `solution/` with Python 3.13.5: `36 passed, 0 failed`.
- `make test` in `solution/` with Python 3.15.3 (Docker image `python:3.15-slim`, `--network none`): `36 passed, 0 failed`.
- `make test` in `project/` with Python 3.13.5: `0 passed, 36 failed` (the exit code is not 0).
- `diff -r project/tests solution/tests`: no difference.
- The facts about the standards and the drafts were read on 2026-12-16 (see Sources). The statement that CUBIC is the default in Linux is not confirmed against a kernel source in this module.
- NOT RUN: a test with a real remote host or with IPv6 (the tests are offline and use `127.0.0.1`).

## Sources

- https://www.rfc-editor.org/rfc/rfc9110.html - sections 9.2.1 and 9.2.2 (safe and idempotent methods), section 10.2.3 (`Retry-After`, the two value forms, use with 503 and 3xx); RFC 9110 is an Internet Standard and is not obsoleted (checked 2026-12-16).
- https://www.rfc-editor.org/rfc/rfc6585.html - the `429 Too Many Requests` status code and its optional `Retry-After` (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc8305 - Happy Eyeballs Version 2, Proposed Standard, December 2017, obsoletes RFC 6555, not obsoleted (checked 2026-12-16).
- https://datatracker.ietf.org/doc/draft-ietf-happy-happyeyeballs-v3/ - revision 06 is an Internet-Draft in working group last call; it adds `SVCB`/`HTTPS` support (checked 2026-12-16).
- https://www.rfc-editor.org/rfc/rfc8305.txt - section 5: the default Connection Attempt Delay of 250 milliseconds (checked 2026-12-16).
- https://www.rfc-editor.org/rfc/rfc6724.json - RFC 6724 is updated by RFC 10076 (https://www.rfc-editor.org/rfc/rfc10076.txt, November 2026) (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc9438 - CUBIC, Proposed Standard, August 2023, obsoletes RFC 8312 (checked 2026-12-16).
- https://datatracker.ietf.org/doc/draft-ietf-ccwg-bbr/ - BBR is an Internet-Draft, revision 07, intended status Experimental, no RFC (checked 2026-12-16).
- https://datatracker.ietf.org/doc/draft-ietf-httpapi-ratelimit-headers/ - revision 12 of 2026-11-20, fields `RateLimit-Policy`, `RateLimit`, `RateLimit-Partition`, no RFC (checked 2026-12-16).
- https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/ - the `Idempotency-Key` header, revision 09 of 2026-11-21, Internet-Draft (checked 2026-12-16).
- https://sre.google/sre-book/handling-overload/ - per-request limit of three attempts, per-client retry budget of 10 percent, the growth of 3X and 1.1X (checked 2026-12-16).
- https://martinfowler.com/bliki/CircuitBreaker.html - the circuit breaker pattern and its trip on a failure threshold (checked 2026-12-16).
- https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/ - the article on full, equal, and decorrelated jitter. The page body did not load in the check, so the claim that full jitter gives the least total load is not confirmed in this run.
- https://curl.se/docs/manpage.html - `--connect-timeout` covers the connection phase (DNS and the TCP, TLS, or QUIC handshakes) (checked 2026-12-16).

Content without a source is the author's own design.
