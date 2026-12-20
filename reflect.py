import re


def verify_answer_citations(found_items, answer_text):
    if not found_items:
        return False
    valid_ids = {getattr(item, "id", item.get("id") if isinstance(item, dict) else None)
                 for item in found_items}
    cited_ids = set(re.findall(r"\[([0-9a-fA-F-]{36})\]", answer_text))
    return bool(cited_ids) and cited_ids.issubset(valid_ids)


def reflect_on_answer(found_items, answer_text):
    if not found_items:
        if any(word in answer_text for word in ("无法", "不能", "不猜测", "不知道")):
            return "REFLECT 通过：无检索来源，已明确不硬答"
        return "REFLECT 不通过：没有检索来源，却给出了确定性回答"

    if verify_answer_citations(found_items, answer_text):
        return "REFLECT 通过：回答基于本地检索资料"

    return "REFLECT 不通过：有检索来源，但回答没有标明依据"
