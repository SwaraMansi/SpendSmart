import sqlite3

import pandas as pd

from retail_analysis import clean_transactions, run_retail_queries


def test_clean_transactions_removes_each_excluded_row_once():
    valid = {
        "Invoice": "10001",
        "StockCode": "A1",
        "Description": "Item",
        "Quantity": 2,
        "InvoiceDate": pd.Timestamp("2010-01-01"),
        "Price": 3.5,
        "Customer ID": 123,
        "Country": "United Kingdom",
    }
    rows = [
        valid.copy(),
        {**valid, "Customer ID": None},
        {**valid, "Invoice": "C10002"},
        {**valid, "Quantity": 0},
        {**valid, "Quantity": -1},
        {**valid, "Price": 0},
        {**valid, "Price": -1},
        valid.copy(),
    ]

    cleaned, removed = clean_transactions(pd.DataFrame(rows))

    assert len(cleaned) == 1
    assert cleaned.iloc[0]["customer_id"] == 123
    assert removed == {
        "Missing customer ID": 1,
        "Cancelled invoice": 1,
        "Zero or negative quantity": 2,
        "Zero or negative price": 2,
        "Exact duplicate": 1,
    }


def test_clean_transactions_detects_cancelled_invoice_prefix():
    row = {
        "Invoice": "C12345",
        "StockCode": "A1",
        "Description": "Item",
        "Quantity": 1,
        "InvoiceDate": pd.Timestamp("2010-01-01"),
        "Price": 1,
        "Customer ID": 5,
        "Country": "United Kingdom",
    }

    cleaned, removed = clean_transactions(pd.DataFrame([row]))

    assert cleaned.empty
    assert removed["Cancelled invoice"] == 1


def test_retail_sql_calculates_customer_metrics_and_revenue():
    connection = sqlite3.connect(":memory:")
    connection.execute(
        """
        CREATE TABLE retail_transactions (
            invoice TEXT,
            quantity INTEGER,
            price REAL,
            invoice_date TEXT,
            customer_id INTEGER
        )
        """
    )
    connection.executemany(
        "INSERT INTO retail_transactions VALUES (?, ?, ?, ?, ?)",
        [
            ("1001", 2, 1.5, "2010-01-01 10:00:00", 1),
            ("1001", 3, 2.0, "2010-01-02 10:00:00", 1),
            ("1002", 1, 5.0, "2010-02-01 10:00:00", 1),
            ("1003", 1, 4.0, "2010-02-02 10:00:00", 2),
        ],
    )

    results = run_retail_queries(connection)
    customer = results["customers"].set_index("customer_id").loc[1]

    assert customer["total_spend"] == 14
    assert customer["order_count"] == 2
    assert customer["last_purchase_date"] == "2010-02-01 10:00:00"
    assert results["segments"]["customers"].sum() == 2
    assert results["segments"]["revenue_share_pct"].sum() == 100
    assert results["monthly_revenue"]["revenue_gbp"].sum() == 18
    connection.close()
