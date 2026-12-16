# Course spec: AI-native engineering (NEW folder `ai-native/`)

Read `WAVE-2026-12.md` first, then `STANDARD.md` and `README-WRITER.md`.

Audience: software developers who build with large language models (LLMs) and who work with coding agents. Each module is sold alone.
The general theory is vendor-neutral and follows the industry standards. Every concrete implementation and example uses Claude:
the Claude API with the model Claude Opus 5.5 (`claude-opus-5-5`) and Claude Code.

## Sources that you must read (do not write Claude API code from memory; the API changed in 2025 and 2026)

The reference files of the `claude-api` skill are on this machine. Base directory:
`<claude-api skill folder>` (a skill that ships with Claude Code; the main session gives the path)

- `python/claude-api/README.md` (client, basic request, thinking, caching, stop details), `python/claude-api/tool-use.md`,
  `python/claude-api/streaming.md`, `python/claude-api/batches.md`, `python/claude-api/opentelemetry.md`
- `shared/tool-use-concepts.md`, `shared/prompt-caching.md`, `shared/token-counting.md`, `shared/agent-design.md`,
  `shared/error-codes.md`, `shared/models.md`, `shared/model-migration.md` (section "Migrating to Claude Opus 5.5"),
  `shared/cost-optimization.md`, `shared/evals/build-eval.md`, `shared/evals/eval-audit.md`, `shared/opentelemetry.md`
- `shared/live-sources.md`: the list of the official documentation URLs. Fetch a page from this list when you need more, and cite
  the official URL (not the local file path) in `## Sources`.

Claude Code documentation: https://code.claude.com/docs (memory and `CLAUDE.md`, settings and permissions, hooks, skills, subagents,
MCP, headless mode, GitHub Actions, the Agent SDK). Claude Code 2.1.349 is on this machine: `claude --help` and `claude <command> --help`
are permitted for exact flag names. Do NOT run `claude -p`, do NOT start a Claude session, and do NOT call the Claude API: these cost
money and nobody approved that.

Standards and guidance to check on the official pages and to use as the base: the Model Context Protocol specification (the newest
dated revision at modelcontextprotocol.io), the OWASP Top 10 for LLM Applications (2025), the OWASP Top 10 for Agentic Applications
(2026), the NIST AI Risk Management Framework 1.0 and its Generative AI Profile (NIST AI 600-1), ISO/IEC 42001:2023, the EU AI Act
timeline (the official EU page), MITRE ATLAS, the OpenTelemetry semantic conventions for generative AI (state their stability
status), the AGENTS.md format, JSON Schema 2020-12, JSON-RPC 2.0, the Anthropic engineering guides ("Building effective agents",
the context engineering guide, "Writing tools for agents", the eval guides) and the Anthropic prompt engineering documentation.

## Facts about Claude Opus 5.5 that every example must follow (from the skill files; check them there)

1. Model id: `claude-opus-5-5`, exactly. No date suffix. Context window 1M tokens, maximum output 128K tokens.
2. Thinking is adaptive and you cannot switch it off: send `thinking={"type": "adaptive"}` or omit it. `budget_tokens` and
   `{"type": "disabled"}` return a 400 error.
3. Depth is set with `output_config={"effort": "low" | "medium" | "high" | "xhigh" | "max"}`. The default is `medium`. Set it explicitly.
4. `temperature`, `top_p`, and `top_k` are not accepted. An assistant prefill is not accepted.
5. Forced tool choice (`{"type": "any"}` or `{"type": "tool"}`) returns a 400 error. Use `{"type": "auto"}`, `strict: true` on the
   tool, and a clear instruction; or structured outputs (`output_config.format`, `client.messages.parse()`).
6. Always check `stop_reason` before you read `content`: `end_turn`, `max_tokens`, `tool_use`, `pause_turn`, `refusal`.
7. Use streaming with `.get_final_message()` for long outputs. Typical `max_tokens`: 16000 without streaming, 64000 with streaming.
8. Prices and limits change: state the price with the date and the URL of the official pricing page.
9. Sign-in for the reader's machine: `ant auth login` first, `ANTHROPIC_API_KEY` as the second way (see the skill's `shared/api-sign-in.md`).

## Code rules for this course

Code: Python standard library only for everything that the tests run (Python 3.13 and 3.15). The tested code takes a `client`
argument with the same surface as the official SDK (`client.messages.create(**kwargs)`, and so on). The tests pass a fake client
(`tests/fake_client.py`) that records each request and returns scripted responses with the real response shape (`content` blocks with
`type`, `text`, `id`, `name`, `input`; `stop_reason`; `usage`). The tests also check the REQUEST: the model id, no sampling
parameters, the effort value, the tool definitions, and the message order.

Each module that calls the API also ships `live_demo.py` (same file in `project/` and `solution/`): a short script that runs the
solution with the real `anthropic` SDK and `claude-opus-5-5`. The tests never import it. Do not install the `anthropic` package on the
host. You may check that `live_demo.py` imports and builds its request inside a `python:3.15-slim` container (network for `pip install
anthropic` only, no API call). Write `NOT RUN: needs API credentials and spends money` in "Verification status" for the live call.

Modules (folder names exact):

00-foundations-and-standards: reading module, no code. What an LLM is (tokens, context window, training and inference, why output
   varies), strengths and limits (hallucination, knowledge cutoff, prompt injection), model families and how to read a model card or
   system card, what "AI-native engineering" means (the model as a component; the agent as a colleague with tools), the standards and
   regulations above in one table (what, owner, version, when it matters), the Claude model family today with ids (from `shared/models.md`).
01-messages-api-basics: the request and the response of the Messages API, roles, the system prompt, `max_tokens`, stop reasons,
   adaptive thinking and effort, streaming, usage and cost, token counting (`client.messages.count_tokens`), errors and retries (the
   SDK retries; typed errors), the refusal stop reason.
   Project: `ask()` (builds a correct request, handles each stop reason, returns text), `continue_if_truncated()`, a `Conversation`
   class that keeps the history, and a cost calculator from `usage` with a price table passed as data.
02-prompt-and-context-engineering: clear and direct instructions, context and motivation, examples, structure with XML tags, roles,
   long documents first and the question last, output format control with no prefill, prompts as versioned code, context engineering
   (the context window as a budget, what to load and when, compaction, notes and memory, sub-agents), prompt anti-patterns for current
   models (too many rules, shouting).
   Project: a prompt template library (named variables, missing-variable errors, XML document blocks with escaping), a context packer
   that fits ranked documents into a token budget with a pluggable token counter, and a prompt registry with versions and a hash.
03-structured-outputs-and-tools: JSON Schema outputs (`output_config.format`, `messages.parse`), tool definitions, `strict: true`, the
   tool loop by hand, parallel tool calls and why all results go in one user message, `is_error` results, tool design (names,
   descriptions, small result sizes, errors that help the model), the SDK tool runner in overview, server tools in overview.
   Project: an extraction function with a schema and a validator (the learner writes a small JSON Schema subset validator), and a manual
   tool loop with 3 tools (calculator, file lookup in a fixture folder, clock with an injected time), a step limit, and error results.
04-retrieval-augmented-generation: when retrieval helps, chunking, lexical search (BM25), embeddings (Anthropic has no embedding model;
   read the official embeddings page for the recommendation), hybrid search and rank fusion, reranking, contextual retrieval, grounded
   answers with citations (the citations feature), retrieval metrics (recall@k, MRR, nDCG), failure modes.
   Project: a chunker, BM25 from first principles, reciprocal rank fusion with a second ranker (a fixture of pre-computed vectors and
   cosine similarity), a prompt builder with numbered sources, a citation checker, and recall@k / MRR on a labeled fixture.
05-evals: why you need evals before you change a prompt or a model, the parts of an eval (dataset, task, grader, score), grader types
   (code, model-based, human), rubric design for a model grader, noise and confidence intervals, train / test split and overfit,
   regression gates in CI, eval health (the skill's `shared/evals/eval-audit.md`), cost of an eval run.
   Project: an eval harness: a JSONL dataset loader, a runner with a fake client, code graders (exact, contains, JSON field), a model
   grader that sends a rubric and parses a structured verdict, a bootstrap confidence interval with a fixed seed, a comparison of two
   prompt versions, and a CI gate with an exit code.
06-agents-and-workflows: workflows versus agents and when to use neither, the patterns from "Building effective agents" (prompt chain,
   routing, parallel work, orchestrator and workers, evaluator and optimizer), the agent loop, context management for long runs
   (compaction, memory files, sub-agents), human approval points, budgets (steps, tokens, money), the ways to build an agent with Claude
   (manual loop, tool runner, Managed Agents, the Claude Agent SDK): what each one gives you, from the skill's `SKILL`-level table in
   `shared/agent-design.md` and the official pages.
   Project: a router, an orchestrator with workers that run in threads with separate histories, an evaluator-optimizer loop with a
   maximum round count, a budget guard, and an approval hook that stops a tool marked as dangerous.
07-model-context-protocol: what MCP solves, hosts / clients / servers, the lifecycle (`initialize`, capabilities), tools, resources,
   prompts, the client features (sampling, elicitation, roots), transports (stdio, Streamable HTTP), authorization (OAuth 2.1 based) in
   overview, security (tool poisoning, confused deputy, token passthrough; the specification's security best practices), how Claude
   Code and the Claude API use MCP servers.
   Project: an MCP server over stdio in the standard library: JSON-RPC 2.0 framing, `initialize`, `tools/list`, `tools/call` for two
   tools with input schemas, `resources/list` and `resources/read`, correct errors. The tests run the server as a subprocess and speak the
   protocol through pipes. The lesson shows `claude mcp add` to connect it (`NOT RUN` in the tests).
08-claude-code-workflows: what Claude Code is, the agent loop in the terminal, `CLAUDE.md` memory files (and the AGENTS.md format),
   settings and permission rules, permission modes and plan mode, skills, slash commands, sub-agents, hooks, MCP servers, headless mode
   (`claude -p`, the JSON output formats), GitHub Actions, parallel sessions with git worktrees, good habits (explore, plan, code,
   verify; tests as the target; small commits; review of the diff).
   Project: prepare a sample repository for agent work. The learner writes: `CLAUDE.md` (the tests check the required sections and a
   length limit), `.claude/settings.json` (permission allow / deny rules; the tests check the JSON shape against the documented
   schema), a `PreToolUse` hook script that reads the hook JSON on stdin and blocks dangerous shell commands with the documented exit
   code or JSON decision, a skill folder with `SKILL.md` front matter, and a sub-agent definition file. Read the current hook and
   settings documentation before you write the fixtures. The tests run the hook with sample inputs.
09-spec-driven-development: the engineering process around agents: a written specification before code, the plan and its review,
   small verifiable steps, tests as the contract, the split between a planning model and a writing model, handoff documents, how to
   review code that an agent wrote, measurement (read the newest DORA report on AI-assisted development), risks (skill decay, unread
   code, security), team rules.
   Project: `speclint.py`: check a specification file (Markdown) for the required sections (goal, files, signatures, do-not-touch
   list, verification commands with expected results), flag vague words, and create a task checklist; plus `handoff.py` that
   builds a handoff document from a status JSON file. `live_demo.py` shows a headless `claude -p` pipeline (`NOT RUN`).
10-security-and-safety: the OWASP Top 10 for LLM Applications (2025), all ten items with one defense each; the OWASP Top 10 for
   Agentic Applications (2026); direct and indirect prompt injection; untrusted content as data; least privilege for tools; the risk
   of private data + untrusted content + an external channel in one agent; human approval; output handling (never trust model output
   in HTML, SQL, or a shell); system prompt leakage; unbounded consumption; MITRE ATLAS; NIST AI 600-1; refusals and safety
   classifiers in the API (`stop_reason: "refusal"`, the fallback options).
   Project: a tool permission gate (allow / ask / deny rules with argument patterns), a wrapper that marks untrusted content and
   strips instruction-like control text from tool results, an output sanitizer (blocks image and link exfiltration in Markdown,
   escapes HTML), a spend limiter, and a "standards map" checklist test.
11-production-operations: cost and latency levers in the right order (prompt caching, batch at 50 % cost, effort, model choice,
   streaming), cache design (prefix stability, breakpoints, silent invalidators), rate limits and retries, refusal fallbacks,
   observability with OpenTelemetry (`gen_ai.*` attributes), prompt and model versioning, model migration, data retention and
   governance (ISO/IEC 42001, the EU AI Act duties in overview).
   Project: a usage ledger with cache-aware cost (prices as data), a prefix stability checker that finds what breaks the cache between
   two requests (timestamps, unsorted JSON, changed tools), a batch request builder with `custom_id` and a result joiner that does
   not depend on order, and a span builder that records the `gen_ai.*` attributes.

Split: agent `ai-a` = 00 to 02; agent `ai-b` = 03 to 05; agent `ai-c` = 06 to 08; agent `ai-d` = 09 to 11.
