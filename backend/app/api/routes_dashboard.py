"""Health check, Dashboard stats, Timeline comparison, and System settings routes."""

from collections import Counter, defaultdict
from typing import Dict, List

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.routes_reports import _to_summary
from app.database.init_db import DEFAULT_USER_ID, ensure_default_user
from app.database.session import get_db
from app.models.db_models import DocumentProcessingLog, LabMeasurement, MedicalDocument
from app.schemas.dashboard import (
    ActivityItem,
    CategoryCount,
    ComparableTestSeries,
    ComparisonPoint,
    DashboardStatsOut,
    SettingsStatusOut,
    TimelineEntryOut,
    TimelineResponseOut,
)
from app.schemas.report import LabMeasurementOut
from app.services.translation_service import HAS_DEEP_TRANSLATOR
from app.utils.config import Settings, get_settings
from app.utils.lab_reference import EDUCATIONAL_TEST_INFO, normalize_unit_for_comparison

router = APIRouter(prefix="/api", tags=["System, Dashboard & Timeline"])


@router.get("/health")
def health_check(db: Session = Depends(get_db), settings: Settings = Depends(get_settings)):
    """Verify API and SQLite database connectivity."""
    db_ok = True
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_ok = False

    return {
        "status": "healthy" if db_ok else "degraded",
        "service": settings.APP_NAME,
        "database": "connected" if db_ok else "error",
        "tesseract_available": bool(settings.TESSERACT_CMD),
        "ai_configured": settings.is_ai_configured,
        "ai_provider": settings.AI_PROVIDER if settings.is_ai_configured else "none (rule-based fallback)",
    }


@router.get("/dashboard/stats", response_model=DashboardStatsOut)
def get_dashboard_stats(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    """Return real aggregated dashboard metrics from SQLite (never invented statistics)."""
    ensure_default_user(db)
    docs = (
        db.query(MedicalDocument)
        .filter(MedicalDocument.user_id == DEFAULT_USER_ID)
        .order_by(MedicalDocument.created_at.desc())
        .all()
    )

    all_measurements: List[LabMeasurement] = []
    category_counter: Counter = Counter()
    pending_review_docs = 0

    for doc in docs:
        category_counter[doc.category] += 1
        ms = doc.measurements or []
        all_measurements.extend(ms)
        if ms and any(not m.is_verified for m in ms):
            pending_review_docs += 1

    categories = [CategoryCount(category=cat, count=cnt) for cat, cnt in category_counter.most_common()]
    recent_reports = [_to_summary(d) for d in docs[:5]]

    # Build recent activity strictly from DB logs / documents
    logs = (
        db.query(DocumentProcessingLog, MedicalDocument)
        .join(MedicalDocument, DocumentProcessingLog.document_id == MedicalDocument.id)
        .filter(MedicalDocument.user_id == DEFAULT_USER_ID)
        .order_by(DocumentProcessingLog.created_at.desc())
        .limit(8)
        .all()
    )
    activities = [
        ActivityItem(
            id=log.id,
            type=log.stage,
            title=f"{doc.title} — {log.stage.replace('_', ' ').title()}",
            detail=log.detail or log.status,
            document_id=doc.id,
            timestamp=log.created_at,
        )
        for log, doc in logs
    ]

    return DashboardStatsOut(
        total_reports=len(docs),
        total_measurements=len(all_measurements),
        verified_measurements=sum(1 for m in all_measurements if m.is_verified),
        reports_pending_review=pending_review_docs,
        categories=categories,
        recent_reports=recent_reports,
        recent_activity=activities,
        ai_configured=settings.is_ai_configured,
        ai_provider=settings.AI_PROVIDER if settings.is_ai_configured else "none",
        demo_mode_notice="Single-User Hackathon Demo Mode (SQLite local storage; use synthetic reports only).",
        disclaimer=settings.DISCLAIMER_TEXT,
    )


@router.get("/timeline", response_model=TimelineResponseOut)
def get_health_timeline(db: Session = Depends(get_db)):
    """
    Build chronological report timeline and safe laboratory comparisons.
    Compares measurements ONLY when canonical test identity AND normalized units match across >= 2 reports.
    Never interprets changes as disease progression or recovery.
    """
    ensure_default_user(db)
    docs = (
        db.query(MedicalDocument)
        .filter(MedicalDocument.user_id == DEFAULT_USER_ID)
        .all()
    )

    # Sort chronologically by report_date (fallback to created_at)
    docs_sorted = sorted(
        docs,
        key=lambda d: (d.report_date or d.created_at.strftime("%Y-%m-%d"), d.created_at),
    )

    entries: List[TimelineEntryOut] = []
    grouped_by_test: Dict[str, List[tuple]] = defaultdict(list)

    for doc in docs_sorted:
        entries.append(
            TimelineEntryOut(
                report_id=doc.id,
                title=doc.title,
                category=doc.category,
                report_date=doc.report_date,
                created_at=doc.created_at,
                extraction_method=doc.extraction_method,
                processing_status=doc.processing_status,
                measurements=[LabMeasurementOut.model_validate(m) for m in doc.measurements],
            )
        )
        for m in doc.measurements:
            grouped_by_test[m.canonical_name].append((doc, m))

    comparisons: List[ComparableTestSeries] = []
    for canonical, pairs in grouped_by_test.items():
        # Need at least 2 distinct reports for a historical comparison
        distinct_docs = {doc.id for doc, _m in pairs}
        if len(distinct_docs) < 2:
            continue

        display_name = EDUCATIONAL_TEST_INFO[canonical][0] if canonical in EDUCATIONAL_TEST_INFO else pairs[0][1].test_name
        norm_units = {normalize_unit_for_comparison(m.unit) for _d, m in pairs}
        has_numeric = all(m.numeric_value is not None for _d, m in pairs)
        non_empty_units = {u for u in norm_units if u}

        points = [
            ComparisonPoint(
                report_id=doc.id,
                report_title=doc.title,
                report_date=doc.report_date or doc.created_at.strftime("%Y-%m-%d"),
                reported_value=m.reported_value,
                numeric_value=m.numeric_value,
                unit=m.unit or "Unspecified",
                reference_range=m.reference_range,
                status=m.status,
                is_verified=m.is_verified,
            )
            for doc, m in pairs
        ]

        if len(non_empty_units) == 1 and "" not in norm_units and has_numeric:
            unit_label = next(iter(non_empty_units))
            comparisons.append(
                ComparableTestSeries(
                    canonical_name=canonical,
                    display_name=display_name,
                    unit=unit_label,
                    comparable=True,
                    comparison_note=(
                        f"Matched test identity ({display_name}) and verified identical unit ({unit_label}) across {len(distinct_docs)} reports. "
                        "Shown objectively without clinical interpretation."
                    ),
                    points=points,
                )
            )
        else:
            comparisons.append(
                ComparableTestSeries(
                    canonical_name=canonical,
                    display_name=display_name,
                    unit=None,
                    comparable=False,
                    comparison_note=(
                        "Reliable numerical comparison unavailable: units differ, are missing, or values are non-numeric across reports."
                    ),
                    points=points,
                )
            )

    comparisons.sort(key=lambda c: (not c.comparable, c.display_name))

    return TimelineResponseOut(
        entries=list(reversed(entries)),  # Latest-first display for timeline readability
        comparisons=comparisons,
        non_diagnostic_notice=(
            "Historical comparison displays recorded measurements side-by-side when test identities and units match. "
            "MediAssist AI does not interpret changes as disease progression, improvement, or recovery."
        ),
    )


@router.get("/settings", response_model=SettingsStatusOut)
def get_system_settings(settings: Settings = Depends(get_settings)):
    """Expose safe non-secret system capability flags to the frontend."""
    dialect = "postgresql" if "postgresql" in settings.DATABASE_URL.lower() else "sqlite"
    return SettingsStatusOut(
        app_name=settings.APP_NAME,
        ai_configured=settings.is_ai_configured,
        ai_provider=settings.AI_PROVIDER if settings.is_ai_configured else "none",
        ai_model=settings.AI_MODEL or None if settings.is_ai_configured else None,
        embedding_backend=settings.EMBEDDING_BACKEND,
        tesseract_available=bool(settings.TESSERACT_CMD),
        tesseract_path_configured=bool(settings.TESSERACT_CMD),
        database_dialect=dialect,
        single_user_demo_mode=True,
        supported_formats=["PDF", "JPG", "JPEG", "PNG"],
        max_file_size_mb=settings.MAX_FILE_SIZE_MB,
        supported_languages=["English", "Telugu", "Hindi"],
        disclaimer=settings.DISCLAIMER_TEXT,
        features={
            "digital_pdf_extraction": True,
            "image_ocr": bool(settings.TESSERACT_CMD),
            "deterministic_lab_parser": True,
            "rag_retrieval": True,
            "generative_ai_chat": settings.is_ai_configured,
            "live_multilingual_translation": settings.is_ai_configured
            or (settings.TRANSLATION_PROVIDER != "none" and HAS_DEEP_TRANSLATOR),
        },
    )
