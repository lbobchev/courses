# Spec-Driven Development with Coding Agents

> **Level:** Intermediate · **Time:** 5-6 hours · **Tested with:** Python 3.13 and 3.15 (standard library only); flag names checked with Claude Code 2.1.349 (`claude --help`)

## What you will build

You build two small command-line tools in Python.

The first tool is `speclint.py`. It reads a specification file (Markdown) and checks that the file has the required sections. It finds vague words. It makes a task checklist from the file.

The second tool is `handoff.py`. It reads a status file (JSON) and writes a handoff document. A handoff document tells the next person, or the next agent session, what is done and what is not done.

You also get `live_demo.py`. It shows a two-step pipeline for the headless mode of Claude Code (`claude -p`). A planning step uses Claude Opus 5.5. A writing step uses a smaller model. The tests never run it.

## What you will learn

- Write a specification that a coding agent can execute without a guess.
- Split the work between a planning model and a writing model.
- Turn a specification into small steps that you can verify.
- Use tests and exact commands as the contract for the agent.
- Write a handoff document that carries state between sessions.
- Review code that an agent wrote.
- Read the newest DORA report on AI-assisted software development and choose what to measure.
- Name the main risks and write team rules for them.

## Before you start

You need these skills:

- You can write and run a Python 3 script.
- You can read a regular expression.
- You can use `git` and `make` in a terminal.
- You know what a coding agent is. An agent is a program that calls a language model in a loop and runs tools, for example a shell.

Set up the project:

1. Open a terminal in the `project/` folder of this module.
2. Make sure that `python3 --version` prints 3.13 or later.
3. Run `make test`. All tests fail at this point. This is correct.
4. Do the tasks in the order of the `TODO(n)` markers.
5. Run `make test` after each task.

You do not need an API key or Claude Code for the tests. You need Claude Code only if you want to run `live_demo.py` with `--run`.

## Why a written specification comes first

An agent writes code that matches your words. If your words are vague, the agent fills the gaps with a guess. A guess that you do not see is the most expensive kind of error.

A specification is a short document that you write before the agent writes code. It has one job. It removes the gaps.

Claude Code best practices say the same thing in other words. The page lists four common reasons why a session goes wrong:

1. The agent built something different from your idea, because it lacked information that is not in the repository.
2. The agent said it was done, but it had no way to check its own work.
3. The agent did something that must never happen, and a prompt alone cannot stop that.
4. The agent got it right, but it spent more time and tokens than the task was worth.

A specification fixes the first two. It also lists the things that must not change, and that helps with the third.

The best-practices page gives a useful test before you write a fact down. Ask: "Could the agent find this by reading the code? Would it actually go and look?" If both answers are yes, leave the fact out. Write only what the agent cannot see. Examples are a decision from a meeting, a command that needs a special environment variable, and a rule about a folder that nobody may touch.

### Let the agent interview you

You do not always know what you want. In that case, ask the agent to interview you and to write the specification. The Claude Code best-practices page gives this example prompt:

```text
I want to add rate limiting to the public API but haven't thought it through yet. Interview me until you could write the spec, then write it to SPEC.md.
```

Then start a new session and build from `SPEC.md`. The new session has a clean context and a written definition of done. This module uses the same idea: the specification file is the input of every later step.

## The parts of a good specification

This module uses one fixed layout. Each part has a reason.

| Section | What it holds | Why it matters |
| --- | --- | --- |
| Goal | One or two sentences about the result | The agent knows what "done" means |
| Files | The files to change, one line for each | The agent does not search in the wrong place |
| Signatures | The exact function or API shapes | The agent cannot invent a different interface |
| Do not touch | Files and folders that stay as they are | A limit that you set before the work starts |
| Verification | Commands and their expected results | The agent can check its own work |

This is a specification that passes `speclint.py`:

````markdown
# Spec: Add retry to the fetch helper

## Goal

Make `fetch_json` retry a failed request three times with a fixed delay.

## Files

- `src/fetch.py`: add the retry loop
- `tests/test_fetch.py`: add three tests for the retry loop

## Signatures

```python
def fetch_json(url: str, retries: int = 3, delay: float = 0.5) -> dict: ...
```

## Do not touch

- `src/auth.py`
- `vendor/`

## Verification

- `make test` -> `14 passed, 0 failed`
- `python3 -m py_compile src/fetch.py` -> `exit code 0`
````

### Vague words

Some words look like requirements, but they are not. "Robust", "fast", "clean", "properly", and "as needed" do not tell the agent when to stop. Replace each of them with a number, a name, or a command.

| Vague | Precise |
| --- | --- |
| Make it fast | Finish `make bench` in under 2 seconds |
| Handle errors properly | Raise `ValueError` for an empty input, and return exit code 2 from the command line |
| Clean code | Pass `make lint` with no warning |
| Improve the importer | Read files over 100 MB without more than 50 MB of memory |

The `speclint.py` tool in this module keeps a list of vague words in `VAGUE_WORDS`. It reports them as warnings, not as errors. A warning asks you to look at the line. It does not prove that the line is wrong.

### Expected results

Every verification command needs an expected result. A command without an expected result gives the agent no way to decide whether the run passed. The format in this module is a bullet with the command in backticks, an arrow `->`, and the result.

## Plan, review, then write

A specification says what to do. A plan says how. For a change that touches many files, ask the agent for a plan before it changes any file.

Claude Code has a plan mode. In plan mode the agent reads files and proposes a plan. It does not edit files. In headless mode you select it with `--permission-mode plan`. The valid values of this flag on Claude Code 2.1.349 are `acceptEdits`, `auto`, `bypassPermissions`, `manual`, `dontAsk`, and `plan`.

Use this order:

1. Write the specification.
2. Run `speclint.py` and fix every error.
3. Ask a strong model to write a plan in plan mode.
4. Read the plan. Change it, or reject it.
5. Give the approved plan to the writing step.
6. Run the verification commands yourself.

Step 4 is the step that most teams skip. A plan is cheap to read and cheap to change. A wrong implementation is not.

### A planning model and a writing model

Planning needs judgment. Writing code to a precise plan is more mechanical. For this reason you can use a strong model to plan and a smaller, cheaper model to write.

The Claude model ids and prices change often. Read the model overview and the pricing page when you decide. On 2026-12-16 the Claude API lists Claude Opus 5.5 (`claude-opus-5-5`) at 4 USD per million input tokens and 20 USD per million output tokens. It lists Claude Sonnet 5.5 (`claude-sonnet-5-5`) at 2 USD and 10 USD. Check the pricing page again before you use these numbers.

The split works only when the plan is precise. A plan that leaves a decision open moves that decision to the writing model. Put these items in the plan, so that the writing step needs no decision of its own:

- The exact file paths.
- The function signatures and names.
- Strings that must match exactly.
- The do-not-touch list.
- The exact verification commands and their expected results.

## Small verifiable steps

Large steps fail in ways that you cannot trace. Small steps fail in one place.

A good step has three properties:

- It changes few files.
- It has a check that runs in seconds.
- It leaves the repository in a state that builds.

`speclint.py` makes a checklist from a specification. Each file in the "Files" section becomes one task. Each verification command becomes one check. The last item reminds you to compare the diff with the do-not-touch list.

```text
# Tasks

- [ ] 1. Change `src/fetch.py`: add the retry loop
- [ ] 2. Change `tests/test_fetch.py`: add three tests for the retry loop
- [ ] Run `make test` and expect `14 passed, 0 failed`
- [ ] Run `python3 -m py_compile src/fetch.py` and expect `exit code 0`
- [ ] Review the diff against the do-not-touch list
```

### Tests are the contract

A test is a statement that a machine can check. This makes tests the best form of a specification for an agent. Claude Code best practices say that an agent which cannot check its own work will often say "done" too early. Give it a test command and an expected result.

Follow these rules:

- Write or change the test first when you can. Let the agent make it pass.
- Tell the agent the exact command. Do not write "run the tests".
- Do not let the agent change a failing test to make it pass, unless you asked for that.
- Run the command yourself at the end. The summary of an agent is a claim. The test output is evidence.

### Rules that cannot have exceptions

Claude Code best practices separate two kinds of instruction. A prompt, a `CLAUDE.md` file, or a skill is read by the model. The model usually follows it, but there is no guarantee. A hook, a deny rule, or a managed setting is run by the program (the harness). The harness applies it every time.

The page gives a direct hint: if you keep adding emphasis to a `CLAUDE.md` line and the agent still misses it, the line belongs in a hook. Use the model-read form for preferences. Use the harness form for rules without exceptions, for example "never edit the generated client in `src/gen/`".

## Project instructions: CLAUDE.md and AGENTS.md

Each Claude Code session starts with a fresh context window. A file with project instructions carries knowledge from one session to the next.

`AGENTS.md` is an open format. Its web site describes it as a "README for agents". It is plain Markdown with no required fields. A repository can hold nested `AGENTS.md` files, and the file closest to the edited file wins. An instruction that you type in the chat overrides every file. The format is now stewarded by the Agentic AI Foundation under the Linux Foundation, and many coding tools read it.

Claude Code reads both formats. The memory documentation gives these rules:

| Files in your repository | What Claude Code reads |
| --- | --- |
| `AGENTS.md` only | `AGENTS.md` |
| `AGENTS.md` and `CLAUDE.md` | `CLAUDE.md` only |
| `CLAUDE.md` that imports `AGENTS.md` | `CLAUDE.md`, with `AGENTS.md` included through the import |

Reading `AGENTS.md` directly needs Claude Code 2.1.277 or later. If you use several coding tools, keep one source of truth. Put the shared rules in `AGENTS.md`. Create a `CLAUDE.md` that contains the line `@AGENTS.md` and your Claude-only additions.

Keep the file short. The memory documentation recommends fewer than 200 lines for each `CLAUDE.md` file. Longer files use more context and lower the rate at which the agent follows them.

Write these items, because the agent cannot find them in the code:

- The commands to build, test, and lint, with the exact flags.
- Environment variables that the tests need.
- Rules about folders, for example "do not edit `src/gen/`".
- Decisions that the team made outside the repository.

## Handoff documents

A session ends. The context window is gone. The next session, or the next person, must start from a document.

A handoff document records the state of the work. It has a fixed shape, so that the reader knows where to look. This module uses these sections: Summary, Done, Remaining, Decisions, Verification, and Do not touch.

One rule makes a handoff useful: nothing counts as done without evidence. In the status file, each item in `done` needs an `evidence` field, for example a command and its result. `handoff.py` rejects a status file that breaks this rule.

This is a status file:

```json
{
  "title": "Retry for the fetch helper",
  "date": "2026-12-16",
  "summary": "The retry loop is in place. The tests for the timeout path are open.",
  "done": [
    {"item": "Add the retry loop to fetch_json", "evidence": "make test -> 14 passed, 0 failed"}
  ],
  "remaining": [
    {"item": "Add the timeout test"},
    {"item": "Update the README", "blocked_by": "the timeout test"}
  ],
  "decisions": ["Use a fixed delay, not exponential backoff"],
  "verification": [
    {"command": "make test", "result": "14 passed, 0 failed"}
  ],
  "do_not_touch": ["src/auth.py", "vendor/"]
}
```

`handoff.py` renders it as a Markdown document. The tool also builds a file name, `2026-12-16-retry-for-the-fetch-helper.md`, from the date and the title. The slug has at most 40 characters.

Keep the "Decisions" section. A decision without its reason is the first thing that a new session forgets, and the first thing that a new session reverses.

## How to review code that an agent wrote

You own the code that the agent writes. The review is your job.

Many developers do not fully trust the output of an AI tool. A fixed review process is a better answer to low trust than a guess.

Use this order for a review:

1. Read the specification and the diff together. Check each file in the diff against the "Files" section.
2. Check the do-not-touch list. Any change there is a failure of the run.
3. Run the verification commands yourself.
4. Read the tests. Look for tests that were deleted, skipped, or weakened.
5. Look for code that you do not understand. Ask the agent to explain it, or remove it.
6. Look for new dependencies and new network calls.
7. Look for large changes that the specification did not ask for.

Claude Code can help with a first pass. The `/code-review` command reviews a diff for correctness bugs. A second model reading the diff finds some errors that the author misses. It does not replace your review.

Never merge a change that you did not read. A change that nobody read is a change that nobody owns.

## Measure the effect

Feeling fast is not the same as being fast. Measure.

The DORA research program publishes a yearly report. The newest report that this module could find on 2026-12-16 is "State of AI-assisted Software Development" from 2025. The DORA site says that its main finding is that AI is an amplifier. In the words of the report, "AI's primary role is as an amplifier, magnifying an organization's existing strengths and weaknesses."

Google Cloud summarizes the report in its announcement. The summary says that AI adoption is now linked to higher delivery throughput, and that it is still linked to lower delivery stability. It also says that DORA added the DORA AI Capabilities Model. Read the report before you quote a number. The names of the seven capabilities and the figures are not confirmed in this module.

What to take from this:

- Do not measure lines of code or the number of prompts. These numbers rise with no gain.
- Measure the delivery metrics that you measured before: lead time, deployment frequency, change failure rate, and time to restore service.
- Watch stability. If throughput rises and the failure rate rises with it, your review and test steps are too weak.
- Compare to a baseline from before you introduced the agent.
- Fix the organization problems. An amplifier makes a weak process louder.

Claude Code also reports cost. With `--output-format json`, the result includes `total_cost_usd`. The documentation says that this number is a client-side estimate and can differ from your bill. Use the usage and cost reports of your account for the real figure.

## Risks

| Risk | What happens | Defense |
| --- | --- | --- |
| Unread code | Nobody understands a part of the system | A review rule: no merge without a human read |
| Skill decay | Developers lose the skill to write and debug alone | Rotate: write some changes by hand, review agent changes with care |
| Security | The agent adds a vulnerable pattern, or runs a harmful command | Deny rules and hooks, a sandbox, a security review of every diff |
| Secret leaks | A key goes into a prompt or a commit | Keep secrets out of the repository and out of prompts; scan commits |
| Runaway cost | A loop spends money | `--max-budget-usd` in headless runs, and a spend limit on the account |
| False "done" | The agent says it finished, but the check did not run | Exact verification commands; run them yourself |
| Specification drift | The code and the specification differ | Update the specification in the same change as the code |

## Team rules

Write the rules down. A rule that lives in one person's head does not scale.

A starting set:

1. Every agent task starts from a written specification that passes `speclint.py`.
2. A human reads and approves every plan for a change over three files.
3. The author of the change owns it, whoever or whatever wrote it.
4. The pull request lists the verification commands and their output.
5. The do-not-touch list is enforced by a hook or by a code owner rule, not only by a prompt.
6. No secret, customer data, or personal data goes into a prompt, unless your organization approved the tool and the data class.
7. Headless runs always have a budget cap and a limited tool list.
8. The team reviews its agent metrics every month and changes the process.

## Headless pipelines with `claude -p`

The flag `-p` (or `--print`) runs Claude Code once and exits. This lets a script run an agent. The documentation shows these facts:

- `--output-format json` prints a JSON object. The text is in the `result` field. The object also has `session_id` and `total_cost_usd`.
- `--allowedTools` lets the agent use named tools without a prompt. The rule `Bash(make test)` allows only that command.
- `--permission-mode` sets the baseline for permissions. In a run with no one at the terminal, a call that needs approval is denied unless a rule, a mode, or a hook approves it.
- `--max-budget-usd` stops the run when the cost reaches the limit.
- `--bare` skips hooks, skills, memory, and `CLAUDE.md` discovery. It is the recommended mode for scripts that do not need those. It does not use your subscription sign-in. It needs `ANTHROPIC_API_KEY`.

`live_demo.py` builds two commands. The first command plans, with Claude Opus 5.5 (the alias `opus`) in plan mode:

```python
def plan_command(spec: str, budget_usd: float = 2.0) -> list[str]:
    return [
        "claude", "-p", PLAN_PROMPT.format(spec=spec),
        "--model", "opus",
        "--permission-mode", "plan",
        "--output-format", "json",
        "--max-budget-usd", str(budget_usd),
    ]
```

The second command writes. It uses a smaller model (the alias `sonnet`) and may edit files, and it may run only `make test`:

```python
def build_command(spec: str, plan: str, budget_usd: float = 5.0) -> list[str]:
    return [
        "claude", "-p", BUILD_PROMPT.format(spec=spec, plan=plan),
        "--model", "sonnet",
        "--permission-mode", "acceptEdits",
        "--allowedTools", "Read,Edit,Bash(make test)",
        "--output-format", "json",
        "--max-budget-usd", str(budget_usd),
    ]
```

Run `python3 live_demo.py SPEC.md` to print both commands. Add `--run` to run them. A real run uses your account and costs money. Read the commands first.

A plan mode run does not edit files. For this reason the plan prompt asks the agent to print the plan. The script passes the printed plan, from the `result` field, to the writing step. Do not trust a pipeline that you did not watch once.

## Project tasks

All tasks are in `project/`. Task *n* matches the marker `TODO(n)` in the code.

1. `parse_sections` in `speclint.py`. Split the text on level-2 headings (`## `). Lowercase each name and remove a trailing colon. Ignore headings inside code fences. Return a dictionary of name to stripped body.
2. `missing_sections`. Return the required sections that are absent or empty, in the order of `REQUIRED_SECTIONS`. A heading such as "Do not touch list" matches the name "do not touch".
3. `find_vague`. Find whole-word matches of `VAGUE_WORDS`, with no case rule. Skip code fences and inline code. Return `Finding(line, word)` objects sorted by line.
4. `parse_checks`. Read bullets that start with a command in backticks. The text after `->` is the expected result. If it is missing, the expected result is `None`.
5. `lint`. Build a `Report`. Missing sections are errors. A verification section without a command is an error. A command without an expected result is an error. Vague words are warnings.
6. `file_entries`. Read bullets of the form ``- `path`: note``. Return `(path, note)` pairs.
7. `task_checklist`. Build the checklist text. The tests show the exact text.
8. `validate_status` in `handoff.py`. Return error strings. Check the required keys, the date format, and the evidence of each done item.
9. `render_handoff`. Render the sections in the fixed order. An empty list prints `None.` Raise `ValueError` for an invalid status.
10. `handoff_filename`. Build `DATE-slug.md`. The slug has lowercase letters, digits, and single hyphens, and at most 40 characters.

## Run the tests

From `project/` or `solution/`:

```bash
make test
```

The last line of the output has the form `N passed, M failed`. The expected result for `solution/` is:

```text
35 passed, 0 failed
```

The command `make clean` removes the Python cache folders.

## Common mistakes

- You write a specification with no verification commands. The agent then has no way to know when it is done.
- You write "run the tests" and not the exact command. The agent picks a different command, or none.
- You put a rule that has no exceptions only in `CLAUDE.md`. Use a hook or a deny rule for it.
- You let the agent plan and write in one step for a large change. You lose the chance to correct the plan.
- You accept "done" from the summary of the agent. Run the verification commands yourself.
- You fill `CLAUDE.md` with facts that the agent can read from the code. The file becomes long, and the important lines get lost.
- You write a handoff without evidence. The next session then trusts a claim that nobody checked.

## Going further

- Add a check to `speclint.py` that finds a file in the "Files" section that is also in the "Do not touch" section.
- Make `speclint.py` read a `--max-files` option and warn when a specification lists more files than the limit.
- Add a `handoff.py --from-git` option that fills the "Done" section from the commit messages since a date.
- Write a `PreToolUse` hook that blocks edits in the folders of the do-not-touch list.

## Verification status

- `make test` in `solution/` on Python 3.13.5: `35 passed, 0 failed`.
- `make test` in `project/` on Python 3.13.5: `0 passed, 35 failed` (the build works and the tests fail, as designed).
- The same test commands in a `python:3.15-slim` container (Python 3.15.3): solution `35 passed, 0 failed`; project `0 passed, 35 failed`.
- `diff -r` of the `tests/` folders of `project/` and `solution/`: no difference.
- `python3 live_demo.py SPEC.md` (without `--run`): prints the two `claude` commands. The flag names come from `claude --help` of Claude Code 2.1.349.
- NOT RUN: `live_demo.py --run`. It needs Claude Code with credentials and spends money.

## Sources

- https://dora.dev/dora-report-2025/ - the title "State of AI-assisted Software Development" (2025) and the finding that AI is an amplifier of existing strengths and weaknesses (checked 2026-12-16)
- https://dora.dev/ai/capabilities-model/ - the DORA AI Capabilities Model exists; the page does not list the capability names in the text that this module read, so the names are not confirmed (checked 2026-12-16)
- https://cloud.google.com/blog/products/ai-machine-learning/announcing-the-2025-dora-report - the release announcement; the summary of higher throughput and lower stability comes from search summaries of this and related pages and is not confirmed against the report PDF (checked 2026-12-16)
- https://agents.md/ - AGENTS.md is a plain-Markdown "README for agents", nested files, the closest file wins, stewardship by the Agentic AI Foundation (checked 2026-12-16)
- https://code.claude.com/docs/en/best-practices - the four failure reasons, the deterministic and non-deterministic instruction table, the interview prompt that writes `SPEC.md`, the advice to write only what the agent cannot see (checked 2026-12-16)
- https://code.claude.com/docs/en/memory - how Claude Code reads `AGENTS.md` and `CLAUDE.md`, the `@AGENTS.md` import, the 200-line target (checked 2026-12-16)
- https://code.claude.com/docs/en/headless - `claude -p`, `--output-format json`, `--allowedTools`, `--permission-mode`, `--max-budget-usd`, `--bare`, the cost estimate note (checked 2026-12-16)
- https://platform.claude.com/docs/en/about-claude/pricing - Claude Opus 5.5 at 4 USD and 20 USD, Claude Sonnet 5.5 at 2 USD and 10 USD per million input and output tokens (checked 2026-12-16)
- Claude Code 2.1.349 `claude --help` on the author's machine - the valid values of `--permission-mode` (checked 2026-12-16)

Content without a source is the author's own design: the specification layout, the vague-word list, the status file format, the team rules, and the project code.
