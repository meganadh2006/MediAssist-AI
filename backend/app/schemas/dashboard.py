"""Schemas for Dashboard stats, Timeline, and System Settings."""

from datetime import datetime
from typing import Dict, List, Optional

from pydantic import BaseModel

from app.schemas.report import LabMeasurementOut, ReportSummaryOut


class CategoryCount(BaseModel):
    category: str
    count: int


class ActivityItem(BaseModel):
    id: str
    type: str
    title: str
    detail: str
    document_id: Optional[str] = None
    timestamp: datetime


class DashboardStatsOut(BaseModel):
    total_reports: int
    total_measurements: int
    verified_measurements: int
    reports_pending_review: int
    categories: List[CategoryCount]
    recent_reports: List[ReportSummaryOut]
    recent_activity: List[ActivityItem]
    ai_configured: bool
    ai_provider: str
    demo_mode_notice: str
    disclaimer: str


class TimelineEntryOut(BaseModel):
    report_id: str
    title: str
    category: str
    report_date: Optional[str] = None
    created_at: datetime
    extraction_method: str
    processing_status: str
    measurements: List[LabMeasurementOut]


class ComparisonPoint(BaseModel):
    report_id: str
    report_title: str
    report_date: Optional[str] = None
    reported_value: str
    numeric_value: Optional[float] = None
    unit: str
    reference_range: Optional[str] = None
    status: str
    is_verified: bool


class ComparableTestSeries(BaseModel):
    canonical_name: str
    display_name: str
    unit: Optional[str] = None
    comparable: bool
    comparison_note: str
    points: List[ComparisonPoint]


class TimelineResponseOut(BaseModel):
    entries: List[TimelineEntryOut]
    comparisons: List[ComparableTestSeries]
    non_diagnostic_notice: str


class SettingsStatusOut(BaseModel):
    app_name: str
    ai_configured: bool
    ai_provider: str
    ai_model: Optional[str] = None
    embedding_backend: str
    tesseract_available: bool
    tesseract_path_configured: bool
    database_dialect: str
    single_user_demo_mode: bool
    supported_formats: List[str]
    max_file_size_mb: int
    supported_languages: List[str]
    disclaimer: str
    features: Dict[str, bool]
