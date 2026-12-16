# Production Operations for LLM Applications

> **Level:** Intermediate to Advanced · **Time:** 6-8 hours · **Tested with:** Python 3.13 and 3.15 (standard library only); the real-model example uses `claude-opus-5-5` with the `anthropic` SDK 2.22.0

## What you will build

You build the operations toolkit of an LLM application. Each part answers one question that production teams ask.

- A usage ledger. How much did each feature cost? The ledger prices the `usage` object of a response, with cache reads, cache writes, and the batch discount. The prices are data.
- A cached request builder and a prefix checker. Why did the cache miss? The checker compares two requests and names the first part that changed.
- A batch builder and a result joiner. How do I run 10,000 jobs at half price? The joiner matches results to inputs by `custom_id`, not by order.
- A span builder. What happened in this call? It writes the `gen_ai.*` attributes of OpenTelemetry (OTel).
- Retry and refusal helpers. What do I do when the API says 429, or refuses?

## What you will learn

- Apply the cost and latency levers in the right order.
- Design a prompt so that the cache works, and find what breaks it.
- Compute the real cost of a request from the `usage` fields.
- Run a batch job and recover from partial failure.
- Handle rate limits, overload, and refusals.
- Record traces with the OpenTelemetry generative AI attributes, and state how stable they are.
- Version prompts and models, and migrate to a new model safely.
- Name the main governance duties: data retention, ISO/IEC 42001, and the EU AI Act.

## Before you start

You need these skills:

- You can write Python functions and dictionaries, and you can read JSON.
- You know the shape of a Messages API request and response. The response has `content` blocks, a `stop_reason`, and a `usage` object.
- You know what a token is. A token is a unit of text that a model reads or writes. Prices are per million tokens (MTok).

Set up the project:

1. Open a terminal in the `project/` folder.
2. Make sure that `python3 --version` prints 3.13 or later.
3. Run `make test`. Almost all tests fail. This is correct.
4. Do the tasks in the order of the `TODO(n)` markers.
5. Run `make test` after each task.

The tests use a fake client (`tests/fake_client.py`). You need no API key and no network.

## Prices on 2026-12-16

Prices change. This table comes from the official pricing page on 2026-12-16. Read the page again before you use the numbers.

| Item (Claude Opus 5.5, `claude-opus-5-5`) | Price per million tokens |
| --- | --- |
| Base input | 4 USD |
| Output | 20 USD |
| Cache write, 5-minute TTL (time to live) | 5 USD (1.25 times the input price) |
| Cache write, 1-hour TTL | 8 USD (2 times the input price) |
| Cache read (hit) | 0.20 USD (0.05 times the input price) |
| Batch input / batch output | 2 USD / 10 USD (50 percent off) |

Other facts from the same page:

- Cache read is 0.05 times the input price on Claude Opus 5.5 and Claude Sonnet 5.5. It is 0.1 times on most other models.
- The Batch API discount and the cache multipliers stack.
- The full 1M-token context window costs the standard price per token for this model.
- Fast mode gives up to 2.5 times more output tokens per second at 8 USD input and 40 USD output on Claude Opus 5.5. It is not available with the Batch API.

The module keeps the prices in a data table, `PRICE_TABLE` in `ledger.py`. A price change is then a data change.

## The levers, in the right order

A cost problem has many possible fixes. Use them in this order. The order follows the cost guidance of Anthropic: start with the levers that cost no quality. That page says to turn on caching "before any other lever", and it calls batch processing the second-largest free lever for unattended work.

1. **Prompt caching.** It costs no quality. It reduces the price of repeated input to 5 percent on this model. Do it first.
2. **Fewer input tokens.** Load only what the task needs. Keep tool results small.
3. **Batch processing.** It halves the price for work that can wait up to 24 hours.
4. **Effort.** A lower `output_config.effort` makes the model think and write less. It can reduce quality. Measure before you ship it.
5. **Model choice.** Compare models on cost per finished task, not on price per token. A smaller model can reduce quality. Change the model last, and measure with your own tests. Also remove prompt instructions that were written for older models, because they can add output that you do not need.

Latency has its own levers: streaming, a lower effort, a smaller model, shorter output, and fast mode. Streaming does not make the model faster. It lets the user read the first words sooner.

Change one lever at a time. Measure cost per finished task, not cost per request. Keep a baseline from before the change. Treat a change that lowers quality as a trade-off that a person must accept.

## Prompt caching

Prompt caching lets the API reuse the work for a part of the prompt that did not change. A cached read costs 5 percent of the input price on Claude Opus 5.5.

### The one rule

Caching is a prefix match. The API renders the request in this order: tools, then system, then messages. A breakpoint marks the end of a cacheable prefix. A change of one byte in the prefix breaks the cache for that point and for everything after it.

Design the request so that stable content comes first and volatile content comes last.

| Content | When it changes | Where it goes |
| --- | --- | --- |
| Tool definitions | Never, or on a release | First. Sorted by name |
| System prompt | Never, or on a release | After the tools. One breakpoint on the last block |
| Conversation history | Each turn | After the system prompt |
| The time, a request id, user-specific values | Each request | In the last message, after the last breakpoint |

### Facts to know (Claude Opus 5.5)

- You can set up to 4 explicit `cache_control` breakpoints in one request.
- The minimum cacheable prompt is 512 tokens. A shorter prompt is not cached, and the API returns no error.
- The default TTL is 5 minutes. Add `"ttl": "1h"` to get 1 hour.
- A cache hit refreshes the timer at no cost. The time starts when the request starts, so the generation time counts.
- Each breakpoint looks back at most 20 positions for an earlier entry.
- A cache entry becomes readable only after the first response starts. For parallel requests, send one, wait for the first token, then send the rest.
- Caches belong to a workspace. They are not shared between workspaces or organizations.

Break-even for Claude Opus 5.5 with the 5-minute TTL: one write costs 1.25 times the input price. One later read costs 0.05 times. Two requests cost 1.30 times the input price, against 2 times without caching. The cache pays back after the first read.

### A request that caches well

`build_cached_request` in this module builds such a request. The system block is stable and has the only marker. The tools are sorted and have a canonical key order. The time goes into the last user message:

```python
"tools": normalize_tools(tools),
"system": [{"type": "text", "text": system_text, "cache_control": {"type": "ephemeral"}}],
"messages": [*history, final_message],
```

The request follows the rules for Claude Opus 5.5. It has no `temperature`, `top_p`, `top_k`, or prefill. Thinking is adaptive and always on, so the code omits it. The code sets `effort` explicitly. The default is `medium`.

### Silent invalidators

These patterns break the cache and show no error. Search your code for them.

| Pattern | Why it breaks the cache |
| --- | --- |
| The time, a date, a random id, or a user name in the system prompt | The prefix is different on each request or for each user |
| `json.dumps(data)` without `sort_keys=True`, or a loop over a `set` | The bytes differ between runs |
| `if flag: system += ...`, or a tool list that differs for each user | Each combination is a new prefix |
| A change of tools or model in the middle of a conversation | Tool changes break the cache. Caches belong to one model |
| A change of `effort` or of the thinking settings | It breaks the messages cache |
| Editing an earlier message | The prefix changes at that message |

Some of these have a cache-friendly alternative on the newest models. For example, a message with `role: "system"` inside `messages` can carry an instruction that arrives in the middle of a conversation, and it keeps the cached prefix. Read the prompt caching documentation for the models and conditions.

### The prefix checker

`diff_requests` compares two requests that you think share a prefix. It removes `cache_control` markers first, because the marker moves from request to request and is not a cause of a miss. Then it compares the parts in render order and returns the first difference:

```python
@dataclass(frozen=True)
class Divergence:
    section: str
    detail: str
```

The order is: the model, the settings (`thinking` and `output_config`), the tools, the system prompt, and then the messages. For messages, the old list must be a prefix of the new list. A new turn at the end is not a divergence.

`find_volatile` searches a text for timestamps, UUIDs, epoch numbers, and request ids. Run it on your system prompt in a test. A test that fails when someone adds `datetime.now()` to the prompt saves you from a silent cost increase.

### Check that caching works

The `usage` object is the only proof. Read these fields after each request:

| Field | Meaning |
| --- | --- |
| `cache_creation_input_tokens` | Tokens written to the cache |
| `cache_read_input_tokens` | Tokens read from the cache |
| `input_tokens` | Tokens after the last breakpoint (not cached) |
| `cache_creation` | The write split into `ephemeral_5m_input_tokens` and `ephemeral_1h_input_tokens` |

The total input is the sum of the first three. A healthy conversation shows a large and growing `cache_read_input_tokens` and a small `cache_creation_input_tokens`. If `cache_read_input_tokens` stays at zero for requests with the same prefix, look for an invalidator. Log the request bodies and compare each pair.

Check this after every change to the code that builds the prompt. The common failure is a regression. Caching works on the first day. Later a new field appears in the prompt, and the bill grows with no error.

## The usage ledger

The ledger turns `usage` into money. The formula for one response is:

```text
cost = ( input_tokens * input_price
       + output_tokens * output_price
       + cache_read_input_tokens * cache_read_price
       + cache_write_5m_tokens * cache_write_5m_price
       + cache_write_1h_tokens * cache_write_1h_price ) / 1,000,000
```

For a batch request, multiply the result by 0.5.

If the response has the `cache_creation` breakdown, the code uses it. If not, the code prices all writes as 5-minute writes.

`UsageLedger` stores each entry with a label (the feature name), and reports:

- `total_usd()` and `by_label()`. Use the labels to find the feature that costs the most.
- `cache_hit_rate()`. This is the cache read tokens divided by all prompt tokens (uncached, read, and written).
- `savings_usd()`. This is the cost without caching minus the real cost. The result can be negative. A prefix that you write and never read costs more than no caching.

Thinking counts as output tokens, so a higher effort raises cost. Put the effort in the label or in your logs. Use the Usage and Cost Analytics API of Anthropic to compare your ledger with the invoice.

## Rate limits, errors, and retries

The Claude API limits requests per minute (RPM), input tokens per minute (ITPM), and output tokens per minute (OTPM). It uses a token bucket. Your capacity refills all the time. It does not reset at fixed times.

Two facts help you:

- The ITPM limit counts only `input_tokens` and `cache_creation_input_tokens`. Cache reads do not count. A high cache hit rate raises your real throughput.
- A sharp rise in traffic can cause a 429 error even below the limits. This is a ramp limit. The error code is `ramp_limit_exceeded`. Raise traffic by a small step each minute.

These are the HTTP errors:

| Status | Error type | Retry? |
| --- | --- | --- |
| 400 | `invalid_request_error` | No. Fix the request. A spend limit that you set also gives a 400 |
| 401, 403, 404, 413 | `authentication_error`, `permission_error`, `not_found_error`, `request_too_large` | No |
| 429 | `rate_limit_error` | Yes. Wait for `retry-after` |
| 500 | `api_error` | Yes |
| 504 | `timeout_error` | Yes |
| 529 | `overloaded_error` | Yes |

One 429 is different. When the organization reaches its monthly spend cap, the API returns a 429 with the error code `enforced_spend_limit_reached`, and no `retry-after` header. Retrying fails until access returns. Branch on the status, the error type, and the error code. Do not parse the message text.

The official SDK already retries. The default is 2 retries (`max_retries`). Do not wrap it in another retry loop for the same errors. Write your own retry logic only for work outside the SDK, for example a batch result that expired. The module has two helpers, `is_retryable` and `retry_delay`. `retry_delay` uses the `retry-after` value when it exists. Else it doubles the wait for each attempt, up to a cap.

Use random jitter in production. Without it, many clients retry at the same moment.

## Refusals and fallbacks

Claude Opus 5.5 can decline a request with a safety classifier. The result is a normal response (HTTP 200) with `stop_reason: "refusal"` and a `stop_details` object. For operations, you need three facts:

- Count refusals as a metric, by `stop_details.category`. A sudden rise means that your inputs or your prompt changed.
- Some refusals are billed, even before output. The documentation lists the billed categories.
- Plan a fallback. On the Claude API, you can set `fallbacks: "default"` with the beta header `server-side-fallback-2026-07-01`. The API then retries on the model that Anthropic recommends for the category. Without server-side support, retry in your code.

`call_with_fallback` shows the shape of a client-side retry. It resends the same request, with a different model, when the category is `cyber`:

A fallback to another model starts with a cold cache, because caches belong to one model. The documentation describes a fallback credit that reduces this cost. Read the page on fallback credit before you build a production flow.

## Batch processing

The Message Batches API runs many Messages requests asynchronously at 50 percent of the standard price. Use it when nobody waits for the answer: evaluations, classification of a backlog, report generation, and data enrichment.

Facts from the documentation:

- One batch has up to 100,000 requests or 256 MB.
- Most batches end in less than 1 hour. The maximum is 24 hours.
- Results are available for 29 days after the batch is created.
- A request in a batch cannot set `stream`, `speed`, or `fallbacks`.
- Each request has a `custom_id`: 1 to 64 characters from `[a-zA-Z0-9_-]`. It must be unique in the batch.
- The results can arrive in any order. Always match by `custom_id`.
- Prompt caching works in a batch, but only on a best-effort basis, because requests run in parallel and in any order.
- Batch data is stored on the server for up to 29 days. The feature is not eligible for zero data retention. Check this against your data policy.

### Build the batch

`build_batch` validates each `custom_id`, rejects duplicates, and builds the requests. All requests share one cached system block:

```python
{
    "custom_id": "t-1",
    "params": {
        "model": "claude-opus-5-5",
        "max_tokens": 16000,
        "output_config": {"effort": "low"},
        "system": [
            {"type": "text", "text": SYSTEM, "cache_control": {"type": "ephemeral"}}
        ],
        "messages": [{"role": "user", "content": "hello"}],
    },
}
```

`split_batches` cuts a long list into batches that stay below the count and size limits. It measures the size of each request as UTF-8 bytes of its canonical JSON, and it keeps the order.

### Join the results

A batch result has a `custom_id` and a `result` with a type. The types are `succeeded`, `errored`, `canceled`, and `expired`. `join_results` returns one `Outcome` for each input id, in the input order. It adds two more states: `missing` for an id with no result, and `refused` or `truncated` for a succeeded result with a `refusal` or `max_tokens` stop reason.

The rules for retry follow the official guidance:

| Outcome | Retry? | Why |
| --- | --- | --- |
| `succeeded` | No | Done |
| `errored` with `invalid_request_error` | No | Fix the request first |
| `errored` with a server error type | Yes | The documentation says it is safe to retry |
| `expired` | Yes | The batch hit the 24 hour limit |
| `canceled` | Yes | A person canceled it |
| `missing` | Yes | No result arrived |
| `refused` | No | A retry on the same model gives the same answer |

`retry_ids` returns the ids to send in a new batch. A result for an id that you did not send, or two results for one id, is a bug. `join_results` raises `ValueError` for both, so that the bug is not hidden.

## Observability with OpenTelemetry

You cannot fix what you cannot see. OpenTelemetry (OTel) is the standard for traces, metrics, and logs. The OTel project defines semantic conventions for generative AI. They name the attributes of a span for a model call.

### Stability status

The generative AI semantic conventions have the status **Development** in the registry of the OpenTelemetry GenAI repository. The older page for these conventions on opentelemetry.io now says that they moved to the repository `open-telemetry/semantic-conventions-genai`. Development means that names and meanings can still change. For this reason:

- Keep the attribute names in one module, so that a rename is one change.
- Pin the version of the instrumentation that you use.
- Read the changelog when you upgrade.

### What the Claude SDK emits

The Claude SDKs and the Claude API can emit OTel spans for requests. The attributes follow the GenAI conventions (`gen_ai.*`). There are two independent sources:

- **SDK tracing.** The SDK emits spans in your process, and your OTel exporter sends them. You set it up in code.
- **API tracing.** The API emits spans on the server side and sends them to a destination that an organization admin adds. It needs no code change.

A request span has the name `anthropic.messages.create`. Its kind is `CLIENT` in the SDK. A basic setup in Python prints spans to the console:

```python
from anthropic import Anthropic
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import ConsoleSpanExporter, SimpleSpanProcessor

provider = TracerProvider()
provider.add_span_processor(SimpleSpanProcessor(ConsoleSpanExporter()))
trace.set_tracer_provider(provider)

client = Anthropic()
```

The default content mode is `metadata_only`. The spans then hold identifiers, timing, status, and token counts, and not the prompts or the answers. A second mode, `content`, adds the prompts and responses. Before you turn it on, check the access and retention rules of your trace backend, because the backend stores that text.

### The attributes in this module

`build_span` records these attributes:

| Attribute | Value |
| --- | --- |
| `gen_ai.operation.name` | `chat` |
| `gen_ai.provider.name` | `anthropic` |
| `gen_ai.request.model` | The requested model |
| `gen_ai.request.max_tokens` | The request limit |
| `gen_ai.response.id` | The response id |
| `gen_ai.response.model` | The model that served the request |
| `gen_ai.response.finish_reasons` | A list with the stop reason |
| `anthropic.message.stop_reason` | The stop reason (the Claude span attribute) |
| `gen_ai.usage.input_tokens` | Input tokens, including cache reads and writes |
| `gen_ai.usage.output_tokens` | Output tokens |
| `gen_ai.usage.cache_read.input_tokens` | Tokens read from the cache |
| `gen_ai.usage.cache_write.input_tokens` | Tokens written to the cache |
| `error.type` | The error type, on a failed call |
| `app.request.effort` | The effort level (an attribute of this module, not of a standard) |

Note a difference that causes many mistakes. In the span, `gen_ai.usage.input_tokens` already **includes** the cache reads and writes. In the Messages API response, `usage.input_tokens` does **not** include them. Do not add the cache attributes to the span value a second time. The module computes the span value as `input + read + write`.

The test checks that the span has no prompt text and no answer text. Metadata is safe to keep for a long time. Content is not.

### What to alert on

Alert on a cache hit rate below the baseline, a cost per task above the baseline, the rate of 429 and 529 errors, the share of refusals by category, the time to first token, and the share of `max_tokens` stops.

## Prompt and model versioning

A prompt is code. Store it in version control. Give each version an id or a hash. Log the id with each request, so that you can link a bad answer to a prompt version.

For models, pin the model id (use `claude-opus-5-5` exactly), keep an evaluation set that you run before each change, roll out to a small share of traffic first, and keep the old version until the new one passes.

### Migrate to a new model

A new model needs a checklist, not a find-and-replace. The migration from Claude Opus 5 to Claude Opus 5.5 shows why. The migration guide lists four breaking changes:

1. Thinking cannot be disabled. `thinking: {"type": "disabled"}` and a `budget_tokens` value return a 400 error. Omit the field or use `{"type": "adaptive"}`. Use `effort` to control the depth.
2. Forced tool choice (`tool_choice` with type `any` or `tool`) returns a 400 error. Use `auto`, `strict: true`, and a clear instruction, or use structured outputs.
3. Thinking blocks are tied to the model and the conversation. Pass them back unchanged.
4. On the Claude API, the earlier computer use tool version returns a 400 error. Use the computer toolset.

The default effort is also `medium`, where Claude Opus 5 used `high`. A silent change like this changes cost and quality with no error. Run your evaluation set.

Opus 5.5 also costs less than Opus 5: 4 USD and 20 USD per million tokens, against 5 USD and 25 USD.

## Data retention and governance

Operations includes the rules about data. Write them down, and check them against the provider terms.

Ask for each feature: what data goes into the prompt, how long the provider stores it (the Batch API stores request and response data for up to 29 days), how long you store prompts, answers, and traces, who can read the logs, and whether you can delete a record when a person asks. Content traces need the same controls as the source data.

Three external documents give structure:

- **ISO/IEC 42001:2023.** This is the international standard for an AI management system. An organization can use it to set up policies, roles, risk assessment, and continual improvement for AI. This module could not read the ISO page, so its description is general knowledge and is not confirmed.
- **NIST AI Risk Management Framework and AI 600-1.** A voluntary guide for managing AI risk. AI 600-1 is the generative AI profile.
- **The EU AI Act.** This is an EU regulation on AI systems. The official AI Act Service Desk timeline lists these dates: it entered into force on 2024-08-01; the prohibitions and the AI literacy duty apply from 2025-02-02; the duties for general-purpose AI models apply from 2025-08-02; most other rules, including transparency rules (Article 50), apply from 2026-08-02; and the high-risk duties apply from 2027-12-02 for the systems in Annex III and from 2028-08-02 for AI in regulated products. The page says that a "Digital Omnibus" changed some dates, so check the page again before you plan.

This is an overview and not legal advice. Ask your legal team which duties apply to your product.

## Project tasks

All tasks are in `project/`. Task *n* matches `TODO(n)` in the code.

1. `cost_usd` in `ledger.py`. Price the five usage parts. A batch costs half.
2. `UsageLedger.record`, `total_usd`, and `by_label`. An unknown model raises `KeyError`.
3. `UsageLedger.cache_hit_rate`.
4. `UsageLedger.savings_usd`.
5. `canonical_json` in `prefix_check.py`. Sorted keys, compact separators, no ASCII escapes.
6. `normalize_tools` and `build_cached_request` in `cache_request.py`.
7. `strip_cache_control`. Return a deep copy without the markers.
8. `find_volatile`. Find timestamps, UUIDs, epoch numbers, and request ids.
9. `_tool_divergence` and `diff_requests`. Return the first `Divergence`, or `None`.
10. `make_custom_id` in `batch_builder.py`. Replace invalid characters, and cut to 64.
11. `build_batch`. Validate, deduplicate, and build the requests.
12. `split_batches`. Split by count and by size, and keep the order.
13. `join_results`. One `Outcome` per input id, in input order.
14. `retry_ids`.
15. `usage_attributes` in `spans.py`.
16. `build_span`. A success, an error, and no content text.
17. `is_retryable` and `retry_delay` in `retry.py`.
18. `call_with_fallback`.

## Run the tests

From `project/` or `solution/`, run `make test`. The last line has the form `N passed, M failed`. The expected result for `solution/` is `71 passed, 0 failed`. The command `make clean` removes the Python cache folders.

To run `live_demo.py` with the real API, sign in with `ant auth login` or set `ANTHROPIC_API_KEY`, and install the SDK in a virtual environment. A real run sends one request and one batch, and it costs money.

## Common mistakes

- You put the current time in the system prompt. The cache then never hits.
- You set a `cache_control` marker at the end of a prompt that ends with unique text. You pay the write price on each request and never read.
- You add the cache fields to `gen_ai.usage.input_tokens` again in a dashboard. The number is then too high.
- You retry a 429 that is a spend cap. It fails until the next month, or until you raise the limit.
- You assume that batch results have the order of the requests.
- You change `effort` or the model in a conversation and do not expect a cold cache.

## Going further

- Add a monthly budget to `UsageLedger` that raises an alert at 80 percent.
- Write a test that fails when `find_volatile` finds anything in your real system prompt.
- Add a pre-warm helper that sends `max_tokens: 0`. Check the rules for this option in the caching documentation.

## Verification status

- `make test` in `solution/` on Python 3.13.5: `71 passed, 0 failed`.
- `make test` in `project/` on Python 3.13.5: `1 passed, 70 failed` (the build works and tests fail, as designed).
- The same test runner in a `python:3.15-slim` container (Python 3.15.3): solution `71 passed, 0 failed`; project `1 passed, 70 failed`.
- `diff -r` of the `tests/` folders of `project/` and `solution/`: no difference.
- In a `python:3.15-slim` container, with `anthropic` 2.22.0 installed: `live_demo.py` imports, the cached request builds, and a batch request item builds as a `Request` with `MessageCreateParamsNonStreaming`. The `Usage` type of the SDK has the field `cache_creation`. No API call was made.
- NOT RUN: the live calls of `live_demo.py`. They need API credentials and spend money.
- NOT RUN: an OpenTelemetry exporter to a real backend. The tests build span dictionaries only.

## Sources

- https://platform.claude.com/docs/en/about-claude/pricing - the Claude Opus 5.5 prices, the cache multipliers (0.05 times for reads on this model), the batch prices, fast mode prices (checked 2026-12-16)
- https://platform.claude.com/docs/en/build-with-claude/prompt-caching - 4 breakpoints, 512-token minimum for Claude Opus 5.5, TTLs, the usage fields and the `cache_creation` breakdown, what invalidates the cache, the 20-block lookback, concurrent requests (checked 2026-12-16)
- https://platform.claude.com/docs/en/build-with-claude/batch-processing - the `custom_id` rule, results in any order, 29-day availability, not eligible for zero data retention, limits (checked 2026-12-16)
- https://platform.claude.com/docs/en/api/rate-limits - token bucket, cache-aware ITPM, ramp limits, `retry-after`, the spend cap 429 (checked 2026-12-16)
- https://platform.claude.com/docs/en/build-with-claude/refusals-and-fallback - the `refusal` stop reason, the categories, billing, server-side `fallbacks` with the beta header `server-side-fallback-2026-07-01` (checked 2026-12-16)
- https://platform.claude.com/docs/en/api/opentelemetry/spans - the span name `anthropic.messages.create`, the `gen_ai.*` attributes, `gen_ai.operation.name` is `chat`, `error.type` (checked 2026-12-16)
- https://github.com/open-telemetry/semantic-conventions-genai - the GenAI conventions moved here; the registry marks the attributes `gen_ai.usage.*`, `gen_ai.request.model`, `gen_ai.response.*` with the status Development (checked 2026-12-16)
- https://opentelemetry.io/docs/specs/semconv/gen-ai/ - the page now says that the conventions moved to the repository above (checked 2026-12-16)
- https://ai-act-service-desk.ec.europa.eu/en/ai-act/timeline/timeline-implementation-eu-ai-act - the EU AI Act application dates and the Digital Omnibus note (checked 2026-12-16)
- https://www.iso.org/standard/42001 - ISO/IEC 42001:2023; the page returned an access error, so the description is not confirmed (checked 2026-12-16)
- https://platform.claude.com/docs/en/api/errors - the error types and status codes, and that a spend limit that you set returns a 400 (checked 2026-12-16)
- https://platform.claude.com/docs/en/about-claude/models/optimizing-for-cost-and-intelligence - the order of the levers: caching first, then trimming tokens, then batch as the second-largest free lever, then prompt audit, effort, and model choice (checked 2026-12-16)

Content without a source is the author's own design: the order of the levers as a teaching sequence, the ledger and the prefix checker, the span helper, the retry rules for batch results, and the project code.
