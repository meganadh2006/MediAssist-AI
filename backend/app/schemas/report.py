"""Schemas for medical report uploads, extraction, verification, and explanations."""

from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, Field

MeasurementStatus = Literal["Below Range", "Within Range", "Above Range", "Unable to Determine"]
SupportedLanguage = Literal["english", "telugu", "hindi"]


class LabMeasurementOut(BaseModel):
    id: str
    document_id: str
    test_name: str
    canonical_name: str
    reported_value: str
    numeric_value: Optional[float] = None
    unit: Optional[str] = None
    reference_range: Optional[str] = None
    ref_low: Optional[float] = None
    ref_high: Optional[float] = None
    status: MeasurementStatus
    source_reference: str
    confidence: float
    needs_review: bool
    is_verified: bool
    verified_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class ProcessingLogOut(BaseModel):
    id: str
    stage: str
    status: str
    detail: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ReportSummaryOut(BaseModel):
    id: str
    title: str
    original_filename: str
    file_type: str
    file_size_bytes: int
    category: str
    patient_label: Optional[str] = None
    report_date: Optional[str] = None
    extraction_method: str
    page_count: int
    ocr_confidence: Optional[float] = None
    processing_status: str
    processing_error: Optional[str] = None
    measurement_count: int = 0
    verified_count: int = 0
    out_of_range_count: int = 0
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ReportDetailOut(ReportSummaryOut):
    extracted_text: Optional[str] = None
    ai_explanation: Optional[str] = None
    ai_explanation_mode: Optional[str] = None
    ai_explanation_lang: Optional[str] = None
    measurements: List[LabMeasurementOut] = Field(default_factory=list)
    processing_logs: List[ProcessingLogOut] = Field(default_factory=list)


class ExtractedDataOut(BaseModel):
    report_id: str
    title: str
    report_date: Optional[str] = None
    extraction_method: str
    processing_status: str
    extracted_text: Optional[str] = None
    ocr_confidence: Optional[float] = None
    measurements: List[LabMeasurementOut] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)


class VerifyMeasurementItem(BaseModel):
    id: Optional[str] = None  # None when user manually adds a missed measurement row
    test_name: str = Field(..., min_length=1, max_length=160)
    reported_value: str = Field(..., min_length=1, max_length=80)
    unit: Optional[str] = Field(default="", max_length=48)
    reference_range: Optional[str] = Field(default="", max_length=120)
    source_reference: Optional[str] = Field(default="User verified entry", max_length=160)
    is_verified: bool = True


class VerifyReportRequest(BaseModel):
    report_date: Optional[str] = Field(default=None, max_length=32)
    category: Optional[str] = Field(default=None, max_length=80)
    title: Optional[str] = Field(default=None, max_length=200)
    measurements: List[VerifyMeasurementItem] = Field(..., min_length=0)


class ExplainReportRequest(BaseModel):
    language: SupportedLanguage = "english"
    focus_question: Optional[str] = Field(default=None, max_length=400)


class ExplainReportResponse(BaseModel):
    report_id: str
    language: SupportedLanguage
    explanation: str
    mode: str  # "llm_provider" or "rule_based_educational_fallback"
    is_generative_ai: bool
    translation_available: bool
    translation_notice: Optional[str] = None
    verified_facts_used: List[LabMeasurementOut] = Field(default_factory=list)
    disclaimer: str
