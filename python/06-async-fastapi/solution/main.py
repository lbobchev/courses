"""Stock Price Lookup API — complete solution with FastAPI + async."""

import asyncio
import random
from datetime import UTC, datetime
from typing import Annotated, Any

import uvicorn
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel

app = FastAPI(title="Stock Price Lookup API")


class StockPrice(BaseModel):
    symbol: str
    price: float
    change: float
    change_percent: str
    timestamp: str


# Simulated in-memory "database" of stock prices
FAKE_PRICES: dict[str, float] = {
    "AAPL": 198.50,
    "GOOG": 185.20,
    "MSFT": 425.30,
    "AMZN": 215.80,
    "TSLA": 175.40,
}


async def fetch_stock(symbol: str) -> dict[str, Any]:
    """Simulate fetching stock data from an external API.
    Uses asyncio.sleep to mimic network I/O.

    C# equivalent: async Task<Dictionary<string, object>> FetchStockAsync(string symbol)
    """
    await asyncio.sleep(0.1)  # simulate network latency

    symbol_upper = symbol.upper()
    if symbol_upper not in FAKE_PRICES:
        raise ValueError(f"Unknown symbol: {symbol_upper}")

    base_price = FAKE_PRICES[symbol_upper]
    change = round(random.uniform(-5.0, 5.0), 2)
    new_price = round(base_price + change, 2)
    change_pct = f"{change / base_price * 100:+.2f}%"

    return {
        "symbol": symbol_upper,
        "price": new_price,
        "change": change,
        "change_percent": change_pct,
        "timestamp": datetime.now(UTC).isoformat(),
    }


@app.get("/stock/{symbol}")
async def get_stock(symbol: str) -> StockPrice:
    """GET /stock/{symbol} — returns current price for a stock.

    C# equivalent: [HttpGet("{symbol}")]
    """
    try:
        data = await fetch_stock(symbol)
        return StockPrice(**data)
    except ValueError:
        raise HTTPException(status_code=404, detail=f"Symbol '{symbol}' not found")


@app.get("/stocks")
async def get_stocks(symbols: Annotated[list[str], Query()]) -> list[StockPrice]:
    """GET /stocks?symbols=AAPL&symbols=GOOG&symbols=MSFT
    Fetches multiple stocks concurrently using asyncio.gather.

    C# equivalent: await Task.WhenAll(tasks)
    """
    tasks = [fetch_stock(sym) for sym in symbols]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    stocks: list[StockPrice] = []
    for result in results:
        if isinstance(result, dict):
            stocks.append(StockPrice(**result))
        elif isinstance(result, BaseException):
            raise HTTPException(status_code=404, detail=str(result))
    return stocks


@app.get("/")
async def root() -> dict[str, Any]:
    return {
        "message": "Stock Price Lookup API",
        "endpoints": {
            "/stock/{symbol}": "Get a single stock price",
            "/stocks?symbols=...": "Get multiple stock prices concurrently",
        },
    }


if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
