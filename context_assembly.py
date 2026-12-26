import tiktoken
def compile_policy(intent):
    policies = {
        "lookup": {
            "max_items": 3,
            "max_chars": 1000,
            "allowed_kinds": {
                "concept", "question",
                "correction", "extension"
            }
        },
        "related": {
            "max_items": 5,
            "max_chars": 1800,
            "allowed_kinds": {
                "concept", "correction", "extension"
            }
        },
        "multi_hop": {
            "max_items": 8,
            "max_chars": 3000,
            "allowed_kinds": {
                "concept", "question",
                "correction", "extension"
            }
        }
    }

    return policies.get(intent, policies["lookup"])


def assemble_context(results, policy):
    blocks = []
    used_ids = []
    used_chars = 0

    for memory, score in results:
        memory_id, title, content, source, kind = memory

        if kind not in policy["allowed_kinds"]:
            continue

        if len(blocks) >= policy["max_items"]:
            break

        block = (
            f"[证据 {memory_id}]\n"
            f"标题：{title}\n"
            f"内容：{content}\n"
            f"来源：{source}"
        )

        separator = "\n\n" if blocks else ""
        added_chars = len(separator) + len(block)

        if used_chars + added_chars > policy["max_chars"]:
            continue

        blocks.append(block)
        used_ids.append(memory_id)
        used_chars += added_chars

    return {
        "context": "\n\n".join(blocks),
        "used_ids": used_ids,
        "context_chars": used_chars
    }

_tokenizer = tiktoken.get_encoding("cl100k_base")


def count_tokens(text: str) -> int:
    return len(_tokenizer.encode(text, disallowed_special=()))


def assemble_with_token_budget(results, policy, max_tokens):
    candidates = list(results)

    while candidates:
        assembled = assemble_context(candidates, policy)
        token_count = count_tokens(assembled["context"])

        if token_count <= max_tokens:
            return {
                **assembled,
                "context_tokens": token_count
            }

        candidates.pop()

    return {
        "context": "",
        "used_ids": [],
        "context_chars": 0,
        "context_tokens": 0
    }