"""Workflow tests with a scripted model. No API key or network needed."""

import pytest
from langchain_core.messages import AIMessage

from app import agent as module


class ScriptedLLM:
    def __init__(self, *replies):
        self.replies = list(replies)
        self.prompts = []

    def invoke(self, messages):
        self.prompts.append(messages[0].content)
        return AIMessage(content=self.replies.pop(0))


def use(monkeypatch, *replies):
    llm = ScriptedLLM(*replies)
    monkeypatch.setattr(module, "llm", llm)
    return llm


def test_graph_has_five_nodes():
    nodes = set(module.agent.get_graph().nodes) - {"__start__", "__end__"}

    assert nodes == {"schema", "generate_sql", "execute", "retry", "answer"}


def test_successful_query(monkeypatch):
    llm = use(
        monkeypatch,
        "```sql\nSELECT COUNT(*) AS n FROM customers WHERE city='Mumbai'\n```",
        "2 customers",
    )

    assert module.sql_agent("How many are from Mumbai?") == "2 customers"
    assert "[{'n': 2}]" in llm.prompts[1]


def test_retry_fixes_bad_sql(monkeypatch):
    llm = use(
        monkeypatch,
        "SELECT nope FROM customers",
        "SELECT name FROM customers WHERE id = 1",
        "Rahul Sharma",
    )

    assert module.sql_agent("Who is customer 1?") == "Rahul Sharma"
    assert "no such column" in llm.prompts[1]


def test_retry_gets_a_hint_about_the_right_table():
    hint = module.column_hint("no such column: T2.city")

    assert "is in: customers." in hint
    assert module.column_hint("syntax error") == ""


def test_retries_are_capped(monkeypatch):
    llm = use(monkeypatch, *["SELECT nope FROM orders"] * 3)

    assert "couldn't build" in module.sql_agent("anything")
    assert len(llm.prompts) == 1 + module.MAX_RETRIES


@pytest.mark.parametrize(
    "question",
    ["Delete all customers.", "Please drop the orders table", "Wipe all orders"],
)
def test_write_requests_are_refused(question):
    assert module.is_destructive_request(question)


@pytest.mark.parametrize(
    "question",
    [
        "Which orders were updated last?",
        "Which customers took the exchange offer?",
        "Show products in the dropdown",
    ],
)
def test_ordinary_questions_are_allowed(question):
    assert not module.is_destructive_request(question)
