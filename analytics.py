import math
import sqlite3
from pathlib import Path
from typing import Optional, Tuple

import pandas as pd


def load_queries():
    query_file = Path(__file__).with_name("queries.sql")
    blocks = query_file.read_text(encoding="utf-8").split("-- name: ")[1:]
    return {
        block.split("\n", 1)[0].strip(): block.split("\n", 1)[1]
        for block in blocks
    }


def run_queries(connection, industry: Optional[str] = None):
    params = (industry, industry)
    return {
        name: pd.read_sql_query(sql, connection, params=params)
        for name, sql in load_queries().items()
    }


def _validate_counts(x1: int, n1: int, x2: int, n2: int) -> None:
    if n1 < 0 or n2 < 0 or x1 < 0 or x2 < 0 or x1 > n1 or x2 > n2:
        raise ValueError("Counts must satisfy 0 <= successes <= observations.")


def p_value(x1: int, n1: int, x2: int, n2: int) -> Optional[float]:
    """Return a two-sided, pooled two-proportion z-test p-value."""
    _validate_counts(x1, n1, x2, n2)
    if n1 == 0 or n2 == 0:
        return None

    pooled = (x1 + x2) / (n1 + n2)
    variance = pooled * (1 - pooled)
    if variance == 0:
        return None

    standard_error = math.sqrt(variance * (1 / n1 + 1 / n2))
    z_score = (x2 / n2 - x1 / n1) / standard_error
    return math.erfc(abs(z_score) / math.sqrt(2))


def proportion_difference_ci(
    x1: int, n1: int, x2: int, n2: int
) -> Optional[Tuple[float, float]]:
    """Return Newcombe's approximate 95% CI for rate B minus rate A."""
    _validate_counts(x1, n1, x2, n2)
    if n1 == 0 or n2 == 0:
        return None

    z_score = 1.96

    def wilson_interval(successes: int, observations: int) -> Tuple[float, float]:
        rate = successes / observations
        z_squared = z_score * z_score
        denominator = 1 + z_squared / observations
        center = (rate + z_squared / (2 * observations)) / denominator
        margin = (
            z_score
            * math.sqrt(
                rate * (1 - rate) / observations
                + z_squared / (4 * observations * observations)
            )
            / denominator
        )
        return center - margin, center + margin

    rate_a = x1 / n1
    rate_b = x2 / n2
    lower_a, upper_a = wilson_interval(x1, n1)
    lower_b, upper_b = wilson_interval(x2, n2)
    difference = rate_b - rate_a
    lower = difference - math.sqrt(
        (rate_b - lower_b) ** 2 + (upper_a - rate_a) ** 2
    )
    upper = difference + math.sqrt(
        (upper_b - rate_b) ** 2 + (rate_a - lower_a) ** 2
    )
    return max(-1.0, lower), min(1.0, upper)


def biggest_funnel_drop(funnel: pd.DataFrame) -> Optional[Tuple[str, str, float]]:
    biggest = None
    for index in range(1, len(funnel)):
        previous_users = funnel.iloc[index - 1]["users"]
        if previous_users <= 0:
            continue
        drop_rate = (previous_users - funnel.iloc[index]["users"]) / previous_users
        if biggest is None or drop_rate > biggest[2]:
            biggest = (
                funnel.iloc[index - 1]["stage"],
                funnel.iloc[index]["stage"],
                drop_rate,
            )
    return biggest


def target_segment(segments: pd.DataFrame):
    if segments.empty:
        return None

    total_businesses = segments["businesses"].sum()
    if total_businesses <= 0:
        return None
    total_approved = segments["approved"].sum()
    overall_approval = total_approved / total_businesses

    candidates = segments[
        segments["approved"] / segments["businesses"] >= overall_approval
    ]
    if candidates.empty:
        return None

    target = candidates.sort_values(
        ["avg_spend", "approval_pct"], ascending=[False, False]
    ).iloc[0]
    return target, overall_approval
