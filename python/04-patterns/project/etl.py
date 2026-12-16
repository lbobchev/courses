"""ETL Pipeline — TODO: implement all marked sections.

Build a streaming pipeline using generators and decorators.
"""

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from functools import wraps
from pathlib import Path
from typing import Any, TextIO


# TODO: Implement a @timer decorator that measures execution time
# TODO: Add @wraps(func) to preserve metadata
def timer(func: Callable) -> Callable:
    ...


# TODO: Implement a @retry(max_attempts=3) decorator
# On exception, retry up to max_attempts times, then re-raise
def retry(max_attempts: int = 3) -> Callable:
    ...


def read_rows(path: str) -> Iterator[list[str]]:
    """Read CSV rows lazily, one line at a time.

    TODO: Use a context manager and loop over the file line by line.
    Skip the header row, split each line by comma, strip whitespace.
    """
    ...


# TODO: Add @timer decorator once implemented
def parse_rows(rows: Iterator[list[str]]) -> Iterator[list[float]]:
    """Parse string rows into float rows.

    TODO: Generator that yields [float(c) for c in row]
    Use a generator expression or a loop.
    """
    ...


def filter_valid(rows: Iterator[list[float]]) -> Iterator[list[float]]:
    """Filter out rows with negative or zero values.

    TODO: Only yield rows where all values are > 0.
    """
    ...


def transform_rows(rows: Iterator[list[float]], factor: float = 1.1) -> Iterator[list[float]]:
    """Multiply each value by a factor.

    TODO: Generator expression or loop applying the factor.
    """
    ...


def write_rows(rows: Iterator[list[float]], path: str) -> None:
    """Write transformed rows to a CSV file.

    TODO: Open file with context manager, write each row as comma-separated.
    """
    ...


def run_pipeline(input_path: str, output_path: str) -> None:
    """Run the full ETL pipeline.

    TODO: Chain generators: read -> parse -> filter -> transform -> write
    """
    ...


if __name__ == "__main__":
    data_dir = Path(__file__).parent
    run_pipeline(str(data_dir / "sales.csv"), str(data_dir / "output.csv"))
