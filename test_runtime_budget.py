import pytest
from pydantic import ValidationError

from runtime_budget import (
    RuntimeBudget,
    check_retrieval_budget
)


def test_default_budget():
    budget = RuntimeBudget()

    assert budget.max_retrieval_calls == 2
    assert budget.max_graph_depth == 2
    assert budget.max_results == 8
    assert budget.max_output_chars == 1000
    assert budget.max_context_tokens == 1500


@pytest.mark.parametrize(
    "calls, expected",
    [
        (0, True),
        (1, True),
        (2, False),
        (3, False)
    ]
)
def test_retrieval_budget(calls, expected):
    budget = RuntimeBudget(max_retrieval_calls=2)

    assert check_retrieval_budget(budget, calls) == expected


def test_invalid_graph_depth():
    with pytest.raises(ValidationError):
        RuntimeBudget(max_graph_depth=-1)


def test_invalid_result_limit():
    with pytest.raises(ValidationError):
        RuntimeBudget(max_results=0)


def test_invalid_context_budget():
    with pytest.raises(ValidationError):
        RuntimeBudget(max_context_tokens=0)


def test_invalid_output_budget():
    with pytest.raises(ValidationError):
        RuntimeBudget(max_output_chars=99)