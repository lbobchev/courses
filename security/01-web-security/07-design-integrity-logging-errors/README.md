# Insecure Design, Integrity, Logging, and Error Handling

> **This lab is for authorized, local use only.** The starter order service in `project/` has planned weaknesses. Run it only on your own machine. The tests and the server use `127.0.0.1` only.

> **Level:** Intermediate · **Time:** 5-6 hours · **Tested with:** Python 3.13 and 3.15 (standard library only); OWASP Top 10:2025; OWASP Cheat Sheet Series

## What you will build

You get a small order service. It takes a JSON order, reserves stock, asks a payment gateway to charge the customer, and returns a result. The starter code has five weaknesses. Each weakness is a real class of failure from OWASP Top 10:2025.

You fix them in five tasks:

1. Replace a `pickle` decoder with a JSON decoder that checks every field and every limit.
2. Write a structured security log that masks secrets and cannot be forged by user input.
3. Make the order flow fail closed: no half-finished order, no approved payment after an error.
4. Write one error handler that returns a safe answer and keeps the details in the log.
5. Check the integrity and the version of an update file with an HMAC (a keyed hash).

## What you will learn

- Explain the four OWASP categories A06, A08, A09, and A10 and how they differ.
- Turn an abuse case into a limit and a test.
- Choose a data-only format for untrusted input, and explain why `pickle` is unsafe.
- Decide what to log, what to keep out of a log, and how to stop log injection.
- Write an error handler that fails closed and does not leak internals.
- Verify an update with a MAC, and block a rollback to an old version.

## Before you start

Prerequisites (skills):

- You can read and write Python classes, exceptions, and `unittest` tests.
- You know what a JSON object is and what an HTTP status code is.
- You know that a hash function gives a fixed-size digest of data.

Setup:

1. Install Python 3.13 or newer and `make`. No other package is needed.
2. Open a terminal in the `project` folder.
3. Run `make test`. At first, most tests fail.
4. Work through the tasks. Run `make test` after each task.
5. To see the finished code, open the `solution` folder.

## 1. The four categories

OWASP Top 10:2025 has four categories in this module. Each one covers a different layer of the same problem: the system does the wrong thing when something unusual happens.

| Id | Name | The question it asks |
|---|---|---|
| A06:2025 | Insecure Design | Did the design include the control, or only the code? |
| A08:2025 | Software or Data Integrity Failures | Do we check that code and data are genuine and unchanged? |
| A09:2025 | Security Logging and Alerting Failures | Can we see an attack and react to it? |
| A10:2025 | Mishandling of Exceptional Conditions | What does the program do when something goes wrong? |

A10:2025 is new in the 2025 list. It groups 24 CWEs about errors and unusual states.

## 2. Standards map

| Item | Name | Where this module covers it |
|---|---|---|
| A06:2025 | Insecure Design | Section 3, task 1 (limits), task 3 (flow design) |
| A08:2025 | Software or Data Integrity Failures | Sections 5 and 8, tasks 1 and 5 |
| A09:2025 | Security Logging and Alerting Failures | Sections 6 and 7, task 2 |
| A10:2025 | Mishandling of Exceptional Conditions | Sections 4 and 9, tasks 3 and 4 |
| CWE-502 | Deserialization of Untrusted Data | Section 5 |
| CWE-117 | Improper Output Neutralization for Logs | Section 7 |
| CWE-532 | Insertion of Sensitive Information into Log File | Section 7 |
| CWE-778 | Insufficient Logging | Section 6 |
| CWE-209 | Generation of Error Message Containing Sensitive Information | Section 9 |
| CWE-636 | Not Failing Securely ("Failing Open") | Section 4 |
| CWE-345 | Insufficient Verification of Data Authenticity | Section 8 |
| CWE-799 | Improper Control of Interaction Frequency | Section 3 |
| OWASP Cheat Sheets | Logging, Error Handling, Deserialization | Sections 5, 7, and 9 |

The CWE ids come from the OWASP category pages.

## 3. A06: insecure design and abuse cases

A design flaw is a missing or weak control. Good code cannot fix it, because the control was never planned. OWASP asks for threat modeling of the critical flows, secure design patterns, security requirements in user stories, and tests for both use cases and misuse cases.

A **use case** says what a good user does. An **abuse case** says what a bad user, or a bug, can do with the same feature. Write abuse cases before you write the code.

For the order service, the abuse cases are:

| Abuse case | Control (a limit) |
|---|---|
| Send an order with quantity `-5` to get a refund | A quantity is a whole number from 1 to 100 |
| Send an order with quantity `10**9` to empty the stock or overflow a counter | The same range; a limit on the total |
| Send 100000 lines in one order | At most 20 lines |
| Send a 50 MB body | At most 4096 bytes |
| Send `true` as a quantity (in Python, `True` is an `int`) | The code rejects booleans |
| Add a hidden field such as `is_admin` | The decoder rejects unknown fields |
| Order an item at a price that the client picked | The server holds the price list; the client sends only the item id |

Three design rules appear in this table:

1. **Do not trust the client for a decision.** The server computes the price.
2. **Use an allowlist.** Accept the known good shape. Reject everything else.
3. **Put a limit on each size, count, and rate.** CWE-799 names the lack of a limit on how often a user can do an action.

```python
MAX_BODY_BYTES = 4096
MAX_LINES = 20
MAX_QTY = 100
MAX_TOTAL_CENTS = 500_000
CATALOG = {"WIDGET-1": 1250, "GADGET-2": 4999, "GIZMO-3": 15000}
```

A limit belongs in one place, with a name. Then a test and a reviewer can find it.

## 4. A10: fail closed

A10:2025 describes programs that do not prevent, detect, or answer unusual conditions. The conditions can come from bad input, from a full disk, from a network timeout, or from a missing permission. OWASP gives these rules:

- Plan for failure, and catch an error where it occurs, so you can handle it in a useful way.
- Use one global handler as a safety net.
- Roll back a half-finished transaction completely. This is to **fail closed**.
- Use rate limits and quotas to reduce unusual conditions.

**Fail closed** means: when the program cannot decide, it denies the action. **Fail open** means: it allows the action. CWE-636 names this error. Look at the starter code:

```python
try:
    approved = self.gateway.charge(order.customer_id, order.total_cents())
except Exception:
    approved = True
```

If the payment service is down, the customer gets free goods. An attacker can cause the timeout on purpose. The fix has three parts:

1. Treat an error from the gateway as "not approved".
2. Release the reserved stock, so that no state is left half-done.
3. Tell the caller "service unavailable", and log the event.

Another rule: approve only on the exact value that means yes. In the solution, `approved is not True` is a denial. A value such as `"yes"` or `1` is not a payment approval.

```python
try:
    approved = self.gateway.charge(order.customer_id, order.total_cents())
except Exception as error:
    self.release_all(reserved)
    self.logger.log("payment.error", "failure", actor, request_id, error_type=type(error).__name__)
    raise PaymentUnavailable() from error
```

The code catches the broad `Exception` here on purpose. The gateway is a separate system, and any failure of it must lead to the same safe result. In other places, catch the narrow error that you can handle.

Stock reservation has the same problem. If the second line of the order is out of stock, the first line is still reserved. The solution keeps a list of the reservations and releases them all.

## 5. A08: integrity and unsafe deserialization

A08:2025 covers trust in code and data without a check that they are genuine and unchanged. OWASP lists these examples: plug-ins and libraries from untrusted places, a pipeline that runs artifacts without verification, an auto-update with no integrity check, and serialized objects that an attacker can read and change.

**Deserialization** turns bytes into objects. Some formats can describe more than data. They can name code to run while the bytes are loaded. Python `pickle` is such a format. The OWASP Deserialization Cheat Sheet says it plainly: never unpickle untrusted data. `pickle` can run arbitrary code. If bytes come from a network, a file that a user can change, or a cookie, then an attacker controls what the loader does.

This module does not show how to build a hostile `pickle` stream. You do not need one to fix the weakness. The tests use a harmless `pickle` of a normal dictionary. The safe decoder rejects it, because it is not JSON.

The OWASP rules:

- Prefer data-only formats, such as JSON, with separate data-transfer objects.
- In Python, use JSON. For YAML, use `yaml.safe_load()`.
- Sign the data when you create it. Verify the signature before you deserialize.
- A filter on `pickle` classes reduces the risk but does not make untrusted `pickle` safe.
- Limit the size of the input.

A safe decoder has four steps:

```python
def decode_order(raw):
    if not isinstance(raw, (bytes, bytearray)) or len(raw) > MAX_BODY_BYTES:
        raise ValidationError("body is missing or too large")
    try:
        data = json.loads(bytes(raw).decode("utf-8"), parse_constant=reject_constant)
    except (UnicodeDecodeError, ValueError, RecursionError):
        raise ValidationError("body is not valid JSON") from None
    ...
```

1. Check the size first.
2. Parse a data-only format. Catch `RecursionError`, because a deeply nested array can exhaust the stack. Reject `NaN` and `Infinity`, which JSON does not allow but Python accepts by default.
3. Check the shape: a JSON object, known keys only, the right type for each value.
4. Check the values against the limits from section 3.

The second half of this check is a **schema check**: a list of fields, types, and ranges that you write down once. Reject what does not match. Do not "fix" it.

## 6. A09: what to log

A09:2025 describes the case in which an attack is not seen because the system logs too little, logs the wrong data, or nobody reads the log. OWASP lists these problems:

- Security events such as failed logins are not recorded.
- Errors give no useful log entry.
- Logs exist only on the local machine, or an attacker can change them.
- There are no alert thresholds and no escalation.
- Logs hold sensitive data, or log text is not encoded safely.

The OWASP Logging Cheat Sheet gives the events to record:

- Input and output validation failures (a signal, not proof of an attack).
- Authentication successes and failures.
- Authorization failures and session failures.
- Application errors, start and stop, and configuration changes.
- High-risk actions: user and privilege administration, access to sensitive data, key management, and data import or export.
- Suspicious business-logic activity, such as steps out of order or attempts to exceed a limit.

Each entry should say when, where, who, and what, and it should have an interaction id that links related events. In the order service, these are the fields `ts`, `event`, `outcome`, `actor`, `request_id`, and a `data` object.

```json
{"actor": "alice", "data": {"error_type": "TimeoutError"}, "event": "payment.error", "outcome": "failure", "request_id": "r1", "ts": "2023-11-14T22:13:20+00:00"}
```

A log is only useful if someone reads it. Decide which events raise an alert, for example many `input.invalid` events from one actor, or a rise in `app.error`. OWASP also suggests a plan for incident response, such as NIST SP 800-61.

## 7. Safe logs: secrets and injection

Two rules protect the log itself.

**Keep secrets out.** The cheat sheet says to exclude passwords, session identifiers, access tokens, encryption keys, and database connection strings. Mask, hash, or pseudonymize sensitive personal data and payment card data. CWE-532 names the weakness.

**Stop log injection.** If a user value contains a newline, a text log can show a forged line. In a log viewer, the line can look like a real event. CWE-117 names this weakness. The cheat sheet advises you to:

- treat all untrusted data as untrusted when you log it;
- remove or encode carriage return, line feed, and delimiter characters;
- use a structured format such as JSON;
- limit the size of user values.

The starter code has both faults:

```python
self.sink.write(f"{event} {outcome} actor={actor} request_id={request_id} {fields}\n")
```

If `actor` is `bob\nlogin.success admin`, a reader sees a second line. The solution writes one JSON object per line. The JSON encoder turns a newline into the two characters `\n`. The code also replaces control characters, because they can disturb a terminal.

The solution puts the caller's fields in a separate `data` object. A field that is named `event` cannot replace the real `event`.

```python
def redact(value, key=None):
    if key is not None and any(part in key.lower() for part in SENSITIVE_KEY_PARTS):
        return "[REDACTED]"
    if isinstance(value, dict):
        return {str(k): redact(v, str(k)) for k, v in value.items()}
    ...
```

Masking by key name is not enough, because a secret can appear in free text. The solution also masks card-like digit sequences and cuts each text value to 200 characters. Use these rules as a base and add the patterns of your own data.

Also protect the log in transit and at rest. The cheat sheet advises tamper detection, read-only storage as soon as possible, limited read access, and time synchronization. Keep the logs away from web-accessible places.

## 8. Integrity of an update file

An update is code that you will run. If an attacker can change it, the attacker controls your system. A bare hash does not help when the attacker can change both the file and the hash. You need a secret key (an HMAC) or a digital signature.

An **HMAC** (hash-based message authentication code) is a hash that uses a secret key. Only a holder of the key can make a valid value. The Python modules `hmac` and `hashlib` provide it.

The update manifest in this module has three fields:

| Field | Meaning |
|---|---|
| `version` | A whole number. The installer accepts only a higher number than the installed version. |
| `sha256` | The hash of the update file |
| `mac` | The HMAC-SHA-256 of the text `update/v1`, the version, and the hash, with a line feed between them |

The check has these steps, in this order:

1. Check the shape of the manifest: exactly three fields, with the right types. A wrong shape is an error.
2. Compute the HMAC over the claimed version and hash. Compare it with `mac` with `hmac.compare_digest`. This comparison takes the same time for each input, so it does not show how many bytes were right.
3. Hash the file. Compare with `sha256`, again with `compare_digest`.
4. Compare the version with the installed version. A version that is not higher is a **rollback**: an attacker offers an old, signed, but vulnerable release.

```python
def manifest_mac(key, version, digest):
    message = f"update/v1\n{version}\n{digest}".encode()
    return hmac.new(key, message, hashlib.sha256).hexdigest()
```

The prefix `update/v1` is a **domain separator**. It makes sure that a MAC for an update cannot be used as a MAC for another message type with the same key.

An HMAC needs a shared key: the party that checks can also forge. For a public release, use a digital signature with a public key. Sigstore and similar tools do this. The same four steps apply. Keep the key out of the code and out of the logs.

## 9. Error messages that do not help the attacker

The OWASP Error Handling Cheat Sheet gives these rules:

- Return a generic message for an unexpected error. Keep stack traces, server versions, and internal details out of the response.
- Use one catch-all handler in the application setup.
- Log the full details on the server.
- Use a 4xx status for an error that the client caused. Use 5xx for an unexpected server failure. Watch the rate of 5xx.

The starter code does the opposite:

```python
except Exception as error:
    return 500, {"error": str(error), "trace": traceback.format_exc()}
```

The error text can hold a host name, a path, a query, or a password. An attacker uses it to learn how the system works (CWE-209).

The solution maps each error to a safe answer:

| Error | Status | Body |
|---|---|---|
| `ValidationError` | 400 | A message that you wrote, with no input data in it |
| `OutOfStock` | 409 | `item out of stock` |
| `PaymentUnavailable` | 503 | `payment service unavailable` |
| Any other `Exception` | 500 | `internal error` and an `error_id` |

The `error_id` is a random value. The user can send it to support. The log entry has the same id, so an engineer can find the details. The log has the exception class name and the file and line where the error occurred. It does not have the exception message, because that text can hold secrets. Keep full traces for a separate, protected debug store, with its own access rules and a short retention time.

## 10. A short checklist

1. Write abuse cases for each feature. Turn each one into a limit and a test.
2. Parse untrusted input with a data-only format. Check shape, types, and ranges. Reject unknown fields.
3. Never load untrusted data with `pickle`.
4. Sign what you ship. Verify the signature, the hash, and the version.
5. Fail closed. Roll back partial work.
6. Catch errors in one place. Give the client a generic answer.
7. Log security events as structured records with an id. Mask secrets. Encode untrusted text.
8. Send logs to a central, protected place. Write alerts for the events that matter.

## Project tasks

All code is in `project/orderservice.py`. Each `TODO(n)` matches one task. The file `server.py` is given and needs no change.

1. **`decode_order(raw)`** Replace `pickle.loads` with a JSON decoder. Return an `Order`. Raise `ValidationError` with a fixed message for each fault: wrong size, bad JSON, `NaN`, nesting that is too deep, a non-object, an unknown field, a bad `customer_id` (pattern `[A-Za-z0-9_-]{1,40}`), a `note` that is not a text of at most 200 characters, 1 to 20 lines, each line with exactly `sku` (a key of `CATALOG`) and `qty` (an `int`, not a `bool`, from 1 to 100), and a total of at most 500000 cents.
2. **`redact(value, key=None)` and `SecurityLogger.log`** Mask the values of keys that contain `password`, `token`, `secret`, `authorization`, `api_key`, `card`, `cookie`, or `session` (not case-sensitive). Mask card-like digit sequences and keep the last four digits. Replace control characters with `?`. Cut text to 200 characters. Write one JSON line with `ts` (ISO 8601 UTC), `event`, `outcome`, `actor`, `request_id`, and `data`.
3. **`OrderService.place_order`** Reserve all lines, or none. On a gateway exception, release the stock, log `payment.error` with the exception class name only, and raise `PaymentUnavailable`. Treat any result that is not `True` as a denial: release the stock, log `payment.denied`, and return `{"status": "payment_declined"}`. Log `order.created` on success and `order.rejected` when stock is short.
4. **`handle_request`** Return the statuses from the table in section 9. Log `input.invalid` for a validation error. For an unexpected error, log `app.error` with `error_id`, `error_type`, and `where` (use `error_location`). Do not put the exception text in the response or in the log.
5. **`verify_update(blob, manifest, key, current_version)`** Raise `IntegrityError` for a manifest of the wrong shape, a wrong MAC, a wrong file hash, and a version that is not higher than `current_version`. Use `hmac.compare_digest`.

## Run the tests

```sh
cd solution
make test      # last line: 40 passed, 0 failed
make clean
```

To see the service work, run `python3 server.py` in `solution/`. It prints the port. The server listens on `127.0.0.1` only. Send an order with `curl`:

```sh
curl -s -X POST http://127.0.0.1:PORT/orders -d '{"customer_id":"c1","lines":[{"sku":"WIDGET-1","qty":2}]}'
```

Stop the server with Ctrl-C.

## Common mistakes

- Catching `Exception` and going on as if nothing happened. Decide what the safe result is.
- Returning `str(error)` to the client "to help with debugging".
- Checking a hash that comes in the same message as the file, and no MAC or signature.
- Comparing a MAC with `==`. Use `hmac.compare_digest`.
- Forgetting the rollback check. A valid old release is still an attack.
- Putting user text into a log line with string formatting.
- Masking only by key name. Secrets also appear in free text and in exception messages.
- Logging so much that nobody reads it, or so little that you cannot trace an attack.

## Going further

- Add a limit on orders for each customer in a time window, and log `order.rate_limited`.
- Write an alert rule as a function. It reads the JSON log lines and reports an actor with five `input.invalid` events in one minute.
- Chain the log records: add the hash of the previous record to each record, so a deleted line is visible.
- Replace the HMAC with a public-key signature from a library that you review, and compare the key handling.

## Verification status

- `make test` in `solution/`: `40 passed, 0 failed` (Python 3.13.5).
- `make test` in `project/`: builds, `4 passed, 36 failed`.
- The folders `project/tests` and `solution/tests` have no difference.
- `make test` in `solution/` on Python 3.15 (image `python:3.15-slim`, `--network none`): `40 passed, 0 failed`.
- The HTTP test binds `127.0.0.1` on port 0. It needs no root and no outside host.

## Sources

Content without a source is the author's own design.

- https://top10.owasp.org/2025/A06_2025-Insecure_Design/ - A06:2025 description, prevention advice, CWE-799 in the mapped list (checked 2026-12-16)
- https://top10.owasp.org/2025/A08_2025-Software_or_Data_Integrity_Failures/ - A08:2025 description, signatures, CWE-502 and CWE-345 (checked 2026-12-16)
- https://top10.owasp.org/2025/A09_2025-Security_Logging_and_Alerting_Failures/ - A09:2025 problems, prevention, CWE-117, CWE-532, CWE-778 (checked 2026-12-16)
- https://top10.owasp.org/2025/A10_2025-Mishandling_of_Exceptional_Conditions/ - A10:2025 description, 24 CWEs, fail closed, CWE-209, CWE-636 (checked 2026-12-16)
- https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html - events to log, data to exclude, log injection, protection of logs (checked 2026-12-16)
- https://cheatsheetseries.owasp.org/cheatsheets/Deserialization_Cheat_Sheet.html - never unpickle untrusted data, prefer JSON, sign data (checked 2026-12-16)
- https://cheatsheetseries.owasp.org/cheatsheets/Error_Handling_Cheat_Sheet.html - generic messages, one global handler, 4xx and 5xx (checked 2026-12-16)
- The use of `hmac.compare_digest` and the Python `hmac` module is the author's design; the Python documentation was not read for this module (not confirmed).
