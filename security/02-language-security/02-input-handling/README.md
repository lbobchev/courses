# Input Handling in Python: Validate, Join Paths, Extract Archives, Parse Safely

> **Level:** Intermediate · **Time:** 4-6 hours · **Tested with:** Python 3.13.5 and Python 3.15.3 (standard library only)

**This lab is for authorized, local use only.** The starter code has weak input handling. You find the weaknesses and fix them. All tests build their own test files in a temporary folder. The module has no exploit against a real system.

## What you will build

You build `safeupload`, a small library for a file upload handler. It has eight functions. They check a file name, join a path, limit the size of a stream, extract `tar` and `zip` archives, parse XML, validate a JSON configuration, and check a user name.

The starter code accepts bad input. The tests send bad input and expect a clear rejection. You write the checks until all tests pass.

## What you will learn

- Explain the difference between validation and sanitization, and prefer an allowlist.
- Reject bad file names, with Unicode problems and Windows device names included.
- Join a path inside a base folder, with symbolic links handled.
- Extract `tar` and `zip` archives with limits and with the `tarfile` extraction filters.
- Refuse XML that has a DTD (document type definition) and parse safe XML.
- Replace unsafe deserialization with JSON and a schema check.
- Replace a slow regular expression with a linear-time check.

## Before you start

Prerequisites (skills):

- You can write Python functions, classes, and exceptions.
- You can use `pathlib.Path` and open files.
- You can read a simple regular expression.

Setup:

1. Install Python 3.13 or later. The module uses only the standard library.
2. Go to the `project` folder (or the `solution` folder).
3. Run the tests.

```sh
cd project           # or: cd solution
make test            # runs tools/run_tests.py
make clean           # removes __pycache__ folders
```

The last line of the output is `N passed, M failed`.

## 1. Validation, sanitization, and the allowlist

Input is all data that your program did not create. It comes from a form, a file, a header, an archive, or another system. The OWASP Input Validation Cheat Sheet gives these main ideas:

- **Validate syntax and meaning.** Syntax is the type and the format. Meaning is whether the value makes sense. For example, an end date must be after a start date.
- **Use an allowlist.** Define what is allowed. Reject all the rest. A denylist of "bad strings" always has a gap.
- **Validate on the server.** A check in the browser is only a convenience.
- **Match the whole value.** A partial match lets bad data stay around the good part.

Two terms:

- **Validation** decides: accept or reject. The value does not change.
- **Sanitization** changes the value to make it safe. For example, it removes `../` from a path.

Prefer validation. Sanitization has a known weakness: a sequence that is repaired can build a new bad sequence. For example, removing `../` once from `....//` leaves `../`. In this module, `clean_filename` rejects a bad name. It never repairs it.

A rejection has a type. The module defines one base exception, `InputRejected`, and sub-types such as `InvalidName`, `UnsafePath`, `TooLarge`, and `UnsafeArchive`. The caller can catch the base type, and a test can check the exact reason.

## 2. File names

The OWASP File Upload Cheat Sheet recommends: allow only the extensions that the business needs, check the extension after decoding, limit the length, and prefer a name that the server generates. If the application must keep the name of the user, restrict the characters.

The rules of `clean_filename`:

1. The name is a non-empty string of ASCII characters only.
2. The whole name matches `[A-Za-z0-9][A-Za-z0-9._-]{0,99}`.
3. The name does not end with a dot.
4. The part before the first dot is not a Windows device name (`CON`, `PRN`, `AUX`, `NUL`, `COM1` to `COM9`, `LPT1` to `LPT9`).
5. The last extension, in lower case, is in an allowlist.

Use `re.fullmatch`. The method `re.match` checks only the start. The anchor `$` also matches before a final newline. This is a classic error:

```python
import re

re.match(r"^[a-z]+$", "abc\n")        # matches: $ accepts a final newline
re.fullmatch(r"[a-z]+", "abc\n")      # None: the whole string must match
```

The character class `\w` matches Unicode letters and digits. Use explicit ranges, or use `re.ASCII`, when the rule is "ASCII only".

## 3. Unicode problems

Unicode has more than one way to write the same visible text. This causes three kinds of error.

**Normalization.** The letter `é` can be one code point (U+00E9) or two (`e` and U+0301). The strings look equal, but `==` says they differ. The function `unicodedata.normalize("NFC", text)` gives one form. The compatibility forms (`NFKC`, `NFKD`) also change characters such as the ligature `ﬁ` (U+FB01) to `fi`, and the fullwidth `ａ` to `a`.

```python
import unicodedata

unicodedata.normalize("NFKC", "ﬁle")    # 'file'
unicodedata.normalize("NFC", "café")   # 'café' (one code point for é)
```

The cheat sheet advice: apply one normalization policy before you validate, store, and compare. Normalization is not sanitization. It does not replace output encoding.

**Case.** Use `str.casefold()` to compare names without case. Do not use `lower()` for this.

**Confusables.** The Cyrillic `а` (U+0430) looks like the Latin `a`. A name can look like another name. Normalization does not fix this. The simplest defense is a small allowlist. For a file name, allow ASCII only. For a user name that must support other scripts, restrict each name to one script, and show the code points in the audit log.

In this module the policy is: reject all non-ASCII file names. A test sends `ﬁle.txt`, `café.txt`, a decomposed `café.txt`, a Cyrillic `а.txt`, and a fullwidth `ａ.txt`. All must be rejected.

## 4. Path traversal and the safe join

Path traversal is CWE-22 (rank 6 in the CWE Top 25 of 2025). The program builds a path from user input. The input contains `..` or an absolute path. The result leaves the intended folder.

Two facts about `os.path.join` and `Path`:

```python
from pathlib import Path

Path("/srv/data") / "/etc/passwd"    # PosixPath('/etc/passwd'): an absolute part wins
Path("/srv/data") / "../x"           # PosixPath("/srv/data/../x"); resolve() gives "/srv/x"
```

The safe join has three steps:

1. Reject a part with a NUL byte or a backslash, and reject an absolute part.
2. Resolve the full path. `Path.resolve()` removes `..` and follows symbolic links.
3. Make sure that the result is inside the resolved base folder. Use `Path.is_relative_to`. Do not use a text prefix test: `/srv/data-evil` starts with `/srv/data`.

```python
root = Path(base).resolve()
target = root.joinpath(*parts).resolve()
if target != root and not target.is_relative_to(root):
    raise UnsafePath("path leaves the base folder")
```

The resolve step makes a symbolic link that points outside the base folder fail the check. A check followed by an open has a time-of-check to time-of-use gap (TOCTOU). Another process can change the path between the two steps. Open files with `open(path, "xb")` so that an existing file is never overwritten. For high-risk code, use `os.open` with `dir_fd` and `O_NOFOLLOW`.

## 5. Size limits

Every input needs a limit: the size of a request body, the number of items, the depth of nesting, and the size after decompression. The weakness for a missing limit is CWE-770 (Allocation of Resources Without Limits or Throttling).

A stream can be endless. Do not call `read()` with no size. Read one byte more than the limit. If you get that byte, reject:

```python
data = stream.read(limit + 1)
if len(data) > limit:
    raise TooLarge(f"more than {limit} bytes")
```

The test uses a stream that raises an error when `read` has no size. The test proves that the code never reads without a bound.

## 6. Archive extraction

Archives are a rich source of weaknesses:

- A member name can contain `../` or an absolute path. For `zip`, people call this "zip slip".
- A member can be a symbolic link, a hard link, or a device file.
- A small archive can unpack to a huge size (a decompression bomb).
- An archive can contain a very large number of members.
- Two members can have the same name.

### The tar filters

Python 3.12 added extraction filters to `tarfile`. The Python documentation describes three named filters:

| Filter | Effect |
|---|---|
| `fully_trusted` | Honours all metadata. Use it only for archives that you fully trust. |
| `tar` | Honours most Unix features. Blocks absolute paths and paths outside the folder. |
| `data` | Also blocks links that point outside the folder, device files, and pipes. It clears the owner and the special mode bits. |

Since Python 3.14 the default is `data`. Before that, the default behaved like `fully_trusted`. Always pass `filter="data"`, so that the code is safe on Python 3.13 too. A refused member raises a subclass of `tarfile.FilterError`.

The documentation also says that filters do not stop every attack and do not stop denial of service. So `extract_tar_safe` adds its own policy:

1. Check the size of the archive file before you open it.
2. Walk the headers. Allow only regular files and directories. Reject links and devices.
3. Count the members and add up the declared sizes. Stop at the limits.
4. Check each name with `safe_join`.
5. Extract each member with `filter="data"`.
6. Extract into a new folder. On any error, remove that folder.

```python
with tarfile.open(archive, mode="r:*") as tar:
    for member in tar:
        if not (member.isreg() or member.isdir()):
            raise UnsafeArchive(f"member type not allowed: {member.name!r}")
    ...
    tar.extract(member, dest, filter="data")
```

### The zip format

The `zipfile` module does not have a filter system. You write the checks. The header of a `zip` file states the size of each member. The header can be wrong. Count the bytes that you really read and write:

```python
with zf.open(info) as source, open(target, "xb") as out:
    while chunk := source.read(65536):
        total += len(chunk)
        if total > max_total:
            raise UnsafeArchive("unpacked size is too large")
        out.write(chunk)
```

Use mode `"xb"`. It fails when the file exists, so a second member with the same name cannot replace the first. Check the Unix mode in `external_attr` to reject a symbolic link entry.

The tests build all archives at test time in a temporary folder. They contain traversal names, absolute names (inside the temporary folder), links, devices, a bomb (5 MB of zero bytes), and a changed header.

## 7. XML

XML parsers have three groups of risk:

- **External entities (XXE).** A DTD can define an entity that points to a file or a URL. The parser can then load that content.
- **Entity expansion.** Nested entities grow very fast ("billion laughs"). A small document can use gigabytes of memory.
- **Compressed XML.** The standard `xmlrpc` module is open to decompression bombs.

The Python documentation says that Expat, the parser of the standard library, does not open local files or network connections by default. The expansion attacks depend on the Expat version. Expat 2.7.2 or later is not affected by the billion laughs case that the page lists. Check your version:

```python
import pyexpat
print(pyexpat.EXPAT_VERSION)
```

The Python version alone does not tell you the Expat version. The OWASP XXE Prevention Cheat Sheet gives the general rules: disable DTDs if you can, reject a `DOCTYPE` if the parser supports it, disable external entities and XInclude, and limit the size of the input. For untrusted XML in production, the cheat sheet recommends the `defusedxml` package. This module uses only the standard library, so it uses a stricter rule: **reject any document that has a DTD**.

```python
from xml.parsers import expat

probe = expat.ParserCreate()
probe.StartDoctypeDeclHandler = reject
probe.EntityDeclHandler = reject
probe.Parse(data, True)
root = ET.fromstring(data)
```

The probe parser sees the declarations after it decodes the bytes. A text search for `<!DOCTYPE` in the raw bytes fails for UTF-16 input. A test checks this case.

## 8. Deserialization

Deserialization turns bytes back into objects. CWE-502 (Deserialization of Untrusted Data) is rank 15 in the CWE Top 25 of 2025.

`pickle` can run code. The Python documentation says: unpickling can execute arbitrary code, so do not unpickle data that could come from an untrusted source. A crafted pickle can name any callable, for example a function that starts a process. The documentation suggests `hmac` signatures for tamper detection, and `json` for untrusted data.

Rules from the OWASP Deserialization Cheat Sheet:

- Avoid native serialization formats for untrusted data. Use a data-only format such as JSON.
- Authenticate the data (sign it) before you deserialize it.
- Do not let the data choose which type is created.
- A `find_class` allowlist or an audit hook is defense in depth. It is not a full fix.
- For YAML, use `yaml.safe_load`. Do not use `yaml.load` with `yaml.Loader`, and do not use `yaml.unsafe_load`.

JSON is data only. It still needs a check of its shape. `load_config_json` does these checks:

- A size limit, before parsing.
- The top-level value is an object, with only the keys `name`, `retries`, and `tags`.
- `retries` is an `int` with `type(value) is int`. In Python, `True` is an `int`, so a plain `isinstance` check accepts it.
- No duplicate keys. Use `object_pairs_hook`.
- No `NaN` or `Infinity`. Use `parse_constant`.
- Convert `RecursionError` from deeply nested input to a rejection.

## 9. Regular expressions and ReDoS

A backtracking regular expression engine can take exponential time on some patterns. This is a regular expression denial of service (ReDoS). The Python `re` module is a backtracking engine with no time limit.

This pattern has nested repetition:

```python
re.compile(r"^([a-zA-Z0-9]+[._-]?)+$")
```

For a string of 30 letters and then `!`, the engine tries about 2 to the power of 30 ways to split the letters. The program stops for minutes.

Defenses, in order of preference:

1. Do not use a regular expression for a simple rule. A loop over the characters runs in linear time and is easy to test.
2. Limit the input length before the match.
3. Write patterns with no nested quantifiers and no overlapping alternatives.
4. Use a non-backtracking engine (for example the `re2` library) or a match time limit, and treat a timeout as a rejection.

`is_valid_username` uses a loop. The rule: 3 to 32 ASCII letters and digits; a single `.`, `_`, or `-` may sit between them; none at the start or the end. The test runs the function in a child process with a 5-second limit and a hostile input of 31 characters.

## 10. Standards map

| Item | Name | Where this module covers it |
|---|---|---|
| CWE-22 | Path Traversal (Top 25 2025, rank 6) | Sections 4 and 6; `safe_join`, archive checks |
| CWE-434 | Unrestricted Upload of File with Dangerous Type (rank 12) | Section 2; `clean_filename`, `save_upload` |
| CWE-502 | Deserialization of Untrusted Data (rank 15) | Section 8; `load_config_json` |
| CWE-20 | Improper Input Validation (rank 18) | Sections 1 to 3 |
| CWE-770 | Allocation of Resources Without Limits (rank 25) | Sections 5 and 6; limits |
| CWE-611 | Improper Restriction of XML External Entity Reference | Section 7; `parse_xml_safe` (not in the 2025 top 25 list; named from the OWASP cheat sheet topic) |
| CWE-1333 | Inefficient Regular Expression Complexity | Section 9; `is_valid_username` (not confirmed on the CWE site) |
| OWASP Cheat Sheets | Input Validation, File Upload, XXE Prevention, Deserialization | Sections 1, 2, 7, 8 |
| OWASP Top 10:2025 A05 Injection, A08 Software or Data Integrity Failures | Input as code; unsafe deserialization | Sections 1 and 8 (the category ids come from the course plan, not from a page read for this module) |
| Python documentation | `tarfile` extraction filters, `pickle` warning, XML vulnerabilities | Sections 6 to 8 |

## Project tasks

Work in `project/src/safeupload.py`. The file has the `TODO(n)` marks.

1. **TODO(1), `clean_filename`.** Apply the five rules of section 2. Raise `InvalidName`.
2. **TODO(2), `safe_join`.** Reject absolute parts, NUL bytes, and backslashes. Resolve the path. Check it with `is_relative_to`. Raise `UnsafePath`.
3. **TODO(3), `read_limited`.** Read `limit + 1` bytes. Raise `TooLarge` when you get more than `limit`.
4. **TODO(4), `extract_tar_safe`.** Follow the six steps of section 6. Raise `UnsafeArchive` or `TooLarge`. Leave no destination folder after an error.
5. **TODO(5), `extract_zip_safe`.** Use the same policy. Count the real bytes. Use mode `"xb"`.
6. **TODO(6), `parse_xml_safe`.** Reject a DTD with the `expat` handlers. Reject documents over the size limit and malformed documents.
7. **TODO(7), `load_config_json`.** Apply the checks of section 8. Return a new dictionary with `name`, `retries`, and `tags`.
8. **TODO(8), `is_valid_username`.** Write the loop of section 9.

The function `save_upload` is complete. It uses the functions of tasks 1 to 3.

## Run the tests

```sh
cd solution
make test
```

The last line of the output for the solution:

```text
52 passed, 0 failed
```

The starter code in `project/` prints a line with `failed` greater than 0 and exits with a non-zero code. Some tests run a child process. A slow regular expression in the starter code stops after 5 seconds.

## Common mistakes

- You repair the input (sanitize) when you can reject it.
- You use `re.match` and `$`, and a final newline passes the check.
- You compare a path with a text prefix. `/srv/data-evil` starts with `/srv/data`.
- You trust the size in an archive header. Count the bytes that you write.
- You pass no `filter` to `extractall` and run on Python 3.13. The old default trusts the archive.
- You use `isinstance(value, int)` and accept `True`.
- You search the raw bytes of an XML document for `<!DOCTYPE`. Other encodings hide it.

## Going further

- Add a file signature check ("magic bytes") for `.png` files in `save_upload`.
- Install `defusedxml` in a virtual environment and compare its results with `parse_xml_safe`.
- Add a limit for the depth of nested JSON before you parse it.
- Write `safe_join` with `os.open`, `dir_fd`, and `O_NOFOLLOW` to close the TOCTOU gap.

## Verification status

Checked on 2026-12-16.

- `make test` in `solution/` with Python 3.13.5: `52 passed, 0 failed`.
- `make test` in `solution/` with Python 3.15.3 (Docker `python:3.15-slim`, no network): `52 passed, 0 failed`.
- `make test` in `project/`: `8 passed, 44 failed` (the starter code fails on purpose; `make` then reports an error).
- The files in `tests/` and `tools/` are the same in `project/` and `solution/`.
- Not checked: Windows. The module rejects backslashes and device names, but the tests ran on Linux only.

## Sources

- https://docs.python.org/3/library/tarfile.html - the `fully_trusted`, `tar`, and `data` filters; `data` is the default since Python 3.14; the `FilterError` subclasses; filters do not stop denial of service (checked 2026-12-16).
- https://docs.python.org/3/library/xml.html - the XML vulnerability table: Expat versions for entity expansion, `xmlrpc` and decompression bombs, no file or network access by default (checked 2026-12-16).
- https://docs.python.org/3/library/pickle.html - the warning about unpickling, `hmac` for tamper detection, and `find_class` (checked 2026-12-16).
- https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html - syntax and meaning checks, allowlist, whole-value match, ReDoS advice, one normalization policy (checked 2026-12-16).
- https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html - extension allowlist, generated names, size limits, content checks (checked 2026-12-16).
- https://cheatsheetseries.owasp.org/cheatsheets/XML_External_Entity_Prevention_Cheat_Sheet.html - disable DTDs, reject `DOCTYPE`, `defusedxml`, Expat 2.7.2 note (checked 2026-12-16).
- https://cheatsheetseries.owasp.org/cheatsheets/Deserialization_Cheat_Sheet.html - avoid native formats, sign data, `pickle` and YAML advice (checked 2026-12-16).
- https://cwe.mitre.org/top25/archive/2025/2025_top25_list.html - ranks of CWE-22, 434, 502, 20, 770 in the 2025 list (checked 2026-12-16). Not confirmed: the ranks in the 2026 list.
- https://cwe.mitre.org/data/definitions/611.html and https://cwe.mitre.org/data/definitions/1333.html - names of CWE-611 and CWE-1333 (not confirmed: the pages were not read for this module).

Content without a source is the author's own design.
