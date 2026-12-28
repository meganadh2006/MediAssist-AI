"""Report upload, retrieval, preview, extraction, verification, and explanation routes."""

from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database.init_db import DEFAULT_USER_ID, ensure_default_user
from app.database.session import get_db
from app.models.db_models import (
    DocumentChunk,
    DocumentProcessingLog,
    LabMeasurement,
    MedicalDocument,
)
from app.schemas.report import (
    ExplainReportRequest,
    ExplainReportResponse,
    ExtractedDataOut,
    LabMeasurementOut,
    ReportDetailOut,
    ReportSummaryOut,
    VerifyReportRequest,
)
from app.services.ai_service import generate_report_explanation
from app.services.document_processor import build_text_chunks, extract_document_content
from app.services.lab_parser import _extract_numeric_value, evaluate_measurement_status, parse_laboratory_report
from app.utils.config import Settings, get_settings
from app.utils.file_security import (
    MIME_BY_EXT,
    resolve_stored_file,
    save_upload_safely,
    validate_and_inspect_upload,
)
from app.utils.lab_reference import canonicalize_test_name

router = APIRouter(prefix="/api/reports", tags=["Reports"])


def _to_summary(doc: MedicalDocument) -> ReportSummaryOut:
    ms = doc.measurements or []
    verified_count = sum(1 for m in ms if m.is_verified)
    out_of_range = sum(1 for m in ms if m.status in ("Above Range", "Below Range"))
    return ReportSummaryOut(
        id=doc.id,
        title=doc.title,
        original_filename=doc.original_filename,
        file_type=doc.file_type,
        file_size_bytes=doc.file_size_bytes,
        category=doc.category,
        patient_label=doc.patient_label,
        report_date=doc.report_date,
        extraction_method=doc.extraction_method,
        page_count=doc.page_count,
        ocr_confidence=doc.ocr_confidence,
        processing_status=doc.processing_status,
        processing_error=doc.processing_error,
        measurement_count=len(ms),
        verified_count=verified_count,
        out_of_range_count=out_of_range,
        created_at=doc.created_at,
        updated_at=doc.updated_at,
    )


def _to_detail(doc: MedicalDocument) -> ReportDetailOut:
    summary = _to_summary(doc)
    return ReportDetailOut(
        **summary.model_dump(),
        extracted_text=doc.extracted_text,
        ai_explanation=doc.ai_explanation,
        ai_explanation_mode=doc.ai_explanation_mode,
        ai_explanation_lang=doc.ai_explanation_lang,
        measurements=[LabMeasurementOut.model_validate(m) for m in doc.measurements],
        processing_logs=doc.processing_logs,
    )


def _get_doc_or_404(db: Session, report_id: str) -> MedicalDocument:
    doc = (
        db.query(MedicalDocument)
        .filter(MedicalDocument.id == report_id, MedicalDocument.user_id == DEFAULT_USER_ID)
        .first()
    )
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medical report not found.")
    return doc


@router.post("/upload", response_model=ReportDetailOut, status_code=status.HTTP_201_CREATED)
async def upload_medical_report(
    file: UploadFile = File(...),
    title: Optional[str] = Form(default=None),
    category: Optional[str] = Form(default=None),
    report_date: Optional[str] = Form(default=None),
    patient_label: Optional[str] = Form(default=None),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    """Validate, securely store, extract text/OCR, parse lab measurements, and index for RAG."""
    ensure_default_user(db)
    raw_bytes = await file.read()
    orig_name, ext, sha256_hex = validate_and_inspect_upload(file.filename or "", raw_bytes, settings)
    stored_filename, saved_path = save_upload_safely(raw_bytes, ext, settings)

    doc_title = (title or "").strip() or orig_name.rsplit(".", 1)[0].replace("_", " ").strip()
    doc = MedicalDocument(
        user_id=DEFAULT_USER_ID,
        title=doc_title[:200],
        original_filename=orig_name,
        stored_filename=stored_filename,
        file_type=ext.lstrip("."),
        file_size_bytes=len(raw_bytes),
        sha256_hash=sha256_hex,
        category=(category or "").strip() or "Laboratory Report",
        patient_label=(patient_label or "").strip() or None,
        report_date=(report_date or "").strip() or None,
        extraction_method="pending",
        processing_status="processing",
    )
    db.add(doc)
    db.flush()

    db.add(
        DocumentProcessingLog(
            document_id=doc.id,
            stage="upload",
            status="completed",
            detail=f"Validated {ext.upper()} ({len(raw_bytes)} bytes) and stored securely.",
        )
    )

    try:
        extraction = extract_document_content(saved_path, ext, settings)
        doc.extracted_text = extraction.full_text
        doc.extraction_method = extraction.extraction_method
        doc.page_count = extraction.page_count
        doc.ocr_confidence = extraction.ocr_confidence

        db.add(
            DocumentProcessingLog(
                document_id=doc.id,
                stage="text_extraction",
                status="completed" if extraction.full_text else "warning",
                detail=f"{extraction.extraction_method} extracted {len(extraction.full_text)} characters across {extraction.page_count} page(s).",
            )
        )

        parsed = parse_laboratory_report(extraction)
        if not doc.report_date and parsed.report_date:
            doc.report_date = parsed.report_date
        if not doc.patient_label and parsed.patient_label:
            doc.patient_label = parsed.patient_label
        if not (category or "").strip():
            doc.category = parsed.inferred_category

        for m in parsed.measurements:
            db.add(
                LabMeasurement(
                    document_id=doc.id,
                    test_name=m.test_name,
                    canonical_name=m.canonical_name,
                    reported_value=m.reported_value,
                    numeric_value=m.numeric_value,
                    unit=m.unit,
                    reference_range=m.reference_range,
                    ref_low=m.ref_low,
                    ref_high=m.ref_high,
                    status=m.status,
                    source_reference=m.source_reference,
                    confidence=m.confidence,
                    needs_review=m.needs_review,
                    is_verified=False,
                )
            )

        db.add(
            DocumentProcessingLog(
                document_id=doc.id,
                stage="lab_parsing",
                status="completed" if parsed.measurements else "warning",
                detail=f"Parsed {len(parsed.measurements)} structured laboratory measurement(s).",
            )
        )

        chunks = build_text_chunks(extraction)
        for idx, (page_num, source_label, chunk_text) in enumerate(chunks):
            db.add(
                DocumentChunk(
                    document_id=doc.id,
                    chunk_index=idx,
                    page_number=page_num,
                    source_label=source_label,
                    content=chunk_text,
                )
            )

        db.add(
            DocumentProcessingLog(
                document_id=doc.id,
                stage="rag_indexing",
                status="completed",
                detail=f"Indexed {len(chunks)} text chunk(s) for document-grounded Q&A.",
            )
        )

        doc.processing_status = "processed"
        if parsed.warnings:
            doc.processing_error = " ".join(parsed.warnings)

        db.commit()
        db.refresh(doc)
        return _to_detail(doc)

    except Exception as exc:
        doc.processing_status = "failed"
        doc.processing_error = str(exc)
        db.add(
            DocumentProcessingLog(
                document_id=doc.id,
                stage="text_extraction",
                status="failed",
                detail=str(exc),
            )
        )
        db.commit()
        db.refresh(doc)
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Report uploaded but processing failed: {exc}",
        ) from exc


@router.get("", response_model=List[ReportSummaryOut])
def list_reports(
    search: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    sort: str = Query(default="date_desc"),
    db: Session = Depends(get_db),
):
    """List uploaded medical reports with search, category filter, and date sorting."""
    ensure_default_user(db)
    query = db.query(MedicalDocument).filter(MedicalDocument.user_id == DEFAULT_USER_ID)

    if category and category.lower() != "all":
        query = query.filter(MedicalDocument.category == category)

    docs = query.all()

    if search:
        term = search.strip().lower()
        docs = [
            d
            for d in docs
            if term in (d.title or "").lower()
            or term in (d.original_filename or "").lower()
            or term in (d.category or "").lower()
            or term in (d.extracted_text or "").lower()
        ]

    if sort == "date_asc":
        docs.sort(key=lambda d: (d.report_date or "9999-99-99", d.created_at))
    elif sort == "uploaded_desc":
        docs.sort(key=lambda d: d.created_at, reverse=True)
    elif sort == "uploaded_asc":
        docs.sort(key=lambda d: d.created_at)
    else:  # date_desc
        docs.sort(key=lambda d: (d.report_date or "", d.created_at.isoformat()), reverse=True)

    return [_to_summary(d) for d in docs]


@router.get("/{report_id}", response_model=ReportDetailOut)
def get_report(report_id: str, db: Session = Depends(get_db)):
    doc = _get_doc_or_404(db, report_id)
    return _to_detail(doc)


@router.delete("/{report_id}", status_code=status.HTTP_200_OK)
def delete_report(
    report_id: str,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    """Delete a medical report, its measurements/chunks, and its stored upload file."""
    doc = _get_doc_or_404(db, report_id)
    stored_name = doc.stored_filename

    db.delete(doc)
    db.commit()

    try:
        file_path = resolve_stored_file(stored_name, settings)
        file_path.unlink(missing_ok=True)
    except HTTPException:
        pass

    return {"deleted": True, "report_id": report_id}


@router.get("/{report_id}/extracted-data", response_model=ExtractedDataOut)
def get_extracted_data(report_id: str, db: Session = Depends(get_db)):
    doc = _get_doc_or_404(db, report_id)
    warnings: List[str] = []
    if doc.processing_error:
        warnings.append(doc.processing_error)
    return ExtractedDataOut(
        report_id=doc.id,
        title=doc.title,
        report_date=doc.report_date,
        extraction_method=doc.extraction_method,
        processing_status=doc.processing_status,
        extracted_text=doc.extracted_text,
        ocr_confidence=doc.ocr_confidence,
        measurements=[LabMeasurementOut.model_validate(m) for m in doc.measurements],
        warnings=warnings,
    )


@router.put("/{report_id}/verify", response_model=ReportDetailOut)
def verify_report_measurements(
    report_id: str,
    payload: VerifyReportRequest,
    db: Session = Depends(get_db),
):
    """Save user-reviewed corrections, add/remove measurements, and recompute statuses deterministically."""
    doc = _get_doc_or_404(db, report_id)

    if payload.title is not None and payload.title.strip():
        doc.title = payload.title.strip()[:200]
    if payload.category is not None and payload.category.strip():
        doc.category = payload.category.strip()[:80]
    if payload.report_date is not None:
        doc.report_date = payload.report_date.strip() or None

    existing_by_id = {m.id: m for m in doc.measurements}
    kept_ids = set()
    now = datetime.now(timezone.utc)

    for item in payload.measurements:
        cleaned_unit = (item.unit or "").strip() or None
        cleaned_ref = (item.reference_range or "").strip() or None
        num_val = _extract_numeric_value(item.reported_value)
        status_label, ref_low, ref_high = evaluate_measurement_status(num_val, cleaned_ref)
        canonical = canonicalize_test_name(item.test_name)

        if item.id and item.id in existing_by_id:
            row = existing_by_id[item.id]
            row.test_name = item.test_name.strip()
            row.canonical_name = canonical
            row.reported_value = item.reported_value.strip()
            row.numeric_value = num_val
            row.unit = cleaned_unit
            row.reference_range = cleaned_ref
            row.ref_low = ref_low
            row.ref_high = ref_high
            row.status = status_label
            row.source_reference = (item.source_reference or row.source_reference).strip()
            row.is_verified = item.is_verified
            row.needs_review = not item.is_verified
            row.verified_at = now if item.is_verified else None
            kept_ids.add(row.id)
        else:
            new_row = LabMeasurement(
                document_id=doc.id,
                test_name=item.test_name.strip(),
                canonical_name=canonical,
                reported_value=item.reported_value.strip(),
                numeric_value=num_val,
                unit=cleaned_unit,
                reference_range=cleaned_ref,
                ref_low=ref_low,
                ref_high=ref_high,
                status=status_label,
                source_reference=(item.source_reference or "User verified entry").strip(),
                confidence=1.0 if item.is_verified else 0.85,
                needs_review=not item.is_verified,
                is_verified=item.is_verified,
                verified_at=now if item.is_verified else None,
            )
            db.add(new_row)

    for existing_id, existing_row in existing_by_id.items():
        if existing_id not in kept_ids:
            db.delete(existing_row)

    db.add(
        DocumentProcessingLog(
            document_id=doc.id,
            stage="verification",
            status="completed",
            detail=f"User saved verification review for {len(payload.measurements)} measurement(s).",
        )
    )
    db.commit()
    db.refresh(doc)
    return _to_detail(doc)


@router.post("/{report_id}/explain", response_model=ExplainReportResponse)
async def explain_report(
    report_id: str,
    payload: ExplainReportRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    """Generate a non-diagnostic educational explanation grounded in extracted/verified facts."""
    doc = _get_doc_or_404(db, report_id)
    text, mode, is_gen, trans_avail, trans_notice = await generate_report_explanation(
        doc=doc,
        measurements=doc.measurements,
        language=payload.language,
        settings=settings,
        focus_question=payload.focus_question,
    )

    doc.ai_explanation = text
    doc.ai_explanation_mode = mode
    doc.ai_explanation_lang = payload.language
    db.commit()

    return ExplainReportResponse(
        report_id=doc.id,
        language=payload.language,
        explanation=text,
        mode=mode,
        is_generative_ai=is_gen,
        translation_available=trans_avail,
        translation_notice=trans_notice,
        verified_facts_used=[LabMeasurementOut.model_validate(m) for m in doc.measurements],
        disclaimer=settings.DISCLAIMER_TEXT,
    )


@router.get("/{report_id}/file")
def preview_report_file(
    report_id: str,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    """
    Controlled endpoint to preview the original uploaded document inside the Analyzer.
    Uploaded files are never mounted as an unrestricted public static directory.
    """
    doc = _get_doc_or_404(db, report_id)
    file_path = resolve_stored_file(doc.stored_filename, settings)
    media_type = MIME_BY_EXT.get(f".{doc.file_type.lower()}", "application/octet-stream")
    return FileResponse(
        path=str(file_path),
        media_type=media_type,
        headers={
            "Content-Disposition": f'inline; filename="{doc.original_filename}"',
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "private, no-store",
        },
    )
