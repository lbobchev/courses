# Claude Code Workflows: Prepare a Repository for Agent Work

> **Level:** Intermediate · **Time:** 4-5 hours · **Tested with:** Python 3.13 and 3.15 (standard library only), Claude Code documentation at code.claude.com (checked 2026-12-16)

## What you will build

You prepare a small sample repository so that a coding agent can work in it safely. You write five files:

- `CLAUDE.md`, the memory file with the rules of the project.
- `.claude/settings.json`, with permission rules and a hook setting.
- `.claude/hooks/guard_bash.py`, a `PreToolUse` hook that blocks dangerous shell commands.
- `.claude/skills/release-notes/SKILL.md`, a skill that a user starts with a slash command.
- `.claude/agents/code-reviewer.md`, a read-only sub-agent.

The tests check each file against the documented format. They run the hook with more than 35 sample commands. The tests do not start Claude Code and do not call the API. All files stay inside the `sample-repo/` folder of this module.

## What you will learn

- Describe the agent loop of Claude Code and the habit "explore, plan, code, verify".
- Write a short `CLAUDE.md` that an agent can follow, and know when to use `AGENTS.md` and `.claude/rules/`.
- Write permission rules with the correct syntax, and explain why deny rules win.
- Choose a permission mode, and use plan mode before a large change.
- Write a hook that reads the documented JSON from standard input and answers with an exit code or a JSON decision.
- Package repeatable work as a skill and delegate focused work to a sub-agent.
- Run Claude Code without a person (headless mode), in GitHub Actions, and in parallel sessions with git worktrees.

## Before you start

You need these skills:

- You can use a terminal, `git`, and `make`.
- You can read and write JSON and simple Markdown.
- You can write a short Python script that reads standard input.

You do not need Claude Code to do the project. You need it only if you want to try the files in a real session.

Set up the project:

1. Open a terminal in the `project/` folder of this module.
2. Make sure that `python3 --version` prints 3.13 or newer.
3. Run `make test`. Many tests fail. This is the expected start state.
4. Open the files in `sample-repo/`. Search for `TODO(`. Each task has a number.
5. Read the theory sections before you write each file.

## What Claude Code is

Claude Code is a coding agent that runs in your terminal, in an editor, and in automation. You give it a goal in natural language. It reads files, runs commands, edits code, and checks the result. It has the same agent loop that this field uses everywhere: the model asks for a tool, the harness runs the tool, the result goes back to the model, and the loop ends when the model has nothing more to do.

Two facts shape everything in this module:

1. The model does not know your rules. It can only follow what you put in its context (memory files) and what the harness enforces (permissions and hooks).
2. Instructions are advice. Permissions and hooks are enforcement. Use the first for style and habits. Use the second for safety.

The same engine is available as a library. The Claude Agent SDK for Python and TypeScript gives you the same tools, agent loop, hooks, and context management inside your own program.

## The working habit: explore, plan, code, verify

A good session follows four steps.

1. **Explore.** Ask the agent to read the code and explain it. Do not ask for changes yet.
2. **Plan.** Ask for a plan. Review it. Change the plan, not the code, if it is wrong. Plan mode is made for this step.
3. **Code.** Let the agent make the change in small steps.
4. **Verify.** Run the tests. Give the agent the test command and make passing tests the target of the work. Read the diff yourself.

Rules that help:

- Give a goal that you can test. "Make `make test` pass" is better than "fix the cart".
- Keep each change small. Make a commit for each working step.
- Read the diff of every change before you merge it. The agent is a fast colleague, not a reviewer of its own work.
- Start a fresh session for a new task. A long session carries old context that can mislead the agent.

## Memory: `CLAUDE.md`

Each session starts with an empty context. `CLAUDE.md` files carry your instructions into every session. Claude Code reads them at the start.

| File | Scope | Shared |
|---|---|---|
| `./CLAUDE.md` or `./.claude/CLAUDE.md` | The project | With the team, through version control |
| `~/.claude/CLAUDE.md` | All your projects | Only you |
| `./CLAUDE.local.md` | You, in this project. Add it to `.gitignore`. | Only you |
| A managed file | The whole organization | By the administrator |

Claude Code loads the files in the working folder and in the folders above it when the session starts. A file in a subfolder loads when the agent works with a file in that subfolder. All files are joined. They do not replace each other. If two instructions contradict each other, the agent may pick one at random, so remove conflicts.

Rules for a good file:

- **Keep it short.** The documentation targets less than 200 lines for each file. A long file uses context and lowers how well the agent follows it. The tests of this module enforce 200 lines.
- **Be concrete and checkable.** Write "Use 2-space indentation", not "Format code properly". Write "Run `npm test` before you commit", not "Test your changes".
- **Use headings and bullets.** The agent follows a structured file better than dense text.
- **Write context, not secrets.** Put build commands, conventions, and the folders that matter.

Four tools extend the file:

- **Imports.** A line such as `@docs/api.md` loads another file. An import does not lower the context cost, because the file loads together with the importing file. The depth is at most four steps.
- **Path rules.** Files in `.claude/rules/` can have a `paths` field. They load only when the agent works with matching files. Use them for rules that apply to one part of the code.
- **`AGENTS.md`.** Other coding tools read the `AGENTS.md` format. Claude Code reads `AGENTS.md` if the project has no `CLAUDE.md`. If both files exist, Claude Code reads only `CLAUDE.md`. To share one file, write `@AGENTS.md` in `CLAUDE.md`.
- **`/init`.** This command analyzes the code and writes a first `CLAUDE.md`. Edit the result, because it is a draft.

Auto memory is a second system. Claude writes notes about what it learns from your corrections. `CLAUDE.md` is what you write. Auto memory is what Claude writes. Both load into the session.

The sample file has the sections Commands, Code style, Testing, and Do not touch. Read it in `solution/sample-repo/CLAUDE.md`.

## Settings and permission rules

Settings are JSON files. Claude Code reads them from these places:

| File | Use |
|---|---|
| `~/.claude/settings.json` | Your settings for all projects |
| `.claude/settings.json` | The project. You commit it. |
| `.claude/settings.local.json` | Your private settings for the project |
| Managed policy settings | The organization. Users cannot override them. |

Permission rules sit under the key `permissions`. There are three lists: `allow`, `ask`, and `deny`. The key `defaultMode` sets the permission mode.

```json
{
  "permissions": {
    "defaultMode": "default",
    "allow": ["Bash(make test)", "Bash(python3 -m unittest *)"],
    "ask": ["Bash(git commit *)"],
    "deny": ["Bash(git push *)", "Read(./.env)", "Edit(./.claude/**)"]
  }
}
```

**Evaluation order.** Claude Code checks deny rules first, then ask rules, then allow rules. The first match decides. A broad deny rule beats a narrow allow rule. You cannot carve an exception out of a deny rule with an allow rule.

**Rule syntax.** A rule is a tool name or `Tool(specifier)`.

| Rule | Meaning |
|---|---|
| `Bash(npm run build)` | The exact command |
| `Bash(npm run *)` | Any command that starts with `npm run ` |
| `Bash(ls:*)` | The same as `Bash(ls *)`. The `:*` form works only at the end. |
| `Read(./.env)` | Reading the `.env` file of the current folder |
| `Edit(./src/**)` | Edits below `src/` |
| `WebFetch(domain:example.com)` | Fetches from one domain |
| `mcp__notes__word_count` | One tool of an MCP server. No parentheses. |
| `mcp__notes__*` | All tools of the server `notes` (allow rules need a fixed server name) |

Details that cause mistakes:

- The space before `*` matters. `Bash(git commit *)` does not match `git commit-tree`. `Bash(git commit*)` does.
- Path patterns follow gitignore rules. A path that starts with `//` is absolute. `~/` is the home folder. `/` is relative to the settings source. `./` is relative to the current folder.
- `Edit` rules apply to all tools that edit files. `Read` rules apply to tools that read. A rule such as `Grep(docs/**)` or `Write(docs/**)` does not match what you expect. Write `Read(docs/**)` or `Edit(docs/**)`.
- A `Bash` rule matches the command text. Claude Code splits compound commands and removes wrappers such as `timeout` and `nohup`. A deny rule is not a security boundary. A different way to write the same command can pass. Use a sandbox or a hook for a real boundary.
- `.claudeignore` has no effect. Use `Read` deny rules.

## Permission modes and plan mode

The permission mode sets how Claude Code treats actions that no rule decides.

| Mode | Behavior |
|---|---|
| `default` | Asks before most edits, shell commands, and network requests |
| `acceptEdits` | Accepts file edits and common file commands in the working folder |
| `plan` | The agent explores and writes a plan. It does not edit. |
| `auto` | A background classifier checks actions instead of you |
| `dontAsk` | Denies every action that would ask, except what rules allow |
| `bypassPermissions` | Skips prompts. Use it only in an isolated environment. |

Start a session in plan mode with `claude --permission-mode plan`. Use plan mode for every large change. Review the plan, and then switch to a mode that lets the agent edit.

The administrator can block `bypassPermissions` and `auto` with the settings `permissions.disableBypassPermissionsMode` and `permissions.disableAutoMode`. The tests of this module accept only the modes `default`, `acceptEdits`, `plan`, `auto`, and `dontAsk`.

## Hooks

A hook is code that Claude Code runs at a fixed point in its life cycle. Hooks make behavior certain. A line in `CLAUDE.md` is a request. A hook is a rule.

There are many events. The main ones are `SessionStart`, `UserPromptSubmit`, `PreToolUse`, `PostToolUse`, `Stop`, `SubagentStop`, and `PreCompact`.

The configuration has three levels: event, matcher group, and handler.

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "command": "python3 \"${CLAUDE_PROJECT_DIR}/.claude/hooks/guard_bash.py\"",
            "timeout": 10
          }
        ]
      }
    ]
  }
}
```

The `matcher` is compared with the tool name. A value with only letters, digits, `_`, `-`, spaces, `,`, and `|` is an exact name or a list, such as `Edit|Write`. Any other character makes it a regular expression. MCP tools have names such as `mcp__memory__create_entities`. The environment variable `CLAUDE_PROJECT_DIR` holds the project folder. Quote it in the shell form of `command`.

The handler `type` can be `command`, `http`, `mcp_tool`, `prompt`, or `agent`. This module uses `command`. The default timeout of a command hook is 600 seconds. Set a short value.

**Input.** The hook gets one JSON object on standard input. For `PreToolUse` it has these fields:

```json
{
  "session_id": "abc123",
  "transcript_path": "/home/user/.claude/projects/.../transcript.jsonl",
  "cwd": "/home/user/my-project",
  "permission_mode": "default",
  "hook_event_name": "PreToolUse",
  "tool_name": "Bash",
  "tool_input": {"command": "npm test", "description": "Run test suite"},
  "tool_use_id": "toolu_01ABC123"
}
```

For the tool `Bash`, `tool_input.command` is the command string.

**Output.** A hook answers with the exit code, and optionally with JSON on standard output.

| Exit code | Result for `PreToolUse` |
|---|---|
| `0` | Success. JSON on standard output is applied. No output means no decision, and the normal permission flow goes on. |
| `2` | Blocking error. The tool call does not run. The text on standard error goes to Claude as the reason. |
| Other | A non-blocking error. The tool call goes on. |

Exit code 1 does not block. To enforce a rule, use exit code 2.

To make a decision with JSON, exit with 0 and print one object:

```json
{
  "hookSpecificOutput": {
    "hookEventName": "PreToolUse",
    "permissionDecision": "deny",
    "permissionDecisionReason": "Destructive command blocked by hook"
  }
}
```

The value of `permissionDecision` is `allow`, `deny`, `ask`, or `defer`. The reason goes to Claude for a deny, and to the user for an ask. An `updatedInput` object can replace the tool input before the tool runs.

A hook must fail closed. If it cannot read its input, it must exit with code 2. A hook that fails open gives a false feeling of safety.

The hook of the project parses the command with `shlex`, splits it at `;`, `&&`, `||`, and `|`, removes wrappers such as `sudo`, and checks each part. A deny gives exit code 2 and a reason on standard error. A risky but sometimes valid command, such as `git reset --hard`, gives the JSON decision `ask`.

A hook is a guard rail, not a sandbox. A determined user or a clever command can get around a text check. Use hooks together with permission rules and with a sandbox for strong isolation.

## Skills and slash commands

A skill is a folder with a `SKILL.md` file. It holds instructions for one task. At the start of a session, only the name and the description of each skill are in the context. The body loads when the skill is used. So skills keep the context small.

Put project skills in `.claude/skills/<name>/SKILL.md`. Put personal skills in `~/.claude/skills/<name>/SKILL.md`. A user starts a skill with `/<name>`. Claude can also start it when the description fits the task.

The file has YAML front matter and a body:

```markdown
---
name: release-notes
description: Write release notes from the git log since the last tag. Use when the user asks for release notes or a changelog entry.
disable-model-invocation: true
allowed-tools: Bash(git describe *) Bash(git log *) Read
argument-hint: "[version]"
arguments: [version]
---

Write release notes for version $version.
```

The main front matter fields:

| Field | Meaning |
|---|---|
| `name` | The command name. It defaults to the folder name. Use lowercase letters and hyphens. |
| `description` | What the skill does and when to use it. Claude uses it to decide. |
| `when_to_use` | More trigger text. With `description` it is cut at 1,536 characters. |
| `disable-model-invocation` | `true` means that only the user can start the skill. Use it for actions with side effects. |
| `allowed-tools` | Tools that need no prompt while the skill runs. A space-separated string, a comma-separated string, or a list. |
| `arguments`, `argument-hint` | Named arguments for `$name` substitution, and a hint for the autocomplete |
| `context`, `agent` | `context: fork` runs the skill in a sub-agent |
| `paths` | Globs that activate the skill |

The body can use `$ARGUMENTS` for the whole argument text and `$name` for a named argument. The text `` !`command` `` runs a shell command before Claude sees the body and puts the output in its place. Keep `SKILL.md` under 500 lines. Put long references in other files in the same folder.

Unknown field names are ignored without a warning. The tests of this module check that every field is a documented one. A misspelled field then fails the test and not silently.

Custom slash commands in `.claude/commands/*.md` are the older format. They still work and accept the same front matter. A skill with the same name wins.

## Sub-agents

A sub-agent is a separate agent with its own context, its own tools, and its own prompt. The main agent delegates a task and gets a short answer. The long search or the long file reading stays out of the main context. This is the main reason to use sub-agents. A second reason is a limit on tools: a reviewer that cannot edit files is safe by design.

A sub-agent is a Markdown file in `.claude/agents/` (project) or `~/.claude/agents/` (user). The `name` and the `description` are required.

| Field | Meaning |
|---|---|
| `name` | Unique identifier. It cannot contain `:`. |
| `description` | Tells Claude when to delegate. A phrase such as "Use proactively" encourages delegation. |
| `tools`, `disallowedTools` | The allowed tools. If you omit `tools`, the sub-agent inherits all tools. |
| `model` | `sonnet`, `opus`, `haiku`, `fable`, a full model id, or `inherit` |
| `effort` | `low`, `medium`, `high`, `xhigh`, or `max` |
| `maxTurns` | The turn limit |
| `permissionMode`, `skills`, `mcpServers`, `hooks`, `memory`, `isolation` | More options. `isolation: worktree` runs it in a temporary git worktree. |

The sample agent:

```markdown
---
name: code-reviewer
description: Reviews a code change for bugs, missing tests, and unclear names. Use proactively after a change in shop/.
tools: Read, Grep, Glob
model: claude-opus-5-5
effort: high
maxTurns: 20
---

You review code. You never change files.
```

Claude Code has built-in sub-agents: `Explore` (fast search, read-only), `Plan` (planning in plan mode), and `general-purpose`. You start your own with a request such as "Use the code-reviewer subagent to check this change", or for a whole session with `claude --agent code-reviewer`.

## MCP servers

Claude Code is an MCP host. Add a server with `claude mcp add`. Options go before `--` and the server command goes after it.

```bash
claude mcp add --transport stdio notes -- python3 -m mcpserver --notes-dir ./notes
claude mcp add --transport http example https://example.com/mcp
claude mcp list
```

The scopes are `local` (the default; private to you in this project), `project` (a `.mcp.json` file that the team shares), and `user` (all your projects). Claude Code asks for approval before it uses a project server. Tool names have the form `mcp__<server>__<tool>`. Use them in permission rules, hook matchers, and sub-agent `tools`. A rule for an MCP tool has no parentheses.

NOT RUN: the commands above change the Claude Code configuration of the machine.

## Headless mode

The flag `-p` (or `--print`) runs Claude Code without an interactive screen. It reads standard input, so you can pipe data in. It exits with code 0 on success.

```bash
claude -p "Find and fix the bug in auth.py" --allowedTools "Read,Edit,Bash"
cat build-error.txt | claude -p "Explain the root cause of this build error"
```

Important flags:

| Flag | Meaning |
|---|---|
| `--output-format` | `text` (default), `json`, or `stream-json` |
| `--json-schema` | A JSON Schema for the result. The answer is in the field `structured_output`. |
| `--allowedTools` | Tools that need no prompt |
| `--permission-mode` | `default`, `acceptEdits`, `plan`, `auto`, `dontAsk`, and others |
| `--max-turns`, `--max-budget-usd` | Limits for turns and money |
| `--append-system-prompt` | Adds text to the system prompt |
| `--continue`, `--resume <id>` | Continues an earlier conversation |
| `--bare` | Skips auto-discovery of hooks, skills, sub-agents, MCP servers, auto memory, and `CLAUDE.md` |
| `--mcp-config`, `--agents`, `--settings` | Load these from a file or JSON |

With `--output-format json`, the result has the text in `result`, the `session_id`, and `total_cost_usd`. The cost is a client-side estimate. If a run ends without valid structured output, `structured_output` is missing, so check for it in scripts.

Two warnings for scripts. First, without `--bare`, a `claude -p` run executes the hooks of the project and connects its MCP servers, even in a folder that you never trusted. Second, `--bare` does not run hooks from settings files. A run that depends on a hook, such as the guard in this module, must not use `--bare`.

In Manual mode, a `claude -p` call that needs approval is denied, unless a rule, a hook, or `--permission-prompt-tool` approves it. For a locked-down pipeline, use `--permission-mode dontAsk` with narrow `--allowedTools`.

## GitHub Actions

The action `anthropics/claude-code-action@v1` runs Claude Code in a workflow. Quick setup: run `/install-github-app` in Claude Code. The command installs the app and writes the workflow files. For manual setup, add the secret `ANTHROPIC_API_KEY` to the repository and copy a workflow.

The workflow runs on `issue_comment` events with `if: contains(github.event.comment.body, '@claude')`. It needs the permissions `contents: write`, `pull-requests: write`, `issues: write`, and `id-token: write`. It checks out the repository and then runs the action with `anthropic_api_key: ${{ secrets.ANTHROPIC_API_KEY }}`.

With no `prompt` input, the action waits for `@claude` in a comment (interactive mode). With a `prompt` input, it runs at once on the event (automation mode). Pass CLI flags in `claude_args`, for example `--max-turns 5 --model claude-opus-5-5`.

Safety rules: store keys only as GitHub secrets, give the job only the permissions that it needs, set `--max-turns` and a workflow timeout, and review every change before the merge. The action requires write access of the person who triggers it. Your `CLAUDE.md` is read in every run, so keep it short.

## Parallel sessions with git worktrees

A git worktree is a second working folder of the same repository on its own branch. Two agents in two worktrees cannot overwrite each other's files. The flag `-w` or `--worktree [name]` creates a worktree for the session.

```bash
claude --worktree feature-cart
claude --worktree fix-rounding
```

Each session has its own branch and its own files. You merge the results through normal pull requests. Auto memory is shared between the worktrees of one repository. A gitignored `CLAUDE.local.md` exists only in the worktree where you created it, so import a file from your home folder if you want the same private notes everywhere.

## Project tasks

Work in `project/sample-repo/`. Run `make test` in `project/` after each task.

1. **`CLAUDE.md`.** Write one sentence about the project. Write the sections Commands, Code style, Testing, and Do not touch, with at least two concrete bullets each. Keep the file under 200 lines. Every `make` command that you name must exist in `Makefile`. Name `.claude/settings.json` and `.env` in "Do not touch".
2. **`.claude/settings.json`.** Replace the placeholder key. Write `allow`, `ask`, and `deny` rules with valid syntax. Allow `make test`. Deny `git push` and reading `.env`. Deny edits in `.claude/`. Add the `PreToolUse` hook for `Bash` with a timeout.
3. **`.claude/hooks/guard_bash.py`.** Read the JSON from standard input. Ignore other tools. Block dangerous commands with exit code 2 and a reason. Return the JSON decision `ask` for risky commands. Fail closed on bad input.
4. **`.claude/skills/release-notes/SKILL.md`.** Add the front matter and the numbered steps. Use only documented fields. Make it user-invoked only. Use the argument `$version`.
5. **`.claude/agents/code-reviewer.md`.** Add the front matter and a prompt for a reviewer that cannot change files. Allow read-only tools.

## Run the tests

```bash
make test
```

In `solution/`, the last line of the output is:

```text
50 passed, 0 failed
```

In `project/` before you start, many tests fail. The count must reach `50 passed, 0 failed` when you finish all tasks.

## Common mistakes

- You write a long `CLAUDE.md` with advice such as "write clean code". The agent follows concrete rules better.
- You use exit code 1 in a hook to block a call. Only exit code 2 blocks.
- Your hook prints a reason on standard output and exits with 2. The reason must go to standard error, or into a JSON decision.
- You write `Bash(git push*)` and expect to match only `git push`. Use a space before the star.
- You rely on a `Bash` deny rule as a security boundary. Add a hook and a sandbox.
- You write `Write(src/**)` or `Grep(docs/**)`. Use `Edit(...)` and `Read(...)` for path rules.
- You put `allow` rules for broad commands such as `Bash` or `Bash(rm *)`.
- You use `--bare` in a script and expect the project hooks to run.
- You give a sub-agent all tools when it needs only to read.

## Going further

- Add a `PostToolUse` hook that runs `make test` after each edit and reports a failure to the agent.
- Add a path rule file in `.claude/rules/` with a `paths` field for the tests folder.
- Write a GitHub Actions workflow with `prompt` and `--max-turns` that reviews each pull request.

## Verification status

- `make test` in `solution/`: `50 passed, 0 failed`.
- `make test` in `project/`: builds; `18 passed, 32 failed`.
- `make test` of the solution in a `python:3.13-slim` container and a `python:3.15-slim` container (no network): `50 passed, 0 failed` in both.
- `diff -r` of the `tests/` folders of `project/` and `solution/`: no difference.
- The tests check the files against the formats in the Claude Code documentation of 2026-12-16 (rule syntax, hook input and output, skill and sub-agent front matter). They do not start Claude Code.
- NOT RUN: a real Claude Code session that loads these files. This needs a signed-in session and costs money.
- NOT RUN: `claude -p` and `claude mcp add`. The first spends money, and the second changes the configuration of the machine.
- NOT RUN: the GitHub Actions workflow. It needs a GitHub repository and a secret.
- Not confirmed: the JSON schema file of the Claude Code settings. The tests use the rules of the permissions documentation instead.

## Sources

- https://code.claude.com/docs/en/memory.md - locations of `CLAUDE.md`, the 200-line target, imports with four steps, `.claude/rules/`, `AGENTS.md` handling, `/init`, auto memory (checked 2026-12-16).
- https://code.claude.com/docs/en/permissions.md - rule syntax, deny-ask-allow order, path patterns, Bash rule limits, permission modes, `.claudeignore` has no effect (checked 2026-12-16).
- https://code.claude.com/docs/en/hooks.md - event list, configuration shape, matcher syntax, `PreToolUse` input JSON, exit codes, the JSON decision, `CLAUDE_PROJECT_DIR`, default timeout (checked 2026-12-16).
- https://code.claude.com/docs/en/skills.md - skill folder, front matter fields, `allowed-tools` syntax, `arguments`, `$ARGUMENTS`, the 500-line advice, commands merged into skills (checked 2026-12-16).
- https://code.claude.com/docs/en/sub-agents.md - sub-agent files, front matter fields, built-in sub-agents, delegation by `description` (checked 2026-12-16).
- https://code.claude.com/docs/en/mcp.md - `claude mcp add`, scopes, `.mcp.json`, tool names, project approval (checked 2026-12-16).
- https://code.claude.com/docs/en/headless.md - `-p`, `--output-format`, `--json-schema`, `--bare`, permission behavior in `-p` runs, `total_cost_usd` (checked 2026-12-16).
- https://code.claude.com/docs/en/github-actions.md - the action `anthropics/claude-code-action@v1`, `/install-github-app`, secrets, modes, `claude_args` (checked 2026-12-16).
- https://code.claude.com/docs/en/agent-sdk/overview - the Agent SDK offers the same tools and agent loop as a library (checked 2026-12-16).
- The flags `--worktree`, `--permission-mode`, `--max-budget-usd`, `--agents`, `--mcp-config`, `--bare`, and `--json-schema` were read in the output of `claude --help` of Claude Code 2.1.349 on the author's machine (checked 2026-12-16). The page about git worktrees (`https://code.claude.com/docs/en/worktrees.md`) was not read: not confirmed.
- https://agents.md - the `AGENTS.md` format. Not read: the facts about it come from the memory page above.

Content without a source is the author's own design.
