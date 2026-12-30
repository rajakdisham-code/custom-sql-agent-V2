"""Read-only SQL tools.

Two independent layers protect the database:
1. validate_sql() checks the query text.
2. SQLite itself refuses writes: the file is opened read-only and an
   authorizer allows only read operations.
"""

import re
import sqlite3
import time

from sqlalchemy import inspect

from app.database.db import engine

MAX_ROWS = 100
TIMEOUT_SECONDS = 20.0

# String literals, quoted identifiers and comments.
_QUOTED_OR_COMMENT = re.compile(
    r"'(?:[^']|'')*'|\"(?:[^\"]|\"\")*\"|`[^`]*`|\[[^\]]*\]"
    r"|--[^\n]*|/\*.*?(?:\*/|\Z)",
    re.DOTALL,
)

_FORBIDDEN = re.compile(
    r"\b(insert|update|delete|drop|alter|create|truncate|attach|detach"
    r"|pragma|vacuum|reindex)\b|\breplace\s+into\b",
    re.IGNORECASE,
)

_ALLOWED_ACTIONS = {
    sqlite3.SQLITE_SELECT,
    sqlite3.SQLITE_READ,
    sqlite3.SQLITE_FUNCTION,
    getattr(sqlite3, "SQLITE_RECURSIVE", 33),
}


def list_tables() -> list[str]:
    """List all tables in the database."""
    return inspect(engine).get_table_names()


def get_schema(table_name: str) -> str:
    """Get columns and foreign keys for a table."""
    inspector = inspect(engine)

    if table_name not in inspector.get_table_names():
        return f"Table '{table_name}' does not exist."

    lines = [f"Table: {table_name}"]
    lines += [
        f"{column['name']} ({column['type']})"
        for column in inspector.get_columns(table_name)
    ]

    foreign_keys = inspector.get_foreign_keys(table_name)

    if foreign_keys:
        lines.append("Foreign Keys:")
        lines += [
            f"{fk['constrained_columns']} -> "
            f"{fk['referred_table']}.{fk['referred_columns']}"
            for fk in foreign_keys
        ]

    return "\n".join(lines)


def validate_sql(query: str) -> str:
    """Layer 1: allow a single SELECT or WITH statement."""
    query = query.strip()
    code = _QUOTED_OR_COMMENT.sub(" ", query).strip().rstrip(";").strip()

    if not re.match(r"(select|with)\b", code, re.IGNORECASE):
        raise ValueError("Only SELECT and WITH queries are allowed.")

    if ";" in code:
        raise ValueError("Only one SQL statement is allowed.")

    forbidden = _FORBIDDEN.search(code)

    if forbidden:
        raise ValueError(
            f"Forbidden SQL operation detected: {forbidden.group(0)}"
        )

    return query


def _authorize(action, *_):
    """Layer 2: SQLite calls this for every operation in a statement."""
    if action in _ALLOWED_ACTIONS:
        return sqlite3.SQLITE_OK

    return sqlite3.SQLITE_DENY


def _unique(names):
    """Keep both columns when two share a name, e.g. name and name_2."""
    result = []

    for name in names:
        candidate, number = name, 2

        while candidate in result:
            candidate, number = f"{name}_{number}", number + 1

        result.append(candidate)

    return result


def execute_sql(query: str) -> list[dict]:
    """Execute a validated query and return at most MAX_ROWS rows."""
    query = validate_sql(query)

    with engine.connect() as connection:
        raw = connection.connection.dbapi_connection
        deadline = time.monotonic() + TIMEOUT_SECONDS
        raw.set_authorizer(_authorize)
        raw.set_progress_handler(lambda: time.monotonic() > deadline, 10_000)

        result = connection.exec_driver_sql(query)
        columns = _unique(result.keys())
        rows = result.fetchmany(MAX_ROWS)

        return [dict(zip(columns, row)) for row in rows]
