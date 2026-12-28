"""Document-grounded AI Assistant chat and Doctor Consultation Preparation routes."""

import json
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database.init_db import DEFAULT_USER_ID, ensure_default_user
from app.database.session import get_db
from app.models.db_models import ChatMessage, ConsultationPrep, MedicalDocument
from app.schemas.chat import ChatMessageOut, ChatRequest, ChatResponse, SourceReference
from app.schemas.consultation import (
    ConsultationPrepOut,
    ConsultationQuestionsRequest,
    ConsultationUpdateRequest,
)
from app.services.ai_service import generate_chat_answer, generate_consultation_prep
from app.services.rag_service import retrieve_context
from app.utils.config import Settings, get_settings

router = APIRouter(tags=["Assistant & Consultation"])


def _serialize_chat_message(msg: ChatMessage) -> ChatMessageOut:
    sources: List[SourceReference] = []
    if msg.sources_json:
        try:
            raw_list = json.loads(msg.sources_json)
            sources = [SourceReference(**item) for item in raw_list]
        except Exception:
            sources = []
    return ChatMessageOut(
        id=msg.id,
        document_id=msg.document_id,
        role=msg.role,
        content=msg.content,
        mode_label=msg.mode_label,
        sources=sources,
        created_at=msg.created_at,
    )


@router.post("/api/chat", response_model=ChatResponse)
async def chat_with_assistant(
    payload: ChatRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    """Answer user questions grounded strictly in uploaded medical reports via RAG."""
    ensure_default_user(db)

    if payload.document_id:
        exists = (
            db.query(MedicalDocument)
            .filter(MedicalDocument.id == payload.document_id, MedicalDocument.user_id == DEFAULT_USER_ID)
            .first()
        )
        if not exists:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Selected medical report not found.")

    sources = retrieve_context(
        db=db,
        user_id=DEFAULT_USER_ID,
        query_text=payload.message,
        settings=settings,
        document_id=payload.document_id,
        top_k=payload.top_k,
    )

    answer, mode, is_gen, config_notice = await generate_chat_answer(
        db=db,
        user_id=DEFAULT_USER_ID,
        query=payload.message,
        sources=sources,
        settings=settings,
        document_id=payload.document_id,
    )

    user_msg = ChatMessage(
        user_id=DEFAULT_USER_ID,
        document_id=payload.document_id,
        role="user",
        content=payload.message.strip(),
        mode_label="user_input",
    )
    assistant_msg = ChatMessage(
        user_id=DEFAULT_USER_ID,
        document_id=payload.document_id,
        role="assistant",
        content=answer,
        mode_label=mode,
        sources_json=json.dumps([s.model_dump() for s in sources]),
    )
    db.add(user_msg)
    db.add(assistant_msg)
    db.commit()
    db.refresh(user_msg)
    db.refresh(assistant_msg)

    return ChatResponse(
        answer=answer,
        mode=mode,
        is_generative_ai=is_gen,
        configuration_notice=config_notice,
        sources=sources,
        user_message=_serialize_chat_message(user_msg),
        assistant_message=_serialize_chat_message(assistant_msg),
        disclaimer=settings.DISCLAIMER_TEXT,
    )


@router.get("/api/chat/history", response_model=List[ChatMessageOut])
def get_chat_history(
    document_id: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    """Retrieve persisted conversational history."""
    ensure_default_user(db)
    query = db.query(ChatMessage).filter(ChatMessage.user_id == DEFAULT_USER_ID)
    if document_id:
        query = query.filter(ChatMessage.document_id == document_id)
    messages = query.order_by(ChatMessage.created_at.asc()).limit(limit).all()
    return [_serialize_chat_message(m) for m in messages]


@router.delete("/api/chat/history")
def clear_chat_history(db: Session = Depends(get_db)):
    """Clear stored chat history for the demo session."""
    ensure_default_user(db)
    db.query(ChatMessage).filter(ChatMessage.user_id == DEFAULT_USER_ID).delete()
    db.commit()
    return {"cleared": True}


def _serialize_consultation(prep: ConsultationPrep, doc: MedicalDocument, settings: Settings) -> ConsultationPrepOut:
    try:
        questions = json.loads(prep.questions_json or "[]")
    except Exception:
        questions = []
    mode_label = prep.mode_label or "rule_based_educational_fallback"
    return ConsultationPrepOut(
        id=prep.id,
        report_id=doc.id,
        report_title=doc.title,
        report_date=doc.report_date,
        summary_text=prep.summary_text,
        questions=questions,
        notes_text=prep.notes_text or "",
        mode_label=mode_label,
        is_generative_ai=mode_label.startswith("llm_provider"),
        disclaimer=settings.DISCLAIMER_TEXT,
        updated_at=prep.updated_at,
    )


@router.post("/api/consultation/questions", response_model=ConsultationPrepOut)
async def create_consultation_questions(
    payload: ConsultationQuestionsRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    """Generate a structured summary and educational doctor discussion questions for a report."""
    ensure_default_user(db)
    doc = (
        db.query(MedicalDocument)
        .filter(MedicalDocument.id == payload.report_id, MedicalDocument.user_id == DEFAULT_USER_ID)
        .first()
    )
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Selected medical report not found.")

    summary_text, questions, mode_label, _is_gen = await generate_consultation_prep(
        doc=doc,
        measurements=doc.measurements,
        settings=settings,
        focus_notes=payload.focus_notes,
    )

    prep = (
        db.query(ConsultationPrep)
        .filter(ConsultationPrep.document_id == doc.id, ConsultationPrep.user_id == DEFAULT_USER_ID)
        .first()
    )
    if prep:
        prep.summary_text = summary_text
        prep.questions_json = json.dumps(questions)
        prep.mode_label = mode_label
        if payload.focus_notes:
            prep.notes_text = payload.focus_notes
    else:
        prep = ConsultationPrep(
            document_id=doc.id,
            user_id=DEFAULT_USER_ID,
            summary_text=summary_text,
            questions_json=json.dumps(questions),
            notes_text=payload.focus_notes or "",
            mode_label=mode_label,
        )
        db.add(prep)

    db.commit()
    db.refresh(prep)
    return _serialize_consultation(prep, doc, settings)


@router.get("/api/consultation/{report_id}", response_model=Optional[ConsultationPrepOut])
def get_consultation_prep(
    report_id: str,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    """Fetch saved consultation prep for a given report, if any."""
    doc = (
        db.query(MedicalDocument)
        .filter(MedicalDocument.id == report_id, MedicalDocument.user_id == DEFAULT_USER_ID)
        .first()
    )
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medical report not found.")

    prep = (
        db.query(ConsultationPrep)
        .filter(ConsultationPrep.document_id == doc.id, ConsultationPrep.user_id == DEFAULT_USER_ID)
        .first()
    )
    if not prep:
        return None
    return _serialize_consultation(prep, doc, settings)


@router.put("/api/consultation/{report_id}", response_model=ConsultationPrepOut)
def update_consultation_prep(
    report_id: str,
    payload: ConsultationUpdateRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    """Save edited consultation questions and personal consultation notes."""
    doc = (
        db.query(MedicalDocument)
        .filter(MedicalDocument.id == report_id, MedicalDocument.user_id == DEFAULT_USER_ID)
        .first()
    )
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medical report not found.")

    prep = (
        db.query(ConsultationPrep)
        .filter(ConsultationPrep.document_id == doc.id, ConsultationPrep.user_id == DEFAULT_USER_ID)
        .first()
    )
    cleaned_questions = [q.strip() for q in payload.questions if q.strip()]
    if not prep:
        prep = ConsultationPrep(
            document_id=doc.id,
            user_id=DEFAULT_USER_ID,
            summary_text=f"Report: {doc.title} ({doc.report_date or 'Not Detected'})",
            questions_json=json.dumps(cleaned_questions),
            notes_text=payload.notes_text,
            mode_label="user_edited",
        )
        db.add(prep)
    else:
        prep.questions_json = json.dumps(cleaned_questions)
        prep.notes_text = payload.notes_text

    db.commit()
    db.refresh(prep)
    return _serialize_consultation(prep, doc, settings)
