# Authentication and Sessions: Passwords, MFA, Sessions, and OAuth (OWASP A07:2025)

> **Level:** Intermediate · **Time:** 5-7 hours · **Tested with:** Python 3.13 and 3.15 (standard library only; `hashlib.scrypt` needs OpenSSL)

## What you will build

You build the core of a login service as a library. It has no web server. You write it in ten steps, and each step has tests:

- password storage with `hashlib.scrypt`, with the parameters from the OWASP Password Storage Cheat Sheet, and a constant-time check;
- a password policy that follows NIST SP 800-63B-4;
- a session store with random identifiers, idle and absolute timeouts, and identifier rotation;
- a session cookie with the correct attributes;
- a login throttle with exponential backoff;
- a Time-based One-Time Password (TOTP) check (RFC 6238), which you write from the RFC;
- the login flow that joins all parts, with one error for all failures.

The starter code has weak versions. For example, it stores an unsalted SHA-256 hash, and it reuses a session identifier that the client sends. The test passwords in this module are plain sample values and are not real secrets.

## What you will learn

- Store passwords with a memory-hard hash, with a salt and the current cost parameters.
- Write a password policy that follows NIST SP 800-63B-4: long passwords, a blocklist, and no composition rules.
- Create session identifiers, and rotate them to stop session fixation.
- Set the cookie attributes `Secure`, `HttpOnly`, `SameSite`, and the `__Host-` prefix.
- Limit guessing without a simple way to lock out other users.
- Implement and use TOTP correctly, with a time window and replay protection.
- Describe passkeys (WebAuthn), OAuth 2.0 security (RFC 9700), the state of OAuth 2.1, and OpenID Connect.

## Before you start

Prerequisites (skills):

- You can write Python classes and use `dataclasses`.
- You know what a hash function and an HTTP cookie are.
- You know what a Unix timestamp is.

Setup:

1. Install Python 3.13 or newer and GNU Make. No package is needed.
2. Open a terminal in the module folder.
3. Run the tests in `project/`. Most of them fail.
4. Edit `project/src/authsvc.py`. Search for `TODO(`.
5. Run the tests again. Repeat until the last line shows `0 failed`.

```sh
cd project
make test
```

The folder `solution/` holds the complete code. Use it to compare your work.

## 1. Authentication failures in the Top 10

OWASP names the category A07:2025 Authentication Failures. The page maps 36 weakness types. The main groups are:

- default, hard-coded, or empty credentials (CWE-259, CWE-798);
- weak or bypassable authentication (CWE-287, CWE-306);
- no limit on repeated guessing (CWE-307);
- weak password rules, change, and recovery (CWE-521, CWE-620, CWE-640);
- session handling: session fixation (CWE-384) and weak expiry (CWE-613).

The prevention list of OWASP is short. Use multi-factor authentication. Block default credentials. Slow down failed logins. Check new passwords against lists of common passwords. Do not force a periodic change. Return the same message for all failures. Issue a new random session identifier after login. Prefer a proven identity system over your own code. This module shows how each point looks in code.

## 2. Standards map

| Item | Name | Where this module covers it |
|---|---|---|
| OWASP Top 10:2025 A07:2025 | Authentication Failures | Whole module |
| CWE-384 | Session fixation | Section 7, Task 5 and Task 10 |
| CWE-613 | Insufficient session expiration | Section 7, Task 4 |
| CWE-307 | Improper restriction of excessive authentication attempts | Section 8, Task 7 |
| CWE-521 | Weak password requirements | Section 4, Task 3 |
| CWE-916 | Password hash with insufficient computational effort (named under A04:2025) | Section 3, Tasks 1 and 2 |
| NIST SP 800-63B-4 | Authentication and Authenticator Management | Sections 4, 6, 7, 9 |
| OWASP Password Storage Cheat Sheet | Parameters for Argon2id, scrypt, PBKDF2, bcrypt | Section 3 |
| OWASP Session Management Cheat Sheet | Identifier, cookie, timeout, logout rules | Section 7 |
| OWASP Authentication Cheat Sheet | Generic errors, brute-force protection | Section 8 |
| RFC 6238 (and RFC 4226) | TOTP (and HOTP) | Section 6, Tasks 8 and 9 |
| RFC 9700 (BCP 240) | OAuth 2.0 Security Best Current Practice | Section 10 |
| W3C WebAuthn Level 3 | Public-key credentials, passkeys | Section 9 |
| OpenID Connect Core 1.0 | Identity layer on OAuth 2.0 | Section 10 |

## 3. Password storage

A password database will leak at some time. The storage method decides how much harm follows. A fast hash such as SHA-256 lets an attacker test billions of guesses each second on a graphics card. A password hashing function is slow on purpose, and the memory-hard types are costly on special hardware too.

The OWASP Password Storage Cheat Sheet gives this order of choice:

| Function | When to use | Minimum parameters from the cheat sheet |
|---|---|---|
| Argon2id | First choice | memory 19 MiB (`m=19456`), 2 iterations, parallelism 1 |
| scrypt | If Argon2id is not available | `N=2^17` (128 MiB), `r=8`, `p=1` |
| bcrypt | Legacy systems only | work factor at least 10, password length limit of 72 bytes |
| PBKDF2 | If FIPS-140 compliance is required | HMAC-SHA-256 with 600,000 iterations; HMAC-SHA-512 with 220,000 |

The Python standard library has `hashlib.scrypt` and `hashlib.pbkdf2_hmac`. It has no Argon2id. This module uses scrypt, as the course spec requires, so you need no package. In a real project that can add a package, a maintained Argon2id library is the first choice. Pin its version.

The rules for all functions:

1. **Use a unique random salt for each password.** The salt makes equal passwords give different hashes. It stops precomputed tables. A salt is not secret. Store it with the hash. Use at least 16 random bytes from `secrets`.
2. **Store the parameters with the hash.** The stored text has a self-describing format, for example `scrypt$131072$8$1$<salt>$<digest>`. When you raise the cost later, old hashes still verify. After a good login you hash the password again with the new cost (`needs_rehash`).
3. **Compare in constant time.** The test `==` stops at the first different byte. This can leak information through timing. Use `hmac.compare_digest`.
4. **Normalize the text.** NIST advises Unicode NFC normalization before hashing, so that the same visible text always gives the same bytes.
5. **Never store a reversible password.** Do not encrypt the password. Hash it.

A pepper is an extra secret key, shared by all passwords, that you keep outside the database (for example in a vault or hardware security module). It adds a layer. It does not help alone, and a change of a pepper needs a password reset for all users who it covers.

The code of the lab:

```python
@dataclass(frozen=True)
class ScryptParams:
    n: int = 2**17
    r: int = 8
    p: int = 1
    salt_len: int = 16
    dklen: int = 32

def hash_password(password, params=DEFAULT_PARAMS, salt=None):
    if salt is None:
        salt = secrets.token_bytes(params.salt_len)
    digest = _derive(password, salt, params, params.dklen)
    salt_b64 = base64.b64encode(salt).decode("ascii")
    digest_b64 = base64.b64encode(digest).decode("ascii")
    return f"scrypt${params.n}${params.r}${params.p}${salt_b64}${digest_b64}"

def verify_password(stored, password):
    try:
        params, salt, expected = parse_hash(stored)
    except ValueError:
        return False
    actual = _derive(password, salt, params, len(expected))
    return hmac.compare_digest(actual, expected)
```

The helper `_derive` calls `hashlib.scrypt` with `maxmem=2**28`. The default memory limit of OpenSSL is 32 MiB. It is too small for `N=2^17` and `r=8`, which needs about 128 MiB. A malformed stored value counts as a failed login. It must not raise an error that tells an attacker about the format.

The tests use a cheap `ScryptParams(n=2**10)` for speed. One test checks that `DEFAULT_PARAMS` equals the cheat sheet values, and one test runs a real hash with the default cost.

## 4. Password policy (NIST SP 800-63B-4)

NIST SP 800-63B-4 changed many old habits. The points from its section 3.1.1.2, which the lab uses:

- **Length.** The minimum is 15 characters when the password is the only factor. It can be 8 characters when the password is one part of multi-factor authentication. The verifier must accept at least 64 characters. The lab sets an upper limit of 256 to bound the work of the server.
- **No composition rules.** Do not require upper case, digits, or symbols. They push users to predictable patterns.
- **No periodic change.** Force a change only when the password is compromised.
- **Blocklist.** Reject a new password that is in a list of breached or common passwords, a dictionary word, or text that comes from the context, such as the service name or the user name. Tell the user why.
- **Unicode and pasting.** Accept all Unicode characters, count each code point as one character, allow password managers, and do not block pasting.

```python
def check_password(password, username, blocklist, mfa=False):
    text = normalize(password)
    problems = []
    if len(text) < (8 if mfa else 15):
        problems.append("too_short")
    if len(text) > MAX_PASSWORD_LENGTH:
        problems.append("too_long")
    if text.casefold() in blocklist:
        problems.append("blocklisted")
    if username and username.casefold() in text.casefold():
        problems.append("contains_username")
    return problems
```

The function returns a list of problem codes. The user interface turns each code into a clear message. A real blocklist is large (millions of entries) and often comes from a breached-password service or a public list. The lab passes a small set.

## 5. Multi-factor authentication and assurance levels

A second factor makes a stolen password less useful. NIST SP 800-63B-4 sets three Authentication Assurance Levels (AAL). The values below are from section 2 of the document:

| Level | Meaning | Reauthentication limits |
|---|---|---|
| AAL1 | Single-factor is allowed. Multi-factor options should be offered. | Overall: 30 days at most |
| AAL2 | Two factors. A phishing-resistant option must be offered. | Overall: 24 hours at most; inactivity: 1 hour at most |
| AAL3 | Phishing-resistant cryptographic authentication with a key that cannot be exported, and two factors. | Overall: 12 hours at most; inactivity: 15 minutes at most |

Not all second factors are equal:

- **SMS and voice codes** are the weakest. The phone number can be moved to another SIM card, and the code can be forwarded by a fake page.
- **TOTP apps** are better. A fake page can still ask the user for the code and pass it on at once. TOTP is not phishing resistant.
- **Passkeys and hardware security keys (WebAuthn)** are phishing resistant. The browser checks the web site origin. Section 9 gives the overview.

## 6. TOTP (RFC 6238)

TOTP makes a short code from a shared secret and the clock. It is HOTP (RFC 4226) with a time value in place of a counter. The formula:

1. `T = floor((unix_time - T0) / X)`. The defaults are `T0 = 0` and `X = 30` seconds.
2. `mac = HMAC(secret, T as 8 bytes, big-endian)`. The default hash is SHA-1. The RFC permits SHA-256 and SHA-512.
3. **Dynamic truncation.** The offset is the low 4 bits of the last byte of `mac`. Take the 4 bytes that start at the offset. Clear the top bit. Read the result as a big-endian integer.
4. The code is that integer modulo `10**digits`, padded with leading zeros.

```python
def hotp(secret, counter, digits=6, digestmod=hashlib.sha1):
    mac = hmac.new(secret, struct.pack(">Q", counter), digestmod).digest()
    offset = mac[-1] & 0x0F
    number = int.from_bytes(mac[offset : offset + 4], "big") & 0x7FFFFFFF
    return str(number % 10**digits).zfill(digits)
```

The RFC test vectors in Appendix B use the ASCII secret `12345678901234567890` and 8 digits. At time 59 the code is `94287082`. The tests in this module check all six SHA-1 vectors. They also check the first counters of RFC 4226 (`755224`, `287082`, `359152`, `969429`, `338314`).

Rules for the verifier (RFC 6238, section 5.2):

- **Allow a small window.** Clocks differ. Accept the previous, current, and next step (`window=1`). A larger window makes guessing easier. The RFC advises to allow at most one step for network delay.
- **Accept a code only once.** The RFC says a verifier must not accept the same code twice after a success. Store the last accepted step for the user. Reject a step that is less than or equal to it.
- **Compare in constant time.** Use `hmac.compare_digest`. Compare bytes of equal type.
- **Limit the tries.** A 6-digit code has only a million values. The login throttle of section 8 applies to a wrong code too.
- **Handle the secret with care.** Make 20 random bytes with `secrets.token_bytes`. Show it once, as Base32 in a QR code, and store it encrypted or in a vault.

```python
def verify_totp(secret, code, unix_time, last_step=None, window=1, step=30, digits=6):
    current = int(unix_time) // step
    accepted = None
    for candidate in range(current - window, current + window + 1):
        expected = hotp(secret, candidate, digits)
        if hmac.compare_digest(expected.encode("ascii"), code.encode("ascii", "replace")):
            accepted = candidate
    if accepted is None or (last_step is not None and accepted <= last_step):
        return None
    return accepted
```

The loop does not stop at the first match, so the run time does not show which step matched. `code.encode("ascii", "replace")` turns a non-ASCII code into question marks, so `compare_digest` does not raise a `TypeError`.

## 7. Sessions

After login, the server must know the user in later requests. The usual method is a session identifier in a cookie. The identifier is a bearer token. Anyone who holds it acts as the user.

### The identifier

- Make it with a cryptographically secure random generator. In Python use `secrets.token_urlsafe(32)`. The OWASP Session Management Cheat Sheet requires at least 64 bits of entropy. 32 random bytes give 256 bits.
- It must be meaningless. Do not put the user name, the role, or a counter in it. Keep the data on the server.
- Keep it out of URLs, logs, and `localStorage`. A URL leaks through the `Referer` header, the browser history, and logs.
- The lab stores only `sha256(sid)` as the key. A read of the session table then does not give working identifiers. The identifier already has high entropy, so a fast hash is correct here. A password hash is not needed.

### Fixation and rotation

In a session fixation attack, the attacker gets a valid identifier (for example from the login page), makes the victim use it, and waits for the victim to log in. If the server keeps the same identifier after login, the attacker now holds a logged-in session. The fix: create a new identifier at login, and destroy the old one. Do the same after each change of privilege, such as a password change or a role change.

```python
def rotate(self, sid):
    record = self._records.get(_key(sid))
    if record is None or self.get(sid) is None:
        return None
    self.destroy(sid)
    return self.create(record["user"], created=record["created"])
```

Rotation keeps the original `created` time. A session must not live longer if a client calls rotate again and again.

### Timeouts and logout

- **Idle timeout:** the session ends after a time with no use.
- **Absolute timeout:** the session ends after a fixed time, even with constant use.
- Enforce both on the server. A cookie `Max-Age` is a hint to the browser, not a control.
- Choose the values by risk. OWASP names 2 to 5 minutes idle for high-value applications and 15 to 30 for low-risk ones. NIST gives the maximum values in the table of section 5. Write down any difference.
- At logout, delete the session on the server and also clear the cookie. Clearing only the cookie leaves a valid identifier on the server. After a password change, `destroy_all` ends the other sessions of the user.

### The cookie

```python
COOKIE_NAME = "__Host-sid"

def session_cookie(sid, max_age=None):
    parts = [f"{COOKIE_NAME}={sid}", "Path=/", "Secure", "HttpOnly", "SameSite=Lax"]
    if max_age is not None:
        parts.append(f"Max-Age={int(max_age)}")
    return "; ".join(parts)
```

| Attribute | Effect |
|---|---|
| `Secure` | The browser sends the cookie only on HTTPS. |
| `HttpOnly` | Script cannot read the cookie, so an XSS flaw cannot copy it. |
| `SameSite=Lax` or `Strict` | The browser does not send the cookie on most cross-site requests. It limits CSRF (cross-site request forgery). Use `None` only with a real need, and then with `Secure`. |
| `__Host-` prefix | The browser accepts the cookie only with `Secure`, with `Path=/`, and without a `Domain` attribute. A subdomain cannot overwrite it. |

Send `Cache-Control: no-store` on responses that hold private data. A `Clear-Site-Data` header at logout is an extra step.

## 8. Guessing, enumeration, and lockout

Online guessing and "credential stuffing" (use of passwords from other leaks) are the common attacks. NIST SP 800-63B-4 requires a limit on consecutive failed tries on one account. The maximum is 100 before the authenticator is disabled. A real service uses a much lower number.

Three design rules, from the OWASP Authentication Cheat Sheet:

1. **One message for all failures.** "Invalid credentials" for a wrong password, an unknown user, and a locked account. The HTTP status code must be equal too. Registration and password reset pages must not say "this e-mail exists".
2. **Equal work.** If the server skips the slow hash for an unknown user, the response time shows that the user does not exist. The lab hashes a dummy value for unknown names. The test counts the calls.
3. **Throttle on the account, not on the address.** An attacker can change the source address. Tie the failure count to the account name.

A hard lockout ("locked until an admin acts") lets an attacker lock a real user out on purpose. An exponential backoff is a better default. After a few free failures, each failure doubles the delay, up to a cap:

```python
def failure(self, username):
    record = self._state.setdefault(username.casefold(), {"count": 0, "until": 0.0})
    record["count"] += 1
    if record["count"] > self.free:
        delay = min(self.cap, self.base * 2 ** (record["count"] - self.free - 1))
        record["until"] = self.clock() + delay
```

With `free=3`, `base=1`, and `cap=900`, the delays are 1, 2, 4, 8 seconds, and so on, up to 15 minutes. A strong password and a second factor do the real work. The throttle makes guessing slow. Add alerts, and give a locked user a safe recovery path (for example the password reset by e-mail). A CAPTCHA after several failures is a useful extra layer, not a full control.

The lab keeps the state in memory. A real service with many servers keeps the counters in a shared store.

## 9. Passkeys and WebAuthn

WebAuthn Level 3 became a W3C Recommendation on 25 August 2026. It is the web API behind passkeys. The key points:

- The user holds a key pair. The server stores only the public key. There is no shared secret to steal from the server.
- The credential is bound to the relying party (the web site). The browser signs only for the right origin, so a fake page cannot get a valid response. This is why WebAuthn is phishing resistant.
- A discoverable credential (a passkey) lets the user sign in without typing a user name first.
- A passkey can be synced between devices by a cloud account, or it can be tied to one hardware key. NIST SP 800-63B-4 allows syncable authenticators at AAL1 and AAL2 and does not allow them at AAL3, because the private key can leave the device.

The ceremony has two steps. At registration, the server sends a random challenge and the browser returns a new public key. At sign-in, the server sends a new challenge, and the authenticator signs it. The server checks the signature, the challenge, the origin, and the signature counter. Use a maintained server library. Do not write the verification yourself. Keep passwords as a fallback only while you move users.

## 10. OAuth 2.0, OAuth 2.1, and OpenID Connect

When a user signs in through another provider ("Sign in with ..."), the application uses OAuth 2.0 for delegated access and OpenID Connect (OIDC) for identity. RFC 9700 (BCP 240) is the current security best practice for OAuth 2.0. The main rules:

- **Use the authorization code flow with PKCE.** Public clients must use PKCE. Confidential clients should use it. The server must enforce the `code_verifier`. Use only the `S256` method.
- **Do not use the implicit grant.** Do not return access tokens in the authorization response.
- **Do not use the password grant** (resource owner password credentials).
- **Match redirect URIs exactly.** Use string comparison. The only exception is the port of a loopback address for a native app. Do not expose open redirectors.
- **Protect refresh tokens of public clients.** Bind them to the sender, or rotate them after each use.
- **Limit access tokens.** Restrict a token to one resource server (audience). Bind it to the client with mutual TLS (RFC 8705) or DPoP (RFC 9449) when you can.
- **Defend against mix-up.** A client that talks to more than one authorization server must check the `iss` response parameter (RFC 9207).

OAuth 2.1 merges OAuth 2.0 (RFC 6749 and RFC 6750) with these practices. It makes PKCE mandatory and drops the implicit and password grants. As of 2026-12-16, it is still an Internet-Draft of the IETF OAuth working group (`draft-ietf-oauth-v2-1-18`, 11 December 2026), not an RFC. Build to RFC 9700 now. That work will fit OAuth 2.1 later.

OpenID Connect Core 1.0 adds an identity layer. The ID Token is a signed JWT. Before you trust it, check these points: the signature, `iss` (the expected provider), `aud` (contains your client id), `exp` (not expired), and `nonce` (equals the value that you sent). The `sub` claim is the stable user identifier. Do not use the e-mail address as the key. An ID Token proves a login. It is not an access token for an API. Use a maintained library for all of these checks.

## 11. Account recovery and other points

- Send a reset link with a random token of at least 128 bits. Store only its hash. Make it single-use, with a short life of minutes. Do not say whether the account exists.
- Treat recovery as an authentication path. If it is weaker than the password, attackers use it.
- Ask for a new login (reauthentication) before a high-risk action, such as a change of password or e-mail address.
- Log login successes and failures, password changes, and factor changes. Never log passwords, codes, or full session identifiers.
- Remove default accounts and default passwords before release.

## Project tasks

All code is in `project/src/authsvc.py`. Task `n` is the line `TODO(n)`.

1. **`hash_password`.** Make a random salt. Derive with scrypt through `_derive`. Return `scrypt$n$r$p$salt$digest`.
2. **`verify_password`.** Use `parse_hash`. Return `False` for a bad format. Derive again and use `hmac.compare_digest`.
3. **`check_password`.** Apply the NIST rules: 15 or 8 characters, a 256 limit, blocklist, user name, and no composition rules.
4. **`SessionStore.create` and `get`.** Use `secrets.token_urlsafe(32)`. Store under `_key(sid)`. Enforce the idle and the absolute timeout.
5. **`SessionStore.rotate`.** Give a new identifier, destroy the old one, and keep the `created` time.
6. **`session_cookie`.** Build the `__Host-` cookie with `Secure`, `HttpOnly`, `SameSite=Lax`, and `Path=/`.
7. **`LoginThrottle`.** Count failures for each name. Use exponential delay after the free tries, with a cap.
8. **`hotp`.** Write the HMAC and the dynamic truncation. Pass the RFC vectors.
9. **`verify_totp`.** Check the window and the replay rule. Use a constant-time compare.
10. **`AuthService.login`.** Join all parts. Use one error. Hash a dummy value for an unknown user. Rotate a presented session. Upgrade old hashes.

## Run the tests

```sh
cd solution
make test
```

The solution prints `49 passed, 0 failed`. The starter in `project/` prints `12 passed, 37 failed`. The two `tests/` folders are the same. When a test fails, `make` ends with an error exit code, and the summary line comes just before the `make` error line.

Run `make clean` to remove the cache folders.

## Common mistakes

- Using SHA-256, MD5, or a fast hash for passwords, or using one global salt.
- Using `==` to compare hashes, tokens, or codes.
- Using the `random` module for identifiers or secrets. Use `secrets`.
- Keeping the same session identifier across the login.
- Setting only a cookie expiry and no server-side timeout.
- Giving different messages (or different response times) for "no such user" and "wrong password".
- Locking an account without a limit and without a recovery path, so that anyone can lock out any user.
- Accepting the same TOTP code twice, or accepting a very wide time window.
- Forcing password changes every 90 days and rules like "one digit and one symbol". NIST advises against both.
- Writing your own JWT or OAuth code when a maintained library exists.

## Going further

- Add `pbkdf2_hmac` as a second scheme with 600,000 iterations of SHA-256. Let `verify_password` read both schemes.
- Add recovery codes for TOTP. Store them as hashes and let each code work once.
- Add a function that reads a large blocklist file in a streaming way and checks a password in constant memory.
- Write a model of a WebAuthn ceremony as a state machine with tests. Do not do the cryptography.

## Verification status

- `make test` in `solution/` with Python 3.13.5: `49 passed, 0 failed`.
- `make test` in `project/` with Python 3.13.5: `12 passed, 37 failed` (exit code not 0).
- `diff -r project/tests solution/tests`: no difference.
- `python3 tests/run_tests.py` in the `python:3.15-slim` image (Python 3.15.3, no network): `49 passed, 0 failed` in `solution/`, `12 passed, 37 failed` in `project/`.
- RFC 6238 vectors and the RFC 4226 counter vectors pass in the tests. The RFC 6238 vectors come from the RFC page that the authors read. The RFC 4226 values were not read from the RFC in this session. The code gives the same values, which supports them.

## Sources

- https://top10.owasp.org/2025/A07_2025-Authentication_Failures/ — the 36 CWEs of A07:2025 and the prevention points (MFA, throttle, blocklist, no forced rotation, same error text, new session id, token claim checks) (checked 2026-12-16).
- https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html — Argon2id, scrypt, bcrypt, PBKDF2 parameters, and the pepper advice (checked 2026-12-16).
- https://pages.nist.gov/800-63-4/sp800-63b.html — password length 15 and 8, 64 characters accepted, no composition rules, no periodic change, blocklist, Unicode and NFC, AAL1 to AAL3 reauthentication limits, syncable authenticators, the limit of 100 failed tries. Only the first part of the long page was read (checked 2026-12-16).
- https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html — 64 bits of entropy, cookie attributes and the `__Host-` prefix, renewal at login, idle and absolute timeouts, logout, `Cache-Control: no-store` (checked 2026-12-16).
- https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html — generic errors, equal processing, throttling and lockout on the account, exponential delay, CAPTCHA as an extra layer (checked 2026-12-16).
- https://www.rfc-editor.org/rfc/rfc6238.html — the TOTP formula, step 30 seconds, hash options, one-step window, no second use of a code, Appendix B vectors (checked 2026-12-16).
- https://www.rfc-editor.org/rfc/rfc9700.html — the OAuth 2.0 security recommendations in section 10. Only the first part of the page was read (checked 2026-12-16).
- https://datatracker.ietf.org/doc/draft-ietf-oauth-v2-1/ — OAuth 2.1 is draft 18 of 11 December 2026 and is not an RFC (checked 2026-12-16).
- https://www.w3.org/TR/webauthn-3/ — WebAuthn Level 3 is a W3C Recommendation of 25 August 2026; passkeys; origin binding (checked 2026-12-16).
- https://openid.net/specs/openid-connect-core-1_0.html — ID Token claims and the checks of section 10 (checked 2026-12-16).
- Not confirmed: the RFC 4226 test values, the OWASP idle timeout numbers beyond the summary read, and the statement that SMS codes are the weakest factor (author's knowledge).

Content without a source is the author's own design.
