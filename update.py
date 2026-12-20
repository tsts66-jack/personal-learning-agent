from memory_store import MemoryStore
from models import MemoryInput


def plan_memory_update(store: MemoryStore, item: MemoryInput):
    return store.plan_update(item)


def apply_memory_update(store: MemoryStore, item: MemoryInput, trace_id: str, *, approved: bool = False):
    return store.add_memory(item, trace_id, approve_correction=approved)


def plan_knowledge_update(found_items):
    if not found_items:
        return "UPDATE：发现知识缺口，已加入待学习清单，后续人工补充"

    return "UPDATE：当前问题已有知识覆盖，暂不需要新增"
