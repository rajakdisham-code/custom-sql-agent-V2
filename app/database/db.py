import os
import sqlite3
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.pool import NullPool

DB_PATH = Path(
    os.getenv("SQL_AGENT_DB")
    or Path(__file__).resolve().parents[2] / "sql_agent.db"
).resolve()


def _connect_read_only():
    return sqlite3.connect(
        f"{DB_PATH.as_uri()}?mode=ro",
        uri=True,
        check_same_thread=False,
    )


# The agent only ever gets this engine, so it cannot write to the database.
engine = create_engine(
    "sqlite://",
    creator=_connect_read_only,
    poolclass=NullPool,
)
