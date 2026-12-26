from __future__ import annotations

from datetime import datetime, timezone
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


class MemoryKind(StrEnum):
    CONCEPT = "concept"
    QUESTION = "question"
    CORRECTION = "correction"
    EXTENSION = "extension"


class Intent(StrEnum):
    QUERY = "query"
    CAPTURE = "capture"
    REFLECT = "reflect"
    UPDATE = "update"


class Evidence(BaseModel):
    model_config = ConfigDict(frozen=True)

    memory_id: str
    title: str
    quote: str
    source_text: str
    revision: int = Field(ge=1)
    score: float = Field(ge=0)


class MemoryInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    kind: MemoryKind = MemoryKind.CONCEPT
    title: str = Field(min_length=1, max_length=200)
    content: str = Field(min_length=1, max_length=20_000)
    source_text: str = Field(min_length=1, max_length=30_000)
    tags: list[str] = Field(default_factory=list, max_length=30)
    confidence: float = Field(default=1.0, ge=0, le=1)


class MemoryRecord(MemoryInput):
    id: str
    revision: int = Field(ge=1)
    status: str = "active"
    supersedes_id: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class RetrievedMemory(BaseModel):
    id: str
    kind: MemoryKind
    title: str
    content: str
    source_text: str
    tags: list[str] = Field(default_factory=list)
    revision: int = 1
    score: float = 0
    retrieval_sources: list[str] = Field(default_factory=list)
    hop: int = 0


class AgentRequest(BaseModel):
    text: str = Field(min_length=1, max_length=20_000)
    intent: Intent | None = None
    scope: list[MemoryKind] | None = None
    max_tokens: int = Field(default=1200, ge=64, le=8000)
    max_output_tokens: int = Field(default=512, ge=32, le=2000)
    top_k: int = Field(default=6, ge=1, le=20)
    approve_correction: bool = False

    @field_validator("text")
    @classmethod
    def strip_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("text must not be blank")
        return value


class AgentResponse(BaseModel):
    trace_id: str
    intent: Intent
    answer: str
    evidence: list[Evidence] = Field(default_factory=list)
    confidence: float = Field(ge=0, le=1)
    verified: bool
    memory_id: str | None = None
    events: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class UpdatePlan(BaseModel):
    allowed: bool
    conflict_ids: list[str] = Field(default_factory=list)
    reason: str
