"""Relational SQLAlchemy models for MediAssist AI."""

from datetime import datetime, timezone
import uuid

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.database.session import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _uuid() -> str:
    return str(uuid.uuid4())


class User(Base):
    """Single-user demo profile (expandable for full multi-user auth later)."""

    __tablename__ = "users"

    id = Column(String(64), primary_key=True, default=_uuid)
    username = Column(String(80), unique=True, nullable=False, index=True)
    display_name = Column(String(120), nullable=False)
    mode_label = Column(String(120), nullable=False, default="Single-User Hackathon Demo Mode")
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    documents = relationship("MedicalDocument", back_populates="user", cascade="all, delete-orphan")
    chat_messages = relationship("ChatMessage", back_populates="user", cascade="all, delete-orphan")
    consultations = relationship("ConsultationPrep", back_populates="user", cascade="all, delete-orphan")


class MedicalDocument(Base):
    """Uploaded medical report metadata, extracted text, and explanation cache."""

    __tablename__ = "medical_documents"

    id = Column(String(64), primary_key=True, default=_uuid)
    user_id = Column(String(64), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    original_filename = Column(String(255), nullable=False)
    stored_filename = Column(String(255), nullable=False, unique=True)
    file_type = Column(String(20), nullable=False)  # pdf, png, jpg, jpeg
    file_size_bytes = Column(Integer, nullable=False)
    sha256_hash = Column(String(64), nullable=False)
    category = Column(String(80), nullable=False, default="Laboratory Report")
    patient_label = Column(String(120), nullable=True)
    report_date = Column(String(32), nullable=True)  # ISO YYYY-MM-DD when detected
    extracted_text = Column(Text, nullable=True)
    extraction_method = Column(String(64), nullable=False, default="pending")
    page_count = Column(Integer, nullable=False, default=1)
    ocr_confidence = Column(Float, nullable=True)
    processing_status = Column(String(40), nullable=False, default="queued")
    processing_error = Column(Text, nullable=True)
    ai_explanation = Column(Text, nullable=True)
    ai_explanation_mode = Column(String(64), nullable=True)
    ai_explanation_lang = Column(String(32), nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)

    user = relationship("User", back_populates="documents")
    measurements = relationship(
        "LabMeasurement", back_populates="document", cascade="all, delete-orphan", order_by="LabMeasurement.created_at"
    )
    processing_logs = relationship(
        "DocumentProcessingLog", back_populates="document", cascade="all, delete-orphan", order_by="DocumentProcessingLog.created_at"
    )
    chunks = relationship(
        "DocumentChunk", back_populates="document", cascade="all, delete-orphan", order_by="DocumentChunk.chunk_index"
    )
    consultations = relationship(
        "ConsultationPrep", back_populates="document", cascade="all, delete-orphan"
    )


class DocumentProcessingLog(Base):
    """Granular document-processing stage status log."""

    __tablename__ = "document_processing_logs"

    id = Column(String(64), primary_key=True, default=_uuid)
    document_id = Column(String(64), ForeignKey("medical_documents.id", ondelete="CASCADE"), nullable=False, index=True)
    stage = Column(String(64), nullable=False)  # upload, text_extraction, ocr, lab_parsing, rag_indexing
    status = Column(String(32), nullable=False)  # started, completed, warning, failed
    detail = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    document = relationship("MedicalDocument", back_populates="processing_logs")


class DocumentChunk(Base):
    """Indexed text chunk for document-grounded RAG retrieval."""

    __tablename__ = "document_chunks"

    id = Column(String(64), primary_key=True, default=_uuid)
    document_id = Column(String(64), ForeignKey("medical_documents.id", ondelete="CASCADE"), nullable=False, index=True)
    chunk_index = Column(Integer, nullable=False)
    page_number = Column(Integer, nullable=False, default=1)
    source_label = Column(String(160), nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    document = relationship("MedicalDocument", back_populates="chunks")


class LabMeasurement(Base):
    """Extracted and user-verified laboratory measurement row."""

    __tablename__ = "lab_measurements"

    id = Column(String(64), primary_key=True, default=_uuid)
    document_id = Column(String(64), ForeignKey("medical_documents.id", ondelete="CASCADE"), nullable=False, index=True)
    test_name = Column(String(160), nullable=False)
    canonical_name = Column(String(100), nullable=False, index=True)
    reported_value = Column(String(80), nullable=False)
    numeric_value = Column(Float, nullable=True)
    unit = Column(String(48), nullable=True)
    reference_range = Column(String(120), nullable=True)
    ref_low = Column(Float, nullable=True)
    ref_high = Column(Float, nullable=True)
    status = Column(String(40), nullable=False, default="Unable to Determine")
    source_reference = Column(String(160), nullable=False, default="Document text")
    confidence = Column(Float, nullable=False, default=0.8)
    needs_review = Column(Boolean, nullable=False, default=True)
    is_verified = Column(Boolean, nullable=False, default=False)
    verified_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)

    document = relationship("MedicalDocument", back_populates="measurements")


class ChatMessage(Base):
    """Persistent conversational assistant history with source references."""

    __tablename__ = "chat_messages"

    id = Column(String(64), primary_key=True, default=_uuid)
    user_id = Column(String(64), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    document_id = Column(String(64), ForeignKey("medical_documents.id", ondelete="SET NULL"), nullable=True, index=True)
    role = Column(String(20), nullable=False)  # user | assistant
    content = Column(Text, nullable=False)
    mode_label = Column(String(80), nullable=True)
    sources_json = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    user = relationship("User", back_populates="chat_messages")


class ConsultationPrep(Base):
    """Saved doctor consultation summary, discussion questions, and personal notes."""

    __tablename__ = "consultation_preps"

    id = Column(String(64), primary_key=True, default=_uuid)
    document_id = Column(String(64), ForeignKey("medical_documents.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(String(64), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    summary_text = Column(Text, nullable=False)
    questions_json = Column(Text, nullable=False, default="[]")
    notes_text = Column(Text, nullable=False, default="")
    mode_label = Column(String(80), nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)

    user = relationship("User", back_populates="consultations")
    document = relationship("MedicalDocument", back_populates="consultations")
