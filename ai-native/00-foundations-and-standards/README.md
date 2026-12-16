# Foundations of AI-Native Engineering and the Standards That Govern It

> **Level:** Beginner · **Time:** 3-4 hours (reading) · **Tested with:** Claude API facts checked on 2026-12-16 (model `claude-opus-5-5`)

## What you will build

This is a reading module. It has no code and no tests.
You will build a clear mental model of how a large language model (LLM) works, where it fails, and which standards apply to a product that uses one.
At the end you will fill in a one-page "standards map" for your own project.
You will also know the current Claude model family, with the exact model identifiers (ids).

## What you will learn

- Explain what a token, a context window, training, and inference are.
- Explain why the same prompt can give different answers.
- Name the main limits of an LLM: hallucination, a knowledge cutoff, and prompt injection.
- Read a model card or a system card and find the facts that matter for your product.
- Define "AI-native engineering": the model is a component, and the agent is a colleague with tools.
- Place each major standard and law in a table: the owner, the version, and the time it matters.
- Choose a Claude model by its id, its context size, and its price.

## Before you start

You need no machine learning background. You need these skills:

1. You can read a short program in any language.
2. You know what an HTTP API is.
3. You know what JSON is.

No setup is needed.
Prices, limits, and dates change often. This module states each of them with the date that we checked it and the official page.
Check the official page again before you make a decision.

## What an LLM is

A large language model (LLM) is a program that predicts the next piece of text.
It reads a sequence of text and computes a probability for each possible next piece.
It picks one piece, adds it to the sequence, and repeats.
A long answer is the result of many such steps.

### Tokens

The model does not read characters or words. It reads tokens.
A token is a piece of text, for example a whole word, a part of a word, or a single punctuation mark.
A tokenizer is the program that cuts text into tokens.
Each model family has its own tokenizer.

Three facts about tokens matter in daily work:

1. The token count of a text depends on the model. The same text gives a different count on a different tokenizer.
2. Code, numbers, and text in languages other than English often use more tokens for the same meaning.
3. Price, speed, and limits are all measured in tokens.

Anthropic states that Claude models from version 4.7 onward use a newer tokenizer.
That tokenizer produces about 30 percent more tokens for the same text than the earlier one.
Therefore, count tokens with the model you use. Do not use the tokenizer of another vendor.

### The context window

The context window is the total amount of text that the model can use for one request.
It holds everything: the system prompt, the messages, the tool definitions, and the answer that the model writes.
The window is measured in tokens.

For Claude Opus 5.5 the context window is 1 million (1M) tokens.
The maximum output of one request is 128 thousand (128K) tokens.
A model does not remember an earlier request. Your program must send the history again each time.

More context is not always better.
Anthropic describes "context rot": as the number of tokens grows, the accuracy of recall goes down.
Treat the window as a limited resource, and put only useful text in it.

### Training and inference

Two phases make a model:

| Phase | What happens | Who does it | When |
| --- | --- | --- | --- |
| Training | The model learns patterns from a very large set of text and from human and automated feedback. | The model vendor | Before release |
| Inference | The model reads your prompt and generates an answer. The weights do not change. | You call it through an API | Each request |

During inference the model does not learn from your request.
A fact that you send in one request is not saved in the model.
If you want the model to "remember" something, your program must store it and send it again.

### Why the output varies

An LLM chooses the next token from a probability distribution. A different choice early in the text leads to a different answer later.
Older APIs let you reduce this variation with settings such as temperature.
Claude Opus 5.5 does not accept the parameters `temperature`, `top_p`, and `top_k`. A request that contains them returns an error.
Adaptive thinking also changes how much the model reasons before it answers.

The practical rule: never write a test that expects an exact string from a model.
Test the properties of the answer instead, for example "the JSON is valid" or "the answer contains the order number".

## Strengths and limits

### What LLMs do well

- They read and write natural language in many languages.
- They write, explain, and review code.
- They summarize and extract data from long documents.
- They follow instructions that you write in plain language.
- They call tools, such as a search or a file reader, when you describe those tools.

### Hallucination

A hallucination is an answer that sounds right but is false.
The model produces likely text. It does not look up facts in a database.
Hallucination is more probable when the facts are rare, when the question needs exact numbers, or when the model has no source text.

Three defenses work together:

1. Give the model the source text and ask it to answer from that text only.
2. Ask the model to quote the part of the source that supports each claim.
3. Check important facts with code or with a person.

### Knowledge cutoff

The model learns only from data that existed before a date. This date is the knowledge cutoff.
Anthropic lists a reliable knowledge cutoff of June 2026 for Claude Opus 5.5.
The model knows nothing about later events unless you provide them in the prompt or through a tool.

### Prompt injection

Prompt injection is an attack in which text that the model reads contains instructions that the attacker wrote.
The text can come from a web page, an email, a document, or a tool result.
The model cannot always tell your instructions from the instructions of an attacker.

There are two kinds:

- Direct injection: the user types the attack in the chat.
- Indirect injection: the attack is hidden in content that the model reads on behalf of the user.

The OWASP Top 10 for LLM Applications lists prompt injection as risk LLM01.
No prompt removes the risk fully. You reduce it with design: least privilege for tools, a person who approves risky actions, and clear marks around untrusted text.

## Model families and model cards

A vendor sells a family of models. The models in a family differ in three ways: capability, speed, and price.
A larger model usually reasons better and costs more. A smaller model is faster and cheaper.
A good engineer chooses the smallest model that passes the tests of the product.

### How to read a model card or a system card

Anthropic publishes a system card for each Claude model.
A system card documents the capabilities, the safety evaluations, and the decisions about responsible deployment.
Anthropic also publishes a model page with the facts that a developer needs: id, price, limits, and cutoff.

Use this checklist when you read one:

| Question | Where to look | Why it matters |
| --- | --- | --- |
| What is the exact model id? | Model page | A wrong id returns a 404 error. |
| How large are the context window and the output? | Model page | It limits the size of your prompts and answers. |
| What does it cost? | Pricing page | Cost is per token, and output tokens cost more. |
| What is the knowledge cutoff? | Model page | It tells you what the model cannot know. |
| Which features does it support? | Model page, models API | Some features depend on the model. |
| What safety tests did the vendor run? | System card | It tells you the known risks and the refusal behavior. |
| When is the model retired? | Deprecations page | You must plan a migration before that date. |

Treat a benchmark score in a card as a hint. Your own evaluation on your own data is the real test.

## What "AI-native engineering" means

AI-native engineering is the practice of building software in which a language model is a normal part of the design, and of building software with agents as part of the team.
It has two parts.

### The model as a component

In an AI-native product, the model is a component like a database or a queue.
It has an interface, a cost, a failure rate, and a version.
You design around these facts:

- The component is probabilistic. You add validation, retries, and fallbacks.
- The component is slow and costly compared with normal code. You measure and limit it.
- The component changes when the vendor releases a new version. You pin the version and you run evaluations before you move.
- The component can be attacked through its input. You treat all its input as untrusted.

Anthropic's guide "Building effective agents" gives a useful base idea: the augmented LLM.
It is an LLM with retrieval, tools, and memory. The guide says to find the simplest solution and to add complexity only when needed.
For many applications, one well-built model call is enough.

### The agent as a colleague with tools

The same guide separates two kinds of system.
A workflow is a system in which code paths that you wrote decide the steps.
An agent is a system in which the model decides its own steps and its own tool use.

A coding agent such as Claude Code works like a colleague:

1. It reads the project.
2. It makes a plan.
3. It uses tools: it reads files, edits files, and runs commands.
4. It checks the result, for example by running the tests.
5. It reports to you.

You manage it as you manage a new team member. You give it clear tasks, the right access, and a way to check its work. You review its output before you accept it.
The standard for the human side is the same as for any code: tests, review, and small steps.

### Three levels of use

| Level | Example | Main skill |
| --- | --- | --- |
| Use an assistant | A developer asks a chat tool for help with a function. | Clear prompts |
| Build with a model | A product calls the Messages API to extract data. | API design, evaluations, cost control |
| Build with agents | A pipeline lets agents edit code and open pull requests. | Specifications, permissions, review, safety |

## The standards and rules in one table

The table lists the main standards and laws for an LLM product.
"Binding" means that a law or a contract can force you to follow it. A voluntary standard is a good practice that an auditor or a customer can still require.

| What | Owner | Version or date (checked 2026-12-16) | Binding? | When it matters |
| --- | --- | --- | --- | --- |
| Model Context Protocol (MCP) | MCP project (modelcontextprotocol.io) | Specification revision 2026-07-28 | No (open protocol) | You connect tools and data to a model host. |
| OWASP Top 10 for LLM Applications | OWASP GenAI Security Project | 2025 edition (LLM01 to LLM10) | No | You review the security of an LLM feature. |
| OWASP Top 10 for Agentic Applications | OWASP GenAI Security Project | 2026 edition (page dated 9 December 2025) | No | Your system uses agents that act. |
| NIST AI Risk Management Framework (AI RMF) | NIST (United States) | Version 1.0, January 2023 | No (voluntary) | You set up AI risk management in a company. |
| NIST AI 600-1, Generative AI Profile | NIST | Published 26 July 2024 | No (voluntary) | You apply the AI RMF to generative AI. |
| ISO/IEC 42001 | ISO and IEC | 2023 edition, first edition | No (certification is voluntary) | A customer or an auditor asks for an AI management system. |
| EU AI Act | European Union | In force since 1 August 2024, with phased dates | Yes | You offer or use an AI system in the European Union. |
| MITRE ATLAS | MITRE | Living knowledge base; a data release dated 2026.07 exists | No | You model threats against AI systems. |
| OpenTelemetry GenAI semantic conventions | OpenTelemetry project | Moved to its own repository; stability not confirmed | No | You add tracing and metrics to LLM calls. |
| AGENTS.md | Agentic AI Foundation (Linux Foundation) | Open format with no version field | No | You give instructions to coding agents in a repository. |
| JSON Schema | JSON Schema organization | Draft 2020-12 is the current version | No | You define the shape of model output or tool input. |
| JSON-RPC 2.0 | JSON-RPC working group | Specification dated 2010, updated 2013 | No | You build or debug an MCP connection. |

### Notes on each entry

**MCP.**
MCP standardizes how a host application connects an LLM to tools and data.
The specification names three roles: hosts, clients, and servers.
Servers offer resources, prompts, and tools. Clients can offer elicitation, which lets a server ask the user for more input.
The revision 2026-07-28 describes stateless, self-contained requests and a capability negotiation on each request.
The messages use JSON-RPC 2.0.
The specification also defines optional extensions, for example Tasks, Skills over MCP, and MCP Apps.

**OWASP Top 10 for LLM Applications (2025).**
The ten risks are:
LLM01 Prompt Injection, LLM02 Sensitive Information Disclosure, LLM03 Supply Chain, LLM04 Data and Model Poisoning,
LLM05 Improper Output Handling, LLM06 Excessive Agency, LLM07 System Prompt Leakage,
LLM08 Vector and Embedding Weaknesses, LLM09 Misinformation, and LLM10 Unbounded Consumption.

**OWASP Top 10 for Agentic Applications (2026).**
This list is for systems in which agents plan and act.
The first entry is ASI01 Agent Goal Hijack: an attacker changes what the agent tries to do.
The list also names ASI02 Tool Misuse, ASI03 Identity and Privilege Abuse, and, as the last entry, ASI10 Rogue Agents.
We did not confirm the names of ASI04 to ASI09 on the official page. Read the official document before you use them.

**NIST AI RMF and AI 600-1.**
The AI RMF is voluntary. It helps an organization build trust into the design, development, use, and evaluation of AI.
It is organized around four functions: Govern, Map, Measure, and Manage.
AI 600-1 is a profile that applies the framework to generative AI.
The NIST page also mentions a draft update of the framework. We did not confirm its details.

**ISO/IEC 42001:2023.**
This is an international standard for an AI management system (AIMS).
It states the requirements to establish, implement, maintain, and improve such a system.
Certification is voluntary. The standard does not replace laws.
We could not open the ISO page directly (the server refused the request). The facts come from the ISO page as shown in search results.

**EU AI Act.**
The Act applies in phases. The official European Commission page gives these dates:

| Date | What starts to apply |
| --- | --- |
| 1 August 2024 | The Act enters into force. |
| 2 February 2025 | Prohibited practices and AI literacy duties. |
| 2 August 2025 | Governance rules and duties for providers of general-purpose AI models. |
| 2 August 2026 | General application, with some exceptions (transparency rules start in August 2026). |
| 2 December 2026 | The prohibition on AI that makes non-consensual intimate images or child sexual abuse material. |
| 2 December 2027 | Duties for high-risk systems in Annex III (for example employment and education). |
| 2 August 2028 | Duties for high-risk AI built into regulated products (Annex I). |

The page says that the "AI Omnibus" simplification package entered into force on 27 July 2026.
It moved the dates for high-risk systems to the two last rows above.
This module is not legal advice. Ask a lawyer how the Act applies to your product.

**MITRE ATLAS.**
ATLAS is a knowledge base of attacker tactics and techniques against AI systems.
It uses the layout of the ATT&CK matrix: tactics are goals, and techniques are methods.
It also holds case studies and mitigations.
Sources give different counts of techniques. Read the current numbers on the official site.

**OpenTelemetry GenAI conventions.**
OpenTelemetry defines names for the data that you record about an LLM call, with attributes in the `gen_ai.*` namespace.
The old documentation page now says that these conventions moved to the repository `open-telemetry/semantic-conventions-genai`.
We could not confirm the stability status. Read the repository before you depend on an attribute name.

**AGENTS.md.**
AGENTS.md is a plain Markdown file at the root of a repository. It tells coding agents how to work in the project.
It has no required fields. Large projects can put more files in subfolders, and the nearest file wins.
Typical sections are the project overview, build and test commands, code style, and security notes.
A direct instruction from the user overrides the file.

**JSON Schema and JSON-RPC.**
JSON Schema describes the shape of JSON data. You use it to describe tool inputs and structured outputs.
JSON-RPC 2.0 defines three message kinds: a request, a response, and a notification (a request without an id).

## The Claude model family today

Anthropic names models by family and version. The three main families are:

- Opus: the most capable general models, for long agentic work and hard tasks.
- Sonnet: a balance of speed and intelligence.
- Haiku: the fastest and cheapest models, for classification, extraction, and routing.

Anthropic also offers the Fable family for the most demanding reasoning, and the Mythos family, which is for verified organizations only.
The table shows the current models as of 2026-12-16.
Prices are in US dollars per million tokens (MTok).

| Model | API id | Context | Max output | Input price | Output price | Default effort |
| --- | --- | --- | --- | --- | --- | --- |
| Claude Fable 5.2 | `claude-fable-5-2` | 1M | 128K | $8 | $40 | `high` |
| Claude Opus 5.5 | `claude-opus-5-5` | 1M | 128K | $4 | $20 | `medium` |
| Claude Sonnet 5.5 | `claude-sonnet-5-5` | 1M | 128K | $2 | $10 | `high` |
| Claude Haiku 5.5 | `claude-haiku-5-5` | 1M | 128K | from $0.10 | from $0.50 | `medium` |

Other models are still served:

| Model | API id | Context | Max output | Input price | Output price |
| --- | --- | --- | --- | --- | --- |
| Claude Mythos 5.2 (verified organizations only) | `claude-mythos-5-2` | 1M | 128K | $8 | $40 |
| Claude Opus 5 | `claude-opus-5` | 1M | 128K | $5 | $25 |
| Claude Opus 4.8 | `claude-opus-4-8` | 1M | 128K | $5 | $25 |
| Claude Sonnet 5 | `claude-sonnet-5` | 1M | 128K | $2 | $10 |
| Claude Sonnet 4.6 | `claude-sonnet-4-6` | 1M | 128K | $3 | $15 |
| Claude Haiku 4.5 | `claude-haiku-4-5` | 200K | 64K | $1 | $5 |

Facts to remember:

1. A model id is exact. Write `claude-opus-5-5`, with no date suffix. A wrong id returns a 404 error.
2. Claude Haiku 5.5 costs more when the prompt is longer than 100,000 tokens: $0.50 for input and $2.50 for output per MTok.
3. The Batch API gives a 50 percent discount on input and output tokens.
4. A prompt-cache read of Claude Opus 5.5 costs $0.20 per MTok, which is 5 percent of the base input price.
5. Anthropic states that Claude Opus 5.5 is retired not sooner than 22 September 2027. Read the deprecations page for the current date.
6. Claude Opus 4.5 is deprecated and retires on 22 January 2027 (from the Claude API reference notes).

This course uses Claude Opus 5.5 for all concrete examples.
Anthropic recommends it as the starting point for most workloads, and it lists Claude Fable 5.2 for the hardest tasks.

### Behavior of Claude Opus 5.5 that you must know

These facts apply to every request in the next modules:

- Thinking is always on and adaptive. You cannot switch it off. A request with `thinking: {"type": "disabled"}` returns a 400 error.
- You control the depth of thinking with `output_config={"effort": ...}`. The values are `low`, `medium`, `high`, `xhigh`, and `max`. The default is `medium`.
- A request with `temperature`, `top_p`, or `top_k` returns a 400 error.
- An assistant prefill (a partial assistant message at the end) returns a 400 error.
- A forced `tool_choice` of type `any` or `tool` returns a 400 error. Use `auto`.
- Safety classifiers can end a response with `stop_reason: "refusal"`. This is a normal HTTP 200 response, not an error.

## Build your standards map

A standards map is a short table that links your project to the rules that apply.
Make one for your own project with these steps:

1. Write what your product does in one sentence.
2. List the data that the model sees. Mark personal data and secrets.
3. List the tools that the model can use. Mark the tools that change something.
4. For each row of the standards table, write "applies", "may apply", or "does not apply".
5. For each "applies" row, write one control that you already have and one that you need.
6. Write the date of your check. Plan to repeat the check each quarter.

Example row:

| Standard | Applies? | Control we have | Control we need |
| --- | --- | --- | --- |
| OWASP LLM05 Improper Output Handling | Applies | Output is shown as plain text | A test that HTML in the output is escaped |

## Common mistakes

- Using the model id of an old tutorial. Check the id on the official models page.
- Trusting a price or a limit from a blog post. Prices change. Read the pricing page and write the date.
- Writing tests that need an exact model answer. Test the properties of the answer.
- Treating the model as a database of facts. Give it the source text.
- Believing that a system prompt stops all attacks. A prompt is a weak control. Use permissions and approvals.
- Treating a voluntary standard as law, or a law as a voluntary standard. The EU AI Act is binding. The NIST documents are voluntary.
- Counting tokens with the tokenizer of another vendor. Use the token counting endpoint of the model you call.

## Going further

1. Read the system card of Claude Opus 5.5 and write a half-page summary of the safety evaluations that matter for your product.
2. Pick one risk from the OWASP Top 10 for LLM Applications. Describe an attack on a product you know, and one defense.
3. Read the EU AI Act page and decide, with your legal team, in which risk category your product falls.
4. Compare the price of one real task on Claude Opus 5.5 and on Claude Sonnet 5.5, using the token counts from a test run.

## Verification status

This module has no code and no tests.

- Facts about the standards and the models were checked on the official pages on 2026-12-16 (see Sources).
- NOT CONFIRMED: the names of OWASP Agentic items ASI04 to ASI09 (the official page text did not list them).
- NOT CONFIRMED: the stability status of the OpenTelemetry GenAI semantic conventions (the pages that we could read did not state it).
- NOT CONFIRMED: the details of the draft update of the NIST AI RMF that the NIST page mentions.
- NOT CONFIRMED on the page itself: ISO/IEC 42001 details (the ISO server refused a direct request with HTTP 403; the facts come from the ISO page as shown in search results).
- NOT CONFIRMED on the page itself: MITRE ATLAS details (the site failed with a certificate error in our environment; the facts come from search results).
- The fact about the retirement of Claude Opus 4.5 comes from the Claude API reference notes, not from a page that we opened.

## Sources

- https://platform.claude.com/docs/en/about-claude/models/overview.md — model ids, context windows, output limits, prices, default effort, knowledge cutoff, retirement dates of Claude Fable 5.2, Opus 5.5, Sonnet 5.5, Haiku 5.5 (checked 2026-12-16)
- https://platform.claude.com/docs/en/about-claude/pricing.md — Opus 5.5 cache read price (0.05x), Batch API 50 percent discount, Haiku 5.5 long-prompt prices, about 30 percent more tokens from the newer tokenizer (checked 2026-12-16)
- https://platform.claude.com/docs/en/build-with-claude/context-windows.md — context window definition, context rot, 128K output, how thinking tokens count (checked 2026-12-16)
- https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-5.md — Opus 5.5 behavior: effort default, safety classifiers, resistance to indirect prompt injection (checked 2026-12-16)
- https://www.anthropic.com/system-cards — a system card documents capabilities, safety evaluations, and deployment decisions (checked 2026-12-16)
- https://www.anthropic.com/engineering/building-effective-agents — workflows versus agents, the augmented LLM, advice to use the simplest solution (checked 2026-12-16)
- https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents — context rot and context as a finite resource (checked 2026-12-16)
- https://modelcontextprotocol.io/specification — MCP revision 2026-07-28, roles, features, extensions, security principles, JSON-RPC 2.0 (checked 2026-12-16)
- https://genai.owasp.org/llm-top-10/ — the ten items of the OWASP Top 10 for LLM Applications, 2025 (checked 2026-12-16)
- https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/ — the Agentic list exists and is dated 9 December 2025 (checked 2026-12-16)
- https://genai.owasp.org/agentic-applications-2026/asi01-agent-goal-hijack/ — ASI01 Agent Goal Hijack (from a search result; checked 2026-12-16)
- https://www.nist.gov/itl/ai-risk-management-framework — AI RMF 1.0, the four functions, a draft update is mentioned (checked 2026-12-16)
- https://www.nist.gov/publications/artificial-intelligence-risk-management-framework-generative-artificial-intelligence — NIST AI 600-1, published 26 July 2024 (checked 2026-12-16)
- https://www.iso.org/standard/42001 — ISO/IEC 42001:2023, AI management system, voluntary certification (not opened directly; search result only; checked 2026-12-16)
- https://digital-strategy.ec.europa.eu/en/policies/regulatory-framework-ai — EU AI Act dates and the AI Omnibus (checked 2026-12-16)
- https://atlas.mitre.org/ — MITRE ATLAS as an ATT&CK-style knowledge base (not opened; search result only; checked 2026-12-16)
- https://github.com/open-telemetry/semantic-conventions-genai — the GenAI conventions moved here; stability not confirmed (checked 2026-12-16)
- https://agents.md — the AGENTS.md format, its steward, and the nearest-file rule (checked 2026-12-16)
- https://json-schema.org/specification — Draft 2020-12 is the current version (checked 2026-12-16)
- https://www.jsonrpc.org/specification — JSON-RPC 2.0 message kinds and dates (checked 2026-12-16)

Content without a source is the author's own design.
