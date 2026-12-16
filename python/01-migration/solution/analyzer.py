"""CSV Sales Analyzer — complete solution."""

from pathlib import Path


def read_csv(path: str) -> tuple[list[str], list[list[str]]]:
    """Read a CSV file and return (headers, rows)."""
    with open(path, encoding="utf-8") as f:
        lines = f.readlines()

    headers = [h.strip() for h in lines[0].split(",")]
    rows = []
    for line in lines[1:]:
        stripped = line.strip()
        if stripped:
            rows.append([cell.strip() for cell in stripped.split(",")])
    return headers, rows


def parse_float_column(rows: list[list[str]], col_idx: int) -> list[float]:
    """Extract a column and parse as float."""
    return [float(r[col_idx]) for r in rows]


def parse_int_column(rows: list[list[str]], col_idx: int) -> list[int]:
    """Extract a column and parse as int."""
    return [int(r[col_idx]) for r in rows]


def compute_stats(values: list[int | float]) -> dict[str, float]:
    """Return {total, avg, min, max} for a list of numbers."""
    return {
        "total": sum(values),
        "avg": sum(values) / len(values),
        "min": min(values),
        "max": max(values),
    }


def main() -> None:
    """Main entry point — C# equivalent of static void Main()."""
    csv_path = Path(__file__).parent / "sales.csv"
    headers, rows = read_csv(str(csv_path))

    prices = parse_float_column(rows, 3)
    quantities = parse_int_column(rows, 4)

    price_stats = compute_stats(prices)
    qty_stats = compute_stats(quantities)

    print(f"{'Stat':<10} {'Price':>10} {'Quantity':>10}")
    print("-" * 32)
    for stat in ("total", "avg", "min", "max"):
        p = price_stats[stat]
        q = qty_stats[stat]
        if stat == "total":
            print(f"{stat:<10} {p:>10.2f} {q:>10d}")
        elif stat == "avg":
            print(f"{stat:<10} {p:>10.2f} {q:>10.2f}")
        else:
            print(f"{stat:<10} {p:>10.2f} {q:>10d}")


if __name__ == "__main__":
    main()
