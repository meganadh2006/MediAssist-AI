"""Schemas for document-grounded AI Assistant chat."""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class SourceReference(BaseModel):
    document_id: str
    document_title: str
    report_date: Optional[str] = None
    source_label: str
    snippet: str
    relevance_score: float


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    document_id: Optional[str] = None
    top_k: int = Field(default=5, ge=1, le=12)


class ChatMessageOut(BaseModel):
    id: str
    document_id: Optional[str] = None
    role: str
    content: str
    mode_label: Optional[str] = None
    sources: List[SourceReference] = Field(default_factory=list)
    created_at: datetime


class ChatResponse(BaseModel):
    answer: str
    mode: str
    is_generative_ai: bool
    configuration_notice: Optional[str] = None
    sources: List[SourceReference] = Field(default_factory=list)
    user_message: ChatMessageOut
    assistant_message: ChatMessageOut
    disclaimer: str
