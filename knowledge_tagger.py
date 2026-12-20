from models import MemoryKind


def tag_question(question):
    """Rule fallback for four persistent-memory categories."""
    text = question.lower()
    if any(word in text for word in ("更正", "修正", "纠错", "勘误")):
        return [MemoryKind.CORRECTION.value]
    if any(word in text for word in ("拓展", "延伸", "联系到")):
        return [MemoryKind.EXTENSION.value]
    if any(word in text for word in ("为什么", "如何", "怎么", "疑问", "问题")) or "?" in text or "？" in text:
        return [MemoryKind.QUESTION.value]
    return [MemoryKind.CONCEPT.value]
