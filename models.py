from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class MemoryKind(StrEnum):
    CONCEPT = "concept"
    QUESTION = "question"
    CORRECTION = "correction"
    EXTENSION = "extension"


class Memory(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid"
    )

    title: str = Field(min_length=1, max_length=200)
    content: str = Field(min_length=1, max_length=10000)
    source: str = Field(min_length=1, max_length=500)
    kind: MemoryKind = MemoryKind.CONCEPT