# The Messages API: Requests, Responses, Streaming, Cost, and Errors

> **Level:** Beginner to Intermediate · **Time:** 4-5 hours · **Tested with:** Python 3.13 and 3.15 (standard library only); Claude API facts for `claude-opus-5-5` checked on 2026-12-16

## What you will build

You will build a small client library for the Claude Messages API, test-first, with a fake client.
The library has four parts:

- `ask()` builds a correct request for Claude Opus 5.5, handles every stop reason, and returns text.
- `continue_if_truncated()` finishes an answer that stopped at `max_tokens`.
- `Conversation` keeps the message history and stays valid when a request fails.
- A cost calculator turns the `usage` of a response into dollars, with a price table that you pass as data.

The tests run offline. They check the answers and also the requests that your code sends.
A short script (`live_demo.py`) runs the same code against the real API when you have credentials.

## What you will learn

- Build a valid Messages API request for Claude Opus 5.5.
- Use roles, the system prompt, and `max_tokens` correctly.
- Control the depth of thinking with `effort`, and explain why `thinking` cannot be turned off.
- Check `stop_reason` before you read `content`, and handle each stop reason.
- Choose between normal and streaming requests.
- Compute the cost of a request from `usage`, including cache tokens.
- Count tokens before a request is sent.
- Handle errors with the typed exceptions of the SDK, and know when you need no retry loop.

## Before you start

You need these skills:

1. You can write and run a Python 3 program, and you know classes and dataclasses.
2. You know what a JSON object is.
3. You can run `make` in a terminal.

Setup:

1. Open a terminal in the folder `project/` of this module.
2. Make sure that `python3 --version` shows 3.13 or newer.
3. Run `make test`. All tests fail at the start. This is correct.
4. Work through the tasks below until `make test` shows `51 passed, 0 failed`.
5. Optional, for the live demo only: install the SDK with `pip install anthropic`.
6. Optional: sign in with `ant auth login`. The second way is to set the environment variable `ANTHROPIC_API_KEY`. Never write a key in a file.

The tests never need the SDK, a key, or a network.
The folder `solution/` has the complete code. Use it only after you try a task.

## The request

The Messages API is stateless.
Each request carries everything that the model needs: the instructions, the full conversation, and the tool definitions.
The server keeps no conversation for you.

The smallest useful request has three fields:

```python
response = client.messages.create(
    model="claude-opus-5-5",
    max_tokens=16000,
    messages=[{"role": "user", "content": "What is the capital of France?"}],
)
```

The field `model` is the exact model id (`claude-opus-5-5`, with no date suffix). The field `max_tokens` is the upper limit for the output. The field `messages` is the list of turns.

An unknown model id returns a 404 error. A missing required field returns a 400 error.

### Roles and the order of messages

A message has one of two roles: `user` or `assistant`.
The rules for the list are:

- The first message must have the role `user`.
- The roles alternate.
- The last message must be a `user` message for Claude Opus 5.5.

An old technique, the prefill, ended the list with a partial `assistant` message so that the model continued it.
Claude Opus 5.5 does not accept a prefill. The request returns a 400 error.

### The system prompt

The system prompt sets the role, the rules, and the style for the whole conversation.
It is a top-level field, not a message:

```python
response = client.messages.create(
    model="claude-opus-5-5",
    max_tokens=16000,
    system="You are a helpful coding assistant. Always provide examples in Python.",
    messages=[{"role": "user", "content": "How do I read a JSON file?"}],
)
```

Keep the system prompt stable between requests. A stable prefix can be cached.

### `max_tokens`

`max_tokens` limits the output. It is not a target length.
The model stops when it is done. It stops at the limit only when the answer is too long.

For Claude Opus 5.5, `max_tokens` also covers the thinking tokens, even when the text of the thinking is not returned.
A limit that is too small cuts the reply off, sometimes before any text starts.
Use 16000 for a normal request. Use 64000 with streaming for a long output. The model allows at most 128000.

### Sampling parameters are gone

Older models accepted `temperature`, `top_p`, and `top_k`.
Claude Opus 5.5 returns a 400 error when a request contains any of them.
Delete these parameters.
To change the style of the answer, change the prompt. To change the depth of reasoning, change `effort`.

## Thinking and effort

Claude Opus 5.5 always thinks before it answers. The thinking is adaptive: the model decides how much to think.
You cannot turn thinking off. These two settings return a 400 error:

```python
thinking={"type": "disabled"}
thinking={"type": "enabled", "budget_tokens": 10000}
```

Both of these are valid, and they are equal:

```python
client.messages.create(model="claude-opus-5-5", max_tokens=16000, messages=messages)
client.messages.create(
    model="claude-opus-5-5",
    max_tokens=16000,
    thinking={"type": "adaptive"},
    messages=messages,
)
```

### Effort

The control for the depth of thinking is `effort`, in the field `output_config`:

```python
response = client.messages.create(
    model="claude-opus-5-5",
    max_tokens=16000,
    output_config={"effort": "high"},
    messages=[{"role": "user", "content": "Solve this step by step..."}],
)
```

The five values are `low`, `medium`, `high`, `xhigh`, and `max`.
The default for Claude Opus 5.5 is `medium`. Set the value explicitly, so that your code does not change when a default changes.

Use `low` when speed and cost matter more than depth, for example for classification.
Use `medium` as the start and measure. Use `high` when `medium` fails your tests.
Use `xhigh` or `max` only when you measured a quality gain that is worth the extra tokens and time.

Anthropic states that Claude Opus 5.5 at `medium` matches or exceeds Claude Opus 5 at `high` on its coding and knowledge-work tests.
If the answers are too long or too slow, lower the effort first. This works more reliably than a prompt that says "think less".
Changing the top-level `effort` between requests invalidates the prompt cache.

### Reading the thinking

By default the thinking text comes back empty. To get a readable summary, send `thinking={"type": "adaptive", "display": "summarized"}`.
Always read a response by block type. The first block can be a `thinking` block.

## The response

A response has these main fields:

| Field | Meaning |
| --- | --- |
| `content` | A list of blocks: `text`, `thinking`, `tool_use`, and others. |
| `stop_reason` | Why the model stopped. |
| `stop_details` | Details for a refusal. It can be `None`. |
| `usage` | The token counts of this request. |
| `model` | The model that served the request. |

Every response object also has the property `_request_id`. Despite the underscore, it is public. Log it when you report a problem to Anthropic.

### Stop reasons

Check `stop_reason` first. Then read `content`.

| Value | Meaning | What your code does |
| --- | --- | --- |
| `end_turn` | The model finished. | Use the text. |
| `max_tokens` | The output reached `max_tokens`. | Raise the limit, stream, or continue. |
| `stop_sequence` | The model wrote one of your stop sequences. | Use the text. |
| `tool_use` | The model wants to call a tool. | Run the tool and send the result. |
| `pause_turn` | A server-side tool loop paused. | Send the assistant content back to resume. |
| `refusal` | A safety classifier ended the response. | Read `stop_details`, then use a fallback. |
| `model_context_window_exceeded` | The response filled the context window. | Treat the text as truncated. |

### The refusal stop reason

A refusal is a normal HTTP 200 response. It is not an error, so no exception is raised.
The response has `stop_reason: "refusal"` and a `stop_details` object:

```python
if response.stop_reason == "refusal" and response.stop_details:
    print(response.stop_details.category)
    print(response.stop_details.explanation)
```

The category can be, for example, `cyber`, `bio`, or `reasoning_extraction`, or `None`.
Treat `stop_details` as information. Branch on `stop_reason`.
Safety classifiers can flag harmless requests. Plan for this.
A refusal before any output still counts against your rate limits.
A request that asks the model to copy its internal reasoning into the answer text can be refused with the category `reasoning_extraction`. Remove such an instruction. Read the thinking blocks instead.
For other categories, the options are a retry on another model, or the server-side fallback feature (a beta feature; read the current documentation before you use it).

### Usage and cost

The `usage` object counts tokens:

| Field | Meaning |
| --- | --- |
| `input_tokens` | Input tokens that were not read from the cache and not written to it. |
| `output_tokens` | Output tokens, including thinking. |
| `cache_creation_input_tokens` | Tokens that were written to the prompt cache. |
| `cache_read_input_tokens` | Tokens that were read from the prompt cache. |
| `cache_creation` | The split of cache writes by lifetime: `ephemeral_5m_input_tokens` and `ephemeral_1h_input_tokens`. |

The cost of one request is the sum of five terms. Each term is a token count multiplied by a price per million tokens (MTok).

Prices for Claude Opus 5.5 on 2026-12-16 (source: https://platform.claude.com/docs/en/about-claude/pricing):

| Item | Price per MTok |
| --- | --- |
| Input | $4 |
| Output | $20 |
| Cache write, 5 minutes | $5 |
| Cache write, 1 hour | $8 |
| Cache read | $0.20 |

The Batch API gives a 50 percent discount on input and output tokens. The multipliers stack.
Prices change. Do not write them in code. Keep them in a data file with a date and a source, as this module does in `prices.json`.

Example: a request with 1,000 input tokens and 500 output tokens costs
`1000 × 4 / 1,000,000 + 500 × 20 / 1,000,000 = 0.004 + 0.01 = 0.014` dollars.

Use `Decimal` for money. Binary floating point numbers give small errors.

## Streaming

A request with a large `max_tokens` can run for minutes.
Use streaming for long outputs. The SDK helper `messages.stream()` gives you the text as it arrives, and `get_final_message()` gives the complete message at the end:

```python
with client.messages.stream(
    model="claude-opus-5-5",
    max_tokens=64000,
    messages=[{"role": "user", "content": "Write a story"}],
) as stream:
    for text in stream.text_stream:
        print(text, end="", flush=True)
    response = stream.get_final_message()
```

`get_final_message()` returns the same kind of object as `messages.create()`. All the code that reads a response works for both.
If you do not need the text as it arrives, you can still use streaming and call only `get_final_message()`.

Rule for this module: use `create()` when `max_tokens` is 16000 or less. Use `stream()` above that.

A stream can also report an error as an event. The SDK does not retry that error. Your code must handle it.

## Token counting

Use the token counting endpoint to know the size of a request before you send it.
Token counts depend on the model. Pass the same model id that you use for the request:

```python
count = client.messages.count_tokens(
    model="claude-opus-5-5",
    messages=[{"role": "user", "content": "Hello"}],
    system="You are a helpful assistant.",
)
print(count.input_tokens)
```

Do not use `tiktoken` or another vendor's tokenizer. It counts Claude tokens wrongly.
Use the count to stay inside the context window and to estimate cost. An input that is too long returns a 400 error.

Do not parse the text of an error message to read token numbers. Count first.

## Errors and retries

The SDK retries when a retry can help. The default is two retries (`max_retries=2`).
Therefore you do not need your own retry loop. A loop around the SDK sends many more requests than you want.
Change the number with the client option or for one call:

```python
client.with_options(timeout=5.0, max_retries=5).messages.create(
    model="claude-opus-5-5",
    max_tokens=1024,
    messages=[{"role": "user", "content": "Hello"}],
)
```

An error that reaches your code is one that the SDK did not retry or gave up on.

The main statuses are 400 (`invalid_request_error`), 401 (`authentication_error`), 403 (`permission_error`),
404 (`not_found_error`), 413 (`request_too_large`), 429 (`rate_limit_error`), 500 (`api_error`), and 529 (`overloaded_error`).

Catch the typed exception classes, from the most specific to the most general:

```python
import anthropic

try:
    response = client.messages.create(...)
except anthropic.NotFoundError:
    print("Invalid model id")
except anthropic.RateLimitError:
    print("Still rate limited after the retries")
except anthropic.APIStatusError as error:
    print(error.status_code, error.message)
except anthropic.APIConnectionError:
    print("Network error")
```

Three rules:

1. Branch on the exception class, the status, or `error.type`. Never match the text of a message.
2. A 429 with the error code `enforced_spend_limit_reached` is a monthly spend cap, not a rate limit.
3. A refusal is not an exception. It is a response with `stop_reason: "refusal"`.

Claude Opus 5.5 returns a 400 error for the settings that it does not accept.
The most common ones are `temperature`, `top_p`, `top_k`, an assistant prefill, `thinking` set to `disabled`, a `budget_tokens` value, and a forced `tool_choice`.
Your fake client in the tests rejects the same requests. A test fails when your code builds an invalid request.

## Continuing a truncated answer

When `stop_reason` is `max_tokens`, the answer is not complete.
The first fix is a larger `max_tokens` with streaming. Sometimes you must continue the answer.

The old method was a prefill: you put the partial text in a final `assistant` message. This does not work on Claude Opus 5.5.
The new method moves the continuation to a user message.
You send the original prompt, the text so far as an `assistant` message, and a new user message:

```python
notice = (
    "Your previous response was interrupted and ended with `%s`. "
    "Continue from where you left off." % tail
)
messages = [
    {"role": "user", "content": prompt},
    {"role": "assistant", "content": text_so_far},
    {"role": "user", "content": notice},
]
```

The last message is a user message, so the request is valid.
Put a limit on the number of rounds. If a request stops with no text at all, the thinking used the whole `max_tokens`. A continuation will not help. Raise `max_tokens`.

## Keeping a conversation

Because the API is stateless, a chat program keeps the history and sends it each time.
The rules for the history:

1. Append the user message before the request, but only commit it after a good response.
2. After a complete answer, append the assistant text.
3. If the request fails, or if the answer is truncated or refused, leave the history as it was.

Rule 3 matters. A history with two user messages in a row, or with a half answer, can cause a later error.
The class in this module builds the new list, sends it, and replaces the stored history only after success.

## Project tasks

Work in `project/messages_basics.py`. Each task matches a `TODO(n)` in the file.

1. **`build_request`.** Return the request dictionary. Include `model`, `max_tokens`, `thinking` as adaptive, `output_config` with the effort, and a copy of the messages. Add `system` only when it is given. Raise `ValueError` for a bad effort, a bad `max_tokens` (zero, negative, a boolean, a string), empty messages, or a last message that is not from the user. Never add sampling parameters. The tests check the exact shape.
2. **`extract_text`.** Join the text of all blocks of type `text`. Ignore thinking and other blocks.
3. **`read_response`.** Branch on `stop_reason` first. `end_turn` and `stop_sequence` give a `Reply`. `max_tokens` and `model_context_window_exceeded` give a `Reply` with `truncated=True`. A refusal raises `RefusalError` with the category. Any other value raises `UnexpectedStopError`. A test makes `content` raise an error, so you must not read it on a refusal.
4. **`send`.** Use `messages.stream()` and `get_final_message()` when `max_tokens` is above `STREAMING_THRESHOLD`. Use `messages.create()` otherwise.
5. **`ask`.** Build a one-message request, send it, raise `TruncatedError` for a truncated reply, and return the text.
6. **`continue_if_truncated`.** Continue with the three-message pattern, and quote only the last 200 characters. Stop after `max_rounds` continuations. Stop at once when no text was written. The last message of every request must be a user message.
7. **`Conversation.send`.** Build the request from the stored history plus the new user message. Store both turns only after a complete reply. Keep the usage of each reply.
8. **`cost_usd`.** Return a `Decimal`. Add the five terms and divide by one million. With `batch=True` multiply the total by `batch_multiplier`.
9. **`estimate_input_cost`.** Call `client.messages.count_tokens` with the model, the messages, and the system prompt when it exists. Return the cost of the input tokens.

Hints:

- The fake client in `tests/fake_client.py` returns scripted responses. It also raises an error for a request that the real API rejects.
- Use `getattr(obj, "name", None)` for fields that can be missing, such as `stop_details`.
- Convert price strings with `Decimal(str(value))`.

## Run the tests

In `project/` or `solution/`:

```
make test
```

The last line shows the result. Expected for `solution/`:

```
51 passed, 0 failed
```

At the start, `project/` shows `6 passed, 45 failed`.
The exit code is not 0 when a test fails.
Run `make clean` to remove the cache folders.

### Run against the real API (optional)

The file `live_demo.py` runs the solution with the real SDK. It costs a small amount of money.
Run `pip install anthropic`, then `ant auth login`, then `python3 live_demo.py`.
The option `--dry-run` prints the request and does not call the API. The tests never import this file.

## Common mistakes

- Reading `response.content[0].text` without a check. The first block can be a `thinking` block.
- Reading `content` before `stop_reason`. A refusal or a truncation then looks like a normal answer.
- Sending `temperature`, `top_p`, `top_k`, or a `thinking` setting that turns thinking off. These return a 400 error.
- Ending the message list with an `assistant` message, or using floats for money.
- Writing a retry loop around the SDK, or matching the text of an error message.

## Going further

1. Add `with_raw_response` to your client wrapper and log the `request-id` header with every failure.
2. Add a cost report that groups the usage of a conversation by cache lifetime.
3. Add a `stream_text(client, prompt)` function that yields text as it arrives, and test it with the fake stream.
4. Write a test for the 429 spend limit: the fake raises an error with `error_code` set, and your code stops without a retry.

## Verification status

- `make test` in `solution/`: `51 passed, 0 failed` (Python 3.13.5 on the host).
- `make test` in `project/`: `6 passed, 45 failed` (it builds; tests fail as designed).
- The test folders of `project/` and `solution/` are identical (`diff -r` shows no difference).
- The tests of `solution/` also pass on Python 3.15.3 in a container: `51 passed, 0 failed`.
- `live_demo.py --dry-run` prints a correct request. It was run with a stub for the `anthropic` module on Python 3.13.5.
- NOT RUN: `live_demo.py` against the real API (needs API credentials and spends money).
- NOT RUN: installation of the `anthropic` package and a check of its method signatures (the `pip install` step in the container failed because of a certificate problem in the network of the test machine).
- The request and response shapes come from the Claude API reference files and the official pages in Sources. They were not tested against the live API.

## Sources

- https://platform.claude.com/docs/en/api/messages/create.md — request fields, response fields, `usage` (reference notes; page not re-read on 2026-12-16)
- https://platform.claude.com/docs/en/about-claude/models/overview.md — model id `claude-opus-5-5`, 1M context, 128K output, default effort `medium` (checked 2026-12-16)
- https://platform.claude.com/docs/en/build-with-claude/handling-stop-reasons.md — the stop reasons and the recommended handling, including `refusal` and `model_context_window_exceeded` (checked 2026-12-16)
- https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-5.md — effort calibration, thinking counts toward `max_tokens`, safeguard refusals, `reasoning_extraction` (checked 2026-12-16)
- https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices.md — prefill is not supported; move the continuation to the user message (checked 2026-12-16)
- https://platform.claude.com/docs/en/about-claude/pricing.md — Opus 5.5 prices, cache multipliers, 50 percent batch discount (checked 2026-12-16)
- https://platform.claude.com/docs/en/build-with-claude/context-windows.md — the context window includes thinking and output; "prompt is too long" is a 400 error (checked 2026-12-16)
- https://platform.claude.com/docs/en/build-with-claude/streaming.md — streaming helpers (reference notes: `messages.stream()`, `text_stream`, `get_final_message()`; page not re-read)
- https://platform.claude.com/docs/en/build-with-claude/token-counting.md — the token counting endpoint is model specific (reference notes; page not re-read)
- https://platform.claude.com/docs/en/api/errors.md — status codes, error types, retry guidance (reference notes; page not re-read)
- https://platform.claude.com/docs/en/build-with-claude/thinking.md and https://platform.claude.com/docs/en/build-with-claude/effort.md — adaptive thinking cannot be disabled on Opus 5.5; effort values (reference notes; pages not re-read)

Content without a source is the author's own design.
