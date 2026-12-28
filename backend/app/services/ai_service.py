"""
AI & Educational Explanation Service for MediAssist AI.

Supports:
1. Configurable server-side LLM providers (OpenAI, Gemini, Anthropic, Ollama, OpenAI-compatible).
2. Honest, clearly-labeled Rule-Based Educational Fallback when no provider key is configured.
3. Strict Responsible AI guardrails: no diagnosis, no treatment advice, no invented lab values/ranges,
   and explicit separation of extracted document facts vs educational explanations.
"""

import json
import re
from typing import Dict, List, Optional, Tuple

import httpx
from sqlalchemy.orm import Session

from app.models.db_models import LabMeasurement, MedicalDocument
from app.schemas.chat import SourceReference
from app.services.translation_service import translate_educational_explanation
from app.utils.config import Settings
from app.utils.lab_reference import canonicalize_test_name, get_educational_summary

SYSTEM_SAFETY_PROMPT = (
    "You are MediAssist AI, an educational healthcare information assistant. "
    "Follow these strict safety rules:\n"
    "1. NEVER diagnose a disease, condition, or illness.\n"
    "2. NEVER prescribe medications, recommend treatment changes, or advise stopping any medication.\n"
    "3. NEVER invent laboratory numbers, units, dates, or reference ranges that are not explicitly in the provided context.\n"
    "4. Clearly separate 'Extracted Report Facts' from 'General Educational Explanation'.\n"
    "5. If requested information is missing from the provided report context, explicitly state that it could not be found in the uploaded documents.\n"
    "6. Always cite source document names/labels when referencing values.\n"
    "7. Remind the user to consult a qualified healthcare professional for medical interpretation."
)


async def _call_configured_llm(system_prompt: str, user_prompt: str, settings: Settings) -> str:
    """Invoke the configured server-side LLM provider via HTTPS API."""
    provider = settings.AI_PROVIDER
    timeout = httpx.Timeout(40.0, connect=10.0)

    async with httpx.AsyncClient(timeout=timeout) as client:
        if provider in ("openai", "openai_compatible"):
            base_url = (settings.AI_BASE_URL or "https://api.openai.com/v1").rstrip("/")
            model = settings.AI_MODEL or "gpt-4o-mini"
            resp = await client.post(
                f"{base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {settings.AI_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": model,
                    "temperature": 0.2,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                },
            )
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"].strip()

        if provider == "gemini":
            model = settings.AI_MODEL or "gemini-2.0-flash"
            base_url = (settings.AI_BASE_URL or "https://generativelanguage.googleapis.com/v1beta").rstrip("/")
            resp = await client.post(
                f"{base_url}/models/{model}:generateContent",
                params={"key": settings.AI_API_KEY},
                headers={"Content-Type": "application/json"},
                json={
                    "systemInstruction": {"parts": [{"text": system_prompt}]},
                    "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
                    "generationConfig": {"temperature": 0.2},
                },
            )
            resp.raise_for_status()
            data = resp.json()
            parts = data["candidates"][0]["content"]["parts"]
            return "\n".join(p.get("text", "") for p in parts).strip()

        if provider == "anthropic":
            model = settings.AI_MODEL or "claude-3-5-haiku-latest"
            base_url = (settings.AI_BASE_URL or "https://api.anthropic.com/v1").rstrip("/")
            resp = await client.post(
                f"{base_url}/messages",
                headers={
                    "x-api-key": settings.AI_API_KEY,
                    "anthropic-version": "2023-06-01",
                    "Content-Type": "application/json",
                },
                json={
                    "model": model,
                    "max_tokens": 1400,
                    "temperature": 0.2,
                    "system": system_prompt,
                    "messages": [{"role": "user", "content": user_prompt}],
                },
            )
            resp.raise_for_status()
            data = resp.json()
            return "\n".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text").strip()

        if provider == "ollama":
            base_url = (settings.AI_BASE_URL or "http://localhost:11434").rstrip("/")
            model = settings.AI_MODEL or "llama3.1"
            resp = await client.post(
                f"{base_url}/api/chat",
                json={
                    "model": model,
                    "stream": False,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                },
            )
            resp.raise_for_status()
            data = resp.json()
            return data["message"]["content"].strip()

    raise ValueError(f"Unsupported AI provider: {provider}")


def _format_facts_block(measurements: List[LabMeasurement]) -> str:
    if not measurements:
        return "No structured laboratory measurements were extracted from this report."
    lines = []
    for m in measurements:
        unit_str = f" {m.unit}" if m.unit else ""
        ref_str = m.reference_range or "Not Provided in Report"
        ver_str = "Verified" if m.is_verified else "Pending User Verification"
        lines.append(
            f"- {m.test_name}: {m.reported_value}{unit_str} | Reference Range: {ref_str} | Status: {m.status} | [{ver_str}; {m.source_reference}]"
        )
    return "\n".join(lines)


def _rule_based_report_explanation(
    doc: MedicalDocument,
    measurements: List[LabMeasurement],
    focus_question: Optional[str] = None,
) -> str:
    """
    Generate a transparent, clearly labeled English rule-based educational explanation.
    """
    above = [m for m in measurements if m.status == "Above Range"]
    below = [m for m in measurements if m.status == "Below Range"]
    within = [m for m in measurements if m.status == "Within Range"]
    unknown = [m for m in measurements if m.status == "Unable to Determine"]
    unverified_count = sum(1 for m in measurements if not m.is_verified)

    sections: List[str] = []
    sections.append(
        "### Mode Notice\n"
        "Generated using **Rule-Based Educational Mode** (no Generative AI API key is configured). "
        "All numbers, units, and reference intervals below are reproduced strictly from your uploaded report."
    )

    if unverified_count > 0:
        sections.append(
            f"> **Verification Note:** {unverified_count} measurement(s) have not yet been marked as verified by you. "
            "Confirm OCR/extracted values against the original document before relying on this summary."
        )

    sections.append(
        "### 1. Extracted Report Facts (Strictly From Document)\n"
        f"- **Document:** {doc.title} (`{doc.original_filename}`)\n"
        f"- **Report Date:** {doc.report_date or 'Not detected in document'}\n"
        f"- **Total Extracted Tests:** {len(measurements)} "
        f"({len(within)} Within Range, {len(above)} Above Range, {len(below)} Below Range, {len(unknown)} Unable to Determine)\n\n"
        + _format_facts_block(measurements)
    )

    edu_lines: List[str] = ["### 2. General Educational Overview (Non-Diagnostic)"]
    if not measurements:
        edu_lines.append(
            "No structured laboratory rows were extracted from this document, so a test-by-test educational breakdown cannot be generated yet. "
            "Review the extracted raw text or add verified values in the Analyzer table."
        )
    else:
        if above or below:
            flagged = above + below
            edu_lines.append(
                "**Values Outside the Report's Printed Reference Range:**\n"
                + "\n".join(
                    f"- **{m.test_name}** (`{m.reported_value}{(' ' + m.unit) if m.unit else ''}`) is **{m.status}** compared to the report's printed interval (`{m.reference_range}`)."
                    for m in flagged
                )
            )
        else:
            edu_lines.append("None of the parsed measurements with valid reference intervals fell outside the report's printed ranges.")

        if unknown:
            edu_lines.append(
                "**Measurements Marked 'Unable to Determine':**\n"
                + "\n".join(
                    f"- **{m.test_name}** (`{m.reported_value}{(' ' + m.unit) if m.unit else ''}`) could not be compared because no valid numeric reference interval was found in the uploaded document."
                    for m in unknown
                )
            )

        edu_lines.append("**What These Laboratory Tests Generally Measure:**")
        seen_canon = set()
        for m in measurements:
            if m.canonical_name in seen_canon:
                continue
            seen_canon.add(m.canonical_name)
            info = get_educational_summary(m.test_name)
            if info:
                display_name, desc, panel = info
                edu_lines.append(f"- **{display_name}** *({panel})*: {desc}")
            else:
                edu_lines.append(
                    f"- **{m.test_name}**: Educational glossary details are not stored locally for this specific marker; ask your clinician what it evaluates in your care context."
                )

    if focus_question:
        edu_lines.append(f"\n**Your Focus Question:** _{focus_question}_\nDiscuss how your specific values relate to your medical history during your clinician visit.")

    sections.append("\n\n".join(edu_lines))
    sections.append(
        "### 3. Next Steps for Your Healthcare Conversation\n"
        "- Share both the original uploaded report and any noted questions with a qualified clinician.\n"
        "- Laboratory reference intervals vary across labs, instruments, and patient context, and a single out-of-range reading is not a diagnosis."
    )

    return "\n\n".join(sections)


async def generate_report_explanation(
    doc: MedicalDocument,
    measurements: List[LabMeasurement],
    language: str,
    settings: Settings,
    focus_question: Optional[str] = None,
) -> Tuple[str, str, bool, bool, Optional[str]]:
    """
    Generate educational report explanation (with live Telugu/Hindi translation support).
    Returns (text, mode, is_generative_ai, translation_available, translation_notice).
    """
    if settings.is_ai_configured:
        lang_instruction = {
            "english": "Respond in clear, compassionate plain English.",
            "telugu": (
                "Write the educational explanation prose in Telugu (తెలుగు), EXCEPT you MUST preserve all "
                "laboratory test names, numerical reported values, measurement units, and reference ranges in their exact original form."
            ),
            "hindi": (
                "Write the educational explanation prose in Hindi (हिन्दी), EXCEPT you MUST preserve all "
                "laboratory test names, numerical reported values, measurement units, and reference ranges in their exact original form."
            ),
        }.get(language, "Respond in clear plain English.")

        facts_block = _format_facts_block(measurements)
        prompt = (
            f"Document Title: {doc.title}\n"
            f"Report Date: {doc.report_date or 'Not Detected'}\n"
            f"Extraction Method: {doc.extraction_method}\n\n"
            f"VERIFIED / EXTRACTED REPORT FACTS:\n{facts_block}\n\n"
            f"EXCERPT OF DOCUMENT TEXT:\n{(doc.extracted_text or '')[:3500]}\n\n"
            f"Task: Provide a structured educational explanation with two clearly separated sections: "
            f"(1) Extracted Report Facts, and (2) Educational Explanation. {lang_instruction}"
        )
        if focus_question:
            prompt += f"\nUser focus question: {focus_question}"

        try:
            text = await _call_configured_llm(SYSTEM_SAFETY_PROMPT, prompt, settings)
            return text, f"llm_provider ({settings.AI_PROVIDER})", True, True, None
        except Exception as exc:
            english_md = _rule_based_report_explanation(doc, measurements, focus_question)
            final_md, trans_avail, trans_notice, trans_prov = await translate_educational_explanation(
                english_md, language, measurements, doc.title, doc.report_date, settings
            )
            mode = "rule_based_educational_fallback" + (f" + {trans_prov}" if trans_avail and language != "english" else "")
            prefix_notice = f"Configured AI provider ({settings.AI_PROVIDER}) call failed ({type(exc).__name__}); fell back to rule-based mode."
            combined_notice = f"{prefix_notice} {trans_notice}" if trans_notice else prefix_notice
            return final_md, mode, False, trans_avail, combined_notice

    english_md = _rule_based_report_explanation(doc, measurements, focus_question)
    final_md, trans_avail, trans_notice, trans_prov = await translate_educational_explanation(
        english_md, language, measurements, doc.title, doc.report_date, settings
    )
    mode = "rule_based_educational_fallback" + (f" + {trans_prov}" if trans_avail and language != "english" else "")
    return final_md, mode, False, trans_avail, trans_notice


def _rule_based_chat_answer(
    db: Session,
    user_id: str,
    query: str,
    sources: List[SourceReference],
    document_id: Optional[str],
) -> str:
    """
    Honest, strictly document-grounded rule-based educational response when no LLM key is configured.
    """
    docs_query = db.query(MedicalDocument).filter(MedicalDocument.user_id == user_id)
    if document_id:
        docs_query = docs_query.filter(MedicalDocument.id == document_id)
    docs = docs_query.order_by(MedicalDocument.report_date.desc(), MedicalDocument.created_at.desc()).all()

    if not docs:
        return (
            "**[Rule-Based Educational Mode — No Generative AI Provider Configured]**\n\n"
            "No uploaded medical reports were found in your workspace yet. Please upload a PDF or image report first so I can answer questions grounded in your documents."
        )

    all_measurements: List[Tuple[MedicalDocument, LabMeasurement]] = []
    for d in docs:
        for m in d.measurements:
            all_measurements.append((d, m))

    q = query.lower().strip()

    # Check if query asks about a specific lab test
    matched_tests: List[Tuple[MedicalDocument, LabMeasurement]] = []
    for d, m in all_measurements:
        if m.test_name.lower() in q or m.canonical_name.replace("_", " ") in q:
            matched_tests.append((d, m))
        else:
            # Check individual significant tokens (>= 3 chars)
            tokens = [t for t in re.split(r"[^a-z0-9]+", m.test_name.lower()) if len(t) >= 3]
            if any(re.search(rf"\b{re.escape(tok)}\b", q) for tok in tokens):
                matched_tests.append((d, m))

    header = "**[Rule-Based Document-Grounded Educational Mode — No Generative AI Provider Configured]**\n\n"

    # Case 1: Questions about previous / earlier reports
    if any(kw in q for kw in ("previous report", "earlier report", "older report", "past report", "history")):
        if len(docs) < 2 and not document_id:
            return (
                header
                + f"Only one report is currently stored (**{docs[0].title}**, dated `{docs[0].report_date or 'Not Detected'}`). "
                "No earlier/previous report was found in your uploaded documents."
            )
        previous_docs = docs[1:] if len(docs) > 1 else [docs[0]]
        lines: List[str] = []
        for idx, target_doc in enumerate(previous_docs):
            prefix = "Previous Report" if idx == 0 else "Earlier Archived Report"
            lines.append(
                f"**{prefix} — {target_doc.title}** (Report Date: `{target_doc.report_date or 'Not Detected'}`):"
            )
            ms = target_doc.measurements
            if ms:
                for m in ms[:12]:
                    u = f" {m.unit}" if m.unit else ""
                    lines.append(
                        f"- **{m.test_name}**: `{m.reported_value}{u}` (Ref: `{m.reference_range or 'Not Provided'}`, Status: **{m.status}**) — *Source: {target_doc.title}, {m.source_reference}*"
                    )
            else:
                lines.append((target_doc.extracted_text or "No readable text found.")[:500])
            lines.append("")
        return header + "\n".join(lines).strip()

    # Case 2: Out-of-range values
    if any(kw in q for kw in ("outside", "out of range", "abnormal", "high", "low", "elevated", "flagged")):
        flagged = [(d, m) for d, m in all_measurements if m.status in ("Above Range", "Below Range")]
        unknown = [(d, m) for d, m in all_measurements if m.status == "Unable to Determine"]
        if not all_measurements:
            return header + "No structured laboratory measurements were found in the selected report(s) to evaluate against reference ranges."
        lines: List[str] = []
        if flagged:
            lines.append("Based on the reference ranges printed in your uploaded report(s), these measurements are outside range:")
            for d, m in flagged:
                u = f" {m.unit}" if m.unit else ""
                lines.append(
                    f"- **{m.test_name}**: `{m.reported_value}{u}` — **{m.status}** (Report Range: `{m.reference_range}`) · *Source: {d.title} ({d.report_date or 'undated'}), {m.source_reference}*"
                )
        else:
            lines.append("None of the extracted measurements with valid reference intervals fell outside the report's printed ranges.")
        if unknown:
            lines.append("\nAdditionally, these measurements could not be compared (`Unable to Determine`) due to missing or unparseable reference intervals:")
            for d, m in unknown:
                lines.append(f"- **{m.test_name}**: `{m.reported_value}` · *Source: {d.title}*")
        return header + "\n".join(lines)

    # Case 3: Doctor questions
    if any(kw in q for kw in ("doctor", "question", "ask", "consultation", "appointment", "discuss")):
        questions = _build_deterministic_questions(docs[0], docs[0].measurements)
        return (
            header
            + f"Here are educational discussion questions grounded in **{docs[0].title}** (`{docs[0].report_date or 'undated'}`):\n"
            + "\n".join(f"{idx}. {question}" for idx, question in enumerate(questions, start=1))
        )

    # Case 4: Specific test explanation or lookup
    if matched_tests or any(kw in q for kw in ("what does", "measure", "mean", "explain this test")):
        if matched_tests:
            lines = ["Here is what was found in your uploaded report(s) along with general educational context:"]
            seen = set()
            for d, m in matched_tests:
                key = (d.id, m.id)
                if key in seen:
                    continue
                seen.add(key)
                u = f" {m.unit}" if m.unit else ""
                info = get_educational_summary(m.test_name)
                edu_desc = info[1] if info else "General educational glossary entry is not available locally for this exact test name."
                lines.append(
                    f"- **{m.test_name}** in **{d.title}** (`{d.report_date or 'undated'}`): "
                    f"Reported `{m.reported_value}{u}` (Ref: `{m.reference_range or 'Not Provided'}`, Status: **{m.status}**). "
                    f"\n  *What it measures:* {edu_desc}"
                )
            return header + "\n".join(lines)

        # Check if user asked about a test from glossary that isn't in their report
        canon = canonicalize_test_name(query)
        info = get_educational_summary(canon)
        if info and canon != re.sub(r"[^a-z0-9]+", "_", q).strip("_"):
            return (
                header
                + f"I could not find **{info[0]}** recorded in your uploaded report(s). "
                f"In general medical education ({info[2]}): {info[1]}"
            )

    # Case 5: Summarize / Explain report
    if any(kw in q for kw in ("summarize", "summary", "explain my", "overview", "report")):
        target_doc = docs[0]
        summary, _, _ = _rule_based_report_explanation(target_doc, target_doc.measurements, "english")
        return summary

    # Case 6: General RAG lookup — check relevance scores AND specific term overlap!
    generic_query_words = {
        "what", "does", "did", "how", "when", "where", "which", "who", "why", "the", "and",
        "for", "are", "was", "were", "with", "from", "this", "that", "these", "those",
        "have", "has", "had", "show", "shows", "tell", "give", "find", "about", "there",
        "report", "reports", "document", "documents", "scan", "test", "tests", "result",
        "results", "value", "values", "level", "levels", "say", "says", "mentioned", "mention",
    }
    query_terms = [
        tok for tok in re.split(r"[^a-z0-9]+", q)
        if len(tok) >= 3 and tok not in generic_query_words
    ]
    top_score = max((s.relevance_score for s in sources), default=0.0)
    combined_snippets = " ".join(s.snippet.lower() for s in sources[:3])
    term_hit = any(re.search(rf"\b{re.escape(t)}\b", combined_snippets) for t in query_terms) if query_terms else (top_score >= 0.08)

    if not sources or top_score < 0.06 or (query_terms and not term_hit):
        return (
            header
            + "I could not find relevant information matching your question in the uploaded medical document(s). "
            "Try asking about specific test names present in your report, out-of-range values, a report summary, or questions to ask your doctor."
        )

    lines = ["Here are the most relevant excerpts found in your uploaded document(s):"]
    for src in sources[:3]:
        if src.relevance_score <= 0.01:
            continue
        lines.append(
            f"- **{src.document_title}** (`{src.report_date or 'undated'}` — *{src.source_label}*):\n  > {src.snippet.replace(chr(10), ' ')}"
        )
    if len(lines) == 1:
        return (
            header
            + "I could not find matching information in your uploaded documents for that query."
        )
    return header + "\n".join(lines)


async def generate_chat_answer(
    db: Session,
    user_id: str,
    query: str,
    sources: List[SourceReference],
    settings: Settings,
    document_id: Optional[str] = None,
) -> Tuple[str, str, bool, Optional[str]]:
    """
    Generate a document-grounded response using retrieved RAG sources.
    Returns (answer, mode, is_generative_ai, configuration_notice).
    """
    if settings.is_ai_configured:
        if not sources:
            return (
                "No uploaded medical documents were found to ground an answer. Please upload a laboratory report first.",
                f"llm_provider ({settings.AI_PROVIDER})",
                True,
                None,
            )

        context_blocks = []
        for idx, s in enumerate(sources, start=1):
            context_blocks.append(
                f"[Source {idx}] Document: {s.document_title} | Date: {s.report_date or 'Not Detected'} | Section: {s.source_label}\n{s.snippet}"
            )
        context_text = "\n\n---\n\n".join(context_blocks)

        prompt = (
            f"RETRIEVED DOCUMENT CONTEXT:\n{context_text}\n\n"
            f"USER QUESTION: {query}\n\n"
            "Instructions: Answer strictly using the retrieved document context and general non-diagnostic medical education. "
            "Cite sources like [Source 1]. If the answer is not in the retrieved context, clearly state that it could not be found in the uploaded documents."
        )
        try:
            answer = await _call_configured_llm(SYSTEM_SAFETY_PROMPT, prompt, settings)
            return answer, f"llm_provider ({settings.AI_PROVIDER})", True, None
        except Exception as exc:
            fallback = _rule_based_chat_answer(db, user_id, query, sources, document_id)
            notice = f"Configured AI provider ({settings.AI_PROVIDER}) call failed ({type(exc).__name__}); using rule-based document retrieval fallback."
            return fallback, "rule_based_educational_fallback", False, notice

    answer = _rule_based_chat_answer(db, user_id, query, sources, document_id)
    notice = (
        "No external Generative AI provider API key is configured in backend/.env. "
        "Responses are generated by a deterministic, clearly labeled rule-based document-grounded assistant."
    )
    return answer, "rule_based_educational_fallback", False, notice


def _build_deterministic_questions(doc: MedicalDocument, measurements: List[LabMeasurement]) -> List[str]:
    """Generate non-diagnostic educational discussion questions grounded in extracted measurements."""
    questions: List[str] = []
    flagged = [m for m in measurements if m.status in ("Above Range", "Below Range")]
    unknown = [m for m in measurements if m.status == "Unable to Determine"]

    for m in flagged[:4]:
        u = f" {m.unit}" if m.unit else ""
        questions.append(
            f"My {m.test_name} was reported as {m.reported_value}{u} ({m.status} relative to {m.reference_range}). "
            "What factors could influence this measurement in my overall health context?"
        )

    for m in unknown[:2]:
        u = f" {m.unit}" if m.unit else ""
        questions.append(
            f"No reference range was listed in this report for {m.test_name} ({m.reported_value}{u}). "
            "What reference interval applies to me for this test?"
        )

    if measurements:
        questions.append(
            f"Looking at the full {doc.category} report dated {doc.report_date or 'on file'}, are there any follow-up tests or repeat timelines you recommend?"
        )
    else:
        questions.append(
            f"Could we review the attached {doc.title} document together and clarify the key findings?"
        )

    questions.append("Are there lifestyle, hydration, fasting, or timing factors to keep in mind before any future lab work?")
    return questions


async def generate_consultation_prep(
    doc: MedicalDocument,
    measurements: List[LabMeasurement],
    settings: Settings,
    focus_notes: Optional[str] = None,
) -> Tuple[str, List[str], str, bool]:
    """
    Generate structured consultation summary + educational doctor questions.
    Returns (summary_text, questions, mode_label, is_generative_ai).
    """
    facts = _format_facts_block(measurements)
    summary_text = (
        f"Report: {doc.title} ({doc.original_filename})\n"
        f"Report Date: {doc.report_date or 'Not Detected'} | Category: {doc.category}\n"
        f"Extraction Method: {doc.extraction_method}\n\n"
        f"Extracted Measurements:\n{facts}"
    )

    if settings.is_ai_configured:
        prompt = (
            f"REPORT FACTS:\n{summary_text}\n\n"
            f"User notes/concerns: {focus_notes or 'None specified'}\n\n"
            "Generate strictly JSON with keys 'summary' (a concise neutral factual summary string) and "
            "'questions' (a JSON array of 4 to 6 concise, polite, non-diagnostic educational questions the patient can ask their doctor). "
            "Do not diagnose or suggest treatments."
        )
        try:
            raw = await _call_configured_llm(SYSTEM_SAFETY_PROMPT, prompt, settings)
            # Extract JSON block safely
            m = re.search(r"\{[\s\S]*\}", raw)
            if m:
                parsed = json.loads(m.group(0))
                ai_summary = str(parsed.get("summary") or summary_text).strip()
                ai_questions = [str(q).strip() for q in parsed.get("questions", []) if str(q).strip()]
                if ai_questions:
                    return ai_summary, ai_questions, f"llm_provider ({settings.AI_PROVIDER})", True
        except Exception:
            pass

    questions = _build_deterministic_questions(doc, measurements)
    if focus_notes:
        questions.insert(0, f"Regarding my note ('{focus_notes.strip()}'): how does this connect to the findings in this report?")
    return summary_text, questions, "rule_based_educational_fallback", False
