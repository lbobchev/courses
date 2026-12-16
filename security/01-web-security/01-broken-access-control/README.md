# Broken Access Control: Authorization, CSRF, SSRF, and Path Traversal

> **This lab is for authorized, local use only.** The starter program in `project/` has planted weaknesses. It runs only on `127.0.0.1` with a port that the kernel picks. Never run it on a shared network. Never point any technique from this module at a system that you do not own.

> **Level:** Intermediate · **Time:** 5-6 hours · **Tested with:** Python 3.13 (standard library only: `http.server`, `sqlite3`, `hashlib`, `hmac`, `ipaddress`); OWASP Top 10:2025; OWASP ASVS 5.0.0

## What you will build

You get a small notes service. Users log in, and they create, read, and delete notes. An administrator can list all notes. A link-preview function fetches a page for the user. A file route serves attachments.

The starter code has seven weak functions. They do not check ownership, roles, cross-site requests, cookie attributes, file paths, or the target of a server-side request. Attack tests call the service over HTTP and try to break each rule. You fix each function until the tests pass.

## What you will learn

- Explain the difference between authentication and authorization.
- Apply deny by default and least privilege in a web service.
- Prevent an insecure direct object reference (IDOR) with an object-level check.
- Add a role check to a function that only administrators may call.
- Stop cross-site request forgery (CSRF) with a signed token, `SameSite` cookies, and Fetch Metadata.
- Stop path traversal with a path check that follows symbolic links.
- Stop server-side request forgery (SSRF) with an allowlist and a check of the resolved address.
- Write tests that prove an access rule.

## Before you start

Prerequisites (skills):

- You can read Python and a small HTTP server.
- You know what a cookie, an HTTP method, and a status code are.
- You can run `make` in a terminal.

Setup:

1. Install Python 3.13 or newer and `make`.
2. Open a terminal in `project` (your work) or in `solution` (the answer).
3. Run `make test`. The first run takes about 6 seconds. The password hashing of the three demo users takes most of this time.
4. Run `make clean` when you finish.

The three demo users are `alice` and `bob` (role `user`) and `carol` (role `admin`). Their passwords are demo values in `notesapp.py`. They are not real secrets.

## 1. Authentication and authorization

**Authentication** answers "who are you?". **Authorization** answers "what may you do?". A user who is logged in is not yet allowed to do everything.

**Access control** is the part of the system that enforces authorization. It is broken when a user can act outside the intended permissions. The result is a leak of data, a change of data that the user does not own, or a use of an administrator function.

Broken Access Control is category A01:2025 in the OWASP Top 10:2025. It keeps the first place. The OWASP page says that all tested applications had some form of it, and that it has the highest number of occurrences in the contributed data.

The category covers 40 weakness types (CWE ids). This module covers the most important ones:

| CWE | Name (short) | Section |
|---|---|---|
| CWE-862 | Missing Authorization | 3, 4 |
| CWE-863 | Incorrect Authorization | 3, 4 |
| CWE-639 | Authorization Bypass Through User-Controlled Key (IDOR) | 3 |
| CWE-352 | Cross-Site Request Forgery | 5 |
| CWE-22 | Path Traversal | 6 |
| CWE-918 | Server-Side Request Forgery | 7 |

## 2. Principles that you apply everywhere

The OWASP Authorization Cheat Sheet gives these rules:

1. **Deny by default.** The application must allow or deny each request in an explicit way. If no rule allows an action, the action is denied. In `notesapp.py`, the last line of the router returns 404 for every unknown route.
2. **Least privilege.** Give a user only the access that the role needs. It is easier to grant access later than to take it back.
3. **Check on every request.** One unchecked path is enough for an attacker. The cheat sheet warns that checks on "just the majority of requests" are not enough. Use one central check (a filter, a middleware, or one function) and not many separate checks.
4. **Check on the server.** A hidden button in the user interface is not a control. The client is under the control of the attacker.
5. **Log the failures.** A burst of denied requests is a signal for detection.
6. **Test the rules.** Write tests that show the deny by default and the safe failure.

For complex rules, attribute-based or relationship-based models are better than plain roles. A role model is enough for this module.

## 3. Object-level authorization and IDOR

An **insecure direct object reference** (IDOR) happens when the application uses an id from the request to find an object, and it does not check that the user may access that object.

The vulnerable request is simple:

```
GET /notes/2        (the user is alice; note 2 belongs to bob)
```

The server finds the note and returns it. Ids that count up make the attack easy. Random ids make it harder, but they do not fix it. The OWASP IDOR Prevention Cheat Sheet says that unpredictable ids are only defense in depth.

The fix is an object-level check. In `notesapp.py` it is the function `require_owner`:

```python
def require_owner(note, user):
    return note["owner_id"] == user["id"]
```

The route calls it after the lookup:

```python
note = db.execute("SELECT * FROM notes WHERE id = ?", (int(match.group(1)),)).fetchone()
if note is None or not require_owner(note, user):
    return self.send_json(404, {"error": "not found"})
```

Two design choices:

- The route returns **404** for a foreign note, not 403. A 403 tells the attacker that the note exists. The same answer for "missing" and "not yours" hides the existence. A test checks that both answers are equal.
- The list route puts the owner into the query: `WHERE owner_id = ?`. A query that already limits the result to the user cannot return a foreign row.

Where possible, take the user from the session and not from the request. The route `GET /notes` has no user id in the URL. The server uses the user from the session.

The same check must cover every operation: read, create, update, delete, export, and administration. In this service `DELETE /notes/<id>` uses the same check as `GET`. A test makes sure that a foreign delete does not remove the note.

### Test with more than one account

The best way to find IDOR is a test with two normal users. User A creates an object. User B tries to read, change, and delete it. Run this test for each route that has an id.

## 4. Function-level authorization and roles

Some functions are for administrators only. The route `GET /admin/notes` lists all notes. If the route only checks "is the user logged in", every user can call it. This flaw is called missing function-level authorization (CWE-862).

The fix is a role check:

```python
def has_role(user, role):
    return user["role"] == role
```

```python
if not has_role(user, "admin"):
    return self.send_json(403, {"error": "forbidden"})
```

Here the answer is 403. The route is known, and the user is not allowed. Compare this with the 404 of the object route.

Rules for roles:

- Take the role from the server-side session or database. Never take it from a request field, a cookie that the client can change, or a hidden form field.
- Check the role in each handler or in one central place that sees every route. A forgotten route is the usual flaw.
- Note that an administrator does not read foreign notes through `GET /notes/<id>` in this service. The administrator has a separate, audited route.

## 5. Cross-site request forgery

**Cross-site request forgery** (CSRF) makes the browser of a logged-in user send a request that the user did not intend. The browser adds the cookie of your site to the request, even when another site starts the request. If the server trusts the cookie alone, the attacker site can delete notes or change data.

CSRF matters when the application uses cookies for authentication. A token in a header that script adds (such as a bearer token) is not sent by the browser on its own. Such an application has no classic CSRF problem.

The OWASP CSRF Prevention Cheat Sheet recommends layers:

1. **Use the protection of your framework** where it exists.
2. **A token that is bound to the session.** The cheat sheet recommends the synchronizer token for stateful applications and the signed double-submit cookie for stateless ones. Always bind the token to session-specific data. A naive double-submit (compare a cookie with a request value) is discouraged, because an attacker who can inject a cookie can defeat it.
3. **`SameSite` cookies** as defense in depth. See below.
4. **Fetch Metadata headers.** Reject cross-site requests that use an unsafe method.
5. **Custom request headers** for AJAX calls. A browser sends a pre-flight check before a cross-site request with a custom header.
6. **Origin and Referer checks** as a fallback. Match the complete origin. Do not accept a missing header or `Origin: null` as proof of a same-origin request.

Also: never change data with `GET`. And remember that XSS (cross-site scripting) defeats all CSRF defenses.

### The signed token in this lab

The server creates the token with an HMAC (a keyed hash) over the session token:

```python
def csrf_token_for(secret, session_token):
    return hmac.new(secret, session_token.encode("utf-8"), hashlib.sha256).hexdigest()


def csrf_ok(secret, session_token, supplied):
    expected = csrf_token_for(secret, session_token).encode("utf-8")
    return bool(supplied) and hmac.compare_digest(expected, supplied.encode("utf-8"))
```

The client gets the token from `GET /csrf` and sends it in the header `X-CSRF-Token` on each `POST` and `DELETE`. The attacker site cannot read the answer of `GET /csrf`, because the browser blocks cross-origin reads. The token of user A does not work for user B, because the HMAC covers the session.

`hmac.compare_digest` compares in constant time. A normal `==` can stop at the first different byte, and the time can leak information.

### SameSite cookies

The `SameSite` attribute tells the browser when to send the cookie in a cross-site request:

| Value | The cookie is sent |
|---|---|
| `Strict` | Only for requests from the same site |
| `Lax` | Same-site requests, and cross-site top-level navigations with a safe method (for example, a link) |
| `None` | On all requests. The attribute `Secure` is required |

With `Lax`, the browser does not send the cookie on a cross-site `fetch()`, on a subresource, or on a `POST`. This stops most CSRF. Some browsers treat a missing attribute as `Lax`. MDN notes that this default is more permissive: the cookie is also sent on cross-site `POST` requests in the first two minutes. Do not rely on a default. Set the attribute.

The other cookie attributes of a session cookie:

- `HttpOnly`: script cannot read the cookie. This limits the damage of XSS.
- `Secure`: the browser sends the cookie only on HTTPS (MDN notes that localhost is an exception).
- `Path=/`: the cookie scope.

```python
def session_cookie(token, secure):
    value = f"session={token}; Path=/; HttpOnly; SameSite=Lax"
    if secure:
        value += "; Secure"
    return value
```

`SameSite` is defense in depth. The token is the main control. A request from a sibling subdomain is "same-site" but not "same-origin", so `Lax` does not stop it.

### Fetch Metadata

Modern browsers send the header `Sec-Fetch-Site` with each request. Script cannot change it. The values are `same-origin`, `same-site`, `cross-site`, and `none` (a user action such as typing a URL). MDN lists the header as widely available since March 2023.

The server rule: for an unsafe method, reject the request unless the value is `same-origin` or `none`.

```python
def cross_site_blocked(headers):
    site = headers.get("Sec-Fetch-Site")
    return site is not None and site not in ("same-origin", "none")
```

An older browser sends no header. In this case the token check is the fallback. Use both.

## 6. Path traversal

A file route that joins a user value to a folder is a risk:

```python
open(os.path.join(root, name))
```

The value `../../etc/passwd` leaves the folder. So do the encoded forms `..%2f` and `%2e%2e/`. An absolute value such as `/etc/passwd` makes `os.path.join` drop the root. A symbolic link inside the folder can also point outside. This is CWE-22.

The fix has four parts:

1. Decode the value one time (the router does this with `urllib.parse.unquote`).
2. Reject an empty value and a null byte.
3. Resolve the final path with `os.path.realpath`. This removes `..` and follows symbolic links.
4. Check that the result is still inside the root folder.

```python
def safe_join(root, name):
    if not name or "\x00" in name:
        return None
    root_real = os.path.realpath(root)
    candidate = os.path.realpath(os.path.join(root_real, name))
    if os.path.commonpath([root_real, candidate]) != root_real:
        return None
    return Path(candidate)
```

Do not use a string prefix test (`startswith`). The path `/data/files-secret` starts with `/data/files` but is outside. `os.path.commonpath` compares path parts.

Better still: do not let users choose file names. Store files under random ids in a database and look up the name. If the route must take a name, use an allowlist of names or a strict pattern.

A check that happens before the open has a small race (a file can change between the check and the use). For high-risk code, use a directory file descriptor and open with flags that refuse symbolic links. For this module, the resolve-and-compare check is the baseline.

## 7. Server-side request forgery

A **server-side request forgery** (SSRF) happens when the server fetches a URL that the user gives, and the user can pick an internal target. The server sits inside the network. It can reach hosts that the attacker cannot reach: an admin panel on `127.0.0.1`, a database port, or the cloud metadata service at `169.254.169.254` that can return credentials.

The OWASP SSRF Prevention Cheat Sheet recommends:

1. **Prefer an allowlist.** Deny lists are easy to bypass. If you know the targets, allow only these hosts.
2. **Do not accept a full URL when you can avoid it.** Take a host name, and build the URL with a fixed scheme, port, and path.
3. **Reject ambiguous URLs.** Parsers can read different hosts from the same text, for example in `http://allowed.test@evil.test/`.
4. **Check the resolved address, not only the name.** A host name on the allowlist can resolve to a private address, or a hostile DNS server can change the answer between your check and your connection (DNS rebinding). Resolve one time, check the addresses, and connect only to a checked address. Keep the original host name for the `Host` header, the TLS server name (SNI), and the certificate check.
5. **Turn off redirects.** A redirect can send you to an internal target after the check.
6. **If you must use a deny list**, block loopback, private ranges (RFC 1918), link-local, multicast, IPv6 unique-local and link-local, IPv4-mapped IPv6, and NAT64. Convert such an address to its IPv4 form before the comparison.
7. **Protect the metadata service.** Block `169.254.169.254`. On AWS, use IMDSv2 and disable IMDSv1.

The lab function `validate_url` does these steps in order:

1. Reject control characters, spaces, and backslashes.
2. Reject a scheme that is not `http` or `https`.
3. Reject user information (`@` in the network part).
4. Take the host name, in lowercase. It must be in the allowlist.
5. Allow only the default port of the scheme.
6. Resolve the name. Reject an empty answer.
7. For every address: reject it if it is not a global address. Python's `ipaddress` module has `is_global`. Also check the IPv4 address that is inside an IPv4-mapped, NAT64 (`64:ff9b::/96`), or 6to4 (`2002::/16`) address.
8. Return a `Target` with the first checked address.

```python
Target = namedtuple("Target", "scheme host port path ip")
```

The fetcher connects to `target.ip` and sends `Host: target.host`. It does not resolve the name a second time. It does not follow redirects. It reads at most 64 KiB.

The allowlist is the strong control. The address check is the second layer. Together they stop the usual bypasses: decimal IP forms (`2130706433`), IPv6 forms (`::ffff:127.0.0.1`), and a name that resolves to a private address.

## 8. Tests for access control

Write the test first for each rule. A good set has these cases:

| Case | Expected result |
|---|---|
| No session | 401 |
| Own object | 200 |
| Object of another user | 404 (same answer as a missing object) |
| Role not allowed | 403 |
| Unsafe method without token | 403 |
| Token of another session | 403 |
| Cross-site `Sec-Fetch-Site` with a valid token | 403 |
| Traversal strings, absolute path, symbolic link | 404 |
| Private, loopback, metadata, and IPv6-mapped addresses | 400 and no fetch |
| Unknown route | 404 |

The tests in this module start the server in a thread on `127.0.0.1` with port 0, log in as each user, and use `http.client`. The test for the fetcher uses a fake fetcher and a fake resolver. The fake records each call, so a test can show that a rejected URL caused no fetch.

Automated tests do not replace a security review. They keep the rules from breaking later.

## 9. Standards map

| Item id | Item name | Where this module covers it |
|---|---|---|
| A01:2025 | Broken Access Control | The whole module |
| CWE-862, CWE-863 | Missing and Incorrect Authorization | Sections 3 and 4 |
| CWE-639 | Authorization Bypass Through User-Controlled Key | Section 3 |
| CWE-352 | Cross-Site Request Forgery | Section 5 |
| CWE-22 | Path Traversal | Section 6 |
| CWE-918 | Server-Side Request Forgery | Section 7 |
| CWE Top 25 (2026) | Rank 4: CWE-306; rank 5: CWE-284; rank 7: CWE-22; rank 10: CWE-862 | Sections 3, 4, 6 |
| OWASP Authorization Cheat Sheet | Deny by default, least privilege, central checks | Section 2 |
| OWASP IDOR Prevention Cheat Sheet | Object-level checks, same answer for missing and denied | Section 3 |
| OWASP CSRF Prevention Cheat Sheet | Tokens, SameSite, Fetch Metadata | Section 5 |
| OWASP SSRF Prevention Cheat Sheet | Allowlist, resolved-address check, no redirects | Section 7 |
| ASVS 5.0.0 | The chapter on authorization, and the chapter on web frontend security | Sections 2 to 7. The exact requirement ids were not read: not confirmed |

## Project tasks

Work in the `project` folder, in `notesapp.py`. The tests are in `tests/`. Do not change them.

1. **TODO(1)** `require_owner(note, user)`: return `True` only when the note belongs to the user.
2. **TODO(2)** `has_role(user, role)`: return `True` only when the user has the role.
3. **TODO(3)** `csrf_token_for` and `csrf_ok`: build the HMAC token, and compare in constant time. Reject an empty value and a non-ASCII value without an error.
4. **TODO(4)** `cross_site_blocked(headers)`: use `Sec-Fetch-Site`. A missing header is not blocked.
5. **TODO(5)** `session_cookie(token, secure)`: add `Path=/`, `HttpOnly`, `SameSite=Lax`, and `Secure` when requested.
6. **TODO(6)** `safe_join(root, name)`: return a resolved path inside the root, or `None`. Handle `..`, an absolute name, an empty name, a null byte, and a symbolic link.
7. **TODO(7)** `validate_url(url, allowlist, resolver)`: apply the eight steps of section 7. Raise `UrlRejected` for each failed step.

Hints:

- The routes in the handler already call these functions in the right order: session, then CSRF, then authorization. You only change the seven functions.
- `ipaddress.ip_address(text).is_global` is false for loopback, private, link-local, and shared (carrier-grade NAT) addresses.
- The helper `_embedded_ipv4` already extracts the IPv4 address from a mapped, NAT64, or 6to4 address.
- Use `urllib.parse.urlsplit`. Its `hostname` is lowercase and has no user information.

## Run the tests

```sh
cd project
make test
```

At the start the last line reads `20 passed, 38 failed`. Fix the functions until it reads `58 passed, 0 failed`. The `solution` folder shows a complete answer, and its last line is `58 passed, 0 failed`.

## Common mistakes

- Checking the role in the user interface only.
- Checking ownership on `GET` and forgetting `DELETE` or `PUT`.
- Returning 403 for a foreign object. The answer confirms that the object exists.
- Using random ids and no object check.
- Using `==` to compare tokens.
- Checking the host name of a URL and then letting the HTTP client resolve it again.
- Following redirects in a server-side fetch.
- Using `startswith` to test a path.
- Relying on `SameSite` as the only CSRF control.
- Trusting a role or a user id that comes from the request body.

## Going further

- Add `PUT /notes/<id>` with the same object check and a test with two users.
- Add a role `auditor` that can read `GET /admin/notes` but cannot delete. Write the tests first.
- Add an `Origin` check as a third CSRF layer. Reject a missing `Origin` on unsafe methods only if no other proof exists.
- Log each denied request with the user, the route, and the reason. Check that the log has no tokens.

## Verification status

- `make test` in `solution`: `58 passed, 0 failed` (Python 3.13.5).
- `make test` in `project`: builds, `20 passed, 38 failed`.
- The test folders of `project` and `solution` have no difference (`diff -r`).
- NOT RUN: the tests on Python 3.15.
- NOT RUN: a test of the real DNS resolver and of a real HTTPS fetch. The tests are offline. `raw_fetch` is tested against a local server over plain HTTP only.

## Sources

- https://top10.owasp.org/2025/A01_2025-Broken_Access_Control : the category name, its 40 mapped CWE ids (including CWE-22, CWE-352, CWE-639, CWE-862, CWE-863, CWE-918), the first place, and the statement that all tested applications had some form of it (checked 2026-12-16).
- https://top10.owasp.org/2025/0x00_2025-Introduction/ : the 2025 list puts SSRF in A01. The page says: "Server-Side Request Forgery (SSRF) has been rolled into this category." (checked 2026-12-16).
- https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html : deny by default, least privilege, validate on every request, test authorization, log failures (checked 2026-12-16).
- https://cheatsheetseries.owasp.org/cheatsheets/Insecure_Direct_Object_Reference_Prevention_Cheat_Sheet.html : object-level checks, scoped queries, unpredictable ids as defense in depth, the same answer for missing and denied objects, tests with several accounts (checked 2026-12-16).
- https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html : synchronizer token, signed double-submit cookie, SameSite as defense in depth, Fetch Metadata, custom headers, Origin checks (checked 2026-12-16).
- https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html : allowlist, resolved-address validation, no redirects, blocked ranges, metadata service (checked 2026-12-16).
- https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Set-Cookie : SameSite values and defaults, Secure, HttpOnly, cookie prefixes (checked 2026-12-16).
- https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Sec-Fetch-Site : the four values, the forbidden-header status, wide availability since March 2023 (checked 2026-12-16).
- https://cwe.mitre.org/top25/archive/2026/2026_cwe_top25.html : ranks of CWE-306, CWE-284, CWE-22, and CWE-862 in the 2026 list (checked 2026-12-16).
- Python documentation for `ipaddress`, `hmac.compare_digest`, `os.path.realpath`, `os.path.commonpath`, and `http.server`: the behavior of these functions was verified by the tests in this module on Python 3.13.5 (no web page read).
- The CWE names (CWE-639, CWE-862, CWE-863, CWE-352, CWE-918) are from the author's knowledge: not confirmed on a CWE page.

Content without a source is the author's own design.
