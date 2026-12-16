# Security Misconfiguration: Secure Defaults, Headers, Cookies, CORS, and Errors

> **This lab is for authorized, local use only.** The starter server in `project/` has planted misconfigurations. It runs only on `127.0.0.1` with a port that the kernel picks. The auditor sends one `GET` request to the URL that you give it. Use it only on systems that you own or that you may test.

> **Level:** Intermediate · **Time:** 4-5 hours · **Tested with:** Python 3.13 (standard library only); OWASP Top 10:2025; OWASP HTTP Headers Cheat Sheet; OWASP CSP Cheat Sheet

## What you will build

You build two parts.

1. `auditor.py`, a tool that reads one HTTP response and reports weak settings. It checks the Content-Security-Policy, the transport and browser headers, the cookie attributes, the CORS headers, the cache rules, and signs of information disclosure (a version banner, a stack trace, a directory listing). It prints findings with a rule id and a severity. The exit code is 1 when it finds a problem.
2. `sample_server.py`, a small web server. In the starter, it is misconfigured on purpose. You harden it until the auditor reports no finding on any of its routes.

## What you will learn

- Explain why Security Misconfiguration is A02:2025, and name the usual causes.
- Set the security response headers, and explain what each one does.
- Write a Content-Security-Policy and know which values weaken it.
- Set cookie attributes: `HttpOnly`, `Secure`, `SameSite`, and the `__Host-` prefix.
- Configure CORS with an allowlist, and explain why CORS is not access control.
- Return safe error pages and log the detail on the server.
- Turn off directory listings and version banners.
- Build a repeatable check that finds a regression.

## Before you start

Prerequisites (skills):

- You know what an HTTP request, a response header, and a cookie are.
- You can read Python and a small `http.server` program.
- You can run `make` in a terminal.

Setup:

1. Install Python 3.13 or newer and `make`.
2. Open a terminal in `project` (your work) or in `solution` (the answer).
3. Run `make test`.
4. Optional: start the sample server with `python3 sample_server.py .` and run `python3 auditor.py http://127.0.0.1:<port>/` from a second terminal. The server prints its port.
5. Run `make clean` when you finish.

## 1. What security misconfiguration is

A system is **misconfigured** when a setting leaves it open to attack. The code can be correct. The settings are wrong.

The OWASP Top 10:2025 lists it as A02:2025, Security Misconfiguration. The category rose from fifth place in the previous edition. The OWASP page says that all tested applications had some form of misconfiguration.

Typical causes:

- No hardening of the system. Defaults are used as they are.
- Unneeded features, sample files, and default accounts stay enabled.
- Error messages show internal detail.
- Security headers and settings have weak values or are missing.
- Debug code or debug mode runs in production.
- Secrets are hard-coded or stored in a configuration file.
- Cloud storage and services have permissive settings.

The page lists 16 mapped weakness types. This module covers the web ones:

| CWE | Name | Section |
|---|---|---|
| CWE-489 | Active Debug Code | 7 |
| CWE-614 | Sensitive Cookie in HTTPS Session Without `Secure` Attribute | 5 |
| CWE-1004 | Sensitive Cookie Without `HttpOnly` Flag | 5 |
| CWE-942 | Permissive Cross-domain Policy with Untrusted Domains | 6 |
| CWE-16 | Configuration | the whole module |
| CWE-611 | XML External Entity Reference | not covered here (see Going further) |

The prevention advice of OWASP has a common idea: make the hardening **repeatable and automatic**. Remove what you do not use. Review settings with each patch. Send security headers. Handle errors in one central place. Use short-lived credentials and not hard-coded secrets.

## 2. Secure by default

A **secure default** means that the safe setting is the one that you get when you do nothing. The user must act to make the system less safe, not the reverse.

Rules for your own code and services:

1. Start closed. Features, ports, and routes are off until you turn them on.
2. Make the production configuration the default. Put development settings behind an explicit flag.
3. Have one configuration for each environment, in version control, and review changes.
4. Use the same hardened base image or template for all services.
5. Test the settings. A check that runs in the pipeline finds a regression on the day that it happens.

The auditor of this module is such a check. It turns a list of recommendations into a test.

## 3. Security response headers

A browser follows rules from response headers. The OWASP HTTP Headers Cheat Sheet recommends these values. Check the cheat sheet again before you deploy, because the advice changes.

| Header | Recommended value | What it does |
|---|---|---|
| `Content-Security-Policy` | A policy with a strict `script-src` and `frame-ancestors` (see section 4) | Limits which scripts, frames, and other resources the page may load |
| `Strict-Transport-Security` | `max-age=63072000; includeSubDomains; preload` | Tells the browser to use HTTPS only |
| `X-Content-Type-Options` | `nosniff` | Stops the browser from guessing the content type |
| `Referrer-Policy` | `strict-origin-when-cross-origin` | Limits the URL data in the `Referer` header |
| `Permissions-Policy` | Turn off unused features, for example `geolocation=(), camera=(), microphone=()` | Limits browser features for the page |
| `X-Frame-Options` | `DENY` (or use CSP `frame-ancestors`) | Stops clickjacking in older browsers |
| `Cross-Origin-Opener-Policy` | `same-origin` | Isolates the browsing context group |
| `Cross-Origin-Resource-Policy` | `same-site` | Limits who may load your resources |
| `Cache-Control` | `no-store` for sensitive responses | Stops caches from keeping private data |
| `Server` | Remove it, or use a neutral value | Hides the software and the version |
| `X-Powered-By` | Remove it | Hides the framework |
| `X-XSS-Protection` | Do not set it | The old browser filter is gone. Use CSP |

Notes:

- **HSTS** works only on HTTPS responses. A browser ignores it on HTTP. The auditor checks HSTS only when the response came over HTTPS. A `max-age` of one year (31536000 seconds) is the minimum that the auditor accepts. The value `preload` is a commitment: removal from the browser preload lists is slow. Read the preload requirements before you add it. The sample server sends `max-age=63072000; includeSubDomains` and leaves out `preload`.
- **nosniff** needs a correct `Content-Type` on every response. If the type is wrong, the browser now refuses to run the file.
- **Cache-Control**: the auditor requires `no-store` on any response that sets a cookie.
- **Server banner**: hiding the version is not a protection. It only saves the attacker a little time. Keep the software up to date. The auditor still reports a version string, because it is free to remove.

The sample server sends this set on every response:

```python
def security_headers(https):
    headers = {
        "Content-Security-Policy": "default-src 'self'; script-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'",
        "X-Content-Type-Options": "nosniff",
        "Referrer-Policy": "strict-origin-when-cross-origin",
        "Permissions-Policy": "geolocation=(), camera=(), microphone=()",
        "Cross-Origin-Opener-Policy": "same-origin",
        "Cache-Control": "no-store",
    }
    if https:
        headers["Strict-Transport-Security"] = "max-age=63072000; includeSubDomains"
    return headers
```

The flag `https` is true when TLS ends at a reverse proxy in front of the server. The server itself speaks plain HTTP in this lab.

## 4. Content-Security-Policy

**Content-Security-Policy** (CSP) is a header that lists the sources from which a page may load scripts, styles, images, frames, and more. Its main job is to reduce the damage of cross-site scripting (XSS). The OWASP CSP Cheat Sheet says that CSP must be an added layer, and not the only XSS defense.

A policy is a list of directives that are separated by `;`. Each directive has a name and a list of sources:

```
Content-Security-Policy: default-src 'self'; script-src 'self'; object-src 'none'; frame-ancestors 'none'
```

Important directives:

| Directive | Controls |
|---|---|
| `default-src` | The fallback for the fetch directives that you do not set |
| `script-src` | Where scripts may come from |
| `object-src` | Plug-ins. Use `'none'` |
| `base-uri` | The allowed values of the `<base>` element. Use `'self'` or `'none'` |
| `form-action` | The targets of forms |
| `frame-ancestors` | Who may put your page in a frame. It does **not** fall back to `default-src` |

Two ways to write a good `script-src`:

1. **The baseline policy.** `default-src 'self'; frame-ancestors 'self'; form-action 'self'`. It blocks inline scripts and styles. It is easy to deploy if your pages have no inline script.
2. **A strict policy with a nonce.** `script-src 'nonce-{RANDOM}' 'strict-dynamic'; object-src 'none'; base-uri 'none';`. The server creates a new random nonce for each response and writes it in the header and in each trusted `<script>` tag. A nonce needs a real template engine. A middleware that adds the nonce to every script tag also adds it to the script that an attacker injects.

Values that weaken a policy. The auditor reports each one (rule `MC002`) in the script sources:

- `'unsafe-inline'`: allows inline scripts. This removes most of the value of CSP. A browser ignores it when the same list has a nonce or a hash. The auditor follows this rule.
- `'unsafe-eval'`: allows `eval` and similar. A nonce does not remove it.
- `*`, `https:`, `http:`, `data:`: allow too many sources.
- No `script-src` and no `default-src`: scripts are not limited at all.

Hashes (`'sha256-...'`) are another way to allow one inline script. Any change in the script, even a space, breaks the hash.

Deploy a new policy with `Content-Security-Policy-Report-Only` first. The browser reports violations and blocks nothing. After you fix the reports, switch to the enforcing header. You may send both headers together.

Clickjacking: use `frame-ancestors 'none'` or `'self'`. The OWASP page says that this directive makes `X-Frame-Options` obsolete. The auditor accepts either one (rule `MC003`).

## 5. Cookies

A cookie that identifies a session needs these attributes. The auditor checks them for each `Set-Cookie` header.

| Attribute | Rule id | Why |
|---|---|---|
| `HttpOnly` | MC010 | Script cannot read the cookie. This limits cookie theft by XSS (CWE-1004) |
| `SameSite` | MC011 | Controls the cross-site sending. Use `Lax` or `Strict` |
| `Secure` on HTTPS | MC012 | The browser sends the cookie only over HTTPS (CWE-614) |
| `SameSite=None` needs `Secure` | MC013 | A browser rejects the other combination |
| Prefix rules | MC014 | See below |

Cookie prefixes make the browser enforce rules:

- `__Secure-`: the cookie needs `Secure` and a secure origin.
- `__Host-`: the cookie needs `Secure`, `Path=/`, and no `Domain` attribute. It is bound to the exact host. A sibling subdomain cannot set it.

```
Set-Cookie: __Host-sid=abc; Path=/; Secure; HttpOnly; SameSite=Lax
```

`SameSite=Lax` sends the cookie on top-level navigations with a safe method (for example, a link) and not on cross-site `fetch()` or `POST` requests. A missing attribute is treated as `Lax` by some browsers. MDN notes that this default is more permissive than an explicit `Lax`. Always set the attribute.

`Secure` cookies work on `localhost` over HTTP in browsers, but they do not work on other plain HTTP origins. This is why the sample server adds `Secure` only when the `https` flag is true.

Add a lifetime. Give a session cookie a short `Max-Age` or no persistence, and expire the session on the server.

## 6. CORS

The browser blocks a page from reading a response from another origin (the same-origin policy). **Cross-Origin Resource Sharing** (CORS) lets a server relax this for chosen origins.

Remember: CORS is not access control. It tells the browser if a script may read a response. The request still reaches the server. Tools such as `curl` do not use CORS. Authenticate and authorize on the server.

Rules:

1. Return `Access-Control-Allow-Origin` with **one** origin that you checked against an allowlist. Compare the exact string. A prefix or suffix test is wrong: `https://app.example.test.evil.test` starts with `https://app.example.test`.
2. Never reflect the `Origin` header without a check.
3. Do not allow the origin `null`. Sandboxed frames and local files send it.
4. `*` cannot be used with credentials. A browser blocks the response. If the data is public, `*` without credentials is fine.
5. If you choose the value from the request, send `Vary: Origin`, so that caches do not serve the wrong answer.
6. Allow only the methods and headers that you need.

```python
def cors_headers(origin, allowed):
    headers = {"Vary": "Origin"}
    if origin is not None and origin in allowed:
        headers["Access-Control-Allow-Origin"] = origin
    return headers
```

The auditor reports a wildcard with credentials and the `null` origin (rule `MC015`). This relates to CWE-942.

A browser sends a **pre-flight** `OPTIONS` request before a "not simple" cross-origin request (for example, a custom header). The sample server does not handle pre-flight. In your service, answer it with the allowed methods and headers for the same allowlist of origins.

## 7. Errors, debug mode, and listings

### Error pages

An error page must not show a stack trace, a file path, a query, a version, or the name of a user. The attacker learns your design from it (CWE-209 and CWE-489 are related).

The OWASP Error Handling Cheat Sheet gives the pattern:

1. Send a generic message to the client.
2. Log the detail on the server.
3. Handle errors in one global place.

A common addition (it is not in the cheat sheet): give each error an id. Put the id in the response and in the log. Support staff can find the log entry from the id.

```python
def error_body(error_id, error):
    payload = {"error": "internal error", "id": error_id}
    return "application/json", json.dumps(payload).encode("utf-8")
```

The handler catches every exception, writes the detail to a server-side log, and returns this body with status 500. The auditor finds a leak with rule `MC017`. It looks for Python and Java stack trace patterns in the body.

Check that the log does not hold secrets. Do not log passwords, tokens, or full card numbers.

### Debug mode

Many frameworks have a debug mode. It shows a console or a trace. In production this is a remote code run on some frameworks. Make the production setting the default. Do not read the mode from a request. Add a test that the production configuration has debug off.

### Directory listings

A web server that lists the files in a folder shows backups, source code, and keys. Turn the feature off. The route should answer with 404 for a folder.

The sample server serves files from `/static/`. The function `directory_response` decides what happens for a folder. The auditor finds a listing with rule `MC018` ("Index of /" or "Directory listing for" in the body).

### Other items

- Remove sample applications, default accounts, and default passwords.
- Close unused ports and services.
- Disable unneeded HTTP methods.
- Use an up-to-date, minimal base image.
- Keep secrets out of configuration files and environment dumps. Use a secret manager and short-lived credentials.
- XML parsers: turn off external entities (CWE-611) and entity expansion (CWE-776).

## 8. Make misconfiguration visible

Settings drift. A check that runs every day finds the drift.

1. Keep the configuration as code (templates, container files, infrastructure as code).
2. Review changes of configuration like code.
3. Run an automated check on each deployment. The auditor is one kind. Other kinds check cloud settings, container settings, and the configuration of the operating system.
4. Compare the running system with the intended baseline. Public baselines exist, for example the CIS Benchmarks.
5. Segment the architecture, so that one weak setting does not open everything.

The auditor in this module reads one response. In practice, run it on the main pages, on an error page, on a static file, and on an API route. The tests do this for the sample server.

## 9. Standards map

| Item id | Item name | Where this module covers it |
|---|---|---|
| A02:2025 | Security Misconfiguration | The whole module |
| CWE-489 | Active Debug Code | Section 7 |
| CWE-614 | Sensitive Cookie in HTTPS Session Without `Secure` Attribute | Section 5, rule MC012 |
| CWE-1004 | Sensitive Cookie Without `HttpOnly` Flag | Section 5, rule MC010 |
| CWE-942 | Permissive Cross-domain Policy with Untrusted Domains | Section 6, rule MC015 |
| CWE-16 | Configuration | Sections 2 and 8 |
| OWASP HTTP Headers Cheat Sheet | Recommended header values | Section 3 |
| OWASP CSP Cheat Sheet | Baseline and strict policies | Section 4 |
| OWASP Error Handling Cheat Sheet | Generic messages, server-side logging | Section 7 |
| ASVS 5.0.0 | The chapters on web frontend security and on configuration | The exact requirement ids were not read: not confirmed |

Auditor rules:

| Rule | Severity | Meaning |
|---|---|---|
| MC001 | high | No Content-Security-Policy |
| MC002 | high | Weak script sources |
| MC003 | medium | No frame control |
| MC004 | medium | No HSTS on an HTTPS response |
| MC005 | medium | HSTS `max-age` below one year |
| MC006 | medium | `X-Content-Type-Options` is not `nosniff` |
| MC007 | low | `Referrer-Policy` missing or leaks the full URL |
| MC008 | low | `Permissions-Policy` missing |
| MC009 | low | Version in `Server`, or `X-Powered-By` present |
| MC010 | high | Cookie without `HttpOnly` |
| MC011 | medium | Cookie without `SameSite` |
| MC012 | high | Cookie without `Secure` on HTTPS |
| MC013 | high | `SameSite=None` without `Secure` |
| MC014 | medium | Cookie prefix rules broken |
| MC015 | high | CORS wildcard with credentials, or `null` origin |
| MC016 | medium | A cookie response without `Cache-Control: no-store` |
| MC017 | high | Stack trace in the body |
| MC018 | medium | Directory listing in the body |

## Project tasks

Work in the `project` folder. Each `TODO(n)` in the code matches a task number.

Part A: the auditor, in `auditor.py`. Each check function returns a list of `Finding(rule, severity, message)`.

1. **TODO(1)** `check_csp`: report MC001, MC002, and MC003. Parse the policy with `parse_csp`. Use `script-src`, or `default-src` when `script-src` is absent. Ignore `'unsafe-inline'` when the list has a nonce or a hash.
2. **TODO(2)** `check_headers`: report MC004 and MC005 (HTTPS only), MC006, MC007, and MC008.
3. **TODO(3)** `check_cookies`: report MC010 to MC014 for each `Set-Cookie` header. Attribute names are not case-sensitive.
4. **TODO(4)** `check_disclosure`: report MC009, MC017, and MC018.
5. **TODO(5)** `check_cors_and_cache`: report MC015 and MC016.

Part B: the server, in `sample_server.py`. Make the auditor report nothing on all routes.

6. **TODO(6)** `server_banner()`: return a banner without a version.
7. **TODO(7)** `security_headers(https)`: return the header set of section 3.
8. **TODO(8)** `cors_headers(origin, allowed)`: allow only listed origins, and send `Vary: Origin`.
9. **TODO(9)** `session_cookie(token, https)`: add `Path=/`, `HttpOnly`, `SameSite=Lax`, and `Secure` on HTTPS.
10. **TODO(10)** `error_body(error_id, error)`: return a generic JSON body with the id.
11. **TODO(11)** `directory_response(path, rel)`: answer a folder request with 404.

Hints:

- `Response.values(name)` returns all values of a header (the name is not case-sensitive). `Response.first(name)` returns the first one or `None`.
- Use `re.search(r"max-age\s*=\s*(\d+)", value, re.I)` for HSTS.
- `parse_set_cookie(value)` is given. It returns the name and a dictionary of lowercase attribute names.
- Part B tests run the auditor on the real responses of your server. Fix one server function at a time and read the finding ids.

## Run the tests

```sh
cd project
make test
```

At the start the last line reads `25 passed, 42 failed`. Fix the code until it reads `67 passed, 0 failed`. The `solution` folder has the complete answer, and its last line is `67 passed, 0 failed`.

To audit a real server that you own, start it and run:

```sh
python3 auditor.py http://127.0.0.1:8080/ --json
```

## Common mistakes

- Setting a header on the main page only. Error pages, static files, and API routes need the same headers.
- Adding `'unsafe-inline'` to "make the page work", and leaving it.
- Using `*` in CORS together with cookies, or reflecting the `Origin` header without a check.
- Testing an `Origin` with `startswith`.
- Showing the exception text to the user "for support".
- Leaving debug mode on, or reading it from an environment variable that the default image sets.
- Sending HSTS over HTTP (a browser ignores it) and thinking that the site is protected.
- Adding `preload` without a plan to keep HTTPS on all subdomains.
- Fixing a setting by hand on one server. The next deployment brings the old value back.

## Going further

- Add `Cross-Origin-Resource-Policy: same-site` and `Cross-Origin-Embedder-Policy` to the sample server. Add a rule to the auditor.
- Add a pre-flight `OPTIONS` handler to the sample server, with tests.
- Make the auditor read a recorded response from a file, so that it can run in a pipeline with no network.
- Write a second auditor for a `sshd_config` file or for a container manifest. The structure (rules, severity, exit code) is the same.
- Read the OWASP XML External Entity Prevention Cheat Sheet. Test with `xml.etree` how your parser treats an entity.

## Verification status

- `make test` in `solution`: `67 passed, 0 failed` (Python 3.13.5).
- `make test` in `project`: builds, `25 passed, 42 failed`.
- The test folders of `project` and `solution` have no difference (`diff -r`).
- NOT RUN: the tests on Python 3.15.
- NOT RUN: the sample server behind real TLS. The `https` flag is tested with plain HTTP and the header values only.

## Sources

- https://top10.owasp.org/2025/A02_2025-Security_Misconfiguration : the category name, the 16 mapped CWE ids, the rise from fifth place, "all tested applications", the prevention advice (checked 2026-12-16).
- https://cheatsheetseries.owasp.org/cheatsheets/HTTP_Headers_Cheat_Sheet.html : recommended values for CSP, HSTS, nosniff, Referrer-Policy, Permissions-Policy, X-Frame-Options, COOP, CORP, Cache-Control, and for the Server, X-Powered-By, and X-XSS-Protection headers (checked 2026-12-16).
- https://cheatsheetseries.owasp.org/cheatsheets/Content_Security_Policy_Cheat_Sheet.html : baseline policy, strict nonce policy, `unsafe-inline`, hashes, `frame-ancestors`, Report-Only (checked 2026-12-16).
- https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Set-Cookie : SameSite values and defaults, Secure, HttpOnly, `__Secure-` and `__Host-` prefixes (checked 2026-12-16).
- https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CORS : wildcard and credentials, `Vary: Origin`, pre-flight, why CORS is not access control (checked 2026-12-16). The "not access control" points are the page content read as a whole; the page does not state them in one sentence.
- https://cheatsheetseries.owasp.org/cheatsheets/Error_Handling_Cheat_Sheet.html : generic client messages, server-side logging, a global handler (checked 2026-12-16). The page does not mention error ids: the id pattern is the author's addition.
- The rule that a browser ignores HSTS on HTTP, and the HSTS preload commitment: from the author's knowledge. Not confirmed on a page in this check.
- CWE names (CWE-209, CWE-776, CWE-1004 and others) outside the OWASP A02 page: from the author's knowledge. CWE-1004, CWE-614, CWE-942, CWE-489, CWE-16, CWE-611 and CWE-776 appear by id and name on the A02 page.

Content without a source is the author's own design.
