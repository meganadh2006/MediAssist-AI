"""Schemas for Doctor Consultation Preparation."""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class ConsultationQuestionsRequest(BaseModel):
    report_id: str
    focus_notes: Optional[str] = Field(default=None, max_length=500)


class ConsultationUpdateRequest(BaseModel):
    questions: List[str] = Field(default_factory=list)
    notes_text: str = Field(default="", max_length=5000)


class ConsultationPrepOut(BaseModel):
    id: str
    report_id: str
    report_title: str
    report_date: Optional[str] = None
    summary_text: str
    questions: List[str] = Field(default_factory=list)
    notes_text: str
    mode_label: str
    is_generative_ai: bool
    disclaimer: str
    updated_at: datetime
