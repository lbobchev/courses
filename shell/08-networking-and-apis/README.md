# Networking and APIs from the command line: curl, jq, and safe secrets

> **Level:** Intermediate · **Time:** 4-5 hours · **Tested with:** bash 5.2, curl 8.14, jq 1.7, wget 1.25 (optional), python3 3.13

## What you will build

You will call a local test API with `curl`, read the replies with `jq`, and handle errors in the right way.
You will solve 15 tasks: status codes, failures, downloads, headers, JSON posts, file uploads, retries, time-outs, and redirects.
You will also write two small tools.
`bin/call_api.sh` sends a request with a token, and does not put the token in the command line.
`bin/redact.sh` removes secrets from a log or a trace before you show it to a person or a model.

The test runner starts the test API on `127.0.0.1` with a free port. No test uses the internet.

## What you will learn

- Choose `curl` options for a script: quiet, but with error messages.
- Read the HTTP status code and the exit code of `curl`.
- Treat HTTP errors as failures with `-f` or `--fail-with-body`.
- Send JSON, form data, and files, and know the danger of `-F` with `@`.
- Retry only when it is safe, and set time limits.
- Filter JSON with `jq`, and pass values with `--arg`.
- Keep secrets out of command lines, history, and logs.

## Before you start

You need these skills:

- You can run a command and read its exit code.
- You know what an HTTP request, a header, and a status code are.
- You can read a short JSON document.

Setup:

1. Open a terminal in the module folder and run `cd project`.
2. Make sure that `bash`, `curl`, `jq`, `python3`, and `make` exist. `wget` is optional.
3. Run `make test`. All tasks fail at the start.
4. Edit `tasks.sh` and the two scripts in `bin/`. Replace each `TODO(n)` with working code.
5. Run `make test` until the last line says `15 passed, 0 failed`.

The runner sets `BASE` from the variable `PORT`. It also unsets the proxy variables and sets `NO_PROXY=127.0.0.1`.
A test of `wget` is skipped when `wget` is not installed. The runner prints `skip` for it.

## Why networking matters for agents

An agent harness (the program that runs the model and its tools) usually has no browser.
It calls an API with `curl` and reads the reply as text.
These points follow from that:

1. The output goes to a program or to a model. Print only what is needed.
2. A command must end. Set a time limit on every call.
3. A script must see an error. A reply with status 404 is a success for `curl` unless you ask for more.
4. A command line and its output can end up in a log, in the shell history, and in the context of a model. Do not put a secret there.

This module describes the general pattern. A specific product can differ (not confirmed for any named product).

## curl in scripts: the base options

```bash
curl -sS "$BASE/users.json"
```

- `-s` (`--silent`) hides the progress meter and the error messages.
- `-S` (`--show-error`) shows an error message when `-s` is on.
- Use `-sS` together. You get no meter and you still see errors.

`-f` is described below. A good default for a script is:

```bash
curl -sSf --max-time 10 --connect-timeout 5 "$url"
```

Quote the URL. An `&` or a `?` in an unquoted URL has a meaning for the shell.

## Status codes and exit codes

Two numbers describe a call. They are not the same thing.

- The HTTP status code comes from the server: 200, 404, 503.
- The curl exit code comes from `curl`: 0 for success, 22 for an HTTP error with `-f`, 28 for a time-out, 7 for a refused connection.

Without `-f`, `curl` exits with 0 when it gets any HTTP reply, also a 404 or a 500.

To print only the status code, use `-w` (`--write-out`) and throw the body away:

```bash
curl -s -o /dev/null -w '%{http_code}\n' "$BASE/missing"
```

```text
404
```

`-o /dev/null` discards the body. `%{http_code}` prints the code after the transfer.
`-w` can also print `%{redirect_url}`, `%{url_effective}`, `%{time_total}`, and `%{size_download}`.

Three ways to treat HTTP errors:

| Option | Exit code for status 400 and above | Body |
| --- | --- | --- |
| none | 0 | printed |
| `-f` (`--fail`) | 22 | not printed |
| `--fail-with-body` | 22 | printed |

```bash
code=0
curl -sSf -o /dev/null "$BASE/missing" 2>/dev/null || code=$?
echo "curl exit: $code"
```

```text
curl exit: 22
```

Use `--fail-with-body` when the error body explains the problem, as many JSON APIs do.
Always set `code=0` and use `|| code=$?` when the script runs with `set -e`.

## Download to a file

```bash
curl -sS -o users_copy.json "$BASE/users.json"
wc -c < users_copy.json
jq length users_copy.json
```

`-o <file>` writes the reply to a file. `-O` uses the name from the URL.
Download first, then read. This lets you check the file size and validate it before you use it.
If a download can fail in the middle, write to a temporary file and rename it when `curl` ends with 0.

## Headers and authentication

`-H` adds a header:

```bash
curl -sS -H "Authorization: Bearer $API_TOKEN" "$BASE/auth"
```

The shell expands `$API_TOKEN` before `curl` starts.
So the token is now part of the argument list of the `curl` process.
Other users on the same machine can read the argument list with `ps`, and a harness often records the command text.
The next sections show safer ways.

## Send data: JSON, forms, and files

### JSON

```bash
curl -sS --data '{"a":1}' -H 'Content-Type: application/json' "$BASE/echo" |
  jq -r '.method, .content_type, .body'
```

`--data` sends the text as a `POST` body. It sets a form content type unless you add your own header.
Add `-H 'Content-Type: application/json'` for JSON.
Build JSON with `jq`, and not with string joins, so that quotes in a value cannot break the document:

```bash
jq -n --arg name "$name" '{name: $name}' | curl -sS --data @- -H 'Content-Type: application/json' "$url"
```

`--data @-` reads the body from standard input.
`--data-urlencode` encodes a value for a form field.

### Multipart forms: -F and --form-string

`-F name=value` sends a multipart form field.
In `-F`, a value that starts with `@` means "send this file". A value that starts with `<` means "read the text from this file".
`--form-string` sends the value as plain text, and does not give a special meaning to `@` or `<`.

```bash
curl -sS -F 'note=@secret.txt' "$BASE/upload"
curl -sS --form-string 'note=@secret.txt' "$BASE/upload"
```

```text
{"has_filename": true, "has_literal_at": false}
{"has_filename": false, "has_literal_at": true}
```

The first call uploads the file `secret.txt`. The second call sends the text `@secret.txt`.
Use `--form-string` when the value comes from a user, a model, or a file that you do not control.
With `-F`, a value such as `@/etc/passwd` makes `curl` read a local file and send it.

## Retries and time limits

`--retry <n>` repeats a transfer after a transient error.
The curl manual defines a transient error as a time-out, an FTP 4xx reply, or an HTTP 408, 429, 500, 502, 503, or 504 reply.
Without `--retry-delay`, `curl` waits 1 second, then doubles the wait for each retry.
A value of 0 for `--retry-delay` selects the default back-off.
`curl` follows a `Retry-After` header when the server sends one.

```bash
curl -sSf --retry 3 --retry-delay 1 "$BASE/flaky?key=task8"
```

```text
{"attempt": 3}
```

The server returns 503 two times. The third try works.
Add `-f` so that the bodies of the failed tries are not printed.
`--retry-all-errors` retries on any error. Do not use it for a request that changes data, because the server can run the request two times.
Only retry a request that is idempotent: a request that has the same effect when it runs more than one time. `GET` is. A `POST` that creates an order is not.

Time limits:

| Option | Limit |
| --- | --- |
| `--connect-timeout <s>` | The connection phase only |
| `--max-time <s>` | The whole transfer. With `--retry`, the counter starts again for each try |
| `--retry-max-time <s>` | The total time for all tries |

```bash
code=0
curl -sS --max-time 1 "$BASE/slow" 2>/dev/null || code=$?
echo "curl exit: $code"
```

```text
curl exit: 28
```

Exit code 28 means a time-out. A call without a limit can block an agent for ever.

## Redirects

`curl` does not follow a redirect unless you add `-L`.

```bash
curl -s -o /dev/null -w '%{http_code} %{redirect_url}\n' "$BASE/redirect"
curl -sL -o /dev/null -w '%{http_code} %{url_effective}\n' "$BASE/redirect"
```

The first call prints `302` and the new URL. The second call follows it and prints `200` and the final URL.
Use `--max-redirs <n>` to limit the number of redirects. Be careful with `-L` and credentials: do not send a token to a host that you did not choose.

## jq on replies

`jq` reads JSON and prints a result. Useful forms:

```bash
jq -r '.[].name'                                   # one value per line, no quotes
jq -c '.[0]'                                       # compact, one line
jq -r --arg role dev '.[] | select(.role == $role) | .name'
jq 'map(.id) | add'                                # compute
jq -e '.status == "ok"'                            # exit code 1 if false or null
```

`--arg name value` passes a shell value to `jq` as a string. Never build the filter by pasting a shell variable into it.
`-e` sets the exit code from the result, so you can use `jq` in an `if`.
`-r` is for text that you want to use in the shell. Without `-r`, strings keep their JSON quotes.
Check with `jq -e . file.json >/dev/null` that a file is valid JSON.

## wget

`wget` is a second download tool. It is not always installed.

```bash
wget -q -O - "$BASE/hello.txt"
```

`-q` is quiet. `-O -` writes to standard output.
`wget` exits with 8 when the server returns an error status such as 404.
Prefer `curl` in scripts, because `curl` is on more systems and has better control of headers and codes.
The tests skip the `wget` task if `wget` is missing.

## Keep secrets out of command lines

A secret can leak in four places:

1. The argument list. `ps` shows it.
2. The shell history. A person who types a token in a command saves it in `~/.bash_history`.
3. The output. A verbose trace (`-v`) prints the `Authorization` header.
4. The context of a model. The harness can send the command and its output to the model provider.

Rules:

- Keep the secret in an environment variable that the harness or a secret store sets. Never write it as a literal in a command.
- Do not pass the secret in an argument. An environment variable is not in the argument list of `curl`, but `$VAR` in `-H "...$VAR"` is expanded into the argument.
- Pass the header through a configuration file on standard input.

```bash
printf 'header = "Authorization: Bearer %s"\n' "$API_TOKEN" |
  curl -sS --fail-with-body --max-time 5 --config - "http://127.0.0.1:${PORT:?}$path"
```

`printf` is a shell built-in, so the token is not in the argument list of any process.
`--config -` (also `-K -`) tells `curl` to read its options from standard input.
curl also accepts `-H @file`, which reads header lines from a file. Keep that file private with `chmod 600`.

The test for this rule uses a shim: a tiny `curl` in `shim/` that writes its arguments to `argv.log` and then calls the real `curl`.
The test prints how many times the token appears in `argv.log`. It must be 0.

`bin/call_api.sh` also stops with exit code 2 and a clear message when the variable is empty.

### Redact before you share

Before you show a trace or a log to a person or to a model, remove the secrets:

```bash
sed -E \
  -e 's/(Authorization: *(Bearer|Basic) +)[^[:space:]]+/\1***/I' \
  -e 's/([?&](token|key|api_key|password)=)[^&[:space:]]*/\1***/g'
```

This is a filter for known patterns. It does not find every secret.
Treat a redaction filter as a second line of defense.
The first line is to keep the secret out of the output.
The test fixtures use fake values (`example-token-123`). Never put a real secret in a test file.

## Proxy settings

`curl` reads `http_proxy`, `https_proxy`, and `no_proxy` from the environment.
In a company network, a proxy can break calls to `127.0.0.1`.
Set `NO_PROXY=127.0.0.1` (the test runner does this), or add `--noproxy '*'`.
The option `--noproxy` overrides the `no_proxy` variable.

## Coming from another language

Python: `urllib.request` is in the standard library. `requests` is a package. Both raise or return an object, and you choose how to handle a 404.
JavaScript: `fetch` does not reject on a 404. You must check `response.ok`. This is the same as `curl` without `-f`.
In each language the same rules apply: set a time-out, check the status, and keep the token out of the log.

## Project tasks

1. Print the names from `users.json` with `jq -r`.
2. Print only the status code of a missing URL.
3. Make `curl -f` fail and print its exit code.
4. Download a file with `-o`. Print its size and its number of users.
5. Print the status without a token. Send the token from the environment and print the body.
6. Post JSON and print three fields of the echo.
7. Upload with `-F` and with `--form-string` and compare the replies.
8. Retry a flaky endpoint.
9. Stop a slow call with `--max-time` and print the exit code.
10. Show the redirect without `-L` and with `-L`.
11. Filter users with `jq --arg`.
12. Write `bin/call_api.sh` so that the token is not in `argv.log`.
13. Write `bin/redact.sh`.
14. Download with `wget` and print its exit code for a 404.
15. Use `--fail-with-body` and print the body and the exit code.

## Run the tests

```bash
cd solution
make test
```

Expected last line: `15 passed, 0 failed`.
In `project/`, `make test` prints `0 passed, 15 failed` before you start.
`make clean` removes temporary files.

## Common mistakes

- You use `curl -s` without `-S`. Errors are silent.
- You trust the exit code 0 of `curl` and forget that a 500 reply is not an error without `-f`.
- You put the token in `-H "Authorization: Bearer $TOKEN"` in a command that is logged.
- You use `-F` with a value that you did not write, and `curl` reads a local file.
- You use `--retry-all-errors` for a `POST` and create two orders.
- You call an API without `--max-time`.
- You build JSON with `echo` and a variable. A quote in the value breaks the JSON.
- You forget to quote a URL that contains `&`.

## Going further

- Add the option `--json` of newer curl versions to task 6 and compare it with `--data`.
- Write `bin/api_get.sh` that retries only on 429 and 503 and reads the `Retry-After` header with `curl -D -`.
- Extend `redact.sh` to hide cookies and `Set-Cookie` headers.
- Use `curl --trace-ascii -` on a call and redact the result.

## Verification status

- `make test` in `solution/`: `15 passed, 0 failed` (curl 8.14, jq 1.7, bash 5.2, python3 3.13.5, run twice).
- `make test` in `project/`: `0 passed, 15 failed`.
- The `tests/` folders of `project/` and `solution/` are identical.
- Task 14 runs only when `wget` exists. It ran on the author's machine.
- NOT RUN: the `--json` option (not used in a test).
- NOT RUN: any call to a real network host. All tests use `127.0.0.1`.

## Sources

- `curl --manual` of curl 8.14 on the author's machine: `--retry` transient errors and back-off, `--retry-delay`, `--retry-all-errors`, `Retry-After`, `-w` variables `http_code`, `redirect_url`, `url_effective`, and the `--json` option (checked 2026-12-16).
- https://curl.se/docs/manpage.html - `-F` and `--form-string`, `--config -`, `-H @file`, `-f`, `--fail-with-body`, `--connect-timeout`, `--data-urlencode`, `--noproxy`, `--max-time` and `--retry` (checked 2026-12-16; the page is long, and the exit codes 7, 22, and 28 are not confirmed on this page. The tests show 22 and 28, and the code 7 is not confirmed).
- https://docs.python.org/3/library/http.server.html - the Python `http.server` module is not for production (checked 2026-12-16).
- The pattern of agent harnesses is a general description, not confirmed for any product.

Content without a source is the author's own design.
