# Module 02: Type Hints & Testing — Gradual Typing and Pytest

## Overview
Add static types and automated tests to Python code. Python's type system is *gradual* — optional but enforceable via `mypy`. Testing uses the lightweight `pytest` framework.

## Key C# → Python Concepts

### Type Annotations vs Static Typing
```python
# Python — optional, checked by mypy
def avg(data: list[float]) -> float:
    return sum(data) / len(data)

value: int | None = None       # Union type (needs Python 3.10)
config: dict[str, Any] = {}    # generic container
```

```csharp
// C# — mandatory, checked by compiler
double Avg(List<double> data) => data.Average();
int? value = null;
Dictionary<string, object> config = new();
```

Python is *still dynamically typed at runtime* — hints are metadata, not enforced.

Use the built-in names `list[int]`, `dict[str, int]`, and `X | None` (Python 3.10). Do not import `List`, `Dict`, `Optional`, or `Union` from `typing`. Import `Callable` and `Iterator` from `collections.abc`, not from `typing`. The `typing` page marks `typing.Callable` as deprecated.

### Modern typing syntax: the oldest version that each form needs

| Form | Needs | Example |
|---|---|---|
| `X \| None`, `match` | 3.10 | `def f(x: int \| None) -> str: ...` |
| `Self` | 3.11 | `def clone(self) -> Self: ...` |
| `@override` | 3.12 | marks a method that replaces a method of the base class |
| Type parameters (PEP 695) | 3.12 | `def first[T](items: list[T]) -> T: ...` |
| `type` statement | 3.12 | `type Pair[T] = tuple[T, T]` |
| `TypeIs`, `ReadOnly` | 3.13 | narrowing in both branches; read-only `TypedDict` keys |
| Deferred annotations (PEP 649, 749) | 3.14 | a forward reference needs no quotes |

```python
from typing import override

class Base:
    def area(self) -> float: ...

class Square(Base):
    @override
    def area(self) -> float: ...   # mypy reports an error if Base has no area
```

In Python 3.14 and later, the interpreter evaluates an annotation only when a tool asks for it. A class can name itself in an annotation without quotes. `from __future__ import annotations` is still allowed. The `__future__` page says it will be deprecated and removed later. If the code must run on Python 3.13, keep the import or quote the name.

### Protocol vs C# Interfaces (Structural Typing)
```python
from typing import Protocol

class Drawable(Protocol):
    def draw(self) -> None: ...

def render(obj: Drawable) -> None:
    obj.draw()

class Circle:           # no "implements Drawable"
    def draw(self) -> None:
        print("Circle") # satisfies protocol structurally
```

```csharp
interface IDrawable { void Draw(); }
class Circle : IDrawable  // explicit implementation
{
    public void Draw() => Console.WriteLine("Circle");
}
```

C# interfaces are *nominal* (must declare `: IDrawable`). Python Protocols are *structural* (duck typing with a type-checkable shape).

### @dataclass vs C# Records
```python
from dataclasses import dataclass

@dataclass(frozen=True, slots=True)
class Point:
    x: float
    y: float

p = Point(3, 4)
print(p)           # Point(x=3, y=4) — auto __repr__
p2 = Point(3, 4)
print(p == p2)     # True — auto __eq__
```

```csharp
record Point(double X, double Y);
var p = new Point(3, 4);
Console.WriteLine(p);            // Point { X = 3, Y = 4 }
Console.WriteLine(p == new(3,4));// True
```

Both generate `ToString`/`__str__`, `Equals`/`__eq__`, `GetHashCode`/`__hash__`.

`frozen=True` makes the instances read-only, like a C# `record`. `slots=True` (Python 3.10) stores the fields in `__slots__`. Use `kw_only=True` (Python 3.10) to make all fields keyword-only.

### pytest vs xUnit / NUnit
```python
# Python — pytest (function-based)
def test_addition():
    assert 1 + 1 == 2

@pytest.mark.parametrize("a,b,expected", [
    (1, 1, 2),
    (2, 3, 5),
    (0, 0, 0),
])
def test_add(a, b, expected):
    assert add(a, b) == expected
```

```csharp
// C# — xUnit
[Theory]
[InlineData(1, 1, 2)]
[InlineData(2, 3, 5)]
[InlineData(0, 0, 0)]
public void Add_ReturnsSum(int a, int b, int expected)
{
    Assert.Equal(expected, Add(a, b));
}
```

`assert` is a keyword (not `Assert.Equal`). `parametrize` replaces `[Theory][InlineData]`.

### Fixtures vs [SetUp]
```python
# Python — pytest fixtures (injected by name)
@pytest.fixture
def sample_data() -> list[int]:
    return [1, 2, 3, 4, 5]

def test_avg(sample_data: list[int]):
    assert avg(sample_data) == 3.0
```

```csharp
// C# — xUnit IClassFixture / [SetUp]
public class TestClass : IClassFixture<SetupData>
{
    [Fact]
    public void TestAvg()
    {
        Assert.Equal(3.0, Avg(_data));
    }
}
```

Fixtures are function-scoped, composable, and don't need base classes.

### Mypy Strict Mode
```bash
uv run mypy --strict solution/analyzer.py
```

> Tools box: `mypy` checks types without running the code. Current mypy needs Python 3.10 or later. `--strict` turns on a group of extra checks, for example `--disallow-untyped-defs`. `ruff` checks style and finds common faults (`uv run ruff check solution`). `pyright` is an alternative type checker. This course uses `mypy`.

### Set up and run the tests
The `pyproject.toml` file in this folder lists `pytest`, `mypy`, and `ruff` in the `dev` group. `uv sync` installs the `dev` group by default.

```bash
uv sync
uv run pytest solution
```

The second way: `python -m venv .venv`, activate it, run `pip install pytest mypy ruff`, and then `pytest solution`.

| C# | Python |
|----|--------|
| Compiler errors | `mypy` errors |
| `dotnet build` | `mypy --strict .` |
| `Nullable<T>` | `T \| None` |
| `interface IFoo` | `class Foo(Protocol)` |

## Project: CSV Stats Analyzer with Types + Tests

Enhance the Module 01 CSV analyzer with full type annotations and pytest tests.

### Exercises
1. ✅ Add type hints to all functions — `list[float]`, `dict[str, float]`, `float | None`
2. ✅ Add a `@dataclass` for `SalesRecord` (or `StatsResult`)
3. ✅ Create a `StatsProvider(Protocol)` that analyzers can implement
4. ✅ Write parametrized tests for `compute_stats`
5. ✅ Write a pytest fixture that provides sample CSV rows
6. Run `mypy --strict .` and fix all issues
7. (Bonus) Add a test that reads `sales.csv` and asserts known values

## Sources

- https://docs.python.org/3/library/typing.html — `typing.Callable` is deprecated in favor of `collections.abc.Callable`; `X | None` is recommended; `Self` (3.11), `TypeIs` and `ReadOnly` (3.13) (checked 2026-12-16)
- https://docs.python.org/3/whatsnew/3.12.html — PEP 695 type parameter syntax and `type` statement, `typing.override` (PEP 698) (checked 2026-12-16)
- https://docs.python.org/3/whatsnew/3.13.html — `TypeIs` (PEP 742), `ReadOnly` (PEP 705) (checked 2026-12-16)
- https://docs.python.org/3/whatsnew/3.14.html — Deferred evaluation of annotations (PEP 649, PEP 749) (checked 2026-12-16)
- https://docs.python.org/3/library/__future__.html — `from __future__ import annotations` is optional and will be deprecated and removed later (checked 2026-12-16)
- https://mypy.readthedocs.io/en/stable/getting_started.html — mypy needs Python 3.10 or later; meaning of `--strict` (checked 2026-12-16)
- https://docs.astral.sh/uv/concepts/projects/dependencies/ — `uv add --dev`, `[dependency-groups]`, and that `uv sync` and `uv run` include the `dev` group by default (checked 2026-12-16)
- https://pypi.org/project/pytest/ — pytest 9.2.0 is the newest release (read with `pip index versions pytest`) (checked 2026-12-16)
- https://pypi.org/project/mypy/ — mypy 2.5.0 is the newest release (read with `pip index versions mypy`) (checked 2026-12-16)
- https://pypi.org/project/ruff/ — ruff 0.17.7 is the newest release (read with `pip index versions ruff`) (checked 2026-12-16)
- https://docs.python.org/3/library/dataclasses.html — `slots=True` and `kw_only=True` were added in Python 3.10 (checked 2026-12-16)
