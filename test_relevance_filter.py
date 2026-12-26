from agent_runtime import verify_evidence


def test_relevant_memory_kept():
    state = {
        "intent": "lookup",
        "results": [
            ((17, "列表推导式", "创建列表", "笔记", "concept"), 0.95)
        ],
        "origins": {
            17: {"cross_encoder_score": 0.95}
        }
    }

    result = verify_evidence(state)

    assert result["verified"] is True
    assert result["results"][0][0][0] == 17


def test_irrelevant_memory_filtered():
    state = {
        "intent": "lookup",
        "results": [
            ((6, "Redis", "缓存", "笔记", "concept"), 0.05)
        ],
        "origins": {
            6: {"cross_encoder_score": 0.05}
        }
    }

    result = verify_evidence(state)

    assert result["verified"] is False
    assert result["results"] == []


def test_threshold_boundary():
    state = {
        "intent": "lookup",
        "results": [
            ((1, "RAG", "检索增强生成", "笔记", "concept"), 0.5)
        ],
        "origins": {
            1: {"cross_encoder_score": 0.5}
        }
    }

    result = verify_evidence(state)

    assert result["verified"] is True