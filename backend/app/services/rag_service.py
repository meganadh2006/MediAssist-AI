"""
Document-grounded Retrieval-Augmented Generation (RAG) index service.
Uses FAISS (IndexFlatIP) over normalized TF-IDF vectors by default for fast,
offline-capable retrieval on any student laptop, with optional sentence-transformers
support when configured via EMBEDDING_BACKEND=sentence_transformers.
"""

from dataclasses import dataclass
from typing import List, Optional

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sqlalchemy.orm import Session

from app.models.db_models import DocumentChunk, LabMeasurement, MedicalDocument
from app.schemas.chat import SourceReference
from app.utils.config import Settings

try:
    import faiss  # type: ignore
    HAS_FAISS = True
except Exception:
    faiss = None
    HAS_FAISS = False


@dataclass
class _IndexedCandidate:
    document_id: str
    document_title: str
    report_date: Optional[str]
    source_label: str
    text: str


_EMBEDDER_CACHE = {}


def _get_sentence_transformer(model_name: str):
    if model_name not in _EMBEDDER_CACHE:
        from sentence_transformers import SentenceTransformer  # type: ignore
        _EMBEDDER_CACHE[model_name] = SentenceTransformer(model_name)
    return _EMBEDDER_CACHE[model_name]


def _build_candidates(db: Session, user_id: str, document_id: Optional[str] = None) -> List[_IndexedCandidate]:
    query = db.query(MedicalDocument).filter(MedicalDocument.user_id == user_id)
    if document_id:
        query = query.filter(MedicalDocument.id == document_id)
    docs = query.order_by(MedicalDocument.created_at.desc()).all()

    candidates: List[_IndexedCandidate] = []
    for doc in docs:
        # 1. Index raw document text chunks
        chunks = (
            db.query(DocumentChunk)
            .filter(DocumentChunk.document_id == doc.id)
            .order_by(DocumentChunk.chunk_index.asc())
            .all()
        )
        for ch in chunks:
            candidates.append(
                _IndexedCandidate(
                    document_id=doc.id,
                    document_title=doc.title,
                    report_date=doc.report_date,
                    source_label=ch.source_label,
                    text=ch.content,
                )
            )

        # 2. Index structured laboratory rows so tabular queries match reliably
        measurements = (
            db.query(LabMeasurement)
            .filter(LabMeasurement.document_id == doc.id)
            .all()
        )
        if measurements:
            lines = [
                f"Structured Lab Summary for {doc.title} (Report Date: {doc.report_date or 'Not Detected'}, Category: {doc.category}):"
            ]
            for m in measurements:
                unit_part = f" {m.unit}" if m.unit else ""
                ref_part = m.reference_range or "Not Specified"
                ver_tag = "Verified" if m.is_verified else "Unverified"
                lines.append(
                    f"- {m.test_name}: {m.reported_value}{unit_part} | Reference Range: {ref_part} | Status: {m.status} ({ver_tag})"
                )
            candidates.append(
                _IndexedCandidate(
                    document_id=doc.id,
                    document_title=doc.title,
                    report_date=doc.report_date,
                    source_label="Structured Lab Table",
                    text="\n".join(lines),
                )
            )
    return candidates


def _score_candidates(query_text: str, candidates: List[_IndexedCandidate], settings: Settings) -> np.ndarray:
    corpus = [c.text for c in candidates]
    if not corpus:
        return np.array([], dtype="float32")

    # Optional dense sentence-transformers + FAISS path
    if settings.EMBEDDING_BACKEND == "sentence_transformers":
        try:
            model = _get_sentence_transformer(settings.SENTENCE_TRANSFORMER_MODEL)
            doc_vecs = np.asarray(model.encode(corpus, normalize_embeddings=True), dtype="float32")
            q_vec = np.asarray(model.encode([query_text], normalize_embeddings=True), dtype="float32")
            if HAS_FAISS and doc_vecs.shape[0] > 0:
                index = faiss.IndexFlatIP(doc_vecs.shape[1])
                index.add(doc_vecs)
                scores, indices = index.search(q_vec, len(corpus))
                aligned = np.zeros(len(corpus), dtype="float32")
                for score, idx in zip(scores[0], indices[0]):
                    if 0 <= idx < len(corpus):
                        aligned[idx] = float(score)
                return aligned
            return (doc_vecs @ q_vec[0]).astype("float32")
        except Exception:
            # Fall back transparently to lightweight TF-IDF + FAISS
            pass

    vectorizer = TfidfVectorizer(ngram_range=(1, 2), stop_words="english", max_features=4096)
    try:
        doc_matrix = vectorizer.fit_transform(corpus).toarray().astype("float32")
        q_matrix = vectorizer.transform([query_text]).toarray().astype("float32")
    except ValueError:
        # Handle tiny/stopword-only inputs
        vectorizer = TfidfVectorizer(ngram_range=(1, 2), max_features=2048)
        doc_matrix = vectorizer.fit_transform(corpus).toarray().astype("float32")
        q_matrix = vectorizer.transform([query_text]).toarray().astype("float32")

    # L2-normalize rows for cosine similarity via inner product
    doc_norms = np.linalg.norm(doc_matrix, axis=1, keepdims=True)
    doc_norms[doc_norms == 0] = 1.0
    doc_vecs = doc_matrix / doc_norms

    q_norm = np.linalg.norm(q_matrix, axis=1, keepdims=True)
    q_norm[q_norm == 0] = 1.0
    q_vec = q_matrix / q_norm

    if HAS_FAISS and doc_vecs.shape[0] > 0 and doc_vecs.shape[1] > 0:
        index = faiss.IndexFlatIP(doc_vecs.shape[1])
        index.add(doc_vecs)
        scores, indices = index.search(q_vec, len(corpus))
        aligned = np.zeros(len(corpus), dtype="float32")
        for score, idx in zip(scores[0], indices[0]):
            if 0 <= idx < len(corpus):
                aligned[idx] = float(score)
        return aligned

    return (doc_vecs @ q_vec[0]).astype("float32")


def retrieve_context(
    db: Session,
    user_id: str,
    query_text: str,
    settings: Settings,
    document_id: Optional[str] = None,
    top_k: int = 5,
) -> List[SourceReference]:
    """
    Retrieve top-k relevant document chunks and structured tables grounded in uploaded reports.
    """
    candidates = _build_candidates(db, user_id=user_id, document_id=document_id)
    if not candidates:
        return []

    scores = _score_candidates(query_text, candidates, settings)
    query_lower = query_text.lower()

    # Boost structured summary slightly for broad summary/range/previous questions
    boosted_indices = list(range(len(candidates)))
    for i, cand in enumerate(candidates):
        if cand.source_label == "Structured Lab Table" and any(
            kw in query_lower for kw in ("range", "outside", "abnormal", "high", "low", "summary", "explain", "previous", "doctor", "report", "value", "test")
        ):
            scores[i] = max(float(scores[i]), 0.15) + 0.12

    boosted_indices.sort(key=lambda idx: float(scores[idx]), reverse=True)

    results: List[SourceReference] = []
    for idx in boosted_indices[:top_k]:
        cand = candidates[idx]
        score = round(float(scores[idx]), 3)
        snippet = cand.text[:420] + ("..." if len(cand.text) > 420 else "")
        results.append(
            SourceReference(
                document_id=cand.document_id,
                document_title=cand.document_title,
                report_date=cand.report_date,
                source_label=cand.source_label,
                snippet=snippet,
                relevance_score=score,
            )
        )
    return results
