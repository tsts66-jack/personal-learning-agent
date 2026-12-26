import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    answer_mode: str = os.getenv("ANSWER_MODE", "local").lower()
    llm_api_key: str = os.getenv("LLM_API_KEY", "")
    llm_model: str = os.getenv("LLM_MODEL", "")
    llm_base_url: str = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")
    database_path: str = os.getenv("LEARNING_AGENT_DB", "learning_agent.db")
    chroma_path: str = os.getenv("CHROMA_PATH", "./.chroma")
    redis_url: str = os.getenv("REDIS_URL", "")
    max_retrievals: int = int(os.getenv("MAX_RETRIEVALS", "3"))
    max_graph_depth: int = int(os.getenv("MAX_GRAPH_DEPTH", "2"))

    @property
    def llm_enabled(self) -> bool:
        return self.answer_mode == "llm" and bool(self.llm_api_key and self.llm_model)


settings = Settings()
ANSWER_MODE = settings.answer_mode
LLM_API_KEY = settings.llm_api_key
LLM_MODEL = settings.llm_model
