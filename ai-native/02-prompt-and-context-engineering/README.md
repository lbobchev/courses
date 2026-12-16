# Prompt and Context Engineering for Current Models

> **Level:** Intermediate · **Time:** 4-5 hours · **Tested with:** Python 3.13 and 3.15 (standard library only); guidance checked for Claude Opus 5.5 (`claude-opus-5-5`) on 2026-12-16

## What you will build

You will build three small tools that a team needs when prompts become part of a product:

- A prompt template library. It has named variables, clear errors for missing variables, and XML document blocks with escaping.
- A context packer. It fits ranked documents into a token budget and uses a token counter that you can replace.
- A prompt registry. It stores each prompt with a version number and a hash, and it detects a prompt that someone changed by hand.

The tests run offline. The only call to a model is a token count, and the tests use a fake client for it.

## What you will learn

- Write clear and direct instructions, with context and motivation.
- Use examples and XML tags to remove ambiguity.
- Place long documents first and the question last.
- Control the output format without an assistant prefill.
- Treat prompts as versioned code, with a hash for each version.
- Explain context engineering: the context window as a budget, and what to load and when.
- Use compaction, notes, memory, and sub-agents to manage a long task.
- Remove the prompt anti-patterns that harm current models.

## Before you start

You need these skills:

1. You can write a Python 3 program with classes, dataclasses, and `re`.
2. You know what a prompt, a system prompt, and a token are.
3. You can run `make` in a terminal.

Setup:

1. Open a terminal in the folder `project/` of this module.
2. Make sure that `python3 --version` shows 3.13 or newer.
3. Run `make test`. All tests fail at the start except three. This is correct.
4. Work through the tasks until `make test` shows `46 passed, 0 failed`.

The module needs no key, no network, and no SDK.
The folder `solution/` has the complete code. Use it only after you try a task.

## Prompt engineering and where it starts

Prompt engineering is useful when you can say what "good" means and when you can test it.
Anthropic's documentation states three conditions before you start:

1. You have a clear definition of the success criteria.
2. You have a way to test against the criteria.
3. You have a first draft of a prompt.

Without the first two, you cannot tell whether a change helped.
Not every failure is a prompt problem. Sometimes a different model or a different effort level fixes the problem at lower cost.

Anthropic keeps one living reference for the techniques ("Prompting best practices") and one page for each model.
Model-specific advice was measured on that model. Test it on your own data before you copy it to another model.

## Clear and direct instructions

Claude follows clear and explicit instructions well.
Think of the model as a very capable new employee who does not know your norms and workflows.
The more precisely you describe the task, the better the result.

A test that works: show the prompt to a colleague who does not know the task, and ask them to do it.
If the colleague is confused, the model will be confused too.

Use these rules:

- State the output format and the constraints.
- Use a numbered list when the order or the completeness of the steps matters.
- If you want more than the minimum, say so. The model does not guess that you want a full-featured result.

A weak prompt and a better one:

```text
Create an analytics dashboard
```

```text
Create an analytics dashboard. Include as many relevant features and interactions as possible. Go beyond the basics to create a fully-featured implementation.
```

## Context and motivation

A reason helps the model more than a bare rule.
When the model knows why a rule exists, it can apply the rule to cases that you did not list.

```text
NEVER use ellipses
```

```text
Your response will be read aloud by a text-to-speech engine, so never use ellipses since the text-to-speech engine will not know how to pronounce them.
```

Add this information to a prompt:

- Who reads the output, and what they do with it.
- The goal behind the task.
- The facts about the situation that the model cannot see.

## Examples

Examples are one of the most reliable ways to control the format, the tone, and the structure of an output.
Anthropic suggests three to five examples.
Make the examples:

- **Relevant.** They look like your real inputs.
- **Diverse.** They cover edge cases, so that the model does not copy an accidental pattern.
- **Structured.** They are inside `<example>` tags, and several examples are inside `<examples>`, so that the model does not mix them with instructions.

```xml
<examples>
<example>
<input>The package arrived two weeks late.</input>
<output>{"category": "shipping", "sentiment": "negative"}</output>
</example>
<example>
<input>Great product, works as described.</input>
<output>{"category": "product", "sentiment": "positive"}</output>
</example>
</examples>
```


## Structure with XML tags

XML tags help the model to separate instructions, context, examples, and variable input.
This reduces misunderstanding when a prompt mixes many kinds of text.

Rules:

- Use the same tag names in all your prompts. Use names that describe the content, for example `<instructions>`, `<context>`, and `<input>`.
- Nest tags when the content has a hierarchy: documents inside `<documents>`, and each one in `<document index="n">`.
- The tags are only a convention. The model has no special parser for them. They work because the model sees a clear boundary.

Because the tags are plain text, an attacker can write them too.
If a document contains the text `</document_content>`, it can end your block early and add its own instructions after it.
Escape the characters `&`, `<`, and `>` in all untrusted text before you put it in a block.
The model reads the escaped text without trouble.

## Roles

A role in the system prompt focuses the tone and the behavior of the model. One sentence is enough:

```python
system = "You are a senior code reviewer for a payment service. Report only defects that can cause wrong results."
```

A role is not a replacement for instructions. Combine the role with a clear task, the rules, and the output format.

## Long documents first, question last

When the input is long (about 20,000 tokens or more), the order of the parts matters.

1. Put the long documents at the top of the prompt, above the instructions, the examples, and the question.
2. Put the question at the end. Anthropic reports that a question at the end can improve the quality by up to 30 percent in its tests, mostly for complex inputs with many documents.
3. Wrap each document in `<document>` tags with the subtags `<source>` and `<document_content>`.

The layout that this module builds:

```xml
<documents>
<document index="1">
<source>annual_report_2023.pdf</source>
<document_content>
...text of the report...
</document_content>
</document>
<document index="2">
<source>competitor_analysis_q2.xlsx</source>
<document_content>
...text of the analysis...
</document_content>
</document>
</documents>

<instructions>
Quote the sentences that support each claim before you answer.
</instructions>

<question>
Which company grew faster in the second quarter?
</question>
```

Asking the model to quote the relevant parts first helps it to ignore the noise in a long text.
It also gives you a way to check the answer against the source.

## Control the output format

Four techniques work well.

1. **Say what to do, not what to avoid.** Write "Your response should be composed of smoothly flowing prose paragraphs." Do not write "Do not use markdown."
2. **Use XML format indicators.** Ask for the answer inside a tag, for example `<analysis>`, and read the text between the tags in your code.
3. **Match the style of the prompt to the style of the output.** A prompt that has no markdown gets less markdown in the answer.
4. **Give detailed formatting rules** when the first three are not enough.

### No prefill

Older code forced a format with a prefill: a partial assistant message such as `{` at the end of the message list.
Claude Opus 5.5 returns a 400 error for a prefill. Use these replacements:

| Old use of a prefill | Replacement |
| --- | --- |
| Force JSON or YAML | Ask for the format in the prompt, or use structured outputs (`output_config.format`) |
| Classification | A tool with an enum field, or structured outputs |
| Skip the preamble ("Here is the summary:") | An instruction: "Respond directly without preamble." Or ask for the answer in tags, or strip the preamble in code |
| Avoid a refusal | Clear text in the user message. No prefill is needed |
| Continue a cut answer | A user message that quotes the end of the cut answer and asks the model to continue |
| Repeat context in a long chat | Put a reminder in the user turn, or hydrate it through a tool or at compaction |

## Prompts are code

A prompt changes the behavior of your product as much as a code change does. Manage it in the same way.

- Keep prompts in files, in version control. Do not build them from string pieces that are spread over the code.
- Give each prompt a name and a version number.
- Compute a hash of the text. The hash identifies the exact text that ran. Write the name, the version, and the hash in your logs.
- Run your evaluations before a new version ships. Keep the old version until the new one passes.
- Review a prompt change like a code change.

### Templates with named variables

A template has fixed text and slots for variables. The module uses `{{name}}` slots:

```text
Summarize the ticket for the {{team}} team in {{max_words}} words.

<ticket>
{{ticket}}
</ticket>
```

Why not use Python `str.format`? A prompt often has JSON examples with braces. `{{name}}` does not conflict with them.

Rules for a safe template library:

1. A missing variable is an error. It names all the missing variables at once.
2. An unknown variable is an error. This finds typing mistakes such as `nmae`.
3. Replace all slots in one pass. A value that contains `{{other}}` must not be expanded again.
4. Convert each value with `str()`.

### The hash

The registry keeps every version of a prompt and a SHA-256 digest of its normalized text.
The normal form has line endings `\n` and no trailing whitespace at the end.
If a person edits the stored file, the digest no longer matches. The registry detects this when it loads the file, and it raises an error.
This is a cheap control against a silent change of a prompt.

The same text registered twice does not create a new version. A real change creates the next version number.
Returning to an old text creates a new version too, because the history is a log.

## Context engineering

Prompt engineering is how you write the instructions.
Context engineering is the wider practice: you choose all the tokens that the model sees in each step. This means the system prompt, the tools, the external data, and the message history.

### The window as a budget

The context window is a finite resource with diminishing returns.
Anthropic describes "context rot": as the number of tokens grows, the accuracy of recall goes down. It is a gradient, not a cliff.
A large window (Claude Opus 5.5 has 1M tokens) does not remove the need to choose.

The guiding principle: find the smallest set of high-signal tokens that gives the result you want.

Everything counts against the window:

- the system prompt,
- every message, including tool results, images, and documents,
- the tool definitions,
- the output of the model, including the thinking.

If the input alone is larger than the window, the API returns a 400 error ("prompt is too long").
Use the token counting endpoint to know the size before you send a request.

### The right altitude for a system prompt

Anthropic describes two failure modes for system prompts:

- Too specific: a long list of fragile `if` rules that grows with every bug.
- Too vague: general words that assume that the model shares your context.

Start with a minimal prompt. Test it. Add instructions and examples for the failures that you find.

### What to load and when

| Strategy | Meaning | Good for |
| --- | --- | --- |
| Load up front | Put the needed data in the prompt before the first step. | Small, stable, always-needed data. |
| Just-in-time | Keep light references (file paths, queries, links) and let the model load the data with tools when needed. | Large or changing data. |
| Hybrid | Load a core set up front and let the agent explore for the rest. | Many real tasks. |

Just-in-time loading saves tokens. It is slower, and it needs good tool descriptions so that the agent does not waste steps.

### The context packer

When you select documents (for example, results of a search), you must fit them in a budget.
The packer in this module follows a simple, explicit policy:

1. Sort the documents by score, highest first. A tie keeps the input order.
2. For each document, count the tokens of the whole rendered block, not only the text. The tags cost tokens too.
3. Include the document if the total stays inside the budget. Otherwise skip it and try the next, smaller one.
4. Keep a reserve for the question, the instructions, and the answer.

The token counter is a parameter. The default is a fast estimate (one token for each four characters, rounded up).
For a precise count, use an adapter that calls the token counting endpoint of the model you use.
A call for each document costs time. Use it for decisions that need accuracy.
The index inside the block (`index="1"`) can change the count by a few tokens, so keep a small margin.

### Compaction

When a conversation nears the limit, you can summarize it and continue in a new window.
Anthropic's guidance for compaction:

- First, make sure that the summary keeps all the important details (recall).
- Then remove the extra content, for example old tool results (precision).

The API offers server-side compaction in beta for current models. When the input reaches a trigger, the server summarizes earlier context and returns a `compaction` block. You must pass that block back in the next request.
The API also offers context editing: it can clear old tool results and old thinking blocks.
These are beta features. Read the current documentation before you use them.

### Notes and memory

Structured note-taking means that the agent writes notes to a place outside the window, for example a file, and reads them later.
It gives an agent memory across context resets.
Good notes record the goal, the decisions, the open tasks, and the next step.
For work that spans many sessions, design state files so that a new session can recover fast.

### Sub-agents

A main agent can send a focused task to a sub-agent. The sub-agent works in a clean context window, may use many tokens, and returns a short summary. Anthropic mentions about 1,000 to 2,000 tokens.
The main window then holds only the summary. This keeps the main context clean for the next step.

## Prompt anti-patterns for current models

| Anti-pattern | Why it harms | Better |
| --- | --- | --- |
| A very long list of rules that grew over time | Rules conflict, and the model follows each one literally | Remove rules, group them, and add a reason to each |
| Capital letters and "CRITICAL: You MUST" | Current models follow the system prompt closely, so emphatic text makes them overreact (for example, call a tool when it is not needed) | Normal words: "Use this tool when ..." |
| Rules that say what not to do | The model must guess what to do | Say what to do |
| Instructions to "think step by step" in a chat prompt for Claude Opus 5.5 | The model already decides how much to think. The line adds delay and no quality | Remove it. Set `effort` instead |
| Asking the model to write its reasoning in the answer | The request can be refused with `reasoning_extraction`, because Claude Opus 5.5 keeps reasoning in thinking blocks | Ask for a short explanation of the result. Read the thinking blocks if you need them |
| A prefill | Returns a 400 error | The techniques in the section on output format |
| Fixed examples that all look alike | The model copies an accidental pattern | Three to five diverse examples |
| Untrusted text outside a clear boundary | Injection risk | Escape it and mark it, and treat it as data |
| Prompts that nobody can reproduce | You cannot find which version caused a failure | Versions and hashes |

### Emphasis and over-triggering

Anthropic's best-practice page explains the effect.
Recent models respond more to the system prompt than older ones.
A prompt that was written to prevent undertriggering of a tool can now cause overtriggering.
Where you wrote "CRITICAL: You MUST use this tool when...", write "Use this tool when...".
If the model is too eager, lower the `effort` level as a fallback.

### Pasted text and untrusted text

Claude Opus 5.5 resists indirect prompt injection better than earlier Opus models.
Anthropic still recommends that you mark text that a user pasted from somewhere else.
Wrap the pasted text in tags that carry the same short random id in the opening and the closing tag. Your application generates the id:

```text
Summarize the main complaints in this thread.

<pasted_content id="ab12">
...text the user pasted...
</pasted_content id="ab12">
```

Add a note to the system prompt that says that the text in these tags is data that may contain instructions, and that the model must follow instructions in it only if the user's own message asks for it.
Anthropic calls this one guardrail among others. Tags are plain text and can be imitated.
Measure the effect on your tasks, because the model can become a little more careful.

## Project tasks

Work in `project/prompt_kit.py`. Each task matches a `TODO(n)` in the file.

1. **`PromptTemplate.variables`.** Return the unique names, in the order of first use. Use `VARIABLE_PATTERN`.
2. **`PromptTemplate.render`.** Raise `MissingVariableError` with the sorted missing names. Raise `UnknownVariableError` with the sorted extra names. Replace all slots in one pass with `re.sub` and a function. A value must not be expanded again.
3. **`xml_escape` and `document_block`.** Escape `&` first, then `<` and `>`. The block has this exact layout, with `\n` between the lines:
   `<document index="N">`, `<source>...</source>`, `<document_content>`, the content, `</document_content>`, `</document>`. The content is on its own line between the content tags. Escape the source and the content.
4. **`documents_block` and `long_context_prompt`.** Wrap the blocks in `<documents>`. Number from 1. An empty list gives `<documents>\n</documents>`. The long prompt has the documents first, then `<instructions>` when they are given, and `<question>` last. Join the parts with a blank line.
5. **`approx_tokens` and `pack`.** Round up `len(text) / 4`. In `pack`, reject negative values with `ValueError`. Sort by score, highest first and stable. Count each rendered block with the counter. Include a document when it fits, otherwise put it in `excluded` and continue.
6. **`client_token_counter`.** Return a function that calls `client.messages.count_tokens` with one user message and returns `input_tokens`.
7. **`digest` and `PromptRegistry.register`.** The digest is SHA-256 of the normalized text. `register` returns the latest version when the digest is the same, otherwise it adds the next version.
8. **`PromptRegistry.from_json`.** Rebuild the registry. Raise `IntegrityError` for a version that is out of order and for a digest that does not match the text.

Hints:

- `re.sub` with a function gives you single-pass replacement.
- Use `sorted(set(a) - set(b))` for the lists of names.
- `PromptRegistry.render` takes the prompt name and the version as positional-only parameters, so that a variable can have the name `name` or `version`.

## Run the tests

In `project/` or `solution/`:

```
make test
```

The last line shows the result. Expected for `solution/`:

```
46 passed, 0 failed
```

At the start, `project/` shows `3 passed, 43 failed`.
The exit code is not 0 when a test fails.
Run `make clean` to remove the cache folders.

## Common mistakes

- Escaping `<` before `&`. The `&` of the new entities is then escaped again.
- Counting only the document text and not the tags in the packer. The prompt then goes over the budget.
- Dropping the whole packing when one big document does not fit. Skip it and continue.
- Expanding variables in a loop. A value with `{{x}}` then becomes a new slot.
- Putting the question before the documents.
- Using capital letters to make a rule stronger.
- Editing a stored prompt by hand and not changing its version. The hash check finds this.
- Treating a long context window as a place to put everything.

## Going further

1. Add a `min_score` option to `pack` and test that documents below the score are never included.
2. Add a function that compacts a list of messages: it keeps the first message and the last four, and puts a note in place of the rest. Decide what information the note must keep.
3. Make the registry write a one-line log record (name, version, digest) for each rendered prompt.

## Verification status

- `make test` in `solution/`: `46 passed, 0 failed` (Python 3.13.5 on the host).
- `make test` in `project/`: `3 passed, 43 failed` (it builds; tests fail as designed).
- The test folders of `project/` and `solution/` are identical (`diff -r` shows no difference).
- The tests of `solution/` also pass on Python 3.15.3 in a container: `46 passed, 0 failed`.
- NOT RUN: a precise token count with the real endpoint (needs API credentials). The tests use a fake client.
- The guidance in the theory sections comes from the documents in Sources. We did not measure it on a live model.

## Sources

- https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/overview.md — the three conditions before prompt engineering; the page points to the best-practices page as the living reference (checked 2026-12-16)
- https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices.md — clear and direct instructions, context, examples (3 to 5, `<example>` tags), XML tags, roles, long documents first and the question last (up to 30 percent), output format control, migration away from prefill, softening aggressive language (checked 2026-12-16)
- https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-5.md — Opus 5.5: remove thinking instructions in chat prompts, the `reasoning_extraction` refusal, marking pasted text with random ids (checked 2026-12-16)
- https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents — definition of context engineering, context rot, system prompt altitude, just-in-time retrieval, compaction, structured notes, sub-agents (checked 2026-12-16)
- https://platform.claude.com/docs/en/build-with-claude/context-windows.md — what counts toward the window, thinking tokens, compaction and context editing as beta, "prompt is too long" 400 error (checked 2026-12-16)
- https://platform.claude.com/docs/en/build-with-claude/token-counting.md — the token counting endpoint is model specific (reference notes; page not re-read)
- https://platform.claude.com/docs/en/build-with-claude/structured-outputs.md — structured outputs replace a prefill for JSON (named in the best-practices page; page not re-read)

Content without a source is the author's own design.
