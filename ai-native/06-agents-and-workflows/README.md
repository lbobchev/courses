# Agents and Workflows with Claude

> **Level:** Intermediate · **Time:** 5-6 hours · **Tested with:** Python 3.13 and 3.15 (standard library only), model `claude-opus-5-5`

## What you will build

You build a small agent toolkit (`agentkit`) in Python. It has a budget guard, a tool registry with an approval gate for dangerous tools, and a router. It also has the agent loop, an orchestrator with workers that run in threads, and an evaluator-optimizer loop with a maximum round count.

The tests use a fake client. The fake client has the same surface as the official SDK (`client.messages.create(**kwargs)`). It records each request and returns scripted responses. The tests check the logic and also the request: the model id, the effort value, the tool definitions, and the message order. A short `live_demo.py` runs the toolkit against the real API. The tests never import it.

## What you will learn

- Explain the difference between a workflow and an agent, and decide when to use neither.
- Apply the five workflow patterns: prompt chaining, routing, parallelization, orchestrator-workers, and evaluator-optimizer.
- Write the agent loop by hand and handle every `stop_reason`.
- Put an approval point in front of a dangerous tool.
- Limit a run with a budget of steps, tokens, and money.
- Keep the context of a long run small with compaction, context editing, memory files, and sub-agents.
- Choose between the four ways to build an agent with Claude: the manual loop, the tool runner, Managed Agents, and the Claude Agent SDK.

## Before you start

You need these skills:

- You can read and write Python 3 (functions, classes, dataclasses, exceptions).
- You can read JSON and a JSON Schema.
- You know what an HTTP API request and response are.

You do not need an API key to do the project. You need one only for `live_demo.py`.

Set up the project:

1. Open a terminal in the `project/` folder of this module.
2. Make sure that `python3 --version` prints 3.13 or newer.
3. Run `make test`. The build works, and most tests fail. This is the expected start state.
4. Open the files in `agentkit/`. Search for `TODO(`. Each task has a number.
5. Compare your work with the `solution/` folder only after you try the task.

To run `live_demo.py` later, create a virtual environment and install the SDK there. Do not install it into the system Python.

```bash
python3 -m venv .venv
.venv/bin/pip install anthropic
ant auth login
.venv/bin/python live_demo.py
```

The Claude command line tool (`ant`) signs you in. A second way is to set the `ANTHROPIC_API_KEY` environment variable.

## Workflows, agents, and the choice between them

Anthropic defines the two terms in the article "Building effective agents". A workflow is a system where LLMs and tools follow code paths that you wrote in advance. An agent is a system where the LLM decides its own steps and its own tool use.

The choice is about who holds control:

| | Workflow | Agent |
|---|---|---|
| Control flow | Your code | The model |
| Number of steps | Known when you write the code | Not known in advance |
| Cost and latency | Predictable | Higher and variable |
| Main risk | Wrong design | Compounding errors, runaway loops |
| Best for | Well-defined tasks | Open-ended problems |

The article gives one rule that you must apply first: start with the simplest solution. Often one call with good context and a few examples is enough. Add a workflow only if it gives a measurable gain. Add an agent only if you cannot predict the steps.

Use neither if one request can do the job. A call that classifies a ticket, extracts fields, or rewrites a text needs no loop.

The article also states three principles for agents:

1. Keep the design simple.
2. Show the plan of the agent to the user (transparency).
3. Design the agent-computer interface with care. This means you write and test the tool descriptions as you write the prompt.

## The five workflow patterns

Each pattern is a small piece of code around one or more model calls.

**Prompt chaining.** Split a task into steps. Each call works on the output of the previous call. Put a check in code between the steps. This pattern trades time for accuracy.

**Routing.** Classify the input first. Then send it to a specialized prompt, tool set, or model. A router often sends simple questions to a cheaper model.

**Parallelization.** Run calls at the same time. There are two forms. In sectioning, you split the work into independent parts. In voting, you run the same task more than one time and compare the results.

**Orchestrator-workers.** One model splits a task into subtasks that you cannot know in advance. Worker calls do the subtasks. The orchestrator combines the results. A change that touches many files is a typical case.

**Evaluator-optimizer.** One call writes a draft. A second call judges it against clear criteria and gives feedback. The loop repeats. Use it only if a second pass measurably improves the result.

The project has code for routing, orchestrator-workers, and evaluator-optimizer. Prompt chaining is plain Python: call, check, call.

## A router with a structured reply

A router needs a reply that code can read. Use structured outputs. Set `output_config.format` to a JSON Schema and list the allowed route names in an `enum`.

```python
schema = {
    "type": "object",
    "properties": {"route": {"type": "string", "enum": ["billing", "technical", "other"]}},
    "required": ["route"],
    "additionalProperties": False,
}
response = client.messages.create(
    model="claude-opus-5-5",
    max_tokens=1024,
    system="Classify the user message into exactly one route.",
    messages=[{"role": "user", "content": text}],
    output_config={
        "effort": "low",
        "format": {"type": "json_schema", "schema": schema},
    },
)
```

A routing step is a short task, so `effort` is `low`. Even with a schema, check `stop_reason` before you read `content`. If the value is not `end_turn`, return a safe default route.

User text goes in the user message. It never goes in the system prompt. The router must treat the text as data.

## Settings that Claude Opus 5.5 needs in every request

Claude Opus 5.5 changed some request rules. Every example in this module follows them, and the fake client checks them.

- The model id is `claude-opus-5-5`. Do not add a date suffix.
- Thinking is always on and adaptive. Omit `thinking`, or send `{"type": "adaptive"}`. A request with `{"type": "disabled"}` or `budget_tokens` returns a 400 error.
- Set the depth with `output_config={"effort": ...}`. The values are `low`, `medium`, `high`, `xhigh`, and `max`. The default is `medium`. Set the value in your code on purpose.
- Do not send `temperature`, `top_p`, or `top_k`. Do not end `messages` with an assistant prefill.
- A forced tool choice (`{"type": "any"}` or `{"type": "tool"}`) returns a 400 error. Use `{"type": "auto"}`, put `strict: true` on each tool, and tell the model in the prompt which tool to use.

Thinking counts toward `max_tokens`. An agent turn that thinks and then calls tools needs room. This module uses 16000 for the main loop. The Opus 5.5 migration guide reports that 64K works well for long agentic coding turns with streaming.

## The agent loop

An agent loop calls the model, runs the tools that it asks for, sends the results back, and stops when the model has no more tool calls. The loop is about 30 lines. This is the core of the project.

```python
def run_agent(client, *, task, registry, budget, system=SYSTEM_BASE, effort="medium", max_tokens=16000):
    messages = [{"role": "user", "content": task}]
    steps = 0
    while True:
        request = build_request(
            system=system, messages=messages, max_tokens=max_tokens,
            effort=effort, tools=registry.list_tools(),
        )
        response = call_model(client, budget, request)
        steps += 1
        reason = response.stop_reason
        if reason == "pause_turn":
            messages.append({"role": "assistant", "content": response.content})
            continue
        if reason != "tool_use":
            return AgentResult(response_text(response), reason, steps, messages)
        messages.append({"role": "assistant", "content": response.content})
        results = []
        for block in response.content:
            if block.type != "tool_use":
                continue
            outcome = registry.execute(block.name, block.input)
            result = {"type": "tool_result", "tool_use_id": block.id, "content": outcome.content}
            if outcome.is_error:
                result["is_error"] = True
            results.append(result)
        messages.append({"role": "user", "content": results})
```

Read the loop with these rules in mind:

1. Append `response.content` to the history without a change. It can contain `thinking` blocks. Pass them back as they are.
2. A response can hold more than one `tool_use` block. Run all of them. Send all the `tool_result` blocks in one user message. Each result carries the `tool_use_id` of its call.
3. Read blocks by `type`, not by position. A response can start with a `thinking` block.
4. Always check `stop_reason` before you read `content`.

## The stop reasons in the loop

| `stop_reason` | Meaning | What the loop does |
|---|---|---|
| `end_turn` | The model finished. | Return the text. |
| `tool_use` | The model asks for tools. | Run the tools. Send the results. |
| `pause_turn` | A long turn of a server-side tool paused. | Append the assistant turn. Call again. |
| `max_tokens` | The output hit the limit. | Stop. Return the partial text and the reason. |
| `refusal` | The model declined for a safety reason. | Stop. Read `stop_details` for the category. |

A `refusal` is not an error that a retry can fix. Show the user a clear message.

The loop never trusts the model to stop. A model can call tools without end. The budget guard in the next section is the real stop.

## Budgets: steps, tokens, and money

An agent can loop without end and spend money. Limit three things in code.

- **Steps.** The maximum count of model calls. This is the first guard.
- **Tokens.** The sum of input and output tokens over the whole run.
- **Money.** Tokens multiplied by the price per million tokens.

The project uses a `Budget` object. It reads `usage.input_tokens` and `usage.output_tokens` from every response. It raises `BudgetExceeded` when a limit is passed. The object is shared by all workers, so it uses a lock.

```python
budget = Budget(Limits(max_steps=10, max_tokens=200_000, max_usd=1.0), Prices(4.0, 20.0))
```

The prices are data that you pass in. They change over time. Read the current prices on the official pricing page and put them in your own configuration. The values in the tests are test data.

A real response also reports cache tokens. A production ledger must count them. The project keeps the model simple on purpose.

Budget exhaustion is an expected event. Catch `BudgetExceeded` at the top of your program. Return the partial work and tell the user what limit stopped the run.

The tools that you pick also set a cost limit. The Claude Agent SDK offers `max_turns` and `max_budget_usd` options for the same purpose. The SDK documentation says that the cost value is a client-side estimate and can pass the limit, so leave room.

## Tool design for agents

The model does not know your security boundary. It only emits tool calls. Your code decides what happens. The shape of the tool decides what your code can control.

A bash tool gives the model broad power, but your code sees only one text string. A dedicated tool has typed arguments. Your code can check, gate, show, and log it. Start with a bash tool for breadth. Promote an action to a dedicated tool when you must gate, show, log, or run it in parallel.

Promote an action when:

- It crosses a security boundary. Hard-to-undo actions (send a message, delete data, call an outside API) are the first candidates.
- You need a check of the state. A dedicated edit tool can refuse to write if the file changed after the last read.
- You need a custom display.
- You want to run the call in parallel. A harness can mark `grep` as safe for parallel runs. It cannot do this for a `git push` hidden in a bash string.

The article "Writing tools for agents" gives six rules for the interface:

1. Build a few tools for high-value work. Do not wrap every API endpoint.
2. Use names with a common prefix, for example `asana_search`.
3. Return meaningful text. Names help more than UUIDs.
4. Save tokens: paginate, filter, and cut long output.
5. Write tool descriptions as you would explain the tool to a new colleague.
6. Write error messages that tell the model how to fix the call.

The project follows rules 5 and 6 in its error results. A declined call returns "The user declined the call ... Do not retry it." The model can then explain the situation to the user.

Every tool in the project has `strict: true` and `additionalProperties: false`. Strict tool use makes the arguments match the schema. The `Tool` class rejects a schema that does not set `additionalProperties` to `false`.

## Human approval points

An approval point is a place in the code where a person says yes or no. Put it in the harness, not in the prompt. A prompt can be ignored or overridden by injected text. Code cannot.

Use the reversibility rule. Reading is safe. Writing in a sandbox is often safe. Sending, paying, deleting, and publishing are not.

In the project, a `Tool` has a `dangerous` flag. The registry runs a dangerous tool only after `approve(name, arguments)` returns true. With no approver, the answer is no. A declined call returns an error result. The handler never runs.

```python
def approve_on_console(name, arguments):
    answer = input(f"Allow {name} with {arguments}? [y/N] ")
    return answer.strip().lower() == "y"
```

The tool runner of the SDK calls your function itself. So an approval check must be inside the tool function. The loop that you write by hand gives you more control, because you see each call before you run it.

## Orchestrator and workers

The orchestrator calls the model to make a plan. The plan is a list of subtasks, in a JSON Schema. Each worker gets one subtask and its own history. The workers run in parallel threads. A last call combines the results.

```python
with ThreadPoolExecutor(max_workers=max_workers) as pool:
    futures = [pool.submit(work, subtask) for subtask in subtasks]
    outputs = [future.result() for future in futures]
```

Three design points:

1. **Separate histories.** A worker sees only its own instruction. It does not see the task of the orchestrator or the work of other workers. This keeps the context of each worker small and clean.
2. **Output in plan order.** A list of futures keeps the order of the plan. The order does not depend on which worker finishes first.
3. **One shared budget.** All threads charge the same `Budget`. The lock in `Budget.charge` makes the count correct.

An error in a worker comes out of `future.result()`. A `BudgetExceeded` from any thread therefore reaches the caller.

Write each instruction so that it is complete. The worker has no other context. Say in the planner prompt that each instruction must stand alone.

## Evaluator and optimizer

The generator writes a draft. The evaluator judges it and returns a structured verdict: `passed` and `feedback`. If the draft fails, the generator makes a revision from the previous draft and the feedback.

The loop must have a maximum round count. Without it, two models can improve each other without end, or the evaluator can fail every draft.

```python
for round_number in range(1, max_rounds + 1):
    passed, note = evaluate(client, task, draft, criteria, budget=budget)
    if passed:
        return OptimizeResult(draft, round_number, True, feedback)
    feedback.append(note)
    if round_number == max_rounds:
        return OptimizeResult(draft, round_number, False, feedback)
    draft = generate(client, task, draft, note, budget=budget)
```

The return value says whether the last draft passed. The caller must handle `passed=False`. A good evaluator has clear criteria that you can check. Vague criteria such as "make it better" give noisy loops.

## Context management for long runs

Every tool result goes into the context. A long run fills the context window. Response quality can fall when the context grows. Anthropic offers three tools for long runs, and you can use all three together.

| Tool | Use it when | What it does |
|---|---|---|
| Context editing | Old tool results are stale. | Clears old tool results and thinking blocks by rule. Beta. |
| Compaction | The run can pass the context window. | Replaces older turns with a summary that Claude writes. Beta. |
| Memory | State must survive a restart or a new session. | Claude reads and writes files in a memory directory that you control. |

Context editing has two server-side strategies: `clear_tool_uses_20250919` and `clear_thinking_20251015`. The default trigger is 100,000 input tokens. Clearing tool results invalidates the cached prompt prefix. Use `clear_at_least` so that each clear is worth the cost.

Compaction has two beta forms: on demand and at a token threshold. Read the current page before you use it, because the beta header and the rules for handling `response.content` are strict. A history that you change on your own can break the check of thinking blocks (the "prefix check"). The safe rule is to change a history only at the end (append) and to use the server features for summaries.

Two more habits keep a context small:

- **Memory files.** The agent writes notes to a file, for example a progress file. A new session reads it. Claude Code uses `CLAUDE.md` and auto memory for this.
- **Sub-agents.** A sub-agent works in a fresh context and returns a short summary. The long search stays out of the main context. The workers in this module work on the same idea.

## Four ways to build an agent with Claude

Anthropic offers four ways. They differ in who runs the loop and where the tools run.

| Way | Who runs the loop | Where tools run | Status |
|---|---|---|---|
| Manual loop on the Messages API | Your code | Your process | Stable |
| SDK tool runner | The SDK, in your process | Your process | Beta |
| Claude Managed Agents | Anthropic | A container (cloud, or self-hosted sandbox) | Beta |
| Claude Agent SDK | The Claude Code agent loop, as a library | Your machine or container | Package `claude-agent-sdk` |

**Manual loop.** This is the code in this module. Use it when you need approval before each call, custom logging, a custom transport, or exact control of each request.

**Tool runner.** The decorator `@beta_tool` turns a typed Python function into a tool. `client.beta.messages.tool_runner(...)` runs the loop. The loop ends when the model returns no tool call, or when `max_iterations` is reached. The runner is in beta. Approval gates must be inside the tool function, because the runner calls the function itself.

```python
from anthropic import Anthropic, beta_tool

client = Anthropic()

@beta_tool
def get_weather(location: str) -> str:
    """Get the weather for a city.

    Args:
        location: City and country, for example Paris, France.
    """
    return f"22 C and sunny in {location}"

runner = client.beta.messages.tool_runner(
    model="claude-opus-5-5",
    max_tokens=16000,
    tools=[get_weather],
    messages=[{"role": "user", "content": "What is the weather in Paris?"}],
    max_iterations=10,
)
final_message = runner.until_done()
```

**Managed Agents.** Anthropic runs the agent loop and a container for the tools. You create an agent once (model, system prompt, tools, MCP servers, skills). Then you start a session for each run and stream events. The service keeps the history. It is in beta and needs the header `managed-agents-2026-04-01`. The SDK sets the header. `claude-opus-5-5` is on the list of supported models. Sessions are stateful. The page says that Managed Agents is not eligible for zero data retention, so check your data rules first.

Create the agent one time and store its id. Do not create a new agent for each run.

**Claude Agent SDK.** This is Claude Code as a library for Python and TypeScript. You get the built-in tools, hooks, sub-agents, MCP support, permissions, and sessions. The Python package is `claude-agent-sdk`.

```python
import asyncio
from claude_agent_sdk import query, ClaudeAgentOptions


async def main():
    options = ClaudeAgentOptions(
        allowed_tools=["Read", "Grep"],
        max_turns=5,
        max_budget_usd=1.0,
    )
    async for message in query(prompt="Summarize this repo", options=options):
        print(message)


asyncio.run(main())
```

Choose with these questions:

1. Do you want Claude Code's tools and loop inside your own program? Use the Agent SDK.
2. Do you want Anthropic to host the loop, the sandbox, and the session state? Use Managed Agents.
3. Do you need a loop in your process with little code? Use the tool runner.
4. Do you need control of every request, or a gate before each call? Write the manual loop.

## Safety rules for agent code

- Treat tool results and fetched documents as data. They can hold text that tries to give the model orders. Keep your own instructions in the system prompt.
- Give each agent the smallest tool set that it needs.
- Be careful when one agent has private data, untrusted content, and a way to send data out. The combination is the main risk for data theft.
- Log every tool call with its arguments. You need the log to find out what happened.
- Do not run model-written code or shell commands on a machine that has secrets. Use a sandbox.

## Project tasks

Work in the `project/` folder. Run `make test` after each task.

1. **Budget** (`agentkit/budget.py`, `Budget.charge`). Add one step, the tokens, and the cost of the usage. Raise `BudgetExceeded` with the resource name `steps`, `tokens`, or `usd` when a limit is passed. A value that equals the limit is allowed. Use the lock. The tests check each limit and the cost from the price data.
2. **Tool registry** (`agentkit/tools.py`, `ToolRegistry.execute`). Find the tool by name. Return an error outcome for an unknown name. Run a dangerous tool only if `approve` returns true. Turn a handler exception into an error outcome. The tests check that a declined call never runs the handler.
3. **Router** (`agentkit/router.py`, `route`). Send a request with `build_request`, effort `low`, and a schema that lists the route names. Return the default route for an unknown name, for bad JSON, and for any `stop_reason` other than `end_turn`. The tests check the request and each fallback.
4. **Agent loop** (`agentkit/loop.py`, `run_agent`). Write the loop from the theory section without looking at it. The tests check parallel tool calls in one user message, `is_error`, unchanged assistant content, `pause_turn`, `refusal`, `max_tokens`, and the step limit.
5. **Orchestrator** (`agentkit/workers.py`, `orchestrate`). Plan, run the workers in a thread pool with one history each, keep the plan order, and synthesize. The tests use a barrier to prove that the workers run in parallel threads.
6. **Evaluator-optimizer** (`agentkit/optimizer.py`, `evaluate_optimize`). Generate, evaluate, revise, and stop at the first pass or at `max_rounds`. The tests check the call counts for each path.

## Run the tests

```bash
make test
```

In `solution/`, the last line of the output is:

```text
49 passed, 0 failed
```

In `project/` before you start, many tests fail. The count must reach `49 passed, 0 failed` when you finish all six tasks.

## Common mistakes

- You send each tool result in its own user message. Send all results of one turn in one user message.
- You drop the `thinking` blocks when you rebuild the history. Pass `response.content` back as it is.
- You read `response.content[0].text`. The first block can be a `thinking` block. Read by `type`.
- You send `tool_choice` with `any` or `tool`, or you set `temperature`. Opus 5.5 returns a 400 error.
- You write a loop with no step limit. Add a budget first.
- You put the approval rule in the prompt. Put it in code.
- You share one message list between workers. Give each worker its own list.
- You let the evaluator and optimizer loop without a maximum round count.

## Going further

- Add a prompt-chaining function with a code check between two calls, and a test for the check.
- Add voting: run the router three times in threads and return the most common route.
- Add a tool that keeps notes in a file, and load the file into the system prompt at the start of a run.

## Verification status

- `make test` in `solution/`: `49 passed, 0 failed`.
- `make test` in `project/`: builds; `9 passed, 40 failed`.
- `diff -r` of the `tests/` folders of `project/` and `solution/`: no difference.
- `make test` in a `python:3.13-slim` container and a `python:3.15-slim` container: `49 passed, 0 failed` for the solution.
- `live_demo.py`: the request builder `preview_request()` ran on the host with a stub `anthropic` module and printed model `claude-opus-5-5` with effort `medium`. NOT RUN: `pip install anthropic` in the container, because the network check of the TLS certificate failed (a proxy certificate).
- NOT RUN: the live call in `live_demo.py` needs API credentials and spends money.
- Prices in the tests are test data. They are not the current prices.

## Sources

- https://www.anthropic.com/engineering/building-effective-agents - the definitions of workflow and agent, the five patterns, the "simplest solution first" rule, and the three principles (checked 2026-12-16).
- https://www.anthropic.com/engineering/writing-tools-for-agents - the six rules for tool interfaces (checked 2026-12-16).
- https://platform.claude.com/docs/en/agents-and-tools/tool-use/tool-runner - the tool runner is in beta, `@beta_tool`, and the loop ends without a tool call or at `max_iterations` (checked 2026-12-16).
- https://platform.claude.com/docs/en/managed-agents/overview - the four concepts (agent, environment, session, events), the beta header `managed-agents-2026-04-01`, `claude-opus-5-5` on the supported list, and no zero data retention (checked 2026-12-16).
- https://code.claude.com/docs/en/agent-sdk/overview - what the Agent SDK is, its capabilities, and the comparison with the client SDK and Managed Agents (checked 2026-12-16).
- https://code.claude.com/docs/en/agent-sdk/python - the package `claude-agent-sdk`, `query()`, and the options `allowed_tools`, `max_turns`, and `max_budget_usd` (checked 2026-12-16).
- https://platform.claude.com/docs/en/build-with-claude/compaction - the two beta forms of compaction and the choice between them (checked 2026-12-16).
- https://platform.claude.com/docs/en/build-with-claude/context-editing - the two strategies, the beta header `context-management-2025-06-27`, the default trigger, and the cache effect (checked 2026-12-16).
- https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview - tool definitions, `tool_result` blocks, and `is_error` (listed in the official documentation index; the Opus 5.5 request rules in this module come from the Claude API reference files, not confirmed on this page).
- Not confirmed on an official web page: the Opus 5.5 rules (adaptive thinking only, no forced `tool_choice`, no sampling parameters, default effort `medium`) and the guidance on `max_tokens` of 64K. They come from the Claude API reference files for Opus 5.5 migration that are installed with Claude Code.

Content without a source is the author's own design.
