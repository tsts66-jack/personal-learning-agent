import pytest

from retrieval_metrics import recall_at_k, mrr_at_k


def test_recall_at_k():
    assert recall_at_k([3, 1, 5], {1, 2}, 3) == 0.5


def test_mrr_at_k():
    assert mrr_at_k([3, 1, 5], {1, 2}, 3) == 0.5


def test_no_hit():
    assert recall_at_k([3, 4], {1, 2}, 2) == 0
    assert mrr_at_k([3, 4], {1, 2}, 2) == 0


def test_first_hit():
    assert mrr_at_k([1, 3], {1, 2}, 2) == 1


@pytest.mark.parametrize("metric", [recall_at_k, mrr_at_k])
def test_invalid_k(metric):
    with pytest.raises(ValueError):
        metric([1], {1}, 0)


@pytest.mark.parametrize("metric", [recall_at_k, mrr_at_k])
def test_empty_relevant(metric):
    with pytest.raises(ValueError):
        metric([1], set(), 1)