# Module 04: Pythonic Patterns — Decorators, Context Managers, Generators

## Overview
Build an ETL pipeline that streams a large CSV, transforms rows using generator pipelines, and writes output. You'll learn three Python features that have no direct C# equivalent.

## Key Concepts

### Generators: `yield` vs `yield return`

```python
# Python — lazy sequence via generator
def read_rows(path: str):
    with open(path, encoding="utf-8") as f:
        for line in f:
            yield line.strip().split(",")
```

```csharp
// C# — lazy sequence via yield return
IEnumerable<string[]> ReadRows(string path)
{
    using var reader = new StreamReader(path);
    while (!reader.EndOfStream)
        yield return reader.ReadLine()!.Split(',');
}
```

Generators maintain state between calls — their stack frame is suspended at `yield` and resumed on next iteration. This is how Python implements lazy evaluation without `IEnumerable<T>`.

### Generator Expressions

```python
squares = (x * x for x in range(10))  # lazy, not a list!
print(list(squares))  # [0, 1, 4, 9, 16, 25, 36, 49, 64, 81]
```

Generator expressions are the lazy version of list comprehensions — they produce values one at a time.

### Chaining Generators (Pipeline Pattern)

```python
def parse_rows(rows):
    for row in rows:
        yield [float(c) if "." in c else int(c) for c in row]

def filter_valid(rows):
    for row in rows:
        if all(isinstance(v, (int, float)) for v in row):
            yield row

pipeline = filter_valid(parse_rows(read_rows("data.csv")))
```

Each stage feeds the next lazily — no intermediate lists. This is Python's equivalent of LINQ's deferred execution.

### Decorators

```python
import time
from collections.abc import Callable
from functools import wraps

def timer[**P, R](func: Callable[P, R]) -> Callable[P, R]:
    @wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        start = time.perf_counter()
        result = func(*args, **kwargs)
        elapsed = time.perf_counter() - start
        print(f"{func.__name__} took {elapsed:.3f}s")
        return result
    return wrapper

@timer
def slow_function():
    ...
```

`def timer[**P, R]` is the type parameter syntax of PEP 695 (Python 3.12). `P` is a `ParamSpec`: it keeps the parameter types of the wrapped function, so the type checker still sees the real signature. Before Python 3.12, write `P = ParamSpec("P")` and `R = TypeVar("R")` at module level.

| Python | C# |
|---|---|
| `@decorator` | `[Attribute]` |
| Runtime wrapping | Compile-time metadata |
| Can modify behavior | Typically metadata-only |
| `functools.wraps` preserves metadata | Attributes baked into assembly |

### Context Managers

```python
# Class-based
class ManagedFile:
    def __init__(self, path: str):
        self.path = path

    def __enter__(self):
        self.file = open(self.path, encoding="utf-8")
        return self.file

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.file.close()

with ManagedFile("data.csv") as f:
    data = f.read()
```

```python
# Generator-based (simpler)
from contextlib import contextmanager

@contextmanager
def managed_file(path: str):
    f = open(path, encoding="utf-8")
    try:
        yield f
    finally:
        f.close()
```

```csharp
// C# — IDisposable + using
using var reader = new StreamReader("data.csv");
var content = reader.ReadToEnd();
```

### `@contextmanager` with `yield`

The `@contextmanager` decorator converts a generator into a context manager. The `yield` splits `__enter__` (before yield) from `__exit__` (after yield, in finally):

```python
@contextmanager
def database_session(conn_string: str):
    conn = create_connection(conn_string)
    try:
        yield conn
    finally:
        conn.close()
```

### Newer syntax in this area (Python 3.14)

Python 3.14 (PEP 758) lets you list several exception types in `except` without parentheses, if there is no `as` clause:

```python
try:
    call_api()
except TimeoutError, ConnectionRefusedError:
    retry()
```

Python 3.13 and older need `except (TimeoutError, ConnectionRefusedError):`. The `solution/` code uses the parenthesized form so that it runs on Python 3.13.

Python 3.14 also adds template strings (PEP 750). A `t'...'` literal gives a `string.templatelib.Template` object, not a `str`. Code can read the fixed parts and the inserted values before it joins them. Use this when you must treat the inserted values with care, for example in a query or in HTML.

## Project: ETL Pipeline

Build a streaming ETL pipeline that:
1. Reads a large CSV of sales data
2. Transforms rows (parse, clean, validate)
3. Filters rows (reject missing values, negative prices)
4. Writes transformed data to output CSV

### Requirements
- Use generators for lazy row-by-row processing
- Use `@contextmanager` for database/file session (or `@timer` decorator)
- Build a composable pipeline: `read → parse → filter → transform → write`
- Use generator expressions where appropriate

### Exercises
1. Add a `@retry(max_attempts=3)` decorator for flaky API calls
2. Add a `@log_calls` decorator that prints function name + args
3. Create a `batch(n)` generator that yields chunks of rows
4. Add an `@timer` decorator to measure each pipeline stage
5. Compare memory usage of streaming vs loading all at once

## Sources

- https://peps.python.org/pep-0695/ — PEP 695 (Final, Python 3.12): `*Ts` and `**P` mark a TypeVarTuple and a ParamSpec in the bracket list (checked 2026-12-16)
- https://docs.python.org/3/whatsnew/3.14.html — `except A, B:` without parentheses (PEP 758); template strings and `string.templatelib.Template` (PEP 750) (checked 2026-12-16)
- https://docs.python.org/3/whatsnew/3.15.html — UTF-8 is the default encoding for `open()` in Python 3.15 (PEP 686) (checked 2026-12-16)
- https://docs.python.org/3/library/typing.html — `typing.Callable` is deprecated; use `collections.abc.Callable` (checked 2026-12-16)
