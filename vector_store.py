from pathlib import Path

import chromadb

from memory_store import list_memories


CHROMA_PATH = Path(__file__).with_name("chroma_data")
COLLECTION_NAME = "learning_memories"


def get_collection():
    client = chromadb.PersistentClient(
        path=str(CHROMA_PATH)
    )

    return client.get_or_create_collection(
        name=COLLECTION_NAME
    )


def sync_memories_to_chroma():
    collection = get_collection()
    memories = list_memories()

    if not memories:
        return 0

    collection.upsert(
        ids=[str(row[0]) for row in memories],
        documents=[
            f"{row[1]}\n{row[2]}"
            for row in memories
        ],
        metadatas=[
            {
                "title": row[1],
                "source": row[3],
                "kind": row[4]
            }
            for row in memories
        ]
    )

    return len(memories)


def vector_search(query, limit=5):
    collection = get_collection()

    if collection.count() == 0:
        return []

    results = collection.query(
        query_texts=[query],
        n_results=min(limit, collection.count())
    )

    matches = []

    ids = results["ids"][0]
    documents = results["documents"][0]
    metadatas = results["metadatas"][0]
    distances = results["distances"][0]

    for memory_id, document, metadata, distance in zip(
        ids,
        documents,
        metadatas,
        distances
    ):
        matches.append({
            "memory_id": int(memory_id),
            "document": document,
            "metadata": metadata,
            "distance": distance
        })

    return matches