# AI-native course status

Target: building with LLMs and coding agents (Claude Opus 5.5 and Claude Code as the concrete examples). Test command in each folder: `make test`. All tests use a fake client.
Date of this status: 2026-12-16. The main session ran a full sweep on the host: 11 code modules and 1 reading module, 656 checks that passed in the `solution/` folders, and 0 modules with problems.
In each module, the starter builds and its tests fail, as designed. The test folders of `project/` and `solution/` are the same.

## Modules

Done = `README.md`, `project/`, and `solution/` are present, the solution passes all tests, and the starter fails its tests.

| Module | State | solution make test | starter make test | Python 3.15 |
|--------|-------|--------------------|-------------------|-------------|
| 00-foundations-and-standards | Done (reading) | n/a | n/a | n/a |
| 01-messages-api-basics | Done | 51 passed, 0 failed | 6 passed, 45 failed (exit 2, expected) | pass, 51 passed, 0 failed |
| 02-prompt-and-context-engineering | Done | 46 passed, 0 failed | 3 passed, 43 failed (exit 2, expected) | pass, 46 passed, 0 failed |
| 03-structured-outputs-and-tools | Done | 66 passed, 0 failed | 4 passed, 62 failed (exit 2, expected) | pass, 66 passed, 0 failed |
| 04-retrieval-augmented-generation | Done | 84 passed, 0 failed | 5 passed, 79 failed (exit 2, expected) | pass, 84 passed, 0 failed |
| 05-evals | Done | 74 passed, 0 failed | 5 passed, 69 failed (exit 2, expected) | pass, 74 passed, 0 failed |
| 06-agents-and-workflows | Done | 49 passed, 0 failed | 9 passed, 40 failed (exit 2, expected) | pass, 49 passed, 0 failed |
| 07-model-context-protocol | Done | 60 passed, 0 failed | 2 passed, 58 failed (exit 2, expected) | pass, 60 passed, 0 failed |
| 08-claude-code-workflows | Done | 50 passed, 0 failed | 18 passed, 32 failed (exit 2, expected) | pass, 50 passed, 0 failed |
| 09-spec-driven-development | Done | 35 passed, 0 failed | 0 passed, 35 failed (exit 2, expected) | pass, 35 passed, 0 failed |
| 10-security-and-safety | Done | 70 passed, 0 failed | 4 passed, 66 failed (exit 2, expected) | pass, 70 passed, 0 failed |
| 11-production-operations | Done | 71 passed, 0 failed | 1 passed, 70 failed (exit 2, expected) | pass, 71 passed, 0 failed |

The starter column shows the numbers of the sweep. The exit code 2 of a failing starter is expected. On Python 3.15 the sweep ran the `solution/` folders in Docker with `--network none`. "n/a" means that the sweep did not run that module on Python 3.15.

## Not run

These checks need a tool or an account that the build machine does not have. The modules mark them as NOT RUN.

- Claude API account and credentials:
  - Every `live_demo.py` against the real API: it needs credentials and costs money. Only `--dry-run` or a stub `anthropic` module ran.
  - The request and response shapes come from the skill reference files and official pages; no live call confirmed them.
  - Module 05: calibration of the model grader against human labels. Module 04: real embeddings and a reranker (the fixture uses toy vectors).
- Claude Code credentials:
  - Module 09: `live_demo.py --run` (`claude -p`) and the plan-then-build pipeline. Module 08: a real Claude Code session, `claude -p`, `claude mcp add`, and the GitHub Actions workflow.
- MCP clients:
  - Module 07: a test with a real MCP client, `claude mcp add`, the HTTP transport, and the OAuth flow (described only).
- pip and the SDK:
  - `pip install anthropic` failed in some Docker runs because of TLS interception. Some writers used the host CA bundle and checked the SDK signatures with `anthropic` 2.22.0; the others checked with a stub module.
- OpenTelemetry backend:
  - Module 11: an exporter to a real backend; the tests build span dictionaries only.

## Not confirmed

The writers could not check these facts on an official page. The module READMEs mark them "not confirmed".

- 07: which MCP revision the Claude Code client speaks. The module implements revision 2026-07-28 and also answers the older `initialize` handshake of revision 2025-11-25.
- 00: ISO/IEC 42001 (HTTP 403 on iso.org) and MITRE ATLAS (certificate error): facts from search results only.
- 00 and 10: the OpenTelemetry GenAI conventions moved to a new repository; the status Development is read from that repository, not from the old page.
- 00: the OWASP Agentic items ASI04 to ASI09 and the NIST AI RMF update draft details.
- 10: NIST AI 600-1 risk names (the PDF was not readable) and the EU AI Act dates (the timeline mentions Digital Omnibus changes).
- 11: DORA 2025 findings and release date come from search summaries.
- 01: the streaming, token counting, and error facts come from the skill reference files and were not re-read.
- 04: the BM25 formula (an image on the source page), the bootstrap and nDCG primary sources.
- 06: the Opus 5.5 request rules come from the local skill files, not from a web page; the Claude tool use overview page was not read.
- 08: the Claude Code documentation pages were read in their first 100,000 characters; the worktrees page and the settings schema were not read.
- 09: how plan mode behaves in a real run.

## Open points

- All `README.md` files are in the limit of 300 to 450 lines.
- MCP: module 07 implements specification revision 2026-07-28 and also answers the older `initialize` handshake of revision 2025-11-25.
- Each module that calls the API ships its own copy of `tests/fake_client.py`.
- Prices and dates in the READMEs are dated 2026-12-16 and will age.
- On a failing starter, `make` prints its own `Error 1` line after the `N passed, M failed` line.

Next steps for the owner:

1. Run each `live_demo.py` once with a real key, and compare the output with the README.
2. Re-check the MCP revision and the OWASP, NIST, and ISO facts that are not confirmed.
3. Test module 08 in a real Claude Code session.
4. Run a style pass for Simplified Technical English.
5. Update the model ids, prices, and standards dates when the next model or revision ships.

## Tools on the build machine

- Present: gcc 14.2 (supports `-std=c23`), GNU binutils (`as`, `ld`, `objdump`, `readelf`), GNU Make 4.4, Go 1.24.4, Python 3.13.5 (with `sqlite3`, `ssl`, PyYAML 6.0.3), Node.js 24.17 and npm 11.13, bash 5.2, git 2.47, `jq` 1.7, `rg` 14, `curl` 8.14, OpenSSL 3.5.4, `ss`, Docker 29.4. `awk` is mawk 1.3.4.
- Not present: clang, cmake, gdb, valgrind, rustc and cargo, nasm, shellcheck, bats, strace, the `sqlite3` command, `yq`, `tree`, `fd`, `kubectl`, `helm`, `terraform`, `nc`, `dig`, `tshark`.
- Docker images on the machine: `golang:1.27`, `rust:1.100`, `python:3.15-slim`, `node:24-slim`, `node:26-slim`, `gcc:15`, and `python:3.13-slim` (pulled by one writer). The `python:3.15-slim` image has no `make` and no C compiler; the writers ran `python3 tests/run_tests.py` in it.
