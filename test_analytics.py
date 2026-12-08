import sqlite3

import pytest

from analytics import p_value, proportion_difference_ci, run_queries


@pytest.fixture
def connection():
    con = sqlite3.connect(":memory:")
    con.execute(
        """
        CREATE TABLE businesses (
            business_id INTEGER,
            industry TEXT,
            monthly_spend REAL,
            ab_group TEXT,
            visited INTEGER,
            started INTEGER,
            submitted INTEGER,
            approved INTEGER
        )
        """
    )
    con.executemany(
        "INSERT INTO businesses VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        [
            (1, "IT", 300, "A", 1, 1, 1, 1),
            (2, "IT", 200, "B", 1, 1, 0, 0),
            (3, "Retail", 100, "A", 1, 1, 1, 1),
            (4, "Retail", 50, "B", 1, 0, 0, 0),
        ],
    )
    yield con
    con.close()


def test_queries_return_expected_totals_and_filter(connection):
    results = run_queries(connection, "IT")

    assert results["segments"]["businesses"].sum() == 2
    assert results["funnel"]["users"].tolist() == [2, 2, 1, 1]
    assert results["ab_test"]["ab_group"].tolist() == ["A", "B"]
    assert results["ab_test"]["submit_pct"].tolist() == [100.0, 0.0]


def test_queries_handle_filter_with_no_matches(connection):
    results = run_queries(connection, "Unknown")

    assert results["segments"].empty
    assert results["ab_test"].empty
    assert results["funnel"]["users"].tolist() == [0, 0, 0, 0]


def test_p_value_is_one_for_equal_rates():
    assert p_value(5, 10, 10, 20) == pytest.approx(1.0)


def test_p_value_detects_large_rate_difference():
    assert p_value(5, 100, 30, 100) < 0.05


def test_p_value_handles_missing_or_zero_variance_samples():
    assert p_value(0, 0, 0, 10) is None
    assert p_value(10, 10, 20, 20) is None


def test_p_value_rejects_invalid_counts():
    with pytest.raises(ValueError):
        p_value(11, 10, 0, 10)


def test_proportion_difference_ci_contains_small_observed_difference():
    interval = proportion_difference_ci(50, 100, 60, 100)

    assert interval is not None
    assert interval[0] < 0
    assert interval[0] < 0.1 < interval[1]


def test_proportion_difference_ci_handles_zero_samples_and_boundary_rates():
    assert proportion_difference_ci(0, 0, 1, 10) is None

    interval = proportion_difference_ci(10, 10, 10, 10)

    assert interval is not None
    assert interval[0] < 0 < interval[1]
