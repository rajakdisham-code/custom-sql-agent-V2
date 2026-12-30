import pytest

from app.tools import sql_tools
from app.tools.sql_tools import execute_sql, get_schema, list_tables

WRITES = [
    "DELETE FROM orders",
    "WITH x AS (SELECT 1) DELETE FROM orders",
    "WITH x AS (SELECT 1) DELETE\nFROM orders",
    "WITH x AS (SELECT 1) DELETE\tFROM orders RETURNING *",
    "WITH x AS (SELECT 1) DELETE/**/FROM orders",
    "WITH x AS (SELECT 1) UPDATE\norders SET quantity = 0",
    "WITH x AS (SELECT 1) REPLACE\nINTO orders (id) VALUES (1)",
    "SELECT 1; DROP TABLE orders",
]


def order_count():
    return execute_sql("SELECT COUNT(*) AS n FROM orders")[0]["n"]


def test_schema_includes_foreign_keys():
    assert set(list_tables()) == {"customers", "orders", "products"}
    assert "customers.['id']" in get_schema("orders")


@pytest.mark.parametrize("query", WRITES)
def test_layer_1_rejects_writes(query):
    with pytest.raises(ValueError):
        execute_sql(query)

    assert order_count() == 5


@pytest.mark.parametrize("query", WRITES)
def test_layer_2_rejects_writes_without_layer_1(query, monkeypatch):
    with monkeypatch.context() as patch:
        patch.setattr(sql_tools, "validate_sql", lambda q: q)

        with pytest.raises(Exception):
            execute_sql(query)

    assert order_count() == 5


def test_keywords_inside_strings_are_allowed():
    query = "SELECT * FROM orders WHERE order_date = 'last update '"

    assert execute_sql(query) == []


def test_replace_function_is_allowed():
    rows = execute_sql("SELECT replace('abc', 'a', 'x') AS v")

    assert rows == [{"v": "xbc"}]


def test_duplicate_column_names_are_kept():
    rows = execute_sql(
        "SELECT c.name, p.name FROM customers c "
        "JOIN orders o ON o.customer_id = c.id "
        "JOIN products p ON p.id = o.product_id ORDER BY o.id LIMIT 1"
    )

    assert rows == [{"name": "Rahul Sharma", "name_2": "Laptop"}]


def test_runaway_query_times_out(monkeypatch):
    monkeypatch.setattr(sql_tools, "TIMEOUT_SECONDS", 0.2)

    with pytest.raises(Exception, match="interrupted"):
        execute_sql(
            "WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i + 1 FROM n) "
            "SELECT COUNT(*) FROM n"
        )
