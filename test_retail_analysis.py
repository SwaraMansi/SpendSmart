import io
import sqlite3
import zipfile

import pandas as pd

from retail_analysis import (
    clean_transactions,
    download_workbook,
    run_retail_queries,
)


def test_download_workbook_extracts_excel_file(tmp_path, monkeypatch):
    workbook_data = io.BytesIO()
    with zipfile.ZipFile(workbook_data, "w") as workbook:
        workbook.writestr("xl/workbook.xml", "<workbook />")

    archive_data = io.BytesIO()
    with zipfile.ZipFile(archive_data, "w") as archive:
        archive.writestr(
            "Online Retail II/online_retail_II.xlsx",
            workbook_data.getvalue(),
        )
    archive_bytes = archive_data.getvalue()

    def fake_urlopen(request, timeout):
        assert timeout == 120
        return io.BytesIO(archive_bytes)

    monkeypatch.setattr("retail_analysis.urlopen", fake_urlopen)
    destination = tmp_path / "data" / "online_retail_II.xlsx"

    result = download_workbook(destination)

    assert result == destination
    assert zipfile.is_zipfile(destination)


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
    assert results["monthly_revenue_by_year"]["revenue_gbp"].sum() == 18
    january_cohort = results["cohort_retention"].query("month_number == 0")
    assert january_cohort["retention_pct"].tolist() == [100.0, 100.0]
    connection.close()


def test_cohort_retention_includes_zero_repeat_purchase_months():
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
            ("1001", 1, 1, "2010-01-05", 1),
            ("1002", 1, 1, "2010-03-05", 1),
            ("1003", 1, 1, "2010-01-20", 2),
            ("1004", 1, 1, "2010-02-20", 2),
            ("1005", 1, 1, "2010-02-20", 3),
        ],
    )

    cohorts = run_retail_queries(connection)["cohort_retention"]
    february_cohort_march = cohorts[
        (cohorts["cohort_month"] == "2010-02-01")
        & (cohorts["month_number"] == 1)
    ].iloc[0]

    assert february_cohort_march["active_customers"] == 0
    assert february_cohort_march["cohort_customers"] == 1
    assert february_cohort_march["retention_pct"] == 0
    connection.close()
