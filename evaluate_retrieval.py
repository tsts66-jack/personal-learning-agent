import json
from pathlib import Path
from statistics import mean

from memory_store import list_memories
from retrieval import bm25_search
from vector_store import vector_search
from hybrid_retrieval import hybrid_search
from retrieval_metrics import recall_at_k, mrr_at_k


def main():
    dataset_path = Path(__file__).with_name("eval_dataset_v2.json")
    dataset = json.loads(dataset_path.read_text(encoding="utf-8"))

    if not dataset:
        raise ValueError("评估集不能为空")

    memories = list_memories()
    existing_ids = {row[0] for row in memories}
    k = 3

    metrics = {
        "BM25": [],
        "Vector": [],
        "Hybrid": []
    }

    for item in dataset:
        query = item["query"]
        relevant = set(item["relevant_ids"])

        if not relevant or not relevant <= existing_ids:
            raise ValueError(f"评估标注无效：{query}")

        bm25_results = bm25_search(query, memories)
        vector_results = vector_search(query, limit=k)
        hybrid_results, _ = hybrid_search(query, limit=k)

        rankings = {
            "BM25": [row[0] for row, _ in bm25_results],
            "Vector": [r["memory_id"] for r in vector_results],
            "Hybrid": [row[0] for row, _ in hybrid_results]
        }

        print(f"\n查询：{query}")
        print(f"相关编号：{sorted(relevant)}")

        for method, ids in rankings.items():
            recall = recall_at_k(ids, relevant, k)
            mrr = mrr_at_k(ids, relevant, k)

            metrics[method].append((recall, mrr))

            print(
                f"{method}：{ids[:k]} "
                f"Recall@{k}={recall:.3f} "
                f"RR@{k}={mrr:.3f}"
            )

    print(f"\n===== 总体评估，共 {len(dataset)} 个查询 =====")

    for method, scores in metrics.items():
        avg_recall = mean(s[0] for s in scores)
        avg_mrr = mean(s[1] for s in scores)

        print(
            f"{method} | "
            f"Recall@{k}={avg_recall:.3f} | "
            f"MRR@{k}={avg_mrr:.3f}"
        )
    report = {
        "dataset": dataset_path.name,
        "query_count": len(dataset),
        "k": k,
        "summary": {},
        "queries": []
    }

    for method, scores in metrics.items():
        report["summary"][method] = {
            "recall_at_k": mean(s[0] for s in scores),
            "mrr_at_k": mean(s[1] for s in scores)
        }

    for index, item in enumerate(dataset):
        query_report = {
            "query": item["query"],
            "relevant_ids": item["relevant_ids"],
            "metrics": {}
        }

        for method, scores in metrics.items():
            recall, rr = scores[index]
            query_report["metrics"][method] = {
                "recall_at_k": recall,
                "rr_at_k": rr
            }

        report["queries"].append(query_report)

    report_path = Path(__file__).with_name("eval_report.json")
    report_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print(f"\n评估报告已保存：{report_path}")

if __name__ == "__main__":
    main()