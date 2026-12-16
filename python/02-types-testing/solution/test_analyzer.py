"""Tests for the CSV analyzer — complete with parametrize and fixtures."""

from pathlib import Path

import pytest
from analyzer import (
    StatsResult,
    compute_stats,
    compute_stats_dataclass,
    parse_float_column,
    parse_int_column,
    read_csv,
)


@pytest.mark.parametrize(
    "values, expected_total, expected_avg, expected_min, expected_max",
    [
        ([1.0, 2.0, 3.0], 6.0, 2.0, 1.0, 3.0),
        ([5.0], 5.0, 5.0, 5.0, 5.0),
        ([0.0, 0.0, 0.0], 0.0, 0.0, 0.0, 0.0),
        ([1.5, 2.5, 3.0], 7.0, 7.0 / 3, 1.5, 3.0),
    ],
)
def test_compute_stats(
    values: list[float],
    expected_total: float,
    expected_avg: float,
    expected_min: float,
    expected_max: float,
) -> None:
    result = compute_stats(values)
    assert result["total"] == pytest.approx(expected_total)
    assert result["avg"] == pytest.approx(expected_avg)
    assert result["min"] == pytest.approx(expected_min)
    assert result["max"] == pytest.approx(expected_max)


def test_compute_stats_empty() -> None:
    """Edge case: empty list returns zeros (not a crash)."""
    result = compute_stats([])
    assert result == {"total": 0.0, "avg": 0.0, "min": 0.0, "max": 0.0}


@pytest.mark.parametrize(
    "values, expected",
    [
        ([1.0, 2.0, 3.0], StatsResult(6.0, 2.0, 1.0, 3.0)),
        ([5.0], StatsResult(5.0, 5.0, 5.0, 5.0)),
    ],
)
def test_compute_stats_dataclass(values: list[float], expected: StatsResult) -> None:
    result = compute_stats_dataclass(values)
    assert result == expected


@pytest.fixture
def sample_rows() -> list[list[str]]:
    """Fixture: provides sample CSV rows for tests.
    C# equivalent: [SetUp] or IClassFixture<SampleData>
    """
    return [
        ["2024-01-15", "Widget A", "Gadgets", "12.99", "10"],
        ["2024-01-16", "Gadget B", "Gadgets", "24.50", "5"],
        ["2024-01-17", "Doohickey C", "Widgets", "7.25", "20"],
    ]


def test_parse_float_column(sample_rows: list[list[str]]) -> None:
    prices = parse_float_column(sample_rows, 3)
    assert prices == pytest.approx([12.99, 24.50, 7.25])


def test_parse_float_column_out_of_range(sample_rows: list[list[str]]) -> None:
    with pytest.raises(IndexError):
        parse_float_column(sample_rows, 99)


def test_read_csv_integration() -> None:
    """Integration test: read the real sales.csv and verify known values."""
    csv_path = Path(__file__).parent.parent / "project" / "sales.csv"
    headers, rows = read_csv(str(csv_path))

    assert headers == ["date", "product", "category", "price", "quantity"]
    assert len(rows) == 20  # 20 data rows in sales.csv

    prices = parse_float_column(rows, 3)
    quantities = parse_int_column(rows, 4)

    assert sum(prices) == pytest.approx(636.91)
    assert sum(quantities) == 232


def test_stats_result_dataclass_equality() -> None:
    r1 = StatsResult(10.0, 2.0, 1.0, 5.0)
    r2 = StatsResult(10.0, 2.0, 1.0, 5.0)
    assert r1 == r2  # auto-generated __eq__
    assert repr(r1) == repr(r2)  # auto-generated __repr__
