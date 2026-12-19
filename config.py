import os

# 默认 local，没有 API Key 也能完整跑
ANSWER_MODE = os.getenv("ANSWER_MODE", "local")

# 先留位置，这一步不读取真实密钥也没关系
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_MODEL = os.getenv("LLM_MODEL", "")