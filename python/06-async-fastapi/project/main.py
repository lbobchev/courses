"""Stock Price Lookup API — FastAPI + async HTTP.

TODO: Build a FastAPI server with a /stock/{symbol} endpoint.
"""

from typing import Any

import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

# TODO: Create a FastAPI app instance
# C# equivalent: var builder = WebApplication.CreateBuilder(args);
app = ...


# TODO: Define a Pydantic model StockPrice with fields:
#   symbol: str
#   price: float
#   change: float
#   change_percent: str  (e.g., "+1.23%")
#   timestamp: str
# C# equivalent: record StockPrice(string Symbol, double Price, ...)
class StockPrice(BaseModel):
    ...


# TODO: Create a fake stock data function (since we don't have a real API)
# that returns a dict with fake price data for a given symbol.
# Use asyncio.sleep(0.1) to simulate network latency.
async def fetch_stock(symbol: str) -> dict[str, Any]:
    """Simulate fetching stock data from an external API.
    C# equivalent: async Task<Dictionary<string, object>> FetchStockAsync(string symbol)
    """
    # TODO: implement
    ...


# TODO: Create GET /stock/{symbol} endpoint
# C# equivalent: [HttpGet("{symbol}")]
# Use FastAPI decorator: @app.get("/stock/{symbol}")
# - Accept symbol: str as path parameter
# - Return a StockPrice model (FastAPI serializes it to JSON)
# - Raise HTTPException(404) for invalid symbols
# C# equivalent: return NotFound() or throw new HttpResponseException(404)
...


# TODO: (Bonus) Create GET /stocks endpoint that accepts multiple symbols
# via query param: /stocks?symbols=AAPL&symbols=GOOG&symbols=MSFT
# Use asyncio.gather to fetch them concurrently
# C# equivalent: await Task.WhenAll(tasks)
...


# TODO: Add if __name__ == "__main__": block to run with uvicorn
# C# equivalent: app.Run();
# Python: uvicorn.run(app, host="127.0.0.1", port=8000)
