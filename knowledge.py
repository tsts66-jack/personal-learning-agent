from memory_store import MemoryStore
from retrieval import HybridRetriever


def search_knowledge(question, store=None, top_k=6):
    """Compatibility helper backed by persistent, evidence-carrying memories."""
    store = store or MemoryStore()
    return [item.model_dump(mode="json") for item in HybridRetriever(store).search(question, top_k=top_k)]


def seed_sample_knowledge(store=None):
    """Explicitly seed a few examples for a fresh demo database."""
    from models import MemoryInput

    store = store or MemoryStore()
    samples = [
        ("RAG", "检索增强生成先从本地知识中取回证据，再基于证据组织答案。"),
        ("向量数据库", "向量数据库保存文本嵌入并按语义相似度召回内容。"),
        ("MySQL 行锁", "行锁限制并发事务对当前记录的更新，降低写冲突。"),
    ]
    added = []
    for title, content in samples:
        if not any(item.title == title for item in store.list_memories()):
            added.append(store.add_memory(MemoryInput(title=title, content=content, source_text=content), "seed"))
    return added
