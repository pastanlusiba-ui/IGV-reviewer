from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel


JobType = Literal["screen_title_abstract", "screen_full_text", "summarize_variable"]
Decision = Literal["included", "excluded", "conflict"]
ProviderName = Literal["openai", "gemini", "perplexity", "deepseek"]


class ReviewReference(BaseModel):
    id: str
    title: str
    abstract: str = ""


class ScreeningResult(BaseModel):
    reference_id: str
    decision: Decision
    reason: str
    provider: str
    completed_at: datetime


class WorkerJob(BaseModel):
    id: str
    type: JobType
    provider: ProviderName = "openai"
    payload: dict
    created_at: datetime = datetime.now(UTC)
