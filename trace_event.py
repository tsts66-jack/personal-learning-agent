from datetime import datetime, timezone

from pydantic import BaseModel, Field


class TraceEvent(BaseModel):
    trace_id: str
    stage: str = Field(min_length=1)
    content: dict = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
