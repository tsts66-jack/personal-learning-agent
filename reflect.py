# REFLECT：检查回答是否和检索结果一致
def reflect_on_answer(found_items, answer_text):
    if not found_items:
        if "没有相关内容" in answer_text or "暂时不能" in answer_text:
            return "REFLECT 通过：无检索来源，已明确不硬答"
        return "REFLECT 不通过：没有检索来源，却给出了确定性回答"

    if "根据本地资料" in answer_text:
        return "REFLECT 通过：回答基于本地检索资料"

    return "REFLECT 不通过：有检索来源，但回答没有标明依据"