import pytest

from evidence_verification import verify_citations


def test_valid_citations():
    result = verify_citations(
        "Redis 支持缓存 [1]，RAG 先检索 [2]。",
        [1, 2]
    )

    assert result.valid is True
    assert result.cited_ids == [1, 2]
    assert result.unknown_ids == []


def test_unknown_citation():
    result = verify_citations(
        "Redis 支持缓存 [99]。",
        [1, 2]
    )

    assert result.valid is False
    assert result.unknown_ids == [99]


def test_no_citation():
    result = verify_citations(
        "Redis 可以缓存数据。",
        [1, 2]
    )

    assert result.valid is False
    assert result.cited_ids == []


def test_duplicate_citations():
    result = verify_citations(
        "缓存 [1]，过期机制 [1]，检索 [2]。",
        [1, 2]
    )

    assert result.valid is True
    assert result.cited_ids == [1, 2]


def test_mixed_citations():
    result = verify_citations(
        "有效证据 [1]，未知证据 [99]。",
        [1, 2]
    )

    assert result.valid is False
    assert result.unknown_ids == [99]


@pytest.mark.parametrize(
    "answer",
    ["", "没有引用", "证据 [abc]"]
)
def test_missing_numeric_citations(answer):
    result = verify_citations(answer, [1])

    assert result.valid is False
    assert result.cited_ids == []