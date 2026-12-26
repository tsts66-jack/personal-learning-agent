import os
from typing import Literal

from openai import OpenAI, OpenAIError
from pydantic import BaseModel


class IntentResult(BaseModel):
    intent: Literal["lookup", "related", "multi_hop"]


def classify_by_rules(query):
    if any(word in query for word in ("多跳", "两跳", "二跳")):
        return "multi_hop"

    if any(word in query for word in ("关联", "关系", "扩展")):
        return "related"

    return "lookup"


def classify_by_cloud(query):
    client = OpenAI(
        api_key=os.environ["DEEPSEEK_API_KEY"],
        base_url="https://api.deepseek.com",
        timeout=20,
        max_retries=0
    )

    response = client.chat.completions.create(
        model="deepseek-flash",
        messages=[
            {
                "role": "system",
                "content": (
                    "你是学习知识查询分类器。"
                    "普通查询为 lookup，"
                    "关联查询为 related，"
                    "多层关系查询为 multi_hop。"
                    '只输出 JSON，例如 {"intent":"related"}。'
                )
            },
            {
                "role": "user",
                "content": query
            }
        ],
        response_format={"type": "json_object"},
        extra_body={"thinking": {"type": "disabled"}},
        max_tokens=128
    )

    content = response.choices[0].message.content

    if not content:
        raise ValueError("DeepSeek 返回空内容")

    return IntentResult.model_validate_json(content).intent


def classify_query(query):
    if os.getenv("DEEPSEEK_API_KEY"):
        try:
            return classify_by_cloud(query), "deepseek"
        except (OpenAIError, ValueError, IndexError):
            pass

    return classify_by_rules(query), "rules"