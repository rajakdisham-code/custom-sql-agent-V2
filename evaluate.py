"""Measure accuracy with the real model: python evaluate.py

Each question is compared with the result of a hand-written query.
The questions are in app/dataset.py.
"""

import math
import time

from app.agent import run_agent
from app.dataset import EVAL_CASES, HOLDOUT_CASES
from app.llm import get_llm
from app.tools.sql_tools import execute_sql


def same(a, b):
    """Equal, allowing decimals to be rounded to two places."""
    if isinstance(a, float) or isinstance(b, float):
        return (
            isinstance(a, (int, float))
            and isinstance(b, (int, float))
            and math.isclose(a, b, rel_tol=1e-9, abs_tol=0.005)
        )

    return a == b


def matches(expected, actual):
    """Same number of rows, and each expected row's values appear in one."""
    if len(expected) != len(actual):
        return False

    remaining = [list(row.values()) for row in actual]

    for row in expected:
        for candidate in remaining:
            if all(any(same(value, c) for c in candidate) for value in row.values()):
                remaining.remove(candidate)
                break
        else:
            return False

    return True


def evaluate(title, cases):
    print(f"\n=== {title} ({len(cases)} questions) ===")
    passed = 0

    for question, gold_sql in cases:
        start = time.perf_counter()
        sql = ""

        try:
            expected = execute_sql(gold_sql)
            state = run_agent(question)
            sql = state["sql"]
            ok = not state["error"] and matches(expected, state["rows"])
        except Exception as error:
            print(f"ERROR  {question}: {error}")
            continue

        passed += ok
        print(
            f"{'PASS' if ok else 'FAIL'}   {question} "
            f"({time.perf_counter() - start:.1f}s, retries: {state['attempts']})"
        )

        if not ok:
            # Show the query so a wrong answer (or a wrong gold query) is visible.
            print(f"       model SQL: {' '.join(sql.split())}")

    return passed


def main():
    get_llm()  # Stop early if the model is not configured.

    first = evaluate("Development questions", EVAL_CASES)
    held = evaluate("Held-out questions", HOLDOUT_CASES)

    print(f"\nDevelopment: {first}/{len(EVAL_CASES)}")
    print(f"Held-out:    {held}/{len(HOLDOUT_CASES)} "
          f"({100 * held / len(HOLDOUT_CASES):.0f}%)")


if __name__ == "__main__":
    main()
