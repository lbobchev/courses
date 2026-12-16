"""ETL Pipeline — complete solution."""

from collections.abc import Callable, Iterator
from functools import wraps
from pathlib import Path
from time import perf_counter
from typing import Any


def timer[**P, R](func: Callable[P, R]) -> Callable[P, R]:
    """Decorator that prints execution time of the wrapped function."""
    @wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        start = perf_counter()
        result = func(*args, **kwargs)
        elapsed = perf_counter() - start
        print(f"{func.__name__} took {elapsed:.4f}s")
        return result
    return wrapper


def retry(max_attempts: int = 3) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Decorator that retries a function on failure."""
    def decorator[**P, R](func: Callable[P, R]) -> Callable[P, R]:
        @wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            last_exc: Exception | None = None
            for attempt in range(1, max_attempts + 1):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exc = e
                    print(f"Attempt {attempt}/{max_attempts} failed: {e}")
            msg = f"All {max_attempts} attempts failed"
            raise RuntimeError(msg) from last_exc
        return wrapper
    return decorator


def read_rows(path: str) -> Iterator[list[str]]:
    """Read CSV rows lazily, one line at a time."""
    with open(path, encoding="utf-8") as f:
        next(f)  # skip header
        for line in f:
            stripped = line.strip()
            if stripped:
                yield [cell.strip() for cell in stripped.split(",")]


@timer
def parse_rows(rows: Iterator[list[str]]) -> Iterator[list[float]]:
    """Parse string rows into float rows."""
    for row in rows:
        yield [float(c) for c in row]


def filter_valid(rows: Iterator[list[float]]) -> Iterator[list[float]]:
    """Filter out rows with negative or zero values."""
    for row in rows:
        if all(v > 0 for v in row):
            yield row


def transform_rows(rows: Iterator[list[float]], factor: float = 1.1) -> Iterator[list[float]]:
    """Multiply each value by a factor."""
    return ([v * factor for v in row] for row in rows)


def write_rows(rows: Iterator[list[float]], path: str) -> None:
    """Write transformed rows to a CSV file."""
    with open(path, "w", encoding="utf-8") as f:
        f.write("price,quantity,discount\n")
        for row in rows:
            f.write(",".join(f"{v:.2f}" for v in row) + "\n")


@timer
def run_pipeline(input_path: str, output_path: str) -> None:
    """Run the full ETL pipeline."""
    pipeline = transform_rows(
        filter_valid(
            parse_rows(
                read_rows(input_path)
            )
        ),
        factor=1.1,
    )
    write_rows(pipeline, output_path)
    print(f"Output written to {output_path}")


if __name__ == "__main__":
    data_dir = Path(__file__).parent
    run_pipeline(
        str(data_dir / "sales.csv"),
        str(data_dir / "output.csv"),
    )
