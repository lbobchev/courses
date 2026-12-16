# The Model Context Protocol (MCP): Build a Server

> **Level:** Intermediate · **Time:** 5-6 hours · **Tested with:** Python 3.13 and 3.15 (standard library only), MCP specification revision 2026-07-28

## What you will build

You build an MCP server that talks over standard input and output (the stdio transport). It uses only the Python standard library. The server answers JSON-RPC 2.0 messages that arrive as one line each.

The server offers two tools with input schemas, and it serves a folder of Markdown notes as resources. It follows the newest specification revision, 2026-07-28. It also answers the older `initialize` handshake, because many clients still use it.

The tests start the server as a subprocess. They write protocol lines to its standard input and read the replies from its standard output. No network and no API key are needed.

## What you will learn

- Explain what problem MCP solves and name the three roles: host, client, and server.
- Read and write the JSON-RPC 2.0 messages of MCP, including the per-request `_meta` fields.
- Implement `server/discover`, `tools/list`, `tools/call`, `resources/list`, and `resources/read`.
- Return the right error type: a JSON-RPC error for a protocol problem and `isError: true` for a tool problem.
- Describe the Streamable HTTP transport and the authorization framework in outline.
- Name the main attacks on MCP systems and the defense for each one.
- Connect a server to Claude Code, and know how the Claude API uses MCP servers.

## Before you start

You need these skills:

- You can write Python functions, classes, and exceptions.
- You can read and write JSON, and you know the basic keywords of a JSON Schema.
- You can use pipes and a subprocess in Python.

Set up the project:

1. Open a terminal in the `project/` folder of this module.
2. Make sure that `python3 --version` prints 3.13 or newer.
3. Run `make test`. Most tests fail. This is the expected start state.
4. Search the files in `mcpserver/` for `TODO(`. Each task has a number.
5. Run the server by hand when the tasks are done:

```bash
mkdir -p notes && printf '# Hello\n' > notes/hello.md
python3 -m mcpserver --notes-dir notes
```

Then type one JSON line, for example the request in the section about `server/discover`, and press Enter.

## What MCP solves

An LLM application needs data and actions from many systems. Without a standard, each pair of application and system needs its own connector. MCP is an open protocol that replaces these connectors with one interface. The specification compares it to the Language Server Protocol, which did the same for programming-language tools.

MCP has three roles:

| Role | What it is | Example |
|---|---|---|
| Host | The LLM application that starts the connections | Claude Code, a chat application |
| Client | A connector inside the host. It talks to one server. | The MCP client code of the host |
| Server | A service that offers context and abilities | Your notes server |

A server can offer three kinds of feature:

- **Tools** are functions that the model can call. The model decides when to call them.
- **Resources** are data for the user or the model. The application decides when to load them.
- **Prompts** are templates that the user starts on purpose, for example a slash command.

A client can offer elicitation. With elicitation the server asks the user for more input. In the 2026-07-28 revision, sampling (the server asks the client for a model call) and roots (the client lists folders) are marked as deprecated.

## Messages: JSON-RPC 2.0

All MCP messages follow JSON-RPC 2.0. There are four kinds.

A request has an `id`, a `method`, and optional `params`. The `id` is a string or an integer. It must not be `null`.

```json
{"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}
```

A result response has the same `id` and a `result` object. In the 2026-07-28 revision, the result must have a `resultType` field. The value `"complete"` means that the request finished.

```json
{"jsonrpc": "2.0", "id": 1, "result": {"resultType": "complete", "tools": []}}
```

An error response has the same `id` and an `error` object with an integer `code` and a `message`. It can have a `data` field. If the server cannot read the `id`, it sends `"id": null`.

```json
{"jsonrpc": "2.0", "id": 1, "error": {"code": -32601, "message": "Method not found: x"}}
```

A notification has a `method` but no `id`. The receiver must not reply.

## What changed from the earlier revisions

Many servers and clients still use the earlier protocol versions, up to 2025-11-25. Know the difference, because you will meet both.

| Topic | 2025-11-25 and earlier ("legacy") | 2026-07-28 ("modern") |
|---|---|---|
| Start of a connection | The client sends `initialize`. The server answers. The client sends `notifications/initialized`. | There is no handshake. |
| Protocol version | Agreed once in `initialize` | Sent in every request, in `_meta` |
| Capabilities | Negotiated once for the session | Sent with every request, in `_meta` |
| State | A session lives as long as the connection | The protocol is stateless. A server must not use earlier requests to know the context. |
| Discovery | The result of `initialize` | The method `server/discover` |
| Result shape | No `resultType` | `resultType` is required. A missing value means `complete` for old servers. |
| Resource not found | Code `-32002` | Code `-32602` |
| HTTP sessions | Header `Mcp-Session-Id`, a GET stream | Removed |

A server that wants to serve both kinds of client is called dual-era. It looks at how the client opens the connection. A request with the modern `_meta` fields gets the modern behavior. An `initialize` request selects the legacy behavior for that process. The project server works this way.

A client that wants to talk to both kinds of server sends `server/discover` first on stdio. If it gets a result, or a modern error such as `UnsupportedProtocolVersion`, the server is modern. Any other answer means a legacy server. Then the client sends `initialize`.

Which revision the client of your tool speaks is not something this module can know. The dual-era design makes the server work in both cases.

## Per-request metadata and `server/discover`

Every modern request carries these fields in `params._meta`:

| Key | Required | Meaning |
|---|---|---|
| `io.modelcontextprotocol/protocolVersion` | Yes | The protocol version, for example `"2026-07-28"` |
| `io.modelcontextprotocol/clientCapabilities` | Yes | The client capabilities that matter for this request |
| `io.modelcontextprotocol/clientInfo` | No | Client name and version |

A request without a required field is malformed. The server must answer with the JSON-RPC error `-32602` (Invalid params).

If the server does not support the requested version, it answers with the error `-32022` (`UnsupportedProtocolVersion`). The `data` field lists the supported versions. The client then repeats the request with a version from the list.

```json
{"jsonrpc": "2.0", "id": 1, "error": {"code": -32022, "message": "Unsupported protocol version",
  "data": {"supported": ["2026-07-28", "2025-11-25"], "requested": "1900-01-01"}}}
```

Servers must implement `server/discover`. Clients may call it first to learn the versions, the capabilities, and the identity of the server. This is the request:

```json
{"jsonrpc": "2.0", "id": "discover-1", "method": "server/discover", "params": {"_meta": {
  "io.modelcontextprotocol/protocolVersion": "2026-07-28",
  "io.modelcontextprotocol/clientInfo": {"name": "ExampleClient", "version": "1.0.0"},
  "io.modelcontextprotocol/clientCapabilities": {}}}}
```

The result holds `supportedVersions`, `capabilities`, optional `instructions`, and the server name and version in `_meta["io.modelcontextprotocol/serverInfo"]`. The server declares `tools` and `resources` in `capabilities`.

The server adds the field `serverInfo` to each modern result. The specification says that clients must not use `serverInfo` or `clientInfo` for security decisions, because the sender reports them itself.

## The stdio transport

In the stdio transport, the client starts the server as a subprocess. The rules are short:

- The server reads messages from standard input and writes messages to standard output.
- A message is one JSON object on one line. A message must not contain a raw newline.
- The server must not write anything to standard output that is not a valid MCP message. Write logs to standard error.
- To stop, the client closes the standard input of the server. The server should then exit.
- The server must not write requests to standard output in the modern revision. It asks for more input in a result instead.

The code in `serve` is the whole transport:

```python
def serve(server, stdin, stdout):
    for line in stdin:
        line = line.strip()
        if not line:
            continue
        message, failure = parse_message(line)
        response = failure if failure is not None else server.handle(message)
        if response is not None:
            stdout.write(encode(response) + "\n")
            stdout.flush()
```

`json.dumps` with the default settings creates no raw newline. Newlines inside strings become `\n` escapes. Flush after each line, or the client waits for ever.

## Tools

A tool has a `name`, an optional `title`, a `description`, an `inputSchema`, and an optional `outputSchema`. The default dialect of the schemas is JSON Schema 2020-12. For a tool with no parameters, the specification recommends `{"type": "object", "additionalProperties": false}`.

Tool names should have 1 to 128 characters. They should use only letters, digits, underscore, hyphen, and dot.

The project has this tool:

```python
WORD_COUNT = {
    "name": "word_count",
    "title": "Word count",
    "description": "Count the words, characters, and lines of a text.",
    "inputSchema": {
        "type": "object",
        "properties": {"text": {"type": "string", "minLength": 1, "maxLength": 100000}},
        "required": ["text"],
        "additionalProperties": False,
    },
}
```

`tools/list` returns the tools. Return them in a fixed order. A fixed order helps clients to cache the list and helps the prompt cache of the model.

`tools/call` takes `name` and `arguments`. A successful result has a `content` array. Each item has a `type` such as `text`, `image`, `audio`, `resource_link`, or `resource`. A tool can also return `structuredContent`, a JSON value that follows its `outputSchema`. A tool that returns structured content should also return the same JSON as text.

```json
{"jsonrpc": "2.0", "id": 2, "result": {"resultType": "complete",
  "content": [{"type": "text", "text": "{\"words\": 3, \"characters\": 13, \"lines\": 2}"}],
  "structuredContent": {"words": 3, "characters": 13, "lines": 2}, "isError": false}}
```

### Two kinds of error

MCP separates two kinds of tool error. This is one of the most important rules.

| Kind | Examples | How to report |
|---|---|---|
| Protocol error | Unknown tool, a malformed request, a server fault | JSON-RPC `error` object. An unknown tool gets code `-32602`. |
| Tool execution error | Invalid arguments, an API failure, a business rule | A normal `result` with `isError: true` and a helpful text |

The model can fix a tool execution error. It reads the text and calls the tool again with better input. It cannot fix a protocol error. So write error text that tells the model what to change. The project says "The temperature is below absolute zero. Check the value and the unit."

The server must validate all tool inputs. The project has its own small validator for JSON Schema. It supports `type`, `enum`, `minimum`, `maximum`, `minLength`, `maxLength`, `items`, `properties`, `required`, and `additionalProperties`. A Python `bool` is a subclass of `int`, so the validator must reject `True` for an integer.

## Resources

A resource is data that has a URI. The project serves the Markdown files of a folder with URIs such as `note:///alpha`.

`resources/list` returns objects with `uri`, `name`, and an optional `mimeType`. `resources/read` takes a `uri` and returns a `contents` array. Each item has the `uri`, a `mimeType`, and `text` or a base64 `blob`.

```json
{"jsonrpc": "2.0", "id": 2, "result": {"resultType": "complete",
  "contents": [{"uri": "note:///alpha", "mimeType": "text/markdown", "text": "# Alpha\n"}]}}
```

If a resource does not exist, the server must return the error `-32602` and may put the URI in `data`. The server must never return an empty `contents` array for a missing resource. An empty array could also mean an empty file.

The specification requires servers to validate all resource URIs and to sanitize file paths. The project uses a strict pattern, `^note:///([a-z0-9][a-z0-9-]*)$`. The pattern cannot match `..` or a slash, so a path traversal is not possible. The project also checks the resolved parent folder, because a symbolic link can point outside the folder.

Resources are application-driven. The host decides which resource goes into the context of the model. Tools are model-driven. Choose the type by who decides.

## Prompts in outline

A prompt is a named template that the user chooses on purpose. The methods are `prompts/list` and `prompts/get`. Claude Code shows the prompts of MCP servers as slash commands. The project does not implement prompts. The server does not declare the `prompts` capability, so it answers `prompts/list` with `-32601`.

## Error codes

| Code | Name | Use |
|---|---|---|
| `-32700` | Parse error | The line is not valid JSON. The `id` is `null`. |
| `-32600` | Invalid Request | The JSON is not a valid request object |
| `-32601` | Method not found | Unknown method |
| `-32602` | Invalid params | Bad or missing parameters, an unknown tool, a missing resource, a missing required `_meta` field |
| `-32603` | Internal error | A fault in the server. Do not put the details in the message. |
| `-32020` | HeaderMismatch | HTTP headers do not match the body |
| `-32021` | MissingRequiredClientCapability | The request needs a capability that the client did not declare |
| `-32022` | UnsupportedProtocolVersion | The server does not support the requested version |

The range `-32020` to `-32099` belongs to the MCP specification. A server must not use a code from this range that the specification does not define. The old code `-32002` (resource not found) must not be emitted by a modern server.

## Streamable HTTP in outline

The second standard transport is Streamable HTTP. The server has one HTTP endpoint, for example `https://example.com/mcp`. The client sends each JSON-RPC message as a new `POST`. The server answers with one JSON object or with a stream of server-sent events.

Important rules of the 2026-07-28 revision:

- Each request has the header `MCP-Protocol-Version`. It must match the version in `_meta`. A mismatch gives HTTP 400 and the error `-32020`.
- The headers `Mcp-Method` and `Mcp-Name` mirror the method and the tool name or resource URI. Gateways can route on them.
- The server must validate the `Origin` header and answer 403 if it is not valid. This stops DNS rebinding.
- A local server should bind to `127.0.0.1`, not `0.0.0.0`.
- Protocol-level sessions and the standalone GET stream were removed.

## Authorization in outline

Authorization is optional. It applies to HTTP transports. A stdio server should not use it and should read credentials from the environment.

The framework is based on OAuth 2.1 (an IETF draft). The MCP server is an OAuth resource server. The MCP client is an OAuth client. A separate authorization server issues tokens.

The flow in short:

1. The client sends a request without a token. The server answers 401 and a `WWW-Authenticate` header with a `resource_metadata` URL.
2. The client reads the Protected Resource Metadata (RFC 9728) and finds the authorization server.
3. The client registers. The preferred way is a Client ID Metadata Document. Dynamic client registration is deprecated.
4. The client uses PKCE and the `resource` parameter (RFC 8707) to ask for a token for this MCP server only.
5. The client sends the token in the header `Authorization: Bearer ...` on every request. A token never goes in the URL.

The server must accept only tokens that were issued for itself. This rule is the base of the defense against token passthrough.

## Security: the main attacks

The specification warns that tools are arbitrary code execution, and that tool descriptions and annotations are untrusted unless the server is trusted. The practical risks are these.

**Tool poisoning.** A malicious or compromised server writes tool descriptions that contain hidden orders for the model. Treat all server-provided text as untrusted input. Show the tool inputs to the user. Pin and review the servers that you add.

**Confused deputy.** An MCP proxy server uses one static client ID with a third-party authorization server. An attacker registers a client and reuses the consent cookie of the user. The proxy must ask for consent for each client, store it on the server, check the exact `redirect_uri`, and validate `state`.

**Token passthrough.** The server accepts a token that was not issued for it and forwards it to another API. This breaks audit and trust boundaries. The specification forbids it. Validate the audience.

**Server-side request forgery (SSRF).** A malicious server puts internal URLs in the OAuth metadata. The client then calls them. Block private and link-local ranges, require HTTPS, check each redirect, and consider an egress proxy.

**State handle hijacking.** A server that keeps state returns a handle such as a basket id. An attacker guesses the handle. Make handles random, bind them to the authenticated user, and never treat a handle as proof of identity.

**Local server compromise.** A one-click configuration can run any command with the rights of the user. Show the exact command and ask for consent. Prefer stdio, which only the client can reach. Sandbox the process.

**Scope inflation.** A token with scopes such as `files:*` makes a leak much worse. Start with minimal scopes and ask for more when needed.

For the server that you build, the defenses are in the code: strict URI patterns, schema validation of tool input, no details in internal errors, nothing but protocol messages on standard output, and a human in the loop for dangerous tools.

## How Claude Code uses MCP servers

Claude Code is an MCP host. You add a server with `claude mcp add`. For a stdio server, put the options before `--` and the command after it:

```bash
claude mcp add notes -- python3 -m mcpserver --notes-dir /path/to/notes
claude mcp add --transport http example https://example.com/mcp
claude mcp list
claude mcp get notes
claude mcp remove notes
```

A server has a scope. The scope `local` is the default and is private to you in the current project. The scope `project` writes a `.mcp.json` file that the team shares. The scope `user` applies to all your projects. Set it with `--scope`.

A `.mcp.json` file for the project server looks like this:

```json
{
  "mcpServers": {
    "notes": {
      "command": "python3",
      "args": ["-m", "mcpserver", "--notes-dir", "./notes"]
    }
  }
}
```

Claude Code asks you to approve a project-scoped server before it uses it. In the session, `/mcp` shows the status of the servers.

Tool names of MCP servers have the form `mcp__<server>__<tool>`. Use these names in permission rules, in hook matchers, and in the `tools` field of a sub-agent. For example, the rule `mcp__notes__word_count` allows one tool.

NOT RUN: the commands above change the Claude Code configuration, so the tests and this module do not run them. Run them yourself on your machine.

## How the Claude API uses MCP servers

The Claude API has an MCP connector. You pass `mcp_servers` and a matching `mcp_toolset` entry in `tools` on a Messages API request. It is in beta and needs the header `mcp-client-2025-11-20`. It supports only tool calls from the MCP feature set. The server must be reachable over HTTP. A local stdio server cannot be connected directly.

```json
{
  "model": "claude-opus-5-5",
  "max_tokens": 1000,
  "messages": [{"role": "user", "content": "What tools do you have available?"}],
  "mcp_servers": [{"type": "url", "url": "https://example.com/mcp", "name": "example-mcp", "authorization_token": "TOKEN"}],
  "tools": [{"type": "mcp_toolset", "mcp_server_name": "example-mcp"}]
}
```

For a local server or for more MCP features, run your own MCP client. The Python SDK has helpers that convert MCP tools, prompts, and resources into API types. They need `pip install anthropic[mcp]`.

In Managed Agents, you declare MCP servers on the agent. Credentials come from a vault for each session, so secrets stay out of the agent definition.

## Project tasks

Work in the `project/` folder. Run `make test` after each task.

1. **Framing** (`mcpserver/jsonrpc.py`, `parse_message`). Return `(message, None)` for a valid message. Return an error response for bad JSON (`-32700`, id `null`) and for an invalid request (`-32600`). Check `jsonrpc`, `method`, and the type of `id`.
2. **Schema validator** (`mcpserver/schema.py`, `validate`). Return a list of error strings with paths. Reject a boolean where an integer or a number is expected.
3. **Request metadata** (`mcpserver/protocol.py`, `check_meta`). Raise `-32602` for a missing version or capabilities. Raise `-32022` with `supported` and `requested` for an unknown version.
4. **Tool call** (`mcpserver/server.py`, `call_tool`). Unknown tool is a protocol error. Invalid arguments and a `ToolFailure` are results with `isError: true`. A success has text, `structuredContent`, and `isError: false`.
5. **Resources** (`mcpserver/notes.py`, `list_resources` and `read`). Use the strict URI pattern. Refuse a symbolic link that leaves the folder. Raise `NoteNotFound` for everything else.
6. **Serve loop** (`mcpserver/server.py`, `serve`). One line in, at most one line out. Skip blank lines. Flush each reply. Stop at the end of the input.

## Run the tests

```bash
make test
```

In `solution/`, the last line of the output is:

```text
60 passed, 0 failed
```

In `project/` before you start, almost all tests fail. The count must reach `60 passed, 0 failed` when you finish all tasks. Each test that needs the server starts a new subprocess. A run takes a few seconds.

## Common mistakes

- You print a log line or a debug message to standard output. This breaks the protocol. Use standard error.
- You forget to flush after a reply. The client waits for ever.
- You put a raw newline inside a message. Use `json.dumps` without `indent`.
- You report bad tool arguments as a JSON-RPC error. Report them as a tool result with `isError: true`, so the model can fix the call.
- You return an empty `contents` array for a missing resource.
- You build a file path from the URI with string joins. Use a strict pattern and check the resolved path.
- You keep state in the server process between requests. The modern protocol is stateless. Use explicit handles.
- You trust the text of a tool description from a server that you did not write.

## Going further

- Add `resources/templates/list` with the template `note:///{name}`.
- Add a prompt, `prompts/list` and `prompts/get`, and declare the `prompts` capability.
- Add a maximum size for one input line and answer too-long lines with `-32600`.
- Write a small client that sends `server/discover` first and falls back to `initialize` after any other answer.

## Verification status

- The server implements MCP revision 2026-07-28 (stateless requests, `server/discover`, `resultType`) and the earlier handshake of revision 2025-11-25 (`initialize`, `notifications/initialized`).
- `make test` in `solution/`: `60 passed, 0 failed`.
- `make test` in `project/`: builds; `2 passed, 58 failed`.
- `make test` of the solution in a `python:3.13-slim` container and a `python:3.15-slim` container (no network): `60 passed, 0 failed` in both.
- `diff -r` of the `tests/` folders of `project/` and `solution/`: no difference.
- NOT RUN: `claude mcp add`, because it changes the Claude Code configuration of the machine.
- NOT RUN: a test against a real MCP client. Not confirmed: which revision the MCP client of Claude Code speaks. The server answers both.
- NOT RUN: the HTTP transport and the OAuth flow. This module describes them only.

## Sources

- https://modelcontextprotocol.io/specification/latest - the newest revision is 2026-07-28; roles, features, key security principles; the deprecation of sampling and roots (checked 2026-12-16).
- https://modelcontextprotocol.io/specification/2026-07-28/basic.md - JSON-RPC message shapes, `resultType`, error codes `-32020` to `-32022`, statelessness, the `_meta` keys, and JSON Schema 2020-12 as the default dialect (checked 2026-12-16).
- https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning.md - no handshake, `UnsupportedProtocolVersionError`, legacy and dual-era behavior (checked 2026-12-16).
- https://modelcontextprotocol.io/specification/2026-07-28/server/discover.md - the `server/discover` request and result (checked 2026-12-16).
- https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/stdio.md - newline framing, standard output and standard error rules, shutdown, and the backward-compatibility probe (checked 2026-12-16).
- https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http.md - POST-only endpoint, the headers `MCP-Protocol-Version`, `Mcp-Method`, `Mcp-Name`, Origin validation, removed sessions (checked 2026-12-16).
- https://modelcontextprotocol.io/specification/2026-07-28/server/tools.md - tool fields, `structuredContent`, `outputSchema`, protocol errors and `isError` results, security duties (checked 2026-12-16).
- https://modelcontextprotocol.io/specification/2026-07-28/server/resources.md - `resources/list`, `resources/read`, the error code `-32602`, no empty `contents`, path sanitizing (checked 2026-12-16).
- https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization.md - OAuth 2.1 base, RFC 9728, RFC 8707, PKCE, Client ID Metadata Documents, deprecated dynamic registration, token audience rule (checked 2026-12-16).
- https://modelcontextprotocol.io/specification/2026-07-28/basic/security_best_practices.md - confused deputy, token passthrough, SSRF, state handle hijacking, local server compromise, scope minimization (checked 2026-12-16).
- https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle.md - the earlier `initialize` request and result and `notifications/initialized` (checked 2026-12-16).
- https://code.claude.com/docs/en/mcp.md - `claude mcp add` syntax, scopes, `.mcp.json`, tool names `mcp__<server>__<tool>`, the approval of project servers (checked 2026-12-16).
- https://platform.claude.com/docs/en/agents-and-tools/mcp-connector - the MCP connector, the beta header `mcp-client-2025-11-20`, `mcp_servers` and `mcp_toolset`, tool calls only, HTTP only (checked 2026-12-16).
- https://platform.claude.com/docs/en/managed-agents/overview - Managed Agents can use MCP servers (checked 2026-12-16).
- Not confirmed on a web page: the SDK helpers for MCP in the Claude Python SDK (`anthropic[mcp]`). They come from the Claude API reference files that are installed with Claude Code.
- The term "tool poisoning" is common industry wording. The specification states the related rule that tool descriptions and annotations are untrusted.

Content without a source is the author's own design.
