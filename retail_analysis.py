import json
import os
import shutil
import sqlite3
import tempfile
import zipfile
from pathlib import Path
from pathlib import PurePosixPath
from typing import Dict, Tuple
from urllib.request import Request, urlopen

import pandas as pd


UCI_DOWNLOAD_URL = (
    "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"
)
WORKBOOK_FILENAME = "online_retail_II.xlsx"
EXPECTED_COLUMNS = [
    "Invoice",
    "StockCode",
    "Description",
    "Quantity",
    "InvoiceDate",
    "Price",
    "Customer ID",
    "Country",
]

COLUMN_NAMES = {
    "Invoice": "invoice",
    "StockCode": "stock_code",
    "Description": "description",
    "Quantity": "quantity",
    "InvoiceDate": "invoice_date",
    "Price": "price",
    "Customer ID": "customer_id",
    "Country": "country",
}


def download_workbook(destination: Path) -> Path:
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(dir=destination.parent) as temporary_dir:
        temporary_path = Path(temporary_dir)
        archive_path = temporary_path / "uci_dataset.zip"
        workbook_path = temporary_path / WORKBOOK_FILENAME
        request = Request(
            UCI_DOWNLOAD_URL,
            headers={"User-Agent": "SpendSmart dashboard"},
        )

        with urlopen(request, timeout=120) as response:
            with archive_path.open("wb") as archive_file:
                shutil.copyfileobj(response, archive_file)

        try:
            with zipfile.ZipFile(archive_path) as archive:
                workbook_members = [
                    member
                    for member in archive.infolist()
                    if PurePosixPath(member.filename).name.casefold()
                    == WORKBOOK_FILENAME.casefold()
                ]
                if len(workbook_members) != 1:
                    raise ValueError(
                        f"Expected one {WORKBOOK_FILENAME} in the UCI archive."
                    )

                with archive.open(workbook_members[0]) as source:
                    with workbook_path.open("wb") as destination_file:
                        shutil.copyfileobj(source, destination_file)
        except zipfile.BadZipFile as error:
            raise ValueError("The UCI download was not a valid ZIP archive.") from error

        if not zipfile.is_zipfile(workbook_path):
            raise ValueError("The downloaded file is not a valid Excel workbook.")

        os.replace(workbook_path, destination)

    return destination


def read_workbook(path: Path) -> pd.DataFrame:
    sheets = pd.read_excel(path, sheet_name=None, engine="openpyxl")
    frames = []
    for sheet_name, frame in sheets.items():
        print(f"Sheet {sheet_name!r} columns: {frame.columns.tolist()}")
        if frame.columns.tolist() != EXPECTED_COLUMNS:
            raise ValueError(f"Unexpected columns in sheet {sheet_name!r}.")
        frames.append(frame)
    if not frames:
        raise ValueError("The workbook contains no sheets.")
    return pd.concat(frames, ignore_index=True)


def clean_transactions(
    transactions: pd.DataFrame,
) -> Tuple[pd.DataFrame, Dict[str, int]]:
    data = transactions.copy()
    removed = {}

    before = len(data)
    data = data[data["Customer ID"].notna()].copy()
    removed["Missing customer ID"] = before - len(data)

    before = len(data)
    cancelled = data["Invoice"].astype("string").str.startswith("C", na=False)
    data = data[~cancelled].copy()
    removed["Cancelled invoice"] = before - len(data)

    before = len(data)
    data = data[data["Quantity"] > 0].copy()
    removed["Zero or negative quantity"] = before - len(data)

    before = len(data)
    data = data[data["Price"] > 0].copy()
    removed["Zero or negative price"] = before - len(data)

    before = len(data)
    data = data.drop_duplicates().copy()
    removed["Exact duplicate"] = before - len(data)

    data = data.rename(columns=COLUMN_NAMES)
    data["customer_id"] = data["customer_id"].astype("int64")
    data["invoice_date"] = pd.to_datetime(data["invoice_date"])
    return data, removed


def load_transactions(workbook_path: Path, database_path: Path) -> Dict[str, int]:
    workbook_path = workbook_path.resolve()
    file_stat = workbook_path.stat()
    with sqlite3.connect(database_path) as connection:
        table_exists = connection.execute(
            """
            SELECT 1 FROM sqlite_master
            WHERE type = 'table' AND name = 'retail_import_info'
            """
        ).fetchone()
        if table_exists:
            cached = connection.execute(
                """
                SELECT file_size, modified_ns, cleaning_counts
                FROM retail_import_info
                WHERE source_path = ?
                """,
                (str(workbook_path),),
            ).fetchone()
            if (
                cached
                and cached[0] == file_stat.st_size
                and cached[1] == file_stat.st_mtime_ns
            ):
                return json.loads(cached[2])

        transactions = read_workbook(workbook_path)
        cleaned, removed = clean_transactions(transactions)
        removed["Rows loaded"] = len(cleaned)
        cleaned.to_sql(
            "retail_transactions", connection, if_exists="replace", index=False
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS retail_import_info (
                source_path TEXT PRIMARY KEY,
                file_size INTEGER NOT NULL,
                modified_ns INTEGER NOT NULL,
                cleaning_counts TEXT NOT NULL
            )
            """
        )
        connection.execute(
            """
            INSERT OR REPLACE INTO retail_import_info
                (source_path, file_size, modified_ns, cleaning_counts)
            VALUES (?, ?, ?, ?)
            """,
            (
                str(workbook_path),
                file_stat.st_size,
                file_stat.st_mtime_ns,
                json.dumps(removed),
            ),
        )
    return removed


def run_retail_queries(connection):
    query_path = Path(__file__).with_name("retail_queries.sql")
    blocks = query_path.read_text(encoding="utf-8").split("-- name: ")[1:]
    queries = {
        block.split("\n", 1)[0].strip(): block.split("\n", 1)[1]
        for block in blocks
    }
    return {
        name: pd.read_sql_query(sql, connection)
        for name, sql in queries.items()
    }


if __name__ == "__main__":
    project_dir = Path(__file__).parent
    workbook = project_dir / "data" / "online_retail_II.xlsx"
    database = project_dir / "spendsmart.db"
    removal_counts = load_transactions(workbook, database)
    for step, count in removal_counts.items():
        print(f"{step}: {count}")
