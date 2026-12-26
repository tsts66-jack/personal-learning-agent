from memory_store import list_memories
from models import MemoryKind


def normalize(text):
    return " ".join(text.casefold().split())


def find_potential_conflicts(memory):
    if memory.kind not in (
        MemoryKind.CONCEPT,
        MemoryKind.CORRECTION
    ):
        return []

    conflicts = []

    for row in list_memories():
        memory_id, title, content, source, kind = row

        if kind not in ("concept", "correction"):
            continue

        same_title = normalize(title) == normalize(memory.title)
        different_content = (
            normalize(content) != normalize(memory.content)
        )

        if same_title and different_content:
            conflicts.append(row)

    return conflicts