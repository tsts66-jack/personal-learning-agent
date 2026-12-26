import re
from pydantic import BaseModel


class CitationCheck(BaseModel):
    valid: bool
    cited_ids: list[int]
    unknown_ids: list[int]
    message: str


def verify_citations(answer: str, allowed_ids: list[int]) -> CitationCheck:
    cited_ids = [
        int(value)
        for value in re.findall(r"\[(\d+)\]", answer)
    ]

    cited_ids = sorted(set(cited_ids))
    allowed = set(allowed_ids)
    unknown_ids = [
        memory_id
        for memory_id in cited_ids
        if memory_id not in allowed
    ]

    if not cited_ids:
        return CitationCheck(
            valid=False,
            cited_ids=[],
            unknown_ids=[],
            message="回答没有引用证据编号"
        )

    if unknown_ids:
        return CitationCheck(
            valid=False,
            cited_ids=cited_ids,
            unknown_ids=unknown_ids,
            message=f"引用了本次未提供的证据：{unknown_ids}"
        )

    return CitationCheck(
        valid=True,
        cited_ids=cited_ids,
        unknown_ids=[],
        message="引用编号均来自本次证据"
    )