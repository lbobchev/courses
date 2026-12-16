# Structured Outputs and Tool Use with the Claude API

> **Level:** Intermediate · **Time:** 5-6 hours · **Tested with:** Python 3.13 and 3.15 (standard library only), Claude Opus 5.5 (`claude-opus-5-5`), facts checked on 2026-12-16

## What you will build

You build the code around two features of the Claude API.
The first feature returns data that follows a JSON Schema (structured outputs).
The second feature lets the model ask your program to run a function (tool use).

The project has four parts:

1. A small validator for a subset of JSON Schema.
2. An extraction function with a schema, a stop reason check, validation, and a retry with the error list.
3. Three tools: a calculator, a file reader for a fixture folder, and a clock with an injected time.
4. A tool loop that you write by hand, with a step limit, parallel tool calls, and error results.

The tests use a fake client. They run offline and spend no money.
The fake client also rejects the requests that the real model rejects with a 400 error.

## What you will learn

- Request data in a fixed shape with `output_config.format`, and read the result safely.
- Explain which JSON Schema keywords the API accepts, and which ones you must check in your code.
- Define a tool with a name, a description, and an input schema. Set `strict: true`.
- Write the tool loop by hand, and answer parallel tool calls in one user message.
- Return errors with `is_error` so that the model can recover.
- Design tools that are small, clear, and safe.

## Before you start

You need these skills:

- You can read and write Python 3 (classes, dataclasses, exceptions).
- You know what JSON is and how `json.loads` works.
- You know what an HTTP API is. You do not need to know the Claude API.

Setup:

1. Make sure that `python3 --version` prints 3.13 or newer.
2. Open a terminal in the `project/` folder of this module and run `make test`. All the tests fail at first. This is correct.
3. Edit the files that contain `TODO(n)`. Run `make test` again after each task.

The tests need no API key and no network.
The file `live_demo.py` calls the real API and spends money. It is optional.
To run it, install the SDK with `pip install anthropic`, sign in with `ant auth login` (or set `ANTHROPIC_API_KEY`), and run `python3 live_demo.py`.

## Why you want structure

Free text is hard to use in a program.
The model can add a greeting, change a field name, or wrap the JSON in a Markdown fence.
The Claude API has two features that remove this work:

- **JSON outputs.** You send a JSON Schema in `output_config.format`. The final text of the response follows the schema.
- **Strict tool use.** You set `strict: true` on a tool. The `input` of each call follows the `input_schema` of the tool.

Both features compile your schema into a grammar that limits the tokens of the model.
A guarantee on the format is not a guarantee on the meaning.
The model can return valid JSON with a wrong value, so check the values that matter.

## JSON outputs with `output_config.format`

A request for JSON outputs looks like this:

```python
response = client.messages.create(
    model="claude-opus-5-5",
    max_tokens=16000,
    output_config={
        "effort": "medium",
        "format": {
            "type": "json_schema",
            "schema": {
                "type": "object",
                "properties": {"name": {"type": "string"}, "demo_requested": {"type": "boolean"}},
                "required": ["name", "demo_requested"],
                "additionalProperties": False,
            },
        },
    },
    messages=[{"role": "user", "content": "Extract: John Smith wants a demo."}],
)
```

Note these points:

- `output_config` holds two settings here. `effort` sets how deep the model thinks. `format` sets the shape of the answer.
- Claude Opus 5.5 always thinks. Do not send `thinking` with `{"type": "disabled"}`. The API returns a 400 error.
- Do not send `temperature`, `top_p`, or `top_k`. This model does not accept them.
- Do not use an assistant prefill to start the JSON. This model does not accept a prefill. Structured outputs also do not work with a prefill.
- The older parameter `output_format` is deprecated. Use `output_config.format`.

Read the result by block type, not by position.
A response can start with a `thinking` block.

```python
if response.stop_reason in ("refusal", "max_tokens"):
    raise RuntimeError(response.stop_reason)
text = next(block.text for block in response.content if block.type == "text")
data = json.loads(text)
```

Always check `stop_reason` first.
Two stop reasons break the guarantee:

- `refusal`: the model declined for safety reasons. The status code is 200. The text may not match your schema.
- `max_tokens`: the output stopped early. The JSON is probably cut in the middle.

**The parse helper.** The Python SDK can build the schema from a Pydantic class and validate the result.
Call `client.messages.parse(..., output_format=Contact)` and read `response.parsed_output`.
This helper needs the `pydantic` package.
The project in this module uses only the standard library and does the same work by hand.

## What the schema may contain

The API supports a subset of JSON Schema.
Use this table when you design a schema.

| Supported | Not supported (400 error) |
|---|---|
| `object`, `array`, `string`, `integer`, `number`, `boolean`, `null` | recursive schemas |
| `enum` and `const` (simple values) | `oneOf` (use `anyOf`) and `not` |
| `anyOf`, `allOf` (with limits) | external `$ref` |
| `$ref`, `$defs`, `definitions` | `minimum`, `maximum`, `multipleOf` |
| `required` | `minLength`, `maxLength` |
| `additionalProperties: false` (required on every object) | `minItems` other than 0 or 1 |
| String formats: `date-time`, `time`, `date`, `duration`, `email`, `hostname`, `uri`, `ipv4`, `ipv6`, `uuid` | `additionalProperties` set to a value other than `false` |

The SDK helpers hide this gap.
They remove the unsupported keywords from the schema that they send.
They add the removed limits to the field descriptions.
They check the original limits again on the client.
Task 2 asks you to write the same transformation.

Other rules that affect your design:

- **Fixed keys only.** The model can return only the keys that you list. For a map with unknown keys, use an array of `{"key": ..., "value": ...}` objects.
- **Enum case.** The model can change the capital letters of an enum value (for example, `Topic 3` instead of `topic 3`). Compare enum values without case. Do not use values that differ only in case.
- **First request.** A new schema needs a compile step. The compiled grammar stays in a cache for 24 hours after the last use. A changed schema structure clears the cache.
- **Extra tokens.** The API adds a short system text that explains the format. It costs input tokens. A change of `output_config.format` also invalidates the prompt cache for the conversation.
- **Reasoning fields.** Do not add a property that asks for the model's step-by-step reasoning. This can cause a refusal with the category `reasoning_extraction`. Ask for a short explanation instead.

**Complexity limits.** The API limits the size of the compiled grammar. These limits apply to the sum over all strict schemas in one request:

| Limit | Value |
|---|---|
| Tools with `strict: true` | 20 |
| Optional parameters (not in `required`) | 24 |
| Parameters with union types (`anyOf` or a type list) | 16 |

A schema that is too complex returns a 400 error ("Schema is too complex for compilation").
Mark only the important tools as strict, make more parameters required, and flatten nested objects.

**Features that do not combine:**

- Citations and `output_config.format` in one request return a 400 error.
- Structured outputs work with streaming, batches, and token counting.
- You can use `output_config.format` and `strict: true` in one request. Check `stop_reason` and the block types, because the model may call a tool or return JSON.

## Validate on your side too

Two reasons to validate again in your code:

1. The API cannot enforce `minimum`, `maxLength`, and similar keywords. Your code must.
2. The stop reason can be `refusal` or `max_tokens`. The text then may not be valid.

The project validator returns a list of errors.
Each error has a path (`$.items[0].quantity`) and a short message.
The same strings go back to the model in a retry, so write them for a reader who does not see your code.

Python has a trap: `True` is an instance of `int`.
Your integer check must exclude booleans.

**Retry with the errors.** When the data is not valid, ask once more.
Send the bad answer as an assistant message and the error list as a user message.
Do not retry without a limit. After the last try, raise an error that holds the list of problems.

## Tool definitions

A tool has three fields: a name, a description, and an input schema.

```python
tool = {
    "name": "get_time",
    "description": "Get the current date and time at a UTC offset. Call this when the user asks for the time.",
    "strict": True,
    "input_schema": {
        "type": "object",
        "properties": {
            "offset_hours": {"type": "integer", "description": "Hours from UTC. Use 0 for UTC."},
        },
        "required": ["offset_hours"],
        "additionalProperties": False,
    },
}
```

The description is the most important field.
The model reads it to decide when to call the tool.
Write what the tool does, and also when to call it.
Recent Opus models call tools with more care than older models, so a trigger condition in the description helps.

Rules for a good definition:

- Use a clear name that has a verb: `search_orders`, not `orders`.
- Describe each property. Use clear names (`user_id`, not `user`). Use `enum` for a fixed set of values.
- Set `strict: true` and `additionalProperties: false`. Then each call has the right keys and types.
- Keep the tool set small. Many similar tools confuse the model.

What a schema cannot say, your code must check.
The clock tool in the project takes `offset_hours` as an integer.
The schema cannot limit the range for a strict tool, so the function checks that the value is from -12 to 14.

## Tool choice on Claude Opus 5.5

`tool_choice` has four values:
`{"type": "auto"}` (the model decides; the default), `{"type": "none"}` (no tool calls),
`{"type": "any"}` (the model must call a tool), and `{"type": "tool", "name": "..."}` (the model must call this tool).
The values `any` and `tool` return a 400 error on Claude Opus 5.5.

A forced tool call is not available on this model.
Use these methods instead:

- For JSON, use `output_config.format`. Do not use a tool as a trick for JSON.
- To steer the model to a tool, write it in the prompt ("Use the `get_time` tool") and set `strict: true`.
- Check that the response has a `tool_use` block. If it has none, send the request again with a clearer instruction.

`disable_parallel_tool_use: true` still works with `auto`. It then means at most one call.

## The tool loop by hand

A tool call is a conversation of several turns.
Your program runs the tool. The model never runs it.

1. Send the user message and the tool definitions.
2. The response has `stop_reason: "tool_use"` and one or more `tool_use` blocks. Each block has an `id`, a `name`, and an `input`.
3. Run each tool with the `input`.
4. Add the assistant turn to `messages`. Use the full `response.content`. Do not drop the `thinking` blocks.
5. Add one user message. It holds one `tool_result` block for each `tool_use` block. Copy the `id` into `tool_use_id`.
6. Send the request again with the same `tools`.
7. Stop when `stop_reason` is `end_turn`.

```python
messages = [{"role": "user", "content": prompt}]
for step in range(1, max_steps + 1):
    response = client.messages.create(
        model="claude-opus-5-5",
        max_tokens=16000,
        output_config={"effort": "medium"},
        tools=registry.definitions(),
        tool_choice={"type": "auto"},
        messages=messages,
    )
    if response.stop_reason == "end_turn":
        return final_text(response)
    messages.append({"role": "assistant", "content": response.content})
    if response.stop_reason == "tool_use":
        results = [
            tool_result_block(b.id, registry.execute(b.name, b.input))
            for b in response.content
            if b.type == "tool_use"
        ]
        messages.append({"role": "user", "content": results})
raise StepLimitError(...)
```

Handle each stop reason:

- `end_turn`: return the text.
- `tool_use`: run the tools and continue.
- `pause_turn`: a server tool turn stopped early. Append the assistant turn and send the request again. Add no extra user message.
- `max_tokens`: raise an error. A `tool_use` block can be cut in the middle, so never run it.
- `refusal`: raise an error. Never run the tools of this turn.

Always set a step limit.
A model can call tools in a cycle, and each cycle costs money.
In the project, one API call is one step.

Thinking counts toward `max_tokens`, so a small limit can cut the answer.
A value of 16000 is a good start for a loop without streaming.

## Parallel tool calls

The model can ask for several tools in one turn.
You can run independent read-only calls at the same time, and calls with side effects one after the other.

The rules for the answer are strict:

- Send **one** user message with **all** the results. Do not send one user message for each result.
- Put each `tool_result` block in the same order as the `tool_use` blocks.
- Put all `tool_result` blocks **before** any text in that message.
- The user message must come directly after the assistant message. Nothing can be between them.
- If you choose not to run a call, still return a `tool_result` for it. Set `is_error: true` and explain why.

A break of these rules gives a 400 error such as "tool_use ids were found without tool_result blocks immediately after".
One message for each result is also a bad pattern. It can reduce the parallel calls of the model later.

## Errors in tool results

A tool can fail.
Do not stop the loop. Tell the model.

```python
{
    "type": "tool_result",
    "tool_use_id": "toolu_01A09q90qw90lq917835lq9",
    "content": "Error: file 'plan.txt' not found. Available files: notes.txt, report.txt",
    "is_error": True,
}
```

The model reads the message and can try again with a better input.
Write error messages for the model:

- Say what went wrong.
- Say what to do next, if you know it (list the valid names, the allowed range, the retry time).
- Do not return a stack trace.

Set `is_error` only for real failures. The project leaves the key out for a good result.
The step limit of the loop limits the retries.

Three kinds of failure need a result: an unknown tool name, an input that does not match the schema, and an exception inside the tool.

## Tool design

Anthropic gives these rules for tools that agents use:

- Build a few tools for the tasks that matter. Do not wrap every endpoint of an API.
- Use a common prefix for related tools (for example `calendar_create`, `calendar_list`).
- Return meaningful text (a name) and not only an internal ID.
- Keep results small. Use pagination, filters, and truncation. Tell the model how to narrow the search.
- Describe a tool like you describe it to a new colleague. Test the tools with real multi-step tasks.

The project applies these rules.
The file reader cuts a long file and adds a notice that says how much text it hid.
The missing-file error lists the files that exist.

**Safe tool code.** A tool runs with the rights of your program.
The input comes from a model, and untrusted text can steer the model.
Check each input like input from the internet.

- The calculator uses the `ast` module and allows only numbers and five operators. It never calls `eval`. It limits the exponent.
- The file reader resolves the real path (`os.path.realpath`) and checks that it stays inside the document folder.
- The clock gets the time as an argument. A test can then fix the time.

Tool results can hold text from outside (web pages, email, files).
Treat this text as data, and keep it inside `tool_result` blocks.
For tools with side effects, ask a person to approve the action first.

## The SDK tool runner

The Python SDK can run the loop for you. This feature is in beta.
You write a function with type hints and a docstring. The decorator `@beta_tool` builds the schema.
Then you call `client.beta.messages.tool_runner(model="claude-opus-5-5", max_tokens=16000, tools=[get_weather], messages=[...])` and iterate over it.

Use the runner when you have no special needs.
It handles the loop, the result format, and parallel calls.
Write the loop by hand when you need approval steps, custom logging, or a request shape that the SDK cannot build.

In the runner, put an approval check inside the tool function.
A `break` in the loop does not cancel a call that is pending.
Call `runner.close()` before you leave the loop early.

## Server tools

Some tools run on Anthropic servers.
You add the definition to `tools` and write no code to run them.

| Tool | Definition | Use |
|---|---|---|
| Web search | `{"type": "web_search_20260318", "name": "web_search"}` | Find current pages |
| Web fetch | `{"type": "web_fetch_20260318", "name": "web_fetch"}` | Read one page |
| Code execution | `{"type": "code_execution_20260120", "name": "code_execution"}` | Run Python in a sandbox |

Two more server features help with many tools or long chains.
**Tool search** lets the model find tools in a large library.
**Programmatic tool calling** lets the model write a script that calls your tools and keeps large results out of the context.

Tool version names change over time. Read the current tool pages before you copy a version string.
A server tool turn can stop with `pause_turn`.
Append the response as an assistant message and send the request again.
Cap the number of resumes.


## Project tasks

Work in `project/`. The task number matches `TODO(n)` in the code.

1. **`schema.validate`.** Return a list of error strings. Support `type` (also a list), `enum`, `const`, `required`, `properties`, `additionalProperties: false`, `items`, `minItems`, `anyOf`, `minLength`, `maxLength`, `minimum`, `maximum`, and `format: date`. Collect all errors. A wrong type stops the other checks for that value. Tests check the exact path strings and the Boolean trap.
2. **`schema.prepare_schema_for_api`.** Return a copy. Remove the unsupported keywords at each depth. Set `additionalProperties` to `false` on each object. Add `Constraints: minimum=1.` to the description. Tests check that the input does not change.
3. **`extract.build_extraction_request`.** Build the request with `output_config` that has `effort` and `format`. Use the prepared schema. Tests check the model id and that no sampling parameter is present.
4. **`extract.extract`.** Send the request. Raise `RefusalError` and `TruncatedError` for those stop reasons. Take the first `text` block. Validate with the original schema. On a problem, retry with the assistant text and the error list. Raise `ExtractionError` at the end.
5. **`tools.calculate`.** Evaluate arithmetic with `ast`. Reject names, calls, and strings. Handle division by zero. Limit the exponent.
6. **`tools.lookup_file`.** Read a file below a root folder. Block `../` and absolute paths. List the files in the error. Truncate long files with a notice.
7. **`tools.ToolRegistry.execute`.** Return a `ToolResult`. Handle an unknown tool, invalid input (use `validate`), and `ToolError`.
8. **`loop.run_tool_loop`.** Write the loop. Answer all tool calls of a turn in one user message. Handle `pause_turn`, `refusal`, and `max_tokens`. Raise `StepLimitError` when the step limit is reached.

The fake client in `tests/fake_client.py` checks each request.
It returns a 400 error for a wrong model id, a sampling parameter, a forced `tool_choice`, a prefill, citations with a format, or a `tool_use` block without a `tool_result`.
Read this file. It is a short list of the rules of the API.

## Run the tests

```bash
cd project   # or solution
make test
```

The last line of the output shows the result.
For `solution/` it is `66 passed, 0 failed`.
For the unchanged `project/` it is `4 passed, 62 failed`.
Run `make clean` to remove the cache folders.

## Common mistakes

- **Forced tool choice.** `any` or `tool` returns a 400 error on Claude Opus 5.5. Use `auto`, `strict: true`, and a clear prompt.
- **One message for each result, or text before a result.** Send all `tool_result` blocks of a turn first, in one user message.
- **Reading `content[0]`.** The first block can be a `thinking` block. Search for the block by `type`.
- **No `stop_reason` check.** A refusal or a cut-off output looks like a normal response.
- **Trusting the schema for values.** The schema fixes the shape. Check ranges and business rules in your code.
- **`minimum` in a strict tool schema.** The API returns a 400 error. Put the rule in the description and in the code.
- **Running a `tool_use` block after `max_tokens`.** The input may be cut. Raise an error.
- **No step limit, or `eval` in a calculator.** Set `max_steps`. Never run model text as code.

## Going further

1. Add a tool that writes a file. Add an approval callback that must return `True` first.
2. Run `live_demo.py` and compare the real response shape with the fake client.

## Verification status

- `make test` in `solution/`: `66 passed, 0 failed` (Python 3.13.5).
- `make test` in `project/`: `4 passed, 62 failed` (the stubs raise `NotImplementedError`).
- The test folders of `project/` and `solution/` are identical (`diff -r` shows no difference).
- `live_demo.py` imports and builds its request in a `python:3.15-slim` container with `anthropic` 2.22.0 (`--dry-run`). The SDK signature of `messages.create` accepts `output_config`, `tool_choice`, and `tools`.
- `make test` in `solution/` on Python 3.15 (`python:3.15-slim`, no network): `66 passed, 0 failed`. In `project/`: `4 passed, 62 failed`.
- Live API call: `NOT RUN: needs API credentials and spends money`.
- The `@beta_tool` runner and the server tool definitions are taken from the reference documentation. They are not run here.

## Sources

- https://platform.claude.com/docs/en/build-with-claude/structured-outputs - `output_config.format`, schema limits, complexity limits, enum case, refusal and `max_tokens` behavior, incompatibility with citations and prefill, 24-hour grammar cache (checked 2026-12-16)
- https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls - result format, order of blocks, `is_error`, error message advice (checked 2026-12-16)
- https://platform.claude.com/docs/en/agents-and-tools/tool-use/parallel-tool-use - one user message for all results, a result for every call, disable parallel use (checked 2026-12-16)
- https://www.anthropic.com/engineering/writing-tools-for-agents - tool design principles (checked 2026-12-16)
- https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview - tool use overview, server tools, `pause_turn` (listed in the official documentation index; the page body was not read) (checked 2026-12-16)
- Claude API reference files of the `claude-api` skill (version 2.1.348): the Opus 5.5 facts (no forced `tool_choice`, no sampling parameters, always-on thinking, default effort `medium`), the tool runner, the server tool versions, strict tool use (checked 2026-12-16)

Content without a source is the author's own design.
