# Injection: SQL, OS Commands, XSS, Templates, Headers, and Logs (OWASP A05:2025)

> **Level:** Intermediate · **Time:** 4-6 hours · **Tested with:** Python 3.13 and 3.15 (standard library only); SQLite 3 through `sqlite3`

This lab is for authorized, local use only. The starter code has real weaknesses. Run it only on your own machine. The tests use an in-memory database and a temporary folder. They open no network port.

## What you will build

You get a small "notes" library with nine weak functions. A search function builds SQL with string joins. A sort function puts a column name into SQL. A report function runs a shell command with a file name. An HTML renderer does not encode text. A link function accepts `javascript:` links. A JSON function can close a `<script>` element. A header function and a log function accept line breaks. A greeting function lets a user template read object attributes.

You write the nine fixes. Attack tests send hostile input to each function. A fix is done when the attack tests and the normal-use tests both pass.

## What you will learn

- Explain the rule "data is not code" and find the place where data becomes code.
- Replace string-built SQL with bound parameters, and map identifiers with an allowlist.
- Start a child process with an argument list, with no shell, and stop argument injection.
- Encode text for the HTML element context and the HTML attribute context, and validate URLs.
- Put JSON into a page without a way to close the `script` element.
- Block header injection and log injection, and keep user templates away from objects.
- Describe the role of Content Security Policy (CSP) and Trusted Types as a second layer.

## Before you start

Prerequisites (skills):

- You can read and write Python functions, `str.format`, and f-strings.
- You know basic SQL: `SELECT`, `WHERE`, `ORDER BY`, and `LIKE`.
- You know what an HTML element and an HTML attribute are.

Setup:

1. Install Python 3.13 or newer and GNU Make. No package is needed.
2. Open a terminal in the module folder.
3. Run the tests of the starter. Most of them fail.
4. Edit `project/src/lab_injection.py`. Search for `TODO(`.
5. Run the tests again. Repeat until the last line shows `0 failed`.

```sh
cd project
make test
```

The folder `solution/` holds the complete code. Use it only to compare your work.

## 1. What injection is

An injection flaw exists when an application sends untrusted data to an interpreter, and the interpreter treats a part of that data as an instruction. The interpreter can be a SQL engine, a shell, a browser HTML parser, a template engine, a log reader, or an HTTP parser.

Every injection has the same shape:

1. The application builds one string. It joins fixed code and variable data.
2. The interpreter parses the string. It cannot tell which part came from the developer and which part came from the user.
3. A special character in the data (a quote, a semicolon, an angle bracket, a line break) ends the data and starts code.

The defense has the same shape in every case. Keep code and data apart, so that the interpreter never parses the data as code. In order of strength:

1. **Use an interface that has no interpreter.** For example, call a library function and not a shell.
2. **Use an interface that sends code and data on separate channels.** For example, SQL with bound parameters, or a process start with an argument list.
3. **Encode the data for the exact context.** Use this when you must build the string, such as HTML.
4. **Validate the input against an allowlist.** This reduces risk, but it is not a complete defense alone.

OWASP lists the category as A05:2025 Injection. It ranks injection as the fifth category in the Top 10:2025. The page maps 37 weakness types (CWEs) to this category. They include CWE-79 (cross-site scripting), CWE-89 (SQL injection), CWE-78 (OS command injection), CWE-93 and CWE-113 (line break injection in headers), and CWE-94, CWE-95, CWE-96, and CWE-917 (code and expression injection).

## 2. Standards map

| Item | Name | Where this module covers it |
|---|---|---|
| OWASP Top 10:2025 A05:2025 | Injection | Sections 1 to 9, all tasks |
| CWE-89 | SQL injection | Section 3, Tasks 1 and 2 |
| CWE-78 | OS command injection | Section 4, Task 3 |
| CWE-79 | Cross-site scripting (XSS) | Sections 5 to 7, Tasks 4 to 6 |
| CWE-113, CWE-93 | HTTP header and line break injection | Section 8, Task 7 |
| CWE-117 | Log injection (not on the A05:2025 list; named in the OWASP Logging Cheat Sheet topic) | Section 8, Task 8 |
| CWE-94, CWE-917 | Code and expression injection (template injection) | Section 9, Task 9 |
| OWASP Cheat Sheets | Injection Prevention, SQL Injection Prevention, OS Command Injection Defense, Cross Site Scripting Prevention, Logging | Sections 3 to 8 |
| OWASP ASVS 5.0 | Output encoding and injection prevention chapter | General: the same controls. The requirement ids are not listed here because they were not checked. |

Note on CWE-117: the cheat sheet describes the risk in the text, but the mapping to CWE-117 is the author's own label.

## 3. SQL injection and bound parameters

The weak search function builds SQL with an f-string:

```python
sql = (
    f"SELECT id, title FROM notes WHERE owner = '{owner}' AND secret = 0"
    f" AND title LIKE '%{term}%' ORDER BY id"
)
conn.execute(sql)
```

If `term` is `zzz' OR owner = 'bob' --`, the final SQL changes. The `OR` clause adds all the notes of another user. The `--` starts a comment and hides the rest of the line. The `AND secret = 0` rule no longer protects the private notes, because `AND` binds before `OR`.

A name like `O'Brien` also breaks the query without any attacker. The quote ends the string. This is a good sign: a code path that fails on a normal apostrophe is probably open to injection.

The fix uses a bound parameter (also called a prepared or parameterized query). The SQL text has placeholders. The values go in a second argument. The driver sends them as data. They can never become SQL syntax:

```python
def search_notes(conn, owner, term):
    pattern = "%" + escape_like(term) + "%"
    cursor = conn.execute(
        "SELECT id, title FROM notes WHERE owner = ? AND secret = 0"
        " AND title LIKE ? ESCAPE '\\' ORDER BY id",
        (owner, pattern),
    )
    return cursor.fetchall()
```

Two points need care:

- A bound parameter makes `%` and `_` safe as SQL syntax. They stay special inside a `LIKE` pattern. A user who types `%` gets every row. The function `escape_like` turns them into literal characters, and the `ESCAPE` clause names the escape character.
- The `sqlite3` module refuses to run two statements in one call. This limits "stacked query" attacks. Other drivers do not always have this limit. Do not rely on it.

### Identifiers cannot be bound

A placeholder stands for a value. It cannot stand for a column name, a table name, or the words `ASC` and `DESC`. The weak sort function writes the column from the request into the SQL text. The OWASP SQL Injection Prevention Cheat Sheet says to map the choice of the user to a fixed value that the application owns. Reject all other input:

```python
SORT_COLUMNS = {"title": "title", "created": "created_at", "id": "id"}

def sort_notes(conn, owner, column, direction="asc"):
    if column not in SORT_COLUMNS:
        raise ValueError("unknown sort column")
    if direction.lower() not in ("asc", "desc"):
        raise ValueError("unknown sort direction")
    sql = (
        "SELECT id FROM notes WHERE owner = ? AND secret = 0"
        f" ORDER BY {SORT_COLUMNS[column]} {direction.upper()}, id"
    )
    return [row[0] for row in conn.execute(sql, (owner,))]
```

The f-string here is safe. Its two inserted parts come from the dictionary and from a fixed pair of words, not from the user. The user text is only a key to look up a value.

### Other points

- An object-relational mapper (ORM) uses bound parameters for normal calls. It is open to injection again when you pass user text to a "raw" or "literal" function. Treat each raw SQL call as a review point.
- A stored procedure is not safe by default. If it builds dynamic SQL inside, it has the same flaw.
- Manual escaping of quotes is the last choice. The cheat sheet calls it strongly discouraged.
- Give the database account of the application the least privilege. A flaw then does less harm. This is defense in depth. It does not replace the fix.

## 4. OS command injection

The weak report function builds a shell command string:

```python
command = f'"{sys.executable}" "{TOOLS / "linecount.py"}" {filename}'
proc = subprocess.run(command, shell=True, cwd=workdir, capture_output=True, text=True)
```

With `shell=True`, Python starts a shell and passes it the whole string. The shell reads characters such as `;`, `|`, `&`, `$()`, and the backtick as syntax. The file name `x.txt; touch pwned.flag` runs a second command. The name `my notes.txt` also fails, because the shell splits it at the space.

The Python documentation says the default is `shell=False`. With the default, no shell runs. Characters such as `;` and `$` reach the child process as plain text. If you must use the shell, the application must quote each untrusted piece (`shlex.quote`). Most code does not need the shell.

The fix has two layers:

```python
NAME_RE = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_. -]{0,63}")

def count_lines(workdir, filename):
    if not NAME_RE.fullmatch(filename):
        raise ValueError("bad file name")
    argv = [sys.executable, str(TOOLS / "linecount.py"), "--", filename]
    proc = subprocess.run(argv, cwd=workdir, capture_output=True, text=True, timeout=10)
    if proc.returncode != 0:
        raise ReportError(proc.stderr.strip())
    return int(proc.stdout)
```

1. **An argument list and no shell.** Each list item is one argument. The user text cannot add a second argument or a second command.
2. **Argument injection control.** A name like `--help` or `-n` is not a shell problem. The child program reads it as an option. The OWASP OS Command Injection Defense Cheat Sheet warns about this. Two controls help. The allowlist expression must not accept a leading dash. The `--` argument ends option parsing for programs that support it.

Also set a `timeout`, and run the child process with the least privilege that it needs. The best defense is to not start a process. If a library function does the same job, call it. A line count needs no child process in real code. The lab uses one to teach the pattern.

## 5. Cross-site scripting (XSS): encode for the context

Cross-site scripting (XSS) is injection into the HTML parser of a browser. The attacker's text becomes markup or script in the page of another user. Script that runs in your page can read the page, act as the user, and send data away.

XSS has three common forms. In stored XSS, the server keeps the text and shows it later to other users. In reflected XSS, the page repeats a request value. In DOM-based XSS, script in the browser moves data into a dangerous place, such as `innerHTML`.

The OWASP Cross Site Scripting Prevention Cheat Sheet teaches one main idea: the correct encoding depends on the place in the page where the data goes. The table lists the common places:

| Place of the data | Defense |
|---|---|
| HTML element content | HTML entity encoding of `&`, `<`, `>`, `"`, `'`. In browser script, set `textContent`, not `innerHTML`. |
| HTML attribute value | Always quote the attribute. Use HTML entity encoding. Never let the user choose the attribute name. Treat event handler attributes (`onclick`) as script. |
| JavaScript | Do not build script text from user data. If you must, put data only inside a quoted string and use a maintained encoder. |
| CSS | Do not insert user data in CSS source. Set one property with an allowlisted value through the CSSOM. |
| URL parameter | Percent-encode the value only, not the whole URL. |
| URL in `href` or `src` | Validate the scheme with an allowlist, then apply HTML attribute encoding. |

The encoder for the element context and the quoted attribute context can be one function:

```python
HTML_ESCAPES = str.maketrans(
    {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#x27;"}
)

def escape_html(text):
    return str(text).translate(HTML_ESCAPES)
```

Use `escape_html` once, at the point of output, and for the correct context. Do not encode at input time. The same text can go to HTML, to a log, to a SQL parameter, and to a CSV file, and each needs different handling. Do not encode twice. Double encoding shows `&amp;lt;` to the user.

The page renderer in the lab shows the use in two contexts:

```python
def render_search_page(term, results, back_url):
    items = "".join(f"<li>{escape_html(title)}</li>" for _id, title in results)
    return (
        f"<h1>Results for {escape_html(term)}</h1>"
        f'<form><input name="q" value="{escape_html(term)}"></form>'
        f"<ul>{items}</ul>"
        f'<a href="{escape_html(safe_href(back_url))}">Back</a>'
    )
```

In production, use a template engine with automatic escaping that is on by default (for example Jinja2 with autoescape, or the `html/template` package of Go). Auto-escaping engines choose the encoder from the context. Write raw output only in a rare, reviewed place.

Do not try to block XSS with a list of bad strings, such as the word `script`. Attackers have many forms, and filters miss them.

## 6. URLs in links

An `href` is a context of its own. The text `javascript:alert(1)` has no angle bracket and passes `escape_html` unchanged. A browser runs it when the user clicks the link. The scheme `data:` has the same risk in some places.

The browser also removes tab and line break characters inside a URL before it reads the scheme. So `java<TAB>script:alert(1)` is the same as `javascript:alert(1)`. A check must do the same cleanup first. A URL that starts with `//` or `/\` is a network-path reference. It goes to another host. The browser reads the backslash like a slash.

```python
ALLOWED_SCHEMES = {"http", "https", "mailto"}

def safe_href(url):
    cleaned = "".join(ch for ch in url if ch not in "\t\r\n").strip()
    if cleaned[:2] in ("//", "/\\", "\\\\", "\\/"):
        return "#"
    scheme = urlsplit(cleaned).scheme.lower()
    if scheme in ALLOWED_SCHEMES or scheme == "":
        return cleaned
    return "#"
```

The function returns a harmless `#` for a bad value. It uses an allowlist of schemes. It does not use a blocklist of bad ones. The output still needs `escape_html` before it goes into the attribute. A valid URL can contain `&` and `"`.

## 7. Data in script, and the second layer

Pages often pass server data to script as JSON. A common pattern puts the JSON in a `<script>` element. The HTML parser looks for the text `</script>` before the JavaScript parser runs. A string value that holds `</script><script>alert(1)</script>` ends the element early. JSON encoding does not change `<` or `>`.

The fix writes the three characters `<`, `>`, and `&` as Unicode escapes. A JSON parser reads them back as the same characters, so the data does not change. The default `json.dumps` already escapes the line separator characters U+2028 and U+2029 because it uses `ensure_ascii=True`.

```python
def json_for_script(value):
    text = json.dumps(value)
    return text.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
```

A better pattern puts the JSON in a data block (`<script type="application/json">`) or in a `data-` attribute, and reads it with `JSON.parse`. Do not build executable script text from data.

### Content Security Policy

Content Security Policy (CSP) is an HTTP response header. It tells the browser which sources of script the page may use. A strict policy with nonces or hashes stops many injected scripts from running, even when an encoding bug exists. OWASP calls CSP defense in depth. It does not replace output encoding.

### Trusted Types

Trusted Types is a browser feature against DOM-based XSS. When it is on, a dangerous sink such as `innerHTML` accepts only a special object that a policy of your code made. A plain string causes a `TypeError`. Two CSP directives control it:

```text
Content-Security-Policy: require-trusted-types-for 'script'; trusted-types app-policy
```

The API does not sanitize. Your policy must call a sanitizer or an encoder. According to MDN, the feature is Baseline 2026 ("Newly available"). It works in the latest browsers since February 2026. Older browsers ignore the header, so keep the encoding fixes.

## 8. Header injection and log injection

An HTTP response has header lines that end with CR LF (the bytes `\r\n`). If the application puts user text in a header value and does not remove line breaks, the user can end the header and add new headers or a new body. This is header injection (response splitting). Modern servers and frameworks reject a CR or LF in a header value, but a custom server or an old library may not. Check at your own code boundary:

```python
def clean_header_value(value):
    for ch in value:
        if ch in "\r\n\x00" or (ord(ch) < 0x20 and ch != "\t") or ord(ch) == 0x7F:
            raise ValueError("control character in header value")
    return value
```

The function rejects the value. It does not silently remove the line break. A silent repair can hide an attack and can join two parts in a new, unwanted way. A redirect target (`Location`) and a `Set-Cookie` value are the usual places for this flaw.

Log injection has the same cause. A text log has one event per line. If an attacker puts a line break in a user name, the log shows a forged line, for example `user=admin msg=login ok`. The OWASP Logging Cheat Sheet says to sanitize all event data. It also advises structured formats such as JSON. A structured encoder escapes the values for you.

The lab function escapes the backslash first. Then it escapes every character that is not printable:

```python
def neutralize(text):
    text = str(text).replace("\\", "\\\\")
    return "".join(
        ch if ch.isprintable() else ch.encode("unicode_escape").decode("ascii")
        for ch in text
    )

def log_line(user, message):
    return f"user={neutralize(user)} msg={neutralize(message)}"
```

The backslash step matters. Without it, an attacker can send the two characters `\n` and the reader cannot tell them from an escaped line break. Terminal escape sequences (`\x1b[2J`) also use non-printable characters, so the same escape removes them. Also limit the length of user values in logs.

## 9. Template injection

Server-side template injection (SSTI) is a flaw where user text becomes the template, and not only the data that a template shows. Template languages can read attributes, call methods, and import code. Python `str.format` is a small case. It lets a format string read attributes of the objects that you pass:

```python
class Account:
    def __init__(self, name):
        self.name = name
        self.api_key = "TEST-ONLY-NOT-A-KEY"

template.format(account=Account(name))
```

If a user can supply `template`, the text `{account.api_key}` reads a secret. The text `{account.__class__}` starts a walk through the object graph. In large template engines, this walk can reach code execution.

Two rules prevent the flaw:

1. **Never compile user text as a template.** The template is code. A user supplies data for a fixed template. If you offer user-written messages, use a logic-less format with a few fixed placeholders.
2. **Do not pass rich objects into a template context.** Pass plain strings and numbers.

```python
def greet(template, name):
    return Template(template).safe_substitute(name=name)
```

`string.Template` has only simple `$name` placeholders. It cannot read an attribute or call a function. The method `safe_substitute` leaves an unknown placeholder as text and does not raise an error. The substituted value is not parsed again, so a name of `$name` stays as is.

## 10. Defense in depth, testing, and review

No single control is complete. Use layers:

- **Design:** avoid interpreters, use safe APIs, and map identifiers.
- **Code review:** search for string joins that reach `execute`, `subprocess`, `eval`, `exec`, `format`, and raw HTML output.
- **Automated tests:** keep attack tests, like the ones in this module, in your suite. Include an apostrophe, a semicolon, an angle bracket, a line break, and a Unicode example.
- **Static analysis and dynamic scanning:** run a static analysis tool (SAST) in the build, and a dynamic scanner against a test deployment.
- **Runtime limits:** least privilege for the database account and the process, CSP, and Trusted Types.

The OWASP A05:2025 page states the same plan: use a safe API, use server-side allowlist validation as help, treat escaping as the last choice, never accept identifier names from users, and test through the whole development cycle.

## Coming from another language

- **Java:** `PreparedStatement` and `ProcessBuilder` with a list give the same separation. JDBC string concatenation is the same flaw.
- **JavaScript:** Template literals do not escape. Use parameterized queries (`?` or `$1`), `child_process.execFile` with an array, and `textContent`.
- **PHP:** Use PDO prepared statements, and `escapeshellarg` only when no list API exists.

## Project tasks

All code is in `project/src/lab_injection.py`. Task `n` is the line `TODO(n)`.

1. **Parameterize `search_notes`.** Use `?` placeholders and a tuple. Use `escape_like` and the `ESCAPE` clause. The tests send a quote, an `OR` clause, a tautology, and the wildcards `%` and `_`.
2. **Allowlist the sort in `sort_notes`.** Map the column through `SORT_COLUMNS`. Accept only `asc` and `desc`. Raise `ValueError` for all else.
3. **Remove the shell in `count_lines`.** Check `NAME_RE`. Build an argument list with `--`. Do not use `shell=True`. The tests use shell metacharacters, command substitution, option-like names, and a name with a space.
4. **Encode in `escape_html`.** Use `HTML_ESCAPES`. The tests check all five characters, and the element and attribute context in the page.
5. **Validate in `safe_href`.** Remove tab and line breaks. Reject network-path references. Allow only the three schemes and relative paths.
6. **Protect `json_for_script`.** Write `<`, `>`, and `&` as Unicode escapes. A JSON parser must read back the same value.
7. **Check `clean_header_value`.** Raise `ValueError` for CR, LF, NUL, and the other control characters except tab.
8. **Neutralize `neutralize`.** Escape the backslash first, then every non-printable character.
9. **Replace the engine in `greet`.** Use `string.Template` and `safe_substitute`. The tests try attribute reads and a double expansion.

## Run the tests

```sh
cd solution
make test
```

The solution prints `26 passed, 0 failed`. In `project/`, the starter code prints `7 passed, 19 failed`. The two folders hold the same test files. When a test fails, `make` ends with an error exit code. The summary line comes just before the `make` error line.

To clean the folders, run `make clean`.

## Common mistakes

- Using a placeholder for a column or table name. It does not work, and the "fix" often goes back to string joins.
- Escaping quotes by hand (`replace("'", "''")`) in place of a bound parameter. It breaks for other encodings and other databases.
- Checking for the word `script` or `<script` and nothing else. Event attributes and `javascript:` links do not need that word in the tag.
- Encoding data on input and storing the encoded form. The text is then wrong for every other output context.
- Using `shell=True` and then `shlex.quote` on part of the string. One missed piece opens the flaw.
- Validating a URL by the start of the string (`startswith("http")`). The text `http.evil.example` or `https:\\` can pass such a check.
- Removing a bad character silently in a header or a log. Reject the value, or escape it, and log the event.

## Going further

- Add a function `safe_filename` for uploads. Reject names with a path separator, a leading dot, or a Windows device name.
- Write a small fuzz test. Generate random strings from a set of special characters. Assert that no function raises an error other than `ValueError`, and that the page text never holds a raw `<`.
- Write a CSP header for a page that uses one inline script with a nonce. Check it with the CSP Evaluator of your choice.
- Add a `search_notes_fts` function with SQLite full-text search. Find what the query syntax of that feature does with user text, and protect it.

## Verification status

- `make test` in `solution/` with Python 3.13.5: `26 passed, 0 failed`.
- `make test` in `project/` with Python 3.13.5: `7 passed, 19 failed` (exit code not 0).
- `diff -r project/tests solution/tests`: no difference.
- `python3 tests/run_tests.py` in the `python:3.15-slim` image (Python 3.15.3, no network): `26 passed, 0 failed` in `solution/`, `7 passed, 19 failed` in `project/`.
- The claims about browsers (Trusted Types support) come from the MDN page that the authors read. They can change.

## Sources

- https://top10.owasp.org/2025/ — the ten category ids and names of OWASP Top 10:2025; A05:2025 is Injection (checked 2026-12-16).
- https://top10.owasp.org/2025/A05_2025-Injection/ — the CWEs that map to A05:2025 (37 entries, including CWE-79, 89, 78, 93, 94, 113, 917) and the prevention points: safe API, allowlist validation, escaping as last choice, no user-chosen identifier names (checked 2026-12-16).
- https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html — bound parameters, allowlist mapping for identifiers and sort direction, stored procedure caution, manual escaping discouraged, least privilege (checked 2026-12-16).
- https://cheatsheetseries.owasp.org/cheatsheets/OS_Command_Injection_Defense_Cheat_Sheet.html — avoid OS commands, structured process APIs, argument injection and `--` (checked 2026-12-16).
- https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html — encoding by context (element, attribute, JavaScript, CSS, URL), CSP and Trusted Types as defense in depth (checked 2026-12-16).
- https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html — sanitize event data, CR LF forged entries, structured logging (checked 2026-12-16).
- https://docs.python.org/3/library/subprocess.html — `shell=False` is the default, and `shell=True` makes quoting the duty of the application (checked 2026-12-16).
- https://developer.mozilla.org/en-US/docs/Web/API/Trusted_Types_API — Trusted Types behavior, the two CSP directives, Baseline 2026 status (checked 2026-12-16).
- Not confirmed: the OWASP ASVS 5.0 requirement ids, the CWE-117 mapping, and the browser behavior that removes tab and line breaks in URLs. These points are the author's knowledge and were not read on an official page in this session.

Content without a source is the author's own design.
