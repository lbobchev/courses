# AI-Native Engineering: Learn-by-Doing Course

A project-based course on how to build software with large language models (LLMs) and how to work with coding agents, based on current industry standards. The concrete examples use Claude Code and Claude Opus 5.5 (`claude-opus-5-5`).

The course is for developers who add a model to a product, build agents, or want a safe and repeatable way to work with a coding agent.

The code is Python with the standard library only. A fake client replaces the real API in every test.

Tested with: Python 3.13.5 and Python 3.15.3 (standard library only); Claude API facts for `claude-opus-5-5` checked on 2026-12-16; MCP specification revision 2026-07-28; Claude Code documentation (code.claude.com, checked 2026-12-16).

## What you need

- Experience in one programming language. The code is Python.
- Python 3.13 or newer and GNU Make.
- No account for the tests. A Claude API account only if you want to run the optional `live_demo.py` scripts (see "Cost and credentials").

## How each module works

```
module-name/
├── README.md      # Theory, tasks, tests, common mistakes, sources
├── project/       # Starter code with TODO(n) tasks; it builds, its tests fail
└── solution/      # Complete reference code; all tests pass
```

1. Read the `README.md` of the module.
2. Open `project/` and finish the `TODO(n)` tasks one by one.
3. Run `make test` in `project/`. The last result line is `N passed, M failed`.
4. Compare with `solution/` when you are stuck, or to check your work.

Reading modules (the number 00 in some courses) have no `project/` and no `solution/`. You can buy and use each module alone.

## Modules (12 modules)

| Module | Level | Time | What you build |
|--------|-------|------|----------------|
| [Foundations of AI-Native Engineering and the Standards That Govern It](00-foundations-and-standards/) | Beginner | 3-4 hours (reading) | A reading module. A mental model of how an LLM works and fails, and a one-page standards map for your own project. |
| [The Messages API: Requests, Responses, Streaming, Cost, and Errors](01-messages-api-basics/) | Beginner to Intermediate | 4-5 hours | A client library for the Claude Messages API with correct requests, stop reason handling, streaming, cost, and error handling. |
| [Prompt and Context Engineering for Current Models](02-prompt-and-context-engineering/) | Intermediate | 4-5 hours | A prompt template library, a context packer that fits documents into a token budget, and a prompt registry that detects hand changes. |
| [Structured Outputs and Tool Use with the Claude API](03-structured-outputs-and-tools/) | Intermediate | 5-6 hours | The code around structured outputs (JSON Schema) and tool use, tested with a strict fake client. |
| [Retrieval-Augmented Generation with Claude](04-retrieval-augmented-generation/) | Intermediate | 6-7 hours | The ten parts of a retrieval-augmented generation (RAG) system: chunker, BM25 index, vector search, rank fusion, and retrieval metrics. |
| [Evals for LLM Applications](05-evals/) | Intermediate | 6-7 hours | An eval harness with a dataset loader, code graders, a model grader, a runner, and a bootstrap confidence interval. |
| [Agents and Workflows with Claude](06-agents-and-workflows/) | Intermediate | 5-6 hours | `agentkit`: a budget guard, a tool registry with an approval gate, a router, an agent loop, and an orchestrator. |
| [The Model Context Protocol (MCP): Build a Server](07-model-context-protocol/) | Intermediate | 5-6 hours | An MCP server on the stdio transport with two tools and Markdown notes as resources. |
| [Claude Code Workflows: Prepare a Repository for Agent Work](08-claude-code-workflows/) | Intermediate | 4-5 hours | Five files that prepare a sample repository for safe agent work, including `CLAUDE.md` and `.claude/settings.json`. |
| [Spec-Driven Development with Coding Agents](09-spec-driven-development/) | Intermediate | 5-6 hours | `speclint.py`, which checks a specification file, and `handoff.py`, which writes a handoff document from a status file. |
| [Security and Safety for LLM Applications and Agents](10-security-and-safety/) | Intermediate to Advanced | 6-8 hours | The defense layers of a tool-using agent: a permission gate, an untrusted content wrapper, an output guard, a spend limiter, and a standards map. |
| [Production Operations for LLM Applications](11-production-operations/) | Intermediate to Advanced | 6-8 hours | An operations toolkit: a usage ledger, a cached request builder, a batch builder, a span builder, and retry and refusal helpers. |

## Course layout

```
ai-native/
├── 00-foundations-and-standards/
├── 01-messages-api-basics/
├── 02-prompt-and-context-engineering/
├── 03-structured-outputs-and-tools/
├── 04-retrieval-augmented-generation/
├── 05-evals/
├── 06-agents-and-workflows/
├── 07-model-context-protocol/
├── 08-claude-code-workflows/
├── 09-spec-driven-development/
├── 10-security-and-safety/
├── 11-production-operations/
├── README.md      # This catalog
└── STATUS.md      # State, checks not run, open points
```

## Standards and sources

- Claude API and model documentation for `claude-opus-5-5` (platform.claude.com), checked 2026-12-16.
- Model Context Protocol specification, revision 2026-07-28. The module server also answers the older `initialize` handshake of revision 2025-11-25.
- Claude Code documentation (code.claude.com) for memory, settings, hooks, and permissions.
- OWASP Top 10 for LLM Applications (2025) and OWASP Top 10 for Agentic Applications (2026).
- NIST AI 600-1 (Generative AI Profile, 2024-07-26), NIST AI Risk Management Framework, and ISO/IEC 42001:2023.
- OpenTelemetry GenAI semantic conventions (status Development).
- The EU AI Act timeline (the module tells the reader to re-check the dates).

Each module lists its sources in its own `Sources` section, with the date of the check.

## Cost and credentials

The tests use a fake client. They need no account and no network, and they cost nothing.

The `live_demo.py` scripts call the Claude API with the model `claude-opus-5-5`. They need credentials, and they cost money. Read the script before you run it. Each script has a dry run that only prints the request.

## Course status

`STATUS.md` lists the state of every module, the checks that were not run, and the open points.
