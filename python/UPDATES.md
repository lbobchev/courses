# Updates for Python 3.15 (2026-12-16)

This update moves the course to Python 3.15 (3.15.0 released 2026-10-09). The code in `solution/` also runs on Python 3.13, the oldest version that the `pyproject.toml` files allow (`requires-python = ">=3.13"`). The third-party packages use the newest versions on PyPI on 2026-12-16: fastapi 0.168.1, pydantic 2.14.4, uvicorn 0.58.0, httpx 0.29.0, pytest 9.2.0, mypy 2.5.0, ruff 0.17.7. The lessons keep the module list and the C# framing.

| Module | Change | Why | Source (URL) |
|---|---|---|---|
| course | `README.md`: target version Python 3.15, "Tested with" line, Quick Start with `uv` as the main way and `python -m venv` + `pip` as the second way | The old text had no version and no dependency setup | https://docs.astral.sh/uv/guides/projects/ |
| 01 | Fix the C# example: `for (var item in items)` became `foreach (var item in items)` | `for ... in` is not valid C# | not applicable (C# syntax fix) |
| 01 | Package section rewritten for `uv add`, `uv sync`, `uv run`, `uv.lock`; `pip` + `venv` kept as the second way | uv is the project tool in the current documentation | https://docs.astral.sh/uv/guides/projects/ |
| 01 | Tools box for `ruff` | Ruff is a linter and formatter in one tool | https://docs.astral.sh/ruff/ |
| 01 | New note on the UTF-8 default (PEP 686); `open(..., encoding="utf-8")` in the lesson and in `solution/analyzer.py` | Python 3.15 uses UTF-8 when `encoding` is missing; the explicit argument gives the same result on 3.13 | https://docs.python.org/3/whatsnew/3.15.html |
| 01 | New note on `lazy import` (PEP 810) | New in Python 3.15; the page lists the limits | https://docs.python.org/3/whatsnew/3.15.html |
| 01 | `solution/analyzer.py`: remove the unused `TextIO` import | Linter finding (F401) | https://docs.astral.sh/ruff/linter/ |
| 02 | New `pyproject.toml` (`requires-python >=3.13`, dev group: pytest, mypy, ruff); `uv sync` / `uv run` commands | The module used pytest and mypy with no dependency file | https://docs.astral.sh/uv/concepts/projects/dependencies/ |
| 02 | Text: built-in generics, `X \| None`, no `Optional`; `Callable` from `collections.abc`; table of the oldest version for each typing form (3.10 to 3.14) | `typing.Callable` is deprecated; version lines were wrong or missing | https://docs.python.org/3/library/typing.html |
| 02 | New examples for `@override`, PEP 695 type parameters, `Self`, `TypeIs`, `ReadOnly` (as a table row) | Typing features that Python 3.11 to 3.13 added | https://docs.python.org/3/whatsnew/3.12.html , https://docs.python.org/3/whatsnew/3.13.html |
| 02 | Note on deferred annotations (3.14) and the status of `from __future__ import annotations` | The `__future__` page says the import will be deprecated and removed later | https://docs.python.org/3/library/__future__.html |
| 02 | Tools box for mypy, ruff, pyright; `--strict` explained | Current mypy needs Python 3.10 or later | https://mypy.readthedocs.io/en/stable/getting_started.html |
| 02 | `@dataclass(frozen=True, slots=True)` in the text and in `solution/analyzer.py` (`StatsResult`) | Dataclass parameters that Python 3.10 added | https://docs.python.org/3/library/dataclasses.html |
| 02 | `solution/analyzer.py`: `open(..., encoding="utf-8")`; add `solution/sales.csv` | `python analyzer.py` in `solution/` failed with `FileNotFoundError` | https://docs.python.org/3/whatsnew/3.15.html |
| 02 | `solution/test_analyzer.py`: import `parse_int_column`; expected price total 575.35 changed to 636.91; sort the imports | The test raised `NameError`; the expected total did not match `sales.csv` (the analyzer prints 636.91) | not applicable (bug fix) |
| 03 | `solution/domain.py`: `@dataclass(slots=True)` instead of a hand-written `__slots__`; `Order.create` returns `Self` | Dataclass `slots` and `typing.Self` are the current idioms | https://docs.python.org/3/library/dataclasses.html , https://docs.python.org/3/library/typing.html |
| 03 | `project/domain.py`: the TODO text names `@dataclass(slots=True)` | Match the solution | https://docs.python.org/3/library/dataclasses.html |
| 03 | Text: `frozen`, `slots`, `kw_only`; `Self`; `@override`; forward references in annotations; note on `frozendict` (3.15) | Features that the lesson topic needs; `frozendict` is new in 3.15 | https://docs.python.org/3/whatsnew/3.15.html |
| 04 | `solution/etl.py`: `Callable` from `collections.abc`; `timer` and `retry` use PEP 695 `ParamSpec` syntax (`def timer[**P, R]`) instead of a module-level `TypeVar` | `typing.Callable` is deprecated; PEP 695 is Final in 3.12 | https://peps.python.org/pep-0695/ |
| 04 | `project/etl.py`: `Callable` from `collections.abc` | Match the solution | https://docs.python.org/3/library/typing.html |
| 04 | `open(..., encoding="utf-8")` in the lesson and in `solution/etl.py` | Same result on 3.13 and 3.15 | https://docs.python.org/3/whatsnew/3.15.html |
| 04 | New note: `except A, B:` without parentheses (3.14, PEP 758) and template strings (PEP 750) | New in Python 3.14; the solution keeps the parenthesized form for 3.13 | https://docs.python.org/3/whatsnew/3.14.html |
| 05 | Version lines for `match` ("Python 3.10 or later"); unquoted forward references in the `Vector` example with a note on 3.13; new box on template strings | Deferred annotations (3.14); the old text used quotes with no note | https://docs.python.org/3/whatsnew/3.14.html |
| 05 | `solution/sexpr.py` keeps `from __future__ import annotations` | The code must run on 3.13, where `SExpr` in its own annotations needs it | https://docs.python.org/3/library/__future__.html |
| 06 | New `pyproject.toml` (`fastapi[standard]`, pydantic, uvicorn, httpx; dev: pytest, ruff) | The module had no dependency file | https://fastapi.tiangolo.com/fastapi-cli/ |
| 06 | Text: no `get_event_loop()` (raises `RuntimeError` without a loop since 3.14); `TaskGroup`, `asyncio.timeout`, `TaskGroup.cancel()` (3.15); free-threaded build (PEP 779) | `run_until_complete` advice was old; structured concurrency is the current API | https://docs.python.org/3/library/asyncio-task.html , https://docs.python.org/3/library/asyncio-eventloop.html |
| 06 | Text: `lifespan` instead of `on_event`; `Annotated[..., Query()]`; `fastapi dev` / `fastapi run`; `TestClient`; Pydantic v2 names | `on_event` is deprecated; the docs recommend `Annotated` | https://fastapi.tiangolo.com/advanced/lifespan/ , https://fastapi.tiangolo.com/tutorial/query-params-str-validations/ , https://pydantic.dev/docs/validation/latest/get-started/migration/ |
| 06 | `solution/main.py`: `Annotated[list[str], Query()]`; `datetime.UTC`; `import random` at the top; remove the unused `httpx` import; `uvicorn.run(... host="127.0.0.1")` | Current idioms; a development server must not listen on all interfaces | https://fastapi.tiangolo.com/tutorial/query-params-str-validations/ |
| 06 | `project/main.py`: host `127.0.0.1` in the comment; fix the typo "FastJSON" | Match the solution | https://fastapi.tiangolo.com/fastapi-cli/ |
| 07 | Fix the `Field` text: the name comes from `__set_name__`, not from the metaclass; new box on PEP 695 generics and `__set_name__` | The old comment did not match the code | https://docs.python.org/3/howto/descriptor.html |
| 07 | `solution/orm.py`: fix `_generate_init_source` (the generated `__init__` had a syntax error; the first parameter was not keyword-only); remove the unused `Callable` import | Any model class raised `IndentationError` on Python 3.13 and 3.15 | not applicable (bug fix) |
| 07 | `project/orm.py`: `Callable` from `collections.abc` | `typing.Callable` is deprecated | https://docs.python.org/3/library/typing.html |
| 08 | New `pyproject.toml` (`fastapi[standard]`, pydantic, uvicorn, httpx; dev: pytest, mypy, ruff) | The module had no dependency file; `UploadFile` needs `python-multipart`, which `fastapi[standard]` installs | https://fastapi.tiangolo.com/fastapi-cli/ |
| 08 | `solution` and `project`: remove `from __future__ import annotations`; `AsyncGenerator[str]` with one argument | The files have no forward references; the 3.13 generator type defaults make the second argument unnecessary | https://docs.python.org/3/whatsnew/3.14.html |
| 08 | Text: `@app.post` (the old text used an undefined `router`), `dict[str, int]`, set-up and run section; the exercise "SQLite + pickle" became "SQLite + JSON" | Fix the sample; the `pickle` page warns against untrusted data | https://docs.python.org/3/library/pickle.html |
| 08 | `solution/rag.py`: remove the unused `Any` import | Linter finding (F401) | https://docs.astral.sh/ruff/linter/ |

## Not changed (checked)

- `match` / `case` stays. Only the version line changed.
- `asyncio.gather` stays in module 06 (it maps to `Task.WhenAll`); the text adds `TaskGroup`.
- Files keep the `.py` names and the folder layout. The module list and the order are the same.
- Hints that are not confirmed: the `fastapi` release notes were read only as headings for 0.160.0 to 0.168.1; the text of the breaking changes comes from the GitHub release pages (https://github.com/fastapi/fastapi/releases).

## Verification

Environment: Docker image `python:3.15-slim` (Python 3.15.3) with uv 0.13.16, on a copy of the course in the scratchpad. The packages came from `uv sync` (network on). All runs after that used `--network none`. Local Python 3.13.5 ran the standard-library modules.

| Check | Result |
|---|---|
| `python -m compileall -q .` (3.15.3) | `compileall-ok` |
| `python -m compileall -q 01* 02* 03* 04* 05* 07*` (3.13.5) | `compile313-ok` |
| `uv sync` in `02-types-testing`, `06-async-fastapi`, `08-final` (3.15.3) | installs pytest 9.2.0, ruff 0.17.7, fastapi 0.168.1, pydantic 2.14.4, uvicorn 0.58.0, httpx 0.29.0 |
| `python analyzer.py sales.csv` in `01-migration/solution` (3.15.3 and 3.13.5) | table of totals; price total 636.91, quantity total 232 |
| `python analyzer.py` in `02-types-testing/solution` (3.13.5) | same totals |
| `python etl.py` in `04-patterns/solution` (3.15.3 and 3.13.5) | `output.csv` written; first rows `26.95,5.50,5.50` |
| `DiscountedOrder.create(...)` smoke test, `03-oop/solution` (3.15.3 and 3.13.5) | total 20, then 18.0 after a 10 percent discount |
| `evaluate(SExpr('+', 1, SExpr('*', 2, 3)))`, `05-dunders-match/solution` (3.15.3 and 3.13.5) | 7; `python -m doctest sexpr.py` passes |
| `Table` / `QuerySet` smoke test, `07-metaclasses/solution` (3.15.3 and 3.13.5) | `['a', 'b'] 1 User(name='b', age=2)`; wrong type raises `TypeError` |
| `pytest solution -q` in `02-types-testing` (3.15.3) | `11 passed in 0.02s` |
| `pytest project -q` in `02-types-testing` | `no tests ran` (the starter has only TODO comments) |
| `mypy --strict` on `02`, `03`, `04`, `05`, `06`, `07`, `08` solutions | `02`, `03`, `04`, `06`, `08`: `Success: no issues found`. `05` and `07`: errors that were in the code before this update (not changed) |
| `TestClient` on `06-async-fastapi/solution` (`/stock/aapl`, `/stock/zzz`, `/stocks`, bad symbol, `/`) | 200, 404, 200, 404, 200 |
| `TestClient` on `08-final/solution` (`/upload`, `/query`, `/documents`, `/health`) | 200, 200, documents list, `{'status': 'ok'}` |
| `fastapi dev solution/main.py` (06 and 08), request with `urllib` | 200 with JSON body |
| Import of each `project/` starter (3.15.3) | all import without error |
| `ruff check solution` | remaining findings are style rules in code that this update did not change (for example `S102` for `exec` in `07`) |
