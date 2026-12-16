# API Security: The OWASP API Top 10, Safe JWTs, and Rate Limits

> **This lab is for authorized, local use only.** The starter API in `project/` has planned weaknesses. Run it only on your own machine. The tests and the server use `127.0.0.1` only.

> **Level:** Intermediate · **Time:** 5-6 hours · **Tested with:** Python 3.13 and 3.15 (standard library only); OWASP API Security Top 10 2023; RFC 8725 (JWT Best Current Practices)

## What you will build

You get a small JSON API for user accounts. It has four routes: list accounts, read an account, update a profile, and delete an account. The starter code trusts the token, returns the whole account record, accepts any field in an update, and has no limits.

You fix it in six tasks. You write a strict validator for JSON Web Tokens (JWT) with the algorithm HS256. You write a token bucket rate limiter. You add paging limits, a property allowlist, object-level and function-level checks, and a checker that compares the routes in the code with the documented routes.

## What you will learn

- Name the ten risks of the OWASP API Security Top 10 (2023) and give a defense for each.
- Check authorization at the object level, the property level, and the function level.
- Validate a JWT with an algorithm allowlist and the claims `exp`, `nbf`, `iss`, `aud`, and `sub`.
- Explain the JWT attacks from RFC 8725 and the rules that stop them.
- Limit resource use with a token bucket, paging caps, and size limits.
- Keep an inventory of your API and find routes that nobody documented.

## Before you start

Prerequisites (skills):

- You can read and write Python functions, classes, and `unittest` tests.
- You know HTTP methods, status codes, and headers.
- You know what a JSON object is and what base64 encoding is.

Setup:

1. Install Python 3.13 or newer and `make`. No other package is needed.
2. Open a terminal in the `project` folder.
3. Run `make test`. At first, many tests fail.
4. Edit `guards.py`. The files `api.py` and `server.py` are given.
5. To see the finished code, open the `solution` folder.

## 1. Why APIs need their own list

An API gives programs direct access to objects and functions. There is often no page that hides the object ids. The client chooses the id, the property names, and how many requests to send. OWASP keeps a separate list for these risks: the OWASP API Security Top 10. The current edition is 2023.

## 2. Standards map

| Id | Name | Where this module covers it |
|---|---|---|
| API1:2023 | Broken Object Level Authorization | Section 3, task 5 |
| API2:2023 | Broken Authentication | Sections 4 and 5, task 1 |
| API3:2023 | Broken Object Property Level Authorization | Section 6, task 4 |
| API4:2023 | Unrestricted Resource Consumption | Section 7, tasks 2 and 3 |
| API5:2023 | Broken Function Level Authorization | Section 8, task 5 |
| API6:2023 | Unrestricted Access to Sensitive Business Flows | Section 9 |
| API7:2023 | Server Side Request Forgery | Section 9 |
| API8:2023 | Security Misconfiguration | Sections 9 and 11 |
| API9:2023 | Improper Inventory Management | Section 10, task 6 |
| API10:2023 | Unsafe Consumption of APIs | Section 9 |
| RFC 8725 | JSON Web Token Best Current Practices | Section 5, task 1 |
| OWASP Cheat Sheets | REST Security, JSON Web Token | Sections 5 and 11 |
| A01:2025 | Broken Access Control | Sections 3 and 8 |

## 3. API1: object level authorization

**Broken Object Level Authorization (BOLA)** happens when the API accepts an object id from the client and acts on the object without a check that the caller may do it. An attacker changes the id in `/accounts/u1` to `/accounts/u2`. This is the most common API flaw, because a server often trusts the id that the client sends.

OWASP advises you to:

- build an authorization mechanism from user policies and the role hierarchy;
- check, in every function that uses a client id, that the current user may do the action on that record;
- use unpredictable ids, and write automated authorization tests that stop the deployment when they fail.

Random ids help, but they are not a control. The check is the control.

The solution has one function that makes the decision:

```python
def authorize(accounts, sub, action, account_id=None):
    viewer = accounts.get(sub)
    if viewer is None:
        raise ApiError(401, "unauthorized")
    is_admin = viewer["role"] == "admin"
    if action in ("list", "delete") and not is_admin:
        raise ApiError(403, "forbidden")
    if account_id is not None:
        if account_id not in accounts or not (is_admin or account_id == sub):
            raise ApiError(404, "not found")
    return viewer
```

Three design points:

1. **One place for the rule.** Every handler calls `authorize`. A new route cannot forget the rule without a visible gap.
2. **A deliberate 404.** When the user has no right to an object, the API answers "not found", the same as for an object that does not exist. The caller cannot test which ids exist.
3. **Role from the server.** The role comes from the account store, looked up with the `sub` of the token. A `role` claim inside the token is not used. A token is data that the client holds. See section 5, rule "do not trust received claims".

## 4. API2: broken authentication

**Broken Authentication** covers weak login protection, poorly checked tokens, and weak password reset. OWASP advises you to:

- ask for the current password again before sensitive changes, such as a new email address;
- apply stricter limits to login and password reset than to other endpoints;
- use established standards for authentication, tokens, and password storage, not custom schemes;
- not use API keys to authenticate a person.

This module does not build a login service. A token comes from an identity provider. Your API only has to check the token correctly. A weak check is the most common way to break authentication in an API.

The API answers each authentication failure in the same way: `401` with the header `WWW-Authenticate: Bearer` and the body `{"error": "unauthorized"}`. It does not say whether the signature, the date, or the audience was wrong.

## 5. JSON Web Tokens: the rules of RFC 8725

A JWT has three parts that are separated by dots: a header, the claims, and a signature. Each part is base64url text. The header names the algorithm. The claims say who the token is for and how long it is valid. The signature protects the first two parts.

Anyone can read the claims. They are encoded, not encrypted. Do not put secrets in them.

RFC 8725 is the best current practice for JWTs. Its section 3 has these rules:

| Rule | Title |
|---|---|
| 3.1 | Perform algorithm verification |
| 3.2 | Use appropriate algorithms |
| 3.3 | Validate all cryptographic operations |
| 3.4 | Validate cryptographic inputs |
| 3.5 | Ensure cryptographic keys have sufficient entropy |
| 3.6 | Avoid compression of encryption inputs |
| 3.7 | Use UTF-8 |
| 3.8 | Validate issuer and subject |
| 3.9 | Use and validate audience |
| 3.10 | Do not trust received claims |
| 3.11 | Use explicit typing |
| 3.12 | Use mutually exclusive validation rules for different kinds of JWTs |

The OWASP JSON Web Token Cheat Sheet adds details about the known attacks:

- **The `none` algorithm.** Some old libraries accepted a token with `"alg": "none"` and no signature. An attacker could forge any token. Make sure that your code rejects it.
- **Algorithm confusion.** Some code accepted a public key as the secret of an HMAC. The attacker then signs a token with the public key. Hard-code the accepted algorithms. Do not take the algorithm from the token header, and do not mix public-key and HMAC algorithms.
- **Keys in the header.** The header parameters `jwk`, `jku`, `x5u`, and `x5c` can point to a key. Do not trust a key that comes with the token.
- **Claims.** Check `exp`, `nbf`, `iss`, and `aud`. Compare the issuer with an exact value. Some libraries check `iss` and `aud` only when you pass the expected value.
- **Token type confusion.** Check `typ` so that an ID token cannot be used as an access token.
- **Revocation.** A signed token stays valid until `exp`. Use short lifetimes. To cancel a token early, keep a deny list of the `jti` claim, or use a session system.

The validator in this module follows these rules for the algorithm HS256:

```python
def verify_jwt(token, key, issuer, audience, now, leeway=0):
    if len(key) < MIN_KEY_BYTES:
        raise ValueError("key is too short")
    ...
    header = decode_json_part(parts[0])
    if header.get("alg") != ALLOWED_ALG:
        raise JwtError("algorithm not allowed")
    if header.get("typ") != TOKEN_TYPE:
        raise JwtError("wrong token type")
    if FORBIDDEN_HEADERS & set(header):
        raise JwtError("header parameter not allowed")
    expected = hmac.new(key, f"{parts[0]}.{parts[1]}".encode(), hashlib.sha256).digest()
    if not hmac.compare_digest(expected, b64url_decode(parts[2])):
        raise JwtError("bad signature")
    ...
```

The order matters. Check the header and the signature first. Read the claims as trusted data only after the signature is correct.

Other details that the tests check:

- The key must be at least 32 bytes (rule 3.5). A short key is a programming error, so the code raises `ValueError`.
- The code accepts only the exact text `HS256`. The value `hs256` or a number is an error.
- The header must have `typ` equal to `at+jwt` (rule 3.11). A token of another type is not an access token.
- The header must not have `jku`, `jwk`, `x5u`, `x5c`, `crit`, or `zip`. The `zip` parameter is about compression (rule 3.6).
- The code decodes base64url strictly. A character outside the alphabet is an error.
- `NaN` and `Infinity` are not valid numbers in JWT JSON. The code rejects them.
- `exp` is required. It must be a number and not a boolean. Python treats `True` as the number 1, so the code checks the type.
- `aud` can be a text or a list of texts. The API checks that its own name is in it.
- `sub` must be a non-empty text.

HS256 uses one shared key. Every party that can verify a token can also make one. For a token that many services verify, prefer a public-key signature, so that only the identity provider can sign.

## 6. API3: property level authorization

**Broken Object Property Level Authorization** has two forms that OWASP merged in 2023:

- **Excessive data exposure.** The API returns properties that the user must not see: password hashes, internal notes, flags.
- **Mass assignment.** The API copies client fields into the stored object. The client adds `"role": "admin"` and becomes an administrator.

The starter code does both:

```python
def apply_profile_update(body):
    return dict(body)

def account_view(account, viewer_is_admin):
    return dict(account)
```

The defense is an allowlist in each direction. The API reads only the fields that a user may change. It writes only the fields that a user may see. OWASP advises you to return only the needed fields, to avoid automatic binding of client input to internal objects, and to validate responses against a schema.

```python
PROFILE_FIELDS = {"display_name", "email"}

def account_view(account, viewer_is_admin):
    view = {key: account[key] for key in ("id", "display_name", "email", "plan")}
    if viewer_is_admin:
        view["role"] = account["role"]
    return view
```

The update function rejects a body with a field that is not in the allowlist. It does not silently ignore it. A clear `400` helps the developer, and it shows an attacker in your log.

## 7. API4: resource consumption

Each request costs CPU, memory, bandwidth, storage, and sometimes money from a third-party service. **Unrestricted Resource Consumption** is the lack of limits on these costs. OWASP asks for:

- maximum sizes for every input: string length, array size, upload size;
- rate limits per client, with stricter limits for sensitive endpoints such as one-time password checks and password recovery;
- server-side checks of the parameters that control how many records come back;
- container or platform limits for memory, CPU, and processes;
- spending limits or billing alerts for third-party services.

The REST Security Cheat Sheet adds the status codes: `429 Too Many Requests` for a rate limit, `413` for a body that is too large, `415` for an unsupported content type, and `405` for a method that is not allowed.

**Paging caps.** A list endpoint must have a default page size and a maximum. The solution rejects a `limit` above 100 with `400`. It rejects a negative number, a text, a decimal point, and Unicode digits. It uses the pattern `[0-9]{1,9}`, because the Python method `str.isdigit()` also accepts digits from other scripts.

**Token bucket.** A token bucket is a common rate-limit algorithm. A bucket for one client holds up to `capacity` tokens. Each request takes one token. The bucket gets `refill_per_second` new tokens each second, up to the capacity. A client can send a short burst, and a long-term rate is limited.

```python
now = self.clock()
tokens, last = self.buckets.pop(key, (self.capacity, now))
tokens = min(self.capacity, tokens + (now - last) * self.rate)
allowed = tokens >= cost
if allowed:
    tokens -= cost
else:
    retry_after = (cost - tokens) / self.rate
```

Design points:

- Inject the clock. Then a test can move time without a sleep.
- Return the wait time. The API puts it in the `Retry-After` header.
- Limit the number of buckets (`max_keys`). A limiter that stores one entry for each client name can itself use all memory when an attacker uses many names. The solution drops the oldest entry when the table is full. The cost: a dropped client starts with a full bucket again. Choose the limit with that in mind.
- Choose the key with care. An IP address is easy to rotate and can hide many users behind one address. A user id needs authentication first.

A rate limit in one process does not work for many servers. In production, use a shared store or the rate limiting of your gateway. The algorithm is the same.

## 8. API5: function level authorization

**Broken Function Level Authorization** lets a normal user call an administrative function. OWASP advises you to use one central authorization module that every business function calls, to deny by default, and to review all endpoints. Do not assume that a route is protected because its path looks internal.

In the solution, `list` and `delete` need the `admin` role. The tests check the case where a token claims `"role": "admin"` but the account store says `user`. The answer is `403`.

BOLA and BFLA differ:

| Risk | The question | Example |
|---|---|---|
| BOLA | May this user use this object? | Read `/accounts/u2` as `u1` |
| BFLA | May this user call this function? | `DELETE /accounts/u1` as a normal user |

## 9. The other risks in short

**API6: Unrestricted Access to Sensitive Business Flows.** A flow such as "buy a ticket" works as designed, but a script can abuse it, for example to buy all of the stock. OWASP advises you to find the flows that can harm the business and to protect them at the right level: device checks, human verification, and detection of behavior that a person cannot do (a purchase in less than a second).

**API7: Server Side Request Forgery.** The API fetches a URL that the client supplies. The attacker aims the server at an internal address. Defenses from OWASP: isolate the fetching function on the network, use allowlists for origins, schemes, ports, and media types, turn off redirects, and use a tested URL parser. Do not return the raw response to the client.

**API8: Security Misconfiguration.** Missing hardening, open permissions, verbose errors, or a wrong CORS policy. Use a repeatable hardening process, TLS for all traffic, disabled HTTP methods that you do not use, a CORS policy, and defined response schemas that include error responses, so that no stack trace leaves the server.

**API10: Unsafe Consumption of APIs.** Developers trust the data from a partner API more than user input. Treat the data from a third-party API as untrusted: use TLS, validate and sanitize the data, do not follow redirects blindly, and keep an allowlist of destinations.

## 10. API9: inventory

**Improper Inventory Management** is the loss of track of hosts, versions, endpoints, and the data that you share. Old versions, test hosts, and forgotten routes have no owner and no patches. OWASP advises you to:

- keep a complete inventory of API hosts with their environment, audience, and version;
- document authentication, errors, rate limits, CORS, and endpoints, and generate the documents in the pipeline;
- protect every exposed version, not only production, and plan the retirement of old ones.

A simple and useful check compares two lists. One list comes from the code: the routes that the server really serves. The other comes from the documentation. The difference tells you two things:

- A route that is in the code but not in the documents is a *shadow* route. Nobody reviewed it.
- A route that is in the documents but not in the code is a *stale* document.

In the solution, `inventory_diff` normalizes both lists (method in upper case, every `{name}` becomes `{}`), and returns `undocumented` and `unimplemented`. Run such a check in the pipeline and fail the build when a shadow route appears.

## 11. Headers, errors, and content types

Some small rules cover many problems:

- Return `application/json` for JSON. Require `Content-Type: application/json` on requests with a body, and return `415` otherwise.
- Allow only the methods that a route needs, and return `405` with an `Allow` header for the others.
- Return generic errors. The API in this module answers an unexpected exception with `{"error": "internal error"}` and no detail.
- Limit the size of a body, and the number of query parameters. Reject a repeated query parameter when the route expects one value.
- Always use TLS. This lab uses plain HTTP on loopback only.

## 12. A review checklist

For each route, ask:

1. Who may call it? Is the check in the central function?
2. For each object id: may this user use this object?
3. Which properties can the client set? Which can the client see? Are both lists explicit?
4. What are the limits for size, count, rate, and cost?
5. Is the token checked with a fixed algorithm, issuer, audience, type, and expiry?
6. Is the route in the inventory?
7. Do error answers show internal data?

## Project tasks

All tasks are in `project/guards.py`. Each `TODO(n)` matches one task. The files `api.py` and `server.py` are given.

1. **`verify_jwt(token, key, issuer, audience, now, leeway=0)`** Follow section 5. Raise `ValueError` for a key shorter than 32 bytes. Raise `JwtError` for every other fault. Use the given helpers `decode_json_part` and `b64url_decode`. Return the claims.
2. **`TokenBucket.allow(key, cost=1)`** Return `(allowed, retry_after_seconds)`. Refill by the time that has passed. Never exceed the capacity. Raise `ValueError` when `cost` is above the capacity. Keep at most `max_keys` buckets, and drop the oldest first.
3. **`parse_page(query, default=20, maximum=100, max_offset=100_000)`** Return `(limit, offset)`. Use `parse_number`. Raise `ApiError(400, ...)` for each bad value.
4. **`apply_profile_update(body)` and `account_view(account, viewer_is_admin)`** Accept only `display_name` (1 to 80 characters, no control characters) and `email` (at most 120 characters, a simple pattern). Reject all other fields with `ApiError(400, ...)`. Return only `id`, `display_name`, `email`, and `plan`, and `role` for an administrator.
5. **`authorize(accounts, sub, action, account_id=None)`** Follow section 3 and section 8. Return the viewer account.
6. **`inventory_diff(implemented, documented)`** Use `normalize_route`. Return a dictionary with the sorted lists `undocumented` and `unimplemented`.

## Run the tests

```sh
cd solution
make test      # last line: 57 passed, 0 failed
make clean
```

To see the API work, run `python3 server.py` in `solution/`. It prints the port. The server listens on `127.0.0.1` only, and it uses a random key at each start. Because you do not have a token issuer, use the tests to see the API in use.

## Common mistakes

- Taking the algorithm from the token header.
- Reading the claims before the signature check, and then using them.
- Checking `exp` but not `iss` and `aud`.
- Using the role from a token claim as the final authority.
- Returning the stored object and hoping that the client ignores the internal fields.
- Copying the request body into the stored object.
- Using `str.isdigit()` to validate a number, or no upper limit on the page size.
- Putting a rate limiter only on the login route.
- Using a short, human-chosen HMAC key.

## Going further

- Add a rate limit for each subject after authentication, with a lower limit for `PATCH`.
- Add a `jti` deny list and a `DELETE /sessions` route that revokes a token.
- Replace HS256 with a public-key algorithm and a key set that is selected by `kid`. Write the rules that stop key confusion.
- Generate the documented route list from a small OpenAPI file and run `inventory_diff` in the test.

## Verification status

- `make test` in `solution/`: `57 passed, 0 failed` (Python 3.13.5).
- `make test` in `project/`: builds, `16 passed, 41 failed`.
- The folders `project/tests` and `solution/tests` have no difference.
- `make test` in `solution/` on Python 3.15 (image `python:3.15-slim`, `--network none`): `57 passed, 0 failed`.
- The HTTP test binds `127.0.0.1` on port 0. It needs no root and no outside host.

## Sources

Content without a source is the author's own design.

- https://api-security.owasp.org/editions/2023/en/0x11-t10 - the ids and names of the ten risks (checked 2026-12-16)
- https://api-security.owasp.org/editions/2023/en/0xa1-broken-object-level-authorization/ - API1 description and prevention (checked 2026-12-16)
- https://api-security.owasp.org/editions/2023/en/0xa2-broken-authentication/ - API2 description and prevention (checked 2026-12-16)
- https://api-security.owasp.org/editions/2023/en/0xa3-broken-object-property-level-authorization/ - API3, the merge of excessive data exposure and mass assignment (checked 2026-12-16)
- https://api-security.owasp.org/editions/2023/en/0xa4-unrestricted-resource-consumption/ - API4 description and prevention (checked 2026-12-16)
- https://api-security.owasp.org/editions/2023/en/0xa5-broken-function-level-authorization/ - API5 description and prevention (checked 2026-12-16)
- https://api-security.owasp.org/editions/2023/en/0xa6-unrestricted-access-to-sensitive-business-flows/ - API6 (checked 2026-12-16)
- https://api-security.owasp.org/editions/2023/en/0xa7-server-side-request-forgery/ - API7 (checked 2026-12-16)
- https://api-security.owasp.org/editions/2023/en/0xa8-security-misconfiguration/ - API8 (checked 2026-12-16)
- https://api-security.owasp.org/editions/2023/en/0xa9-improper-inventory-management/ - API9 (checked 2026-12-16)
- https://api-security.owasp.org/editions/2023/en/0xaa-unsafe-consumption-of-apis/ - API10 (checked 2026-12-16)
- https://www.rfc-editor.org/rfc/rfc8725 - the titles of the best practices in section 3 (checked 2026-12-16)
- https://cheatsheetseries.owasp.org/cheatsheets/JSON_Web_Token_Cheat_Sheet.html - none algorithm, algorithm confusion, header keys, claims, `typ`, revocation (checked 2026-12-16)
- https://cheatsheetseries.owasp.org/cheatsheets/REST_Security_Cheat_Sheet.html - status codes 429, 413, 415, 405, JWT claims, input validation (checked 2026-12-16)
- https://top10.owasp.org/2025/ - the id A01:2025 Broken Access Control (checked 2026-12-16)
- The token bucket algorithm and the Python `str.isdigit()` behavior are the author's own knowledge; no source was read for them (not confirmed).
