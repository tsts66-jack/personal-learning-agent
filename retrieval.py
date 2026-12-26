import math
import re
from collections import Counter


def tokenize(text):
    english = re.findall(r"[a-z0-9]+", text.lower())
    chinese = re.findall(r"[\u4e00-\u9fff]", text)

    bigrams = [
        chinese[i] + chinese[i + 1]
        for i in range(len(chinese) - 1)
    ]

    return english + chinese + bigrams


def bm25_search(query, memories):
    if not memories:
        return []

    documents = [
        tokenize(f"{row[1]} {row[2]}")
        for row in memories
    ]

    query_tokens = set(tokenize(query))
    avg_length = sum(map(len, documents)) / len(documents)

    k1 = 1.5
    b = 0.75
    results = []

    for row, tokens in zip(memories, documents):
        counts = Counter(tokens)
        score = 0.0

        for term in query_tokens:
            frequency = counts[term]

            if frequency == 0:
                continue

            document_frequency = sum(
                term in document for document in documents
            )

            idf = math.log(
                1 + (len(documents) - document_frequency + 0.5)
                / (document_frequency + 0.5)
            )

            denominator = frequency + k1 * (
                1 - b + b * len(tokens) / (avg_length or 1)
            )

            score += idf * frequency * (k1 + 1) / denominator

        if score > 0:
            results.append((row, score))

    return sorted(results, key=lambda item: item[1], reverse=True)