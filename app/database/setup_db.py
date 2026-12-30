"""Build the SQLite database from the CSV files in the dataset zip.

Run again whenever the data changes. The old database is replaced.
"""

import csv
import io
import os
import re
import sqlite3
import zipfile
from pathlib import Path, PurePosixPath

from app import dataset
from app.database.db import DB_PATH

PROJECT_DIR = Path(__file__).resolve().parents[2]

# No leading zeros, so codes such as postcode '01037' stay text.
_INTEGER = re.compile(r"-?(0|[1-9]\d{0,17})")
_REAL = re.compile(r"-?(0|[1-9]\d*)(\.\d+)?([eE][+-]?\d+)?")


def _quote(name):
    return '"' + name.replace('"', '""') + '"'


def _table_name(member):
    name = PurePosixPath(member).stem

    for part in dataset.REMOVE_FROM_NAMES:
        name = name.replace(part, "")

    return re.sub(r"\W+", "_", name).strip("_").lower()


def _read_csv(archive, member):
    with archive.open(member) as raw:
        text = io.TextIOWrapper(raw, encoding="utf-8-sig", newline="")
        yield from csv.reader(text)


def _column_types(rows, width):
    could_be_int = [True] * width
    could_be_real = [True] * width

    for row in rows:
        for i, value in enumerate(row[:width]):
            if not value:
                continue

            if could_be_int[i] and not _INTEGER.fullmatch(value):
                could_be_int[i] = False

            if could_be_real[i] and not _REAL.fullmatch(value):
                could_be_real[i] = False

    return [
        "INTEGER" if i else "REAL" if r else "TEXT"
        for i, r in zip(could_be_int, could_be_real)
    ]


def _load_table(connection, archive, member):
    table = _table_name(member)
    rows = _read_csv(archive, member)
    header = next(rows)
    types = _column_types(rows, len(header))

    columns = [f"{_quote(n)} {t}" for n, t in zip(header, types)]
    columns += [
        f"FOREIGN KEY ({_quote(column)}) "
        f"REFERENCES {_quote(other)} ({_quote(other_column)})"
        for name, column, other, other_column in dataset.FOREIGN_KEYS
        if name == table
    ]
    connection.execute(f"CREATE TABLE {_quote(table)} ({', '.join(columns)})")

    rows = _read_csv(archive, member)
    next(rows)
    marks = ", ".join("?" * len(header))
    connection.executemany(
        f"INSERT INTO {_quote(table)} VALUES ({marks})",
        ([value if value != "" else None for value in row] for row in rows if row),
    )

    count = connection.execute(f"SELECT COUNT(*) FROM {_quote(table)}").fetchone()[0]
    print(f"{table}: {count:,} rows ({', '.join(header)})")


def setup_database(archive_path=None, db_path=None):
    archive_path = Path(archive_path or PROJECT_DIR / dataset.ARCHIVE)
    db_path = Path(db_path or DB_PATH)
    temporary = db_path.with_suffix(".building")
    temporary.unlink(missing_ok=True)

    connection = sqlite3.connect(temporary)

    try:
        with zipfile.ZipFile(archive_path) as archive:
            members = [
                m for m in archive.namelist()
                if m.lower().endswith(".csv")
                and PurePosixPath(m).name not in dataset.SKIP_FILES
            ]

            if not members:
                raise ValueError(f"No CSV files found in {archive_path}")

            for member in members:
                _load_table(connection, archive, member)

        # Index both ends of every relationship so joins stay fast.
        keys = set()
        for table, column, other, other_column in dataset.FOREIGN_KEYS:
            keys |= {(table, column), (other, other_column)}

        for number, (table, column) in enumerate(sorted(keys)):
            connection.execute(
                f"CREATE INDEX idx_{number} ON {_quote(table)} ({_quote(column)})"
            )

        connection.commit()
    finally:
        connection.close()

    os.replace(temporary, db_path)


if __name__ == "__main__":
    setup_database()
    print(f"Database ready: {DB_PATH}")
