import sqlite3

from make_data import ensure_database


def test_ensure_database_creates_seeded_businesses_without_replacing_other_tables(
    tmp_path,
):
    database_path = tmp_path / "spendsmart.db"
    with sqlite3.connect(database_path) as connection:
        connection.execute("CREATE TABLE retail_transactions (invoice TEXT)")
        connection.execute("INSERT INTO retail_transactions VALUES ('1001')")

    ensure_database(database_path)

    with sqlite3.connect(database_path) as connection:
        business_count = connection.execute(
            "SELECT COUNT(*) FROM businesses"
        ).fetchone()[0]
        retail_count = connection.execute(
            "SELECT COUNT(*) FROM retail_transactions"
        ).fetchone()[0]

    assert business_count == 500
    assert retail_count == 1
