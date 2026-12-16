# Resilience Patterns for Cloud Services

> **Level:** Intermediate · **Time:** 5-6 hours · **Tested with:** Python 3.13.5 and 3.15.3 (standard library only)

## What you will build

You build the server-side parts of a resilient service in Python, with the standard library only. The parts are small and they are tested with many threads.

- A token bucket rate limiter that uses an injected clock, so the tests do not sleep.
- Full-jitter backoff, a retry function with a deadline, and a retry budget.
- An idempotency-key store and a `POST` handler that runs its action one time for each key.
- A bulkhead: a bounded number of concurrent calls, with fast rejection.
- A load shedder that drops low-priority work first.
- A circuit breaker and a deadline helper, which are supplied and tested.

## What you will learn

- Explain how a small failure grows into a cascading failure, and which patterns stop it.
- Set timeouts and propagate deadlines.
- Retry with exponential backoff and jitter, and limit retries with a budget.
- Make a `POST` safe to retry with an idempotency key.
- Limit the rate of a client with a token bucket, and explain the leaky bucket.
- Isolate resources with a bulkhead, and drop load with a shedder.
- Describe the states of a circuit breaker.
- Explain backpressure and graceful degradation.
- Plan a chaos experiment with the Principles of Chaos Engineering.

## Before you start

Prerequisites (skills):

- You can write Python classes, and use `threading.Lock` and `threading.Event`.
- You can read an HTTP status code and say what 4xx and 5xx mean.
- You know what a timeout is.
- You can run `make` targets in a terminal.

Setup:

1. Install Python 3.13 or newer, and GNU Make.
2. Open a terminal in the module folder. Use `project/` for the exercise and `solution/` for the reference.
3. Run the tests.

```sh
cd project           # or: cd solution
make test            # runs 50 tests
make clean
```

The tests use a fake clock (`FakeClock`) and do not need the network. A few tests sleep for less than one millisecond to let threads overlap. The whole run takes less than one second.

## 1. How failures spread

A distributed system fails in parts. A part can be slow, wrong, or gone. The dangerous case is a part that is slow, because callers wait, and their resources stay in use.

The Google SRE book describes a cascading failure as a failure that grows through positive feedback. One failing part raises the load on the other parts, so they fail too. Common triggers are:

- Server overload. This is the most common trigger.
- Resource exhaustion: CPU, memory, threads, and file descriptors.
- A new release, a configuration push, a cold cache, or a planned drain.

Each pattern in this module breaks a feedback loop.

| Pattern | The loop that it breaks |
|---|---|
| Timeout and deadline | a caller that waits forever holds its threads |
| Backoff, jitter, and budget | retries that add load to a server that is already overloaded |
| Rate limit | one client that takes all the capacity |
| Load shedding | a server that does work that it cannot finish |
| Bulkhead | one slow dependency that uses all the threads |
| Circuit breaker | calls to a dependency that is known to be down |
| Idempotency key | a retry that does a side effect two times |

The AWS Well-Architected Framework has a reliability pillar. It makes resilience the main topic: the ability of a workload to recover from disruptions and to use compute resources as demand changes.
It has four areas: foundations, workload architecture, change management, and failure management. Section 12 maps the patterns to them.

## 2. Timeouts and deadlines

Every remote call needs a timeout, on the connection and on the whole request. A call with no timeout can wait forever. Then a slow dependency becomes your outage.

The AWS Builders' Library gives the main trade-off. A timeout that is too long wastes resources. A timeout that is too short makes false timeouts, which trigger retries, which can make a retry storm.
A good method is to choose an acceptable rate of false timeouts, then set the timeout at the matching latency percentile of the dependency, plus a margin for the network.

A **deadline** is the point in time when the answer is no longer useful. A deadline is better than a timeout for a chain of calls. The Google SRE book gives two rules:

- Propagate the deadline down the call tree. A downstream service must see the time that remains, not a fresh timeout.
- Propagate the cancellation. When the caller gives up, the work in all layers below it must stop.

The `Deadline` class holds an end time and a clock:

```python
class Deadline:
    def __init__(self, clock, timeout):
        self._clock = clock
        self._end = clock.now() + timeout

    def remaining(self):
        return max(0.0, self._end - self._clock.now())

    def expired(self):
        return self.remaining() <= 0.0
```

A service that gets a request with 200 ms left must not start a call with a 1 second timeout. It uses `min(own_timeout, deadline.remaining())`. If nothing is left, it fails at once.

## 3. Retries, backoff, and jitter

A retry helps with a short fault, such as a lost packet or a restart. A retry also adds load. If the server is slow because of overload, retries make it worse.

Rules from the AWS Builders' Library and from the SRE book:

- Retry only errors that can go away: timeouts, connection errors, and 503. Do not retry a client error or a malformed request.
- Retry at **one** layer. If every one of five layers retries three times, the attempts multiply. The Builders' Library gives this example and calls the result 243 times the load on the database.
- Limit the number of attempts for each request.
- Use exponential backoff: wait longer before each attempt.
- Add jitter (randomness), so clients do not retry at the same moment.
- Retry only when the call is idempotent (section 4).

### Full jitter

With exponential backoff alone, all clients that failed together retry together. They make a wave again and again. Jitter spreads the wave.

The delay for attempt `i` is a random number between 0 and `min(cap, base * 2**i)`:

```python
def backoff_delays(attempts, base, cap, rng):
    return [rng.uniform(0, min(cap, base * 2**index)) for index in range(attempts)]
```

The random source is a parameter. A test passes a stub or a seeded `random.Random`, so it is deterministic.

### The retry function

```python
def retry(operation, *, is_retryable, delays, sleep, deadline=None, budget=None):
    if budget is not None:
        budget.record_request()
    attempt = 0
    while True:
        try:
            return operation()
        except Exception as error:
            if not is_retryable(error) or attempt >= len(delays):
                raise
            delay = delays[attempt]
            if deadline is not None and delay >= deadline.remaining():
                raise
            if budget is not None and not budget.try_retry():
                raise
            sleep(delay)
            attempt += 1
```

`sleep` is a parameter, so a test records the delays and does not wait. The function stops in four cases: the error is permanent, no delay is left, the next delay does not fit in the deadline, or the budget refuses.

### The retry budget

A limit for each request is not enough. If every request retries 3 times, then 100 percent failures give 400 percent load. A **retry budget** limits retries as a share of all traffic.

The module uses a token counter. Each request adds `ratio` tokens, up to a maximum. Each retry takes one token. With `ratio=0.1`, retries can be at most about 10 percent of the traffic.

`record_request()` adds tokens up to the maximum. `try_retry()` takes one token, or returns `False` when no token is left. Both run under a lock.

The SRE book recommends the same idea: a per-request limit, and a budget for a whole process, so that extra retries fail fast. The AWS SDKs use a token bucket for retries. The Builders' Library notes that this has an effect like a circuit breaker, and it is easier to test.

## 4. Idempotency and idempotency keys

An operation is idempotent when two calls give the same result as one call. `GET`, `PUT`, and `DELETE` are idempotent by definition. `POST` is not.

A client that times out on a `POST` does not know if the server did the work. If it retries, it can charge a card two times. The fix is an **idempotency key**: a unique value that the client makes for each logical operation and sends with each attempt.

The IETF HTTP API working group has a draft for this: `draft-ietf-httpapi-idempotency-key-header`, version 09. It is an Internet-Draft, not an RFC. It is dated 21 November 2026 and expires 25 May 2027. Do not call it a standard. Many payment APIs use the same pattern already.

The draft says:

- The client makes the key, and a UUID is recommended. The client must not reuse a key with a different payload.
- A retry after the first request finished: the server answers as if the first request completed.
- A request while the first is still running: the server returns **409 Conflict**.
- The same key with a different payload: **422 Unprocessable Content**. The server needs a fingerprint of the request to see this.
- A missing key on an operation that needs it: **400 Bad Request**.

The module has a store with these outcomes:

| Outcome | When | HTTP status |
|---|---|---|
| `new` | first use of the key | the action runs |
| `in_progress` | another request holds the key | 409 |
| `replay` | the first request finished | the stored response |
| `mismatch` | same key, other fingerprint | 422 |

The most important detail is that `begin` checks and inserts in one step, under one lock. If two threads could both see "no key", the action would run two times. The test starts 30 threads on one key and checks that the action runs one time.

```python
def handle_post(store, key, body, action):
    if not key:
        return 400, {"error": "Idempotency-Key header is required"}
    fingerprint = hashlib.sha256(body.encode("utf-8")).hexdigest()
    outcome = store.begin(key, fingerprint)
    if outcome.kind == "mismatch":
        return 422, {"error": "key was used with a different request"}
    if outcome.kind == "in_progress":
        return 409, {"error": "a request with this key is still running"}
    if outcome.kind == "replay":
        return outcome.response
    try:
        response = action(body)
    except BaseException:
        store.abandon(key)
        raise
    store.complete(key, response)
    return response
```

If the action raises an error, the handler frees the key, so the client can retry. Entries expire after a time to live (TTL), so the store does not grow without limit.
In production, the store is a database table with a unique key, because the service has many instances. The in-memory store here shows the logic only. The action and the store update should share a transaction when they can.

## 5. Rate limiting

A rate limiter protects a service from one client, and from its own bugs. The limiter answers: may this request go on now?

### Token bucket

A bucket holds up to `capacity` tokens. Tokens are added at `rate` for each second. A request takes a token. If the bucket is empty, the request is refused.

This allows a burst of up to `capacity` requests, and then a steady rate. Most API gateways use this model.

```python
def _refill(self):
    now = self._clock.now()
    elapsed = max(0.0, now - self._last)
    self._tokens = min(self._capacity, self._tokens + elapsed * self._rate)
    self._last = now

def try_acquire(self, tokens=1):
    if tokens > self._capacity:
        raise ValueError("request is larger than the bucket")
    with self._lock:
        self._refill()
        if self._tokens >= tokens:
            self._tokens -= tokens
            return True
        return False
```

Three design points:

- The bucket **computes** the tokens from the elapsed time. It needs no timer thread.
- The clock is a parameter. A test advances a `FakeClock` by 0.5 s and checks the result, with no sleep.
- The check and the take are under one lock. Without the lock, 16 threads could take more than `capacity` tokens. The test starts 16 threads that try 25 times each, with capacity 100, and expects exactly 100 successes.

`retry_after(tokens)` returns the seconds until the tokens exist. A server uses it for the `Retry-After` header on a **429 Too Many Requests** answer. The status code and the header come from HTTP and are common practice. This module did not read the RFC text.

### Leaky bucket

A leaky bucket is a queue that drains at a fixed rate. Requests that arrive when the queue is full are dropped. The output is smooth, with no bursts. Use it when a dependency cannot take bursts.
The two buckets are two views of the same idea. The token bucket allows bursts, and the leaky bucket smooths them.

Limit at the edge for each client, and inside for each caller service. Choose the key with care: a limit for each IP address punishes users behind one shared address.

## 6. Load shedding

A rate limit is about one client. **Load shedding** is about the server: when the server is near overload, it drops some requests so that it can finish the others.

The Google SRE book names two tools:

- Return an error quickly when too many requests are in flight. An example is HTTP 503.
- Use a queue that drops work that is likely abandoned already (LIFO instead of FIFO, or the CoDel algorithm).

Rules:

- A shed request must cost almost nothing. Decide before you parse the body or open a connection.
- Shed in order of priority. Health checks and writes of paying users stay. Batch jobs and low-value reads go first.
- Return a clear signal (503 with `Retry-After`), so clients back off.
- Keep queues short. A long queue adds latency and does not add throughput.

The module's `LoadShedder` counts the requests in flight. Each priority has a threshold as a share of the limit.

| Priority | Admitted while in flight is below |
|---|---|
| `low` | 50 percent of the limit |
| `normal` | 80 percent |
| `critical` | 100 percent |

With a limit of 10, a stream of `low` requests gets 5 slots. `normal` gets 8. `critical` gets all 10. The test starts 40 threads that each try 10 normal requests with limit 100, and expects exactly 80 admitted and 320 shed.

The in-flight count is a simple signal. Real systems also use CPU use, queue delay, or the latency of the service itself.

## 7. Bulkheads

A ship has watertight sections. A hole in one section does not sink the ship. A **bulkhead** in software gives each dependency or each class of work its own limited pool of resources.

Without a bulkhead, a slow dependency takes all the threads, and the whole service stops, even for requests that do not use that dependency.

The module's bulkhead is a counter that never blocks:

```python
def acquire(self):
    with self._lock:
        if self._in_flight >= self._max:
            return False
        self._in_flight += 1
        return True
```

`guard()` is a context manager. It raises `BulkheadFull` when `acquire` fails, and it always releases in a `finally` block. The caller turns `BulkheadFull` into a fast 503 or a fallback.

A bulkhead that waits in a long queue is a bad bulkhead. The point is to fail fast. If you need a queue, make it short and bounded.

The tests prove the limit in two ways. In the first test, five threads hold the bulkhead, and ten more threads must all be rejected at once. In the second test, 24 threads make 480 attempts, and the highest number of threads inside is never more than 4.

Typical bulkheads: a separate connection pool for each dependency, a separate thread pool for each kind of work, and a separate Pod set for each class of customer.

## 8. Circuit breakers

A **circuit breaker** stops calls to a dependency that is known to be failing. Martin Fowler describes three states:

| State | Behaviour |
|---|---|
| Closed | Calls pass. The breaker counts failures. A success sets the count to zero. |
| Open | At the failure threshold, the breaker trips. Calls fail at once, with no call to the dependency. |
| Half-open | After the reset timeout, the breaker lets one trial call through. If it works, the breaker closes. If it fails, the timeout starts again. |

The module's `CircuitBreaker` has this behaviour. It lets only **one** trial call through in the half-open state. Other callers get `CircuitOpen` until the trial ends.

Operations advice from the same source: log every state change, expose the state, and alert when a breaker opens. A trip is an early warning of a deeper problem.
The threshold can be a count (5 failures) or a rate (50 percent). It can differ for each error kind. The Builders' Library notes that a breaker is harder to test than a retry token bucket and can slow recovery, so use it with thought.

A breaker works best with a fallback: a cached value, a default, or a clear error for the user.

## 9. Backpressure

**Backpressure** is a signal from a slow consumer to a fast producer: slow down. Without it, the queue between them grows until memory ends.

Ways to apply it:

- A bounded queue. When the queue is full, `put` blocks or fails.
- A rejection with a clear status (429 or 503) and `Retry-After`.
- Credit-based flow: the consumer says how many items it can take.
- Pull instead of push: the consumer asks when it is ready.

Backpressure must go all the way to the source. If one layer hides it with an unbounded buffer, the problem moves, and it comes back later as an out-of-memory crash.
Rate limits, load shedding, and bulkheads are all forms of backpressure at different places.

## 10. Graceful degradation

When a part fails, give a reduced but useful answer. Examples: show cached data, hide the recommendation box, use a simple ranking, or accept an order and process it later.

The SRE book says that graceful degradation reduces the work for each request, and that you must test it regularly, because rarely used code paths break.
Plan it per feature. Decide which features are essential, which are nice to have, and what the user sees when each one fails.

## 11. Chaos engineering

Chaos engineering is the practice of running experiments on a system to find weaknesses before an incident does. The Principles of Chaos Engineering define the method.

1. **Steady state.** Define a measurable output that shows normal behaviour, such as throughput, error rate, and latency. Measure outputs, not internals.
2. **Hypothesis.** State that the steady state holds in both the control group and the experiment group.
3. **Vary real-world events.** Inject events such as server failure, malformed responses, and traffic spikes. Rank them by impact and frequency.
4. **Run in production.** Real traffic is the best test, so the principles prefer production. Start in a test environment while you build trust.
5. **Automate.** Run experiments all the time, with automatic analysis.
6. **Minimize the blast radius.** Keep the harm to users small and contained. Have a stop button.

A first experiment for this module:

1. Steady state: 99.9 percent of requests succeed, and the p99 latency is under 300 ms.
2. Hypothesis: if one dependency answers with a 2 s delay, the steady state holds, because of the timeout, the bulkhead, and the fallback.
3. Method: add a delay to one dependency in a test environment, for 10 minutes, and watch the SLI.
4. Stop rule: the SLI is under 99 percent.

The principles come from a short public page. The details of a tool (for example a fault injection service of a cloud) are outside this module.

## 12. The reliability pillar

The AWS reliability pillar groups its guidance in four areas. The table shows where the patterns of this module fit.

| Area | Topic from the pillar | Patterns in this module |
|---|---|---|
| Foundations | service quotas, network topology | rate limits (quotas for your own clients) |
| Workload architecture | design the interactions to prevent failures and to withstand them | idempotency, retries with jitter, timeouts, deadlines |
| Change management | monitor, adapt to demand, implement change | load shedding, backpressure |
| Failure management | back up data, isolate faults, withstand failures, test reliability, disaster recovery | bulkheads, circuit breakers, graceful degradation, chaos experiments |

The mapping is the author's reading. Azure and Google Cloud also publish well-architected frameworks with a reliability pillar. This module did not read them.

## Project tasks

Each task matches a `TODO(n)` comment in `project/`.

1. **Token bucket** (`TokenBucket._refill`, `try_acquire` in `resilkit/ratelimit.py`). Compute the refill from the clock. Take tokens under the lock.
2. **Retry-after** (`TokenBucket.retry_after`). Return the seconds until the tokens exist.
3. **Full jitter** (`backoff_delays` in `resilkit/backoff.py`). Use `rng.uniform(0, min(cap, base * 2**i))`.
4. **Retry budget** (`RetryBudget`). Add tokens for requests, and take a token for a retry.
5. **Retry** (`retry`). Handle permanent errors, the last delay, the deadline, and the budget.
6. **Idempotency store** (`IdempotencyStore.begin`, `complete`, `abandon` in `resilkit/idempotency.py`). Check and insert under one lock. Expire entries after the TTL.
7. **POST handler** (`handle_post`). Return 400, 409, 422, a replay, or the new response.
8. **Bulkhead** (`Bulkhead.acquire`, `release` in `resilkit/bulkhead.py`).
9. **Load shedder** (`LoadShedder.try_enter`, `exit` in `resilkit/shedding.py`). Count what you shed.

Hints:

- In task 1, a failed `try_acquire` must not take any token.
- In task 5, the exception that you re-raise is the last error. Use a bare `raise`.
- In task 6, compare `expires` with the clock before you decide that a key exists.

## Run the tests

```sh
cd solution
make test
```

Expected result for `solution/`: `50 passed, 0 failed`. In `project/` at the start, `15 passed, 35 failed`.
The last line of the test output has the form `N passed, M failed`. The exit code is not 0 when a test fails.

## Common mistakes

- Retrying at every layer. The attempts multiply.
- Retrying without jitter, or without a limit.
- Retrying a non-idempotent call that has no idempotency key.
- Using `time.time()` for rate limits. The wall clock can jump. Use a monotonic clock.
- Checking the idempotency key and inserting it in two steps. Two threads pass the check.
- A bulkhead or a shedder that waits. Fail fast instead.
- A rate limit key that is too coarse (the whole company) or too fine (a random header).
- Tests that use `sleep` to wait for a rate limit. Use a fake clock.

## Going further

- Add a leaky bucket class with the same interface as `TokenBucket`, and test it with the fake clock.
- Wire the parts into a `http.server` handler on `127.0.0.1` port 0, and test the 429, 409, and 503 answers.
- Make the shedder use the queue delay of the requests as the signal, not the count in flight.
- Optional and NOT RUN here: run a small fault injection experiment with a proxy that adds delay, as in section 11. This needs a proxy tool.

## Verification status

- `make test` in `solution/` with Python 3.13.5: `50 passed, 0 failed`. PASSED.
- `make test` in `project/` with Python 3.13.5: `15 passed, 35 failed`. As expected for the starter.
- `python3 tests/run_tests.py` in `solution/` and `project/` with Python 3.15.3 in the Docker image `python:3.15-slim` (option `--network none`): `50 passed, 0 failed` and `15 passed, 35 failed`.
- `diff -r` of the `tests/` folders of `project/` and `solution/`: no difference.
- NOT RUN: a fault injection tool, a real HTTP service under load, and a service mesh with retry and circuit breaker settings.

## Sources

- https://sre.google/sre-book/addressing-cascading-failures/ - the causes of a cascading failure, load shedding, graceful degradation, retry advice, retry budgets, deadline propagation, and short queues. (checked 2026-12-16)
- https://builder.aws.com/content/3EumjoZascWd1oZiEgL8ORlv3qE/timeouts-retries-and-backoff-with-jitter - timeouts, the cost of retries, retry at one layer (the 243 times example), the token bucket for retries, backoff, jitter, and idempotency. (The old address `https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/` redirects here.) (checked 2026-12-16)
- https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/ - Internet-Draft version 09, the status "not an RFC", and the 400, 409, and 422 behaviour. (checked 2026-12-16)
- https://martinfowler.com/bliki/CircuitBreaker.html - the three states, the threshold, the reset timeout, and the monitoring advice. (checked 2026-12-16)
- https://principlesofchaos.org/ - the definition of steady state and the five advanced principles. (checked 2026-12-16)
- https://docs.aws.amazon.com/wellarchitected/latest/reliability-pillar/welcome.html - the reliability pillar, its focus on resilience, and its four areas. (checked 2026-12-16)

Not confirmed: the leaky bucket description, the `429` and `Retry-After` practice, and the claim that a payment API uses idempotency keys. They are general knowledge. Check the HTTP RFCs before you rely on them.

Content without a source is the author's own design. This includes the `resilkit` library, the shedder thresholds, the retry budget counter, the tasks, and the tests.
