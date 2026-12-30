"""The CSV loader, tested on a tiny zip file."""

import sqlite3
import zipfile

from app import dataset
from app.database.setup_db import setup_database


def test_loader_builds_tables_types_and_keys(tmp_path, monkeypatch):
    monkeypatch.setattr(dataset, "SKIP_FILES", ["skip.csv"])
    monkeypatch.setattr(
        dataset, "FOREIGN_KEYS", [("orders", "shop_id", "shops", "shop_id")]
    )

    archive = tmp_path / "data.zip"

    with zipfile.ZipFile(archive, "w") as zipped:
        zipped.writestr("olist_shops_dataset.csv", "\ufeffshop_id,zip\na,01037\n")
        zipped.writestr(
            "olist_orders_dataset.csv",
            'shop_id,price,qty,note\na,9.5,2,"two\nlines"\na,3,,\n',
        )
        zipped.writestr("skip.csv", "x\n1\n")

    database = tmp_path / "out.db"
    setup_database(archive, database)
    setup_database(archive, database)  # rebuilding must work

    connection = sqlite3.connect(database)

    def query(sql):
        return connection.execute(sql).fetchall()

    assert query("SELECT zip FROM shops") == [("01037",)]
    assert query("SELECT price, qty, note FROM orders") == [
        (9.5, 2, "two\nlines"),
        (3.0, None, None),
    ]
    assert query("PRAGMA foreign_key_list(orders)")[0][2] == "shops"
    assert query("SELECT COUNT(*) FROM sqlite_master WHERE name='skip'") == [(0,)]
    connection.close()
