# Module 06: Async Python & FastAPI — Cooperative Concurrency and Auto-documented APIs

## Overview
Python's `async`/`await` (since Python 3.5) brings cooperative concurrency without threads or callbacks. FastAPI leverages type hints for request validation, serialization, and auto-generated OpenAPI docs — a modern alternative to ASP.NET Core.

## Key C# → Python Concepts

### async def / await vs async Task / await
```python
# Python
async def fetch_data(url: str) -> dict[str, Any]:
    async with httpx.AsyncClient() as client:
        resp = await client.get(url)
        return resp.json()
```

```csharp
// C#
async Task<Dictionary<string, object>> FetchDataAsync(string url)
{
    using var client = new HttpClient();
    var resp = await client.GetAsync(url);
    return resp.Content.ReadFromJsonAsync<Dictionary<string, object>>();
}
```

Key difference: Python uses `async def` (not `async Task<T>`), and awaits on `awaitable` objects (coroutines, tasks, futures).

### asyncio.run(main()) vs Implicit Event Loop
```python
# Python — must explicitly create and run the event loop
async def main() -> None:
    result = await fetch_data("https://api.example.com")
    print(result)

if __name__ == "__main__":
    asyncio.run(main())  # creates loop, runs, closes
```

```csharp
// C# — event loop implicit (ASP.NET) or built-in (Console)
await MainAsync();  // compiler auto-generates the loop
```

C# `async Main()` is syntactic sugar. Python requires `asyncio.run()`.

Do not call `asyncio.get_event_loop()` to start a program. In Python 3.14 and later it raises `RuntimeError` if there is no current event loop. Inside a coroutine, use `asyncio.get_running_loop()`. The asyncio policy system is deprecated and the docs plan to remove it in Python 3.16.

### asyncio.gather vs Task.WhenAll
```python
# Python
async def fetch_all(urls: list[str]) -> list[dict[str, Any]]:
    async with httpx.AsyncClient() as client:
        tasks = [client.get(url) for url in urls]
        results = await asyncio.gather(*tasks)
        return [r.json() for r in results]
```

```csharp
// C#
async Task<List<Dictionary<string, object>>> FetchAllAsync(List<string> urls)
{
    using var client = new HttpClient();
    var tasks = urls.Select(u => client.GetAsync(u));
    var results = await Task.WhenAll(tasks);
    return results.Select(r => r.Content.ReadFromJsonAsync<Dictionary<string, object>>()).ToList();
}
```

`asyncio.gather(*tasks)` vs `Task.WhenAll(tasks)`. Both run tasks concurrently.

### TaskGroup and timeout (Python 3.11)

`asyncio.TaskGroup` gives structured concurrency. If one task fails, the group cancels the other tasks. After all tasks end, the group raises an `ExceptionGroup` with the failures. `asyncio.gather` does not cancel the other tasks.

```python
async def fetch_all(urls: list[str]) -> list[dict[str, Any]]:
    async with httpx.AsyncClient() as client:
        async with asyncio.TaskGroup() as tg:
            tasks = [tg.create_task(client.get(u)) for u in urls]
        return [t.result().json() for t in tasks]

try:
    async with asyncio.timeout(10):
        await fetch_all(urls)
except TimeoutError:
    print("too slow")
```

Catch the `TimeoutError` outside the `async with asyncio.timeout(...)` block. Python 3.15 adds `TaskGroup.cancel()`. It cancels all unfinished tasks of the group and the `async with` block ends without `CancelledError`.

The free-threaded build of CPython (PEP 779) is an officially supported build since Python 3.14. It runs threads without the global interpreter lock (GIL). `asyncio` code does not need it.

### FastAPI vs ASP.NET Core
```python
# Python — FastAPI
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class Item(BaseModel):
    name: str
    price: float

@app.get("/items/{item_id}")
async def get_item(item_id: int) -> Item:
    return Item(name="Widget", price=9.99)
```

```csharp
// C# — ASP.NET Core
[ApiController]
[Route("[controller]")]
public class ItemsController : ControllerBase
{
    [HttpGet("{id}")]
    public async Task<Item> GetItem(int id)
    {
        return new Item { Name = "Widget", Price = 9.99 };
    }
}

public record Item(string Name, double Price);
```

FastAPI uses type hints for validation + serialization automatically. No separate controller class needed.

Declare a query parameter with `Annotated` (the style of the current FastAPI documentation) and use `lifespan` for start-up and shut-down code:

```python
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated
from fastapi import FastAPI, Query

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.cache = {}        # runs at start-up
    yield
    app.state.cache.clear()     # runs at shut-down

app = FastAPI(lifespan=lifespan)

@app.get("/stocks")
async def get_stocks(symbols: Annotated[list[str], Query()]) -> list[str]:
    return symbols
```

`@app.on_event("startup")` and `@app.on_event("shutdown")` are deprecated. If you pass `lifespan` to `FastAPI()`, FastAPI ignores them. FastAPI release 0.162.6 dropped support for Python 3.10.

### Run and test
```bash
uv sync
uv run fastapi dev solution/main.py     # development: reload on, host 127.0.0.1
uv run fastapi run solution/main.py     # production style: reload off, host 0.0.0.0
uv run python solution/main.py          # the `__main__` block of the solution (uvicorn)
```

The `fastapi` command comes from `fastapi[standard]`, which `pyproject.toml` lists. The second way: `python -m venv .venv`, activate it, `pip install "fastapi[standard]"`, then `fastapi dev solution/main.py`.

`fastapi.testclient.TestClient` calls the app without a network. It needs `httpx`. The test functions are normal `def` functions:

```python
from fastapi.testclient import TestClient
client = TestClient(app)
assert client.get("/stock/AAPL").status_code == 200
```

### Pydantic Models vs C# Records + Data Annotations
```python
# Python — Pydantic
from pydantic import BaseModel, Field

class StockPrice(BaseModel):
    symbol: str = Field(..., min_length=1, max_length=5)
    price: float = Field(..., gt=0)
    change: float
```

```csharp
// C# — record + data annotations
public record StockPrice(
    [Required, MinLength(1), MaxLength(5)] string Symbol,
    [Range(0, double.MaxValue)] double Price,
    double Change
);
```

Pydantic validates at construction time, generates JSON Schema, and powers FastAPI's OpenAPI docs.

Use the Pydantic v2 names. The v1 names still exist but give a `DeprecationWarning`:

| Pydantic v1 (deprecated) | Pydantic v2 |
|---|---|
| `obj.dict()` | `obj.model_dump()` |
| `obj.json()` | `obj.model_dump_json()` |
| `Model.parse_obj(data)` | `Model.model_validate(data)` |
| `@validator("f")` | `@field_validator("f")` |
| `class Config:` | `model_config = ConfigDict(...)` |

```python
from pydantic import BaseModel, ConfigDict, field_validator

class StockPrice(BaseModel):
    model_config = ConfigDict(frozen=True)
    symbol: str

    @field_validator("symbol")
    @classmethod
    def upper(cls, v: str) -> str:
        return v.upper()
```

### httpx.AsyncClient vs HttpClient
```python
# Python — httpx
async with httpx.AsyncClient() as client:
    resp = await client.get("https://api.example.com/stocks/AAPL")
    data = resp.json()
```

```csharp
// C# — HttpClient
using var client = new HttpClient();
var resp = await client.GetAsync("https://api.example.com/stocks/AAPL");
var data = await resp.Content.ReadFromJsonAsync<StockPrice>();
```

httpx has a similar API to `requests` (synchronous) but supports async natively.

| C# | Python |
|----|--------|
| `async Task<T> Foo()` | `async def foo() -> T` |
| `await Task.WhenAll(t1, t2)` | `await asyncio.gather(t1, t2)` |
| `HttpClient` | `httpx.AsyncClient` |
| `[ApiController]` | `app = FastAPI()` |
| `record` + data annotations | Pydantic `BaseModel` |

## Project: Stock Price Lookup API

Build a FastAPI server with a single endpoint that fetches real stock data from an external API using `httpx.AsyncClient`.

### Exercises
1. ✅ Create a FastAPI app with a `/stock/{symbol}` endpoint
2. ✅ Define a Pydantic `StockPrice` model (symbol, price, change, timestamp)
3. ✅ Use `httpx.AsyncClient` to fetch from a mock/fake stock API
4. ✅ Add error handling for invalid symbols (HTTP 404)
5. ✅ Run multiple concurrent requests with `asyncio.gather`
6. (Bonus) Add a `/stocks` endpoint that accepts multiple symbols via query params
7. (Bonus) Add async background task to log every request

## Sources

- https://docs.python.org/3/library/asyncio-task.html — `TaskGroup` and `asyncio.timeout` (Python 3.11); `TaskGroup.cancel()` (Python 3.15); `TaskGroup` cancels the other tasks, `gather` does not (checked 2026-12-16)
- https://docs.python.org/3/library/asyncio-eventloop.html — `get_event_loop()` raises `RuntimeError` without a current loop since Python 3.14; prefer `asyncio.run()` and `get_running_loop()`; policy system removal planned for 3.16 (checked 2026-12-16)
- https://docs.python.org/3/whatsnew/3.14.html — Supported free-threaded build (PEP 779) (checked 2026-12-16)
- https://fastapi.tiangolo.com/advanced/lifespan/ — `lifespan` with `asynccontextmanager`; `on_event` is deprecated; `lifespan` makes FastAPI skip the event handlers (checked 2026-12-16)
- https://fastapi.tiangolo.com/fastapi-cli/ — `fastapi dev` (reload, 127.0.0.1) and `fastapi run` (no reload, 0.0.0.0); installed with `fastapi[standard]` (checked 2026-12-16)
- https://fastapi.tiangolo.com/tutorial/testing/ — `TestClient` import path and the `httpx` requirement (checked 2026-12-16)
- https://fastapi.tiangolo.com/release-notes/ — latest release at the check: 0.168.1 (2026-12-14) (checked 2026-12-16)
- https://fastapi.tiangolo.com/tutorial/query-params-str-validations/ — `Annotated[..., Query()]` is the recommended style; a `list` query parameter needs `Query` (checked 2026-12-16)
- https://github.com/fastapi/fastapi/releases/tag/0.162.6 — 0.162.6 drops support for Python 3.10 (checked 2026-12-16)
- https://pydantic.dev/docs/validation/latest/get-started/migration/ — v1 to v2 renames (`model_dump`, `model_validate`, `field_validator`, `ConfigDict`) and their deprecation (checked 2026-12-16)
- https://docs.astral.sh/uv/guides/projects/ — `uv sync` and `uv run` (checked 2026-12-16)
