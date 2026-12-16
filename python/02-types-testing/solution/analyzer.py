"""CSV Stats Analyzer — complete solution with types, Protocol, and dataclass."""

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


class StatsProvider(Protocol):
    """Protocol: any type with a `compute` method satisfies this.
    C# equivalent: interface IStatsProvider { Dictionary<string, double> Compute(List<double> values); }
    """

    def compute(self, values: list[float]) -> dict[str, float]: ...


@dataclass(frozen=True, slots=True)
class StatsResult:
    """Python @dataclass → auto __init__, __repr__, __eq__.
    C# equivalent: record StatsResult(double Total, double Avg, double Min, double Max);
    """
    total: float
    avg: float
    min_val: float
    max_val: float


def read_csv(path: str) -> tuple[list[str], list[list[str]]]:
    """Read a CSV file and return (headers, rows)."""
    with open(path, encoding="utf-8") as f:
        lines = f.readlines()

    headers = [h.strip() for h in lines[0].split(",")]
    rows = [
        [cell.strip() for cell in line.strip().split(",")]
        for line in lines[1:]
        if line.strip()
    ]
    return headers, rows


def parse_float_column(rows: list[list[str]], col_idx: int) -> list[float]:
    """Extract a column and parse as float."""
    return [float(r[col_idx]) for r in rows]


def parse_int_column(rows: list[list[str]], col_idx: int) -> list[int]:
    """Extract a column and parse as int."""
    return [int(r[col_idx]) for r in rows]


def compute_stats(values: list[float]) -> dict[str, float]:
    """Return {total, avg, min, max} for a list of numbers."""
    if not values:
        return {"total": 0.0, "avg": 0.0, "min": 0.0, "max": 0.0}
    return {
        "total": sum(values),
        "avg": sum(values) / len(values),
        "min": min(values),
        "max": max(values),
    }


def compute_stats_dataclass(values: list[float]) -> StatsResult:
    """Same as compute_stats but returns a typed dataclass instead of dict."""
    if not values:
        return StatsResult(0.0, 0.0, 0.0, 0.0)
    return StatsResult(
        total=sum(values),
        avg=sum(values) / len(values),
        min_val=min(values),
        max_val=max(values),
    )


def main() -> None:
    """Entry point."""
    csv_path = Path(__file__).parent / "sales.csv"
    headers, rows = read_csv(str(csv_path))

    prices = parse_float_column(rows, 3)
    quantities = parse_int_column(rows, 4)

    price_stats = compute_stats(prices)
    qty_stats = compute_stats([float(q) for q in quantities])

    print(f"{'Stat':<10} {'Price':>10} {'Quantity':>10}")
    print("-" * 32)
    for stat in ("total", "avg", "min", "max"):
        p = price_stats[stat]
        q = qty_stats[stat]
        if stat in ("total", "min", "max"):
            print(f"{stat:<10} {p:>10.2f} {q:>10.0f}")
        else:
            print(f"{stat:<10} {p:>10.2f} {q:>10.2f}")


if __name__ == "__main__":
    main()
