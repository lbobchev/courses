# Python for C# Engineers — Learn-by-Doing

A progressive, project-based Python curriculum for experienced C# developers. 8 modules covering Python's unique features from a C# perspective.

Target version: Python 3.15 (3.15.0 released 2026-10-09). The code in `solution/` also runs on Python 3.13. Each lesson names the oldest Python version that a syntax needs.

Tested with: Python 3.15.3 (Docker image `python:3.15-slim`), uv 0.13.16, fastapi 0.168.1, pydantic 2.14.4, uvicorn 0.58.0, httpx 0.29.0, pytest 9.2.0, mypy 2.5.0, ruff 0.17.7 (checked 2026-12-16). The list of changes is in `UPDATES.md`.

## Modules

| # | Module | Project | Key C# Contrast |
|---|--------|---------|-----------------|
| 1 | **The Great Migration** | Port C# CSV analyzer to Python | Dynamic typing, indentation, comprehensions vs LINQ |
| 2 | **Type Hints & Testing** | Add types + pytest to analyzer | Gradual typing, `Protocol` vs interfaces, pytest vs xUnit |
| 3 | **Python OOP** | E-commerce domain model | `@dataclass` vs records, `@property`, `ABC` |
| 4 | **Pythonic Patterns** | ETL pipeline with generators | `yield` vs `IEnumerable<T>`, decorators, context managers |
| 5 | **Dunders & Pattern Matching** | S-expression calculator | `__eq__` vs `Equals`, `match/case` vs C# switch |
| 6 | **Async & FastAPI** | Stock price lookup API | `asyncio.run` vs automatic loop, FastAPI vs ASP.NET |
| 7 | **Descriptors & Metaclasses** | Mini-ORM | No C# equivalent — Python's unique object model |
| 8 | **Final** | RAG Document Q&A | Async + FastAPI + generators + types all combined |

## Quick Start

Modules 01, 03, 04, 05, and 07 need only the Python standard library.

```bash
cd 01-migration/project
python analyzer.py sales.csv
```

Modules 02, 06, and 08 have a `pyproject.toml` file with the packages that the module needs. Use `uv` (see https://docs.astral.sh/uv/) as the main way:

```bash
cd 02-types-testing
uv sync                      # creates .venv and installs the packages
uv run pytest solution       # runs the tests
```

The second way uses `python -m venv` and `pip`:

```bash
cd 02-types-testing
python -m venv .venv
source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install pytest mypy ruff
pytest solution
```

Do not commit the `.venv` folder.
