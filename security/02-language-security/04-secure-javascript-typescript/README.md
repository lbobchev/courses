# Secure JavaScript on Node.js: Prototype Pollution, DOM XSS, Paths, and npm Habits

> **Level:** Intermediate · **Time:** 5-6 hours · **Tested with:** Node.js 24.17 and 26.15 (`node --test`, no npm packages)

This lab is for authorized, local use only.

## What you will build

You get a small library of five helpers. The starter version of each helper has a weakness. The helpers are a deep merge, an HTML template tag, a link filter, a path guard, and a label check.

Attack tests send hostile input to each helper. The tests include `__proto__` payloads from JSON, quote-breaking text, `javascript:` links, `../` paths, symbolic links, and a string that makes a regular expression run for a long time. You fix each helper until all tests pass.

Three more tests start a child `node` process. They show the `--disable-proto=delete` flag and the Node.js permission model. These tests pass in the starter and in the solution.

## What you will learn

- Explain how prototype pollution works, and block it with key checks and own-property rules.
- Choose safe DOM and HTML output rules, and explain why Trusted Types closes the whole class of DOM XSS sinks.
- Avoid `eval`, `new Function`, and string timers.
- Contain file access with a path guard that resolves symbolic links.
- Write a regular expression check that runs in linear time, and limit input size.
- Install npm packages with safe habits: `npm ci`, `ignore-scripts`, and provenance checks.
- Use the Node.js permission model as a safety belt, and know its limits.

## Before you start

Prerequisites (skills):

- You can write JavaScript functions, classes, and tagged template literals.
- You can run a command in a terminal and read a test report.
- You know what an HTML tag and an HTML attribute are.

Setup:

1. Install Node.js 22 or newer. This lab was tested with Node.js 24.17. You need `make` and `sh`.
2. Open a terminal in the `solution` folder or the `project` folder.
3. Run the tests:

```sh
cd project        # or: cd solution
make test         # prints the test report and then "N passed, M failed"
make clean
```

4. The lab has no dependencies. Do not run `npm install`. The file `.npmrc` sets `ignore-scripts=true`.

## 1. The threat model for JavaScript code

JavaScript runs in the browser, inside a page, and in Node.js, as a process with the rights of the user. Both have the same root problem: the language mixes data and code. A string can become code with `eval`. A JSON key can change the behavior of every object in the process. A text value can become a script in a page.

Remember three rules: treat all input as hostile, keep data as data (encode it for its place), and give the process the smallest rights that it needs.

## 2. Standards map

| Item | Name | Where this module covers it |
|---|---|---|
| OWASP Top 10:2025 A05 | Injection | Sections 5, 6, 8 (XSS, `eval`) |
| OWASP Top 10:2025 A03 | Software Supply Chain Failures | Section 10 |
| OWASP Top 10:2025 A02 | Security Misconfiguration | Sections 6, 11 (CSP, permission flags) |
| CWE-1321 | Improperly Controlled Modification of Object Prototype Attributes | Section 3, task 1 |
| CWE-79 | Cross-site Scripting | Sections 5, 6, tasks 2 to 4 |
| CWE-95 | Eval Injection | Section 8 |
| CWE-22 | Path Traversal | Section 9, task 5 |
| CWE-1333 | Inefficient Regular Expression Complexity | Section 9, task 6 |
| CWE-798 | Use of Hard-coded Credentials | Section 12 |
| OWASP Cheat Sheets | Prototype Pollution Prevention, DOM based XSS Prevention, NPM Security, Nodejs Security | Sections 3, 5, 10, 11 |
| NIST SP 800-218 (SSDF) | Secure Software Development Framework | Section 10 (dependencies), Section 13 (checks in CI) |
| OWASP ASVS 5.0 | Application Security Verification Standard | The chapters on encoding, validation, and dependencies. Chapter numbers are not confirmed here. |

## 3. Prototype pollution

Every JavaScript object has a prototype. If a property is not found on the object, the engine looks on the prototype. Most plain objects share one prototype: `Object.prototype`.

Prototype pollution means that an attacker adds a property to a shared prototype. Then every object in the process gets that property. The effect depends on the code. It can bypass an `isAdmin` check, change a default option, or break a feature (a denial of service).

The usual cause is a recursive merge or a "set by path" function. The code reads the key `__proto__`. That key returns `Object.prototype`. The code then writes into it.

```js
function merge(target, source) {
  for (const key in source) {
    if (typeof source[key] === 'object' && source[key] !== null) {
      if (!target[key]) target[key] = {};
      merge(target[key], source[key]);
    } else {
      target[key] = source[key];
    }
  }
  return target;
}

merge({}, JSON.parse('{"__proto__": {"isAdmin": true}}'));
console.log({}.isAdmin); // true
```

`JSON.parse` creates `__proto__` as a normal own key. An object literal does not. This is why the attack comes from JSON.

A second path is `constructor.prototype`. The key `constructor` returns a function. The key `prototype` on that function returns `Object.prototype`.

### Defenses

The OWASP Prototype Pollution Prevention Cheat Sheet lists these main defenses:

- Use `Map` and `Set` for key-value data and allow-lists.
- Create lookup objects with `Object.create(null)`.
- Freeze the built-in prototypes with `Object.freeze()` after you test your libraries. The freeze is shallow.
- Do not trust `Object.seal()`. It blocks new keys but not changes to existing values.
- In Node.js, start with `--disable-proto=delete`. This is defense in depth. The `constructor.prototype` path still works.

Add these rules in your own code:

- Reject the keys `__proto__`, `constructor`, and `prototype` in merge and set-by-path code.
- Read and write only own properties. Use `Object.hasOwn(obj, key)`.
- Limit the depth of recursion.
- Validate input against a schema before you merge it.

The solution does this:

```js
const FORBIDDEN_KEYS = new Set(['__proto__', 'constructor', 'prototype']);

for (const key of Object.keys(source)) {
  if (FORBIDDEN_KEYS.has(key)) {
    throw new TypeError(`forbidden key: ${key}`);
  }
  const existing = Object.hasOwn(target, key) ? target[key] : undefined;
  // recurse only when value and existing are plain objects
}
```

`Object.keys` returns only own, enumerable keys. A `for...in` loop also returns inherited keys, so avoid it.

The command line flag works like this:

```sh
node --disable-proto=delete -e "console.log(typeof ({}).__proto__)"   # undefined
```

## 4. Task 1: a safe deep merge

Write `safeMerge(target, ...sources)` in `src/merge.js`.

- Merge plain objects recursively. Copy all other values.
- Throw a `TypeError` for a forbidden key at any depth.
- Throw a `RangeError` when the depth is more than 32.
- Never read an inherited property of `target`.

The tests parse hostile JSON and then check that `{}.polluted` is still `undefined`.

## 5. DOM cross-site scripting

Cross-site scripting (XSS) means that an attacker makes a page run the attacker's script. In DOM XSS, the page's own JavaScript puts untrusted data into a dangerous place (a sink).

The OWASP DOM based XSS Prevention Cheat Sheet names these sinks:

| Kind | Examples |
|---|---|
| HTML sinks | `innerHTML`, `outerHTML`, `document.write()`, `document.writeln()` |
| Code sinks | `eval()`, `setTimeout(string)`, `setInterval(string)`, `new Function(string)` |
| Attribute sinks | event handler attributes such as `onclick`, set with `setAttribute` |

The safe alternatives:

```js
el.textContent = userText;                 // data becomes text, never markup
const a = document.createElement('a');
a.setAttribute('href', safeUrl(userLink)); // only for a checked URL
parent.appendChild(a);
const data = JSON.parse(text);             // never eval(text)
```

If you must show untrusted HTML, use a maintained sanitizer library, for example DOMPurify. The support of the new `Element.setHTML()` API is not confirmed here.

## 6. Context-aware output encoding and Trusted Types

The correct encoding depends on the place where the data goes. This is the "context". The helpers in this lab cover two contexts: element text and quoted attribute values.

| Context | Rule |
|---|---|
| Element text | Encode `&`, `<`, and `>`. |
| Quoted attribute | Also encode `"` and `'`. Always quote the attribute. |
| URL attribute (`href`, `src`) | Allow only known protocols. Encoding is not enough. |
| Script block or event handler | Do not put data here. Use `data-` attributes and read them with code. |
| CSS | Do not put data here. |

An unquoted attribute is not safe. A space in the data ends the value and starts a new attribute.

The solution encodes the characters with a lookup table:

```js
const ESCAPES = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;', '`': '&#96;' };

function escapeHtml(value) {
  return String(value ?? '').replace(/[&<>"'`]/g, (ch) => ESCAPES[ch]);
}
```

### The tag function

A tagged template gets the fixed text and the values in separate lists. This is the key fact. The fixed text comes from the developer. The values are the data.

```js
function html(strings, ...values) {
  let out = strings[0];
  for (let i = 0; i < values.length; i += 1) {
    out += render(values[i]) + strings[i + 1];
  }
  return new SafeHtml(out);
}

const view = html`<a title="${title}">${name}</a>`;
```

The result is a `SafeHtml` object. A `SafeHtml` value is not encoded a second time when you nest it in another template. A plain string is always encoded. This is the same idea as the typed values of Trusted Types.

### Unsafe link schemes

An attribute such as `href="javascript:..."` runs code when the user clicks. Encoding does not help. The `safeUrl` helper parses the link with the `URL` class and allows `http:`, `https:`, `mailto:`, and relative links. The parser removes tabs and new lines inside the scheme, so `java\tscript:` is detected.

```js
const url = new URL(text, 'https://relative.invalid/');
if (!ALLOWED_PROTOCOLS.has(url.protocol)) return '#';
```

### Trusted Types

Trusted Types is a browser feature that closes the DOM XSS sinks. The W3C publishes it as a Working Draft (7 October 2026 version, on the Recommendation track). A page turns it on with a CSP header:

```text
Content-Security-Policy: require-trusted-types-for 'script'; trusted-types app-html
```

After this, a sink such as `innerHTML` accepts only a `TrustedHTML` object, not a string. Only a named policy can create such an object:

```js
const policy = trustedTypes.createPolicy('app-html', {
  createHTML: (input) => sanitize(input),
});
el.innerHTML = policy.createHTML(userHtml);
```

The effect: the number of places that create trusted values is small and easy to review. A plain string in `innerHTML` throws a `TypeError`. Browser support differs between browsers and versions. Check the current support table before you rely on it. Use a report-only header first:

```text
Content-Security-Policy-Report-Only: require-trusted-types-for 'script'
```

## 7. Task 2, 3, and 4: HTML encoding, the tag, and links

Write these functions in `src/html.js`:

- Task 2: `escapeHtml(value)`. Encode six characters. Return `''` for `null` and `undefined`.
- Task 3: `html` tag. Encode each value. Keep `SafeHtml` values. Render arrays item by item.
- Task 4: `safeUrl(input)`. Return the trimmed text for the allowed protocols and relative links. Return `'#'` for the rest.

## 8. `eval`, `Function`, and code from strings

`eval(text)` runs any JavaScript in the current scope. `new Function(text)` creates a function from text in the global scope. `setTimeout("code", 0)` does the same as `eval`. Never pass user data to these. This weakness is CWE-95.

Safer choices: `JSON.parse` for data, a `Map` of names to functions for dispatch, and a tagged template with escaping for templates.

```js
const handlers = new Map([['add', add], ['remove', remove]]);
const fn = handlers.get(action);
if (!fn) throw new RangeError('unknown action');
fn(payload);
```

The `vm` module of Node.js is not a security boundary. Its documentation says so. Do not use it to run untrusted code. Use a separate process with the permission model and with operating system limits.

A strict CSP without `'unsafe-eval'` also blocks `eval` in the browser.

## 9. Path guards and regular expression denial of service

### Path traversal

A path traversal bug (CWE-22) lets the user read or write outside an intended folder. The input `../../etc/passwd` is the classic case. Symbolic links make it harder: a link inside the folder can point outside.

A string check on `..` is not enough. The reliable method has four steps:

1. Reject non-strings, empty strings, null bytes (`\0`), and absolute paths.
2. Join the user path to the base path.
3. Resolve symbolic links with `fs.realpathSync`.
4. Check that the result is inside the real base folder.

```js
const rel = path.relative(base, real);
if (rel === '' || rel === '..' || rel.startsWith(`..${path.sep}`) || path.isAbsolute(rel)) {
  throw new RangeError('path escapes the base directory');
}
```

Do not test with `startsWith('..')`. A file named `..notes` is legal and is inside the folder.

There is a small gap between the check and the later use of the file (a time-of-check to time-of-use race, TOCTOU). A local user who can write in the folder can swap a link after the check. For high risk, open the file and check the handle, or use the permission model (section 11).

### Task 5

Write `resolveInside(baseDir, userPath)` in `src/pathguard.js`. Return the real path. A new file in an existing folder is allowed. The tests build a temporary tree with links.

### Regular expression denial of service

Some regular expressions take exponential time on some inputs (ReDoS, CWE-1333). The JavaScript engine has one thread. One slow match blocks the whole server. The starter uses `/^([a-z0-9]+-?)+$/`. The group has a quantifier inside a quantifier. For `aaaa...a!`, each extra `a` doubles the time.

Defenses: limit the input length before the match, remove nested quantifiers and overlapping alternatives, and prefer a split with a check of each part.

```js
function isValidLabel(value) {
  if (typeof value !== 'string' || value.length < 1 || value.length > 63) return false;
  return value.split('-').every((part) => /^[a-z0-9]+$/.test(part));
}
```

### Task 6

Write `isValidLabel(value)` in `src/label.js`. The label has 1 to 63 characters, lowercase letters and digits, and single hyphens between parts. The test measures the time for a 29-character attack string and for 5 million characters.

## 10. npm supply chain habits

Your code is a small part of the code that runs. Packages that you install can run code while they install, and again when you import them.

The OWASP NPM Security Cheat Sheet gives these habits:

| Habit | Command or setting | Why |
|---|---|---|
| Install from the lockfile | `npm ci` | `npm ci` removes `node_modules`, installs exactly the lockfile, and exits with an error if `package.json` and the lockfile differ. It never writes the lockfile. |
| Do not run install scripts | `ignore-scripts=true` in `.npmrc`, or `--ignore-scripts` | Install scripts run with your rights. Allow scripts only for packages that need them. |
| Check names | `npm view <package>` | Typosquatting and names that an AI tool invents. |
| Scope internal names | `@company/name`, with the scope mapped to a private registry | Dependency confusion. |
| Use 2FA | `npm profile enable-2fa auth-and-writes` | Protect your publish account. |
| Publish from CI | Trusted publishing (OIDC) | No long-lived token to steal. |
| Check the tarball | `npm publish --dry-run`, and the `files` allow-list | Keep secrets out of the package. |
| Audit | `npm audit`, `npm outdated`, an SBOM | Find known issues. |

### Provenance

A provenance statement links a published package to its source repository and build. A package author creates it with `npm publish --provenance` in a supported CI system, with `id-token: write` permission on GitHub Actions. A consumer checks the signatures and attestations of the installed packages with:

```sh
npm audit signatures
```

The npm documentation says that provenance does not guarantee that a package has no malicious code. It only shows where the package came from.

A good CI install step:

```sh
npm ci --ignore-scripts
npm audit signatures
npm test
```

## 11. The Node.js permission model

The permission model limits what a Node.js process can do. You start the process with `--permission`. Then each action needs an allow flag.

| Flag | Allows |
|---|---|
| `--allow-fs-read=<path>` | Reading files in the path |
| `--allow-fs-write=<path>` | Writing files in the path |
| `--allow-child-process` | Starting child processes |
| `--allow-worker` | Worker threads |
| `--allow-addons` | Native addons |
| `--allow-wasi` | WASI |

A denied action throws an error with the code `ERR_ACCESS_DENIED`.

```sh
node --permission --allow-fs-read=/app --allow-fs-write=/tmp/out index.js
```

In a program, `process.permission.has('fs.write')` tells you if the process holds a permission. The flag `--permission-audit` only logs violations, so you can find the needed flags before you enforce them.

The Node.js documentation says that the model is a "seat belt". It protects against accidental access by code that you trust. It is not a sandbox for hostile code. Use it together with the controls of the operating system.

The tests in `test/runtime.test.js` start a child process with `--permission`. They check that a read outside the allowed folder fails, and that a child process is denied by default.

Pass an argument array to `execFile`. Never build a shell string from user data.

## 12. Secrets in bundles and in source

A bundler puts front-end code into files that every visitor can download. A key in a bundle is a leaked key. Keep real secrets on the server. Know which variable prefixes your bundler copies into the bundle. Search the build output before you publish, for example with `grep -rE 'AKIA|BEGIN .*PRIVATE KEY' dist/`. Do not publish source maps with secrets. Never commit `.env` files.

## 13. Checks in your pipeline

Run `node --test` and `npm ci` in every build. Add a linter with security rules, `npm audit`, and CodeQL for JavaScript and TypeScript.

TypeScript adds static types. Types do not check data at run time. A value from `JSON.parse` has the type `any` until you validate it. Validate at the border of your program, then use the typed value.

## Project tasks

1. `src/merge.js`: write `safeMerge`. Block forbidden keys, copy own keys, limit the depth.
2. `src/html.js`: write `escapeHtml` for six characters.
3. `src/html.js`: write the `html` tag. Keep `SafeHtml` values and render arrays.
4. `src/html.js`: write `safeUrl` with a protocol allow-list.
5. `src/pathguard.js`: write `resolveInside` with symbolic link resolution.
6. `src/label.js`: write `isValidLabel` with a linear-time check.

## Run the tests

```sh
cd solution
make test      # expected last line: 31 passed, 0 failed
make clean
```

In `project`, the starter prints `10 passed, 21 failed`. The last line is `N passed, M failed`. The exit code is not 0 when a test fails.

The `make test` command runs `tools/run-tests.sh`. The script runs `node --test test/*.test.js`, prints the report, and prints the line `N passed, M failed` from the `pass` and `fail` counts of the Node.js test runner.

## Common mistakes

- You check the key `__proto__` but not `constructor.prototype`. Both reach `Object.prototype`.
- You use `for...in` in a merge. It reads inherited keys.
- You encode data for the element context and then put it in an unquoted attribute or in a `href`.
- You use `startsWith('..')` for the path check. This rejects legal names and the check is often done before the links are resolved.
- You test a regular expression only with normal input. Test it with a long string that nearly matches.
- You run `npm install` in CI. Use `npm ci`.
- You treat the permission model as a sandbox for hostile code.

## Going further

- Add a Content Security Policy builder for the `require-trusted-types-for` and `trusted-types` directives, and test the string.
- Add `Object.freeze(Object.prototype)` at the start of a test process and find which tests fail.
- Write a script that lists the packages with install scripts in `package-lock.json` (the field `hasInstallScript`).

## Verification status

- `make test` in `solution/`: `31 passed, 0 failed` (Node.js 24.17).
- `make test` in `project/`: `10 passed, 21 failed` (the starter fails as planned).
- `diff -r solution/test project/test`: no difference.
- `node --test` in the `node:26-slim` image (Node.js 26.15.0), on a copy of `solution/`: `pass 31`, `fail 0`.
- Browser behavior of Trusted Types is NOT RUN: needs a browser. The section describes the specification only.
- The `npm audit signatures` command and the provenance publishing flow are NOT RUN: need network access and a registry.

## Sources

- https://cheatsheetseries.owasp.org/cheatsheets/Prototype_Pollution_Prevention_Cheat_Sheet.html : the defenses against prototype pollution (`Map`, `Object.create(null)`, freeze, `--disable-proto=delete`). (checked 2026-12-16)
- https://cheatsheetseries.owasp.org/cheatsheets/DOM_based_XSS_Prevention_Cheat_Sheet.html : the dangerous sinks and the safe alternatives (`textContent`, `JSON.parse`). (checked 2026-12-16)
- https://www.w3.org/TR/trusted-types/ : Trusted Types is a W3C Working Draft of 7 October 2026; the directives `require-trusted-types-for` and `trusted-types`. (checked 2026-12-16)
- https://cheatsheetseries.owasp.org/cheatsheets/NPM_Security_Cheat_Sheet.html : `npm ci`, `ignore-scripts`, 2FA, trusted publishing, `files` allow-list, scoped names. (checked 2026-12-16)
- https://docs.npmjs.com/generating-provenance-statements : `npm publish --provenance`, `id-token: write`, `npm audit signatures`, and the limit of provenance. (checked 2026-12-16)
- https://docs.npmjs.com/cli/v11/commands/npm-ci : `npm ci` removes `node_modules`, needs a lockfile, never writes it, and fails on a mismatch. (checked 2026-12-16)
- https://nodejs.org/api/permissions.html : the flags of the permission model, `ERR_ACCESS_DENIED`, `process.permission.has`, `--permission-audit`, and the "seat belt" statement. (checked 2026-12-16; the page was the Node.js 26 version, so check the Node.js 24 page for flags that are newer)
- The `vm` module remark, the Node.js Security Best Practices list, the `Element.setHTML()` support, and the OWASP ASVS 5.0 chapter numbers: not confirmed.

Content without a source is the author's own design.
