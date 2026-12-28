"""
Multilingual Educational Translation Service for MediAssist AI.

Supports English, Telugu ('te'), and Hindi ('hi').
Strictly preserves original laboratory test names, numerical values, units,
and reference intervals verbatim using placeholder substitution.

Provider chain (real external translation services only; never fake translations):
1. Google Translate GTX endpoint (via httpx)
2. deep-translator GoogleTranslator
3. MyMemory Translated API (via httpx)
If all external services are unreachable or rate-limited, returns
translation_available=False with an honest limitation notice.
"""

import asyncio
import re
import time
from typing import Dict, List, Optional, Tuple

import httpx

from app.models.db_models import LabMeasurement
from app.utils.config import Settings

try:
    from deep_translator import GoogleTranslator  # type: ignore
    HAS_DEEP_TRANSLATOR = True
except Exception:
    GoogleTranslator = None
    HAS_DEEP_TRANSLATOR = False

LANG_CODE_MAP = {
    "english": "en",
    "telugu": "te",
    "hindi": "hi",
}

LANG_DISPLAY_MAP = {
    "english": "English",
    "telugu": "Telugu (తెలుగు)",
    "hindi": "Hindi (हिन्दी)",
}


def _build_protected_terms(measurements: List[LabMeasurement], doc_title: str, report_date: Optional[str]) -> List[str]:
    """Collect exact medical identifiers, values, units, and reference intervals to preserve verbatim."""
    raw_terms: List[str] = []
    if doc_title:
        raw_terms.append(doc_title.strip())
    if report_date:
        raw_terms.append(report_date.strip())

    for m in measurements:
        if m.test_name:
            raw_terms.append(m.test_name.strip())
        if m.reported_value and m.unit:
            raw_terms.append(f"{m.reported_value.strip()} {m.unit.strip()}")
        if m.reported_value:
            raw_terms.append(m.reported_value.strip())
        if m.unit:
            raw_terms.append(m.unit.strip())
        if m.reference_range:
            raw_terms.append(m.reference_range.strip())

    return sorted({t for t in raw_terms if t and len(t) >= 2}, key=len, reverse=True)


def _protect_line(line: str, protected_terms: List[str]) -> Tuple[str, Dict[str, str]]:
    """Replace backticked spans and medical terms with translator-safe opaque tokens."""
    token_map: Dict[str, str] = {}
    counter = 0

    def _next_token(val: str) -> str:
        nonlocal counter
        tok = f"XZMED{counter:03d}XZ"
        counter += 1
        token_map[tok] = val
        return tok

    working = re.sub(r"`[^`]+`", lambda m: _next_token(m.group(0)), line)

    for term in protected_terms:
        if term in working:
            if re.match(r"^[A-Za-z0-9]+$", term):
                pattern = re.compile(rf"\b{re.escape(term)}\b")
                if pattern.search(working):
                    tok = _next_token(term)
                    working = pattern.sub(tok, working)
            else:
                tok = _next_token(term)
                working = working.replace(term, tok)

    return working, token_map


def _restore_tokens(text: str, token_map: Dict[str, str]) -> str:
    restored = text
    for tok, original in token_map.items():
        restored = re.sub(re.escape(tok), lambda _m, o=original: o, restored, flags=re.I)
    return restored


def _translate_via_gtx(text: str, target_lang_code: str) -> str:
    """Translate text via Google Translate GTX endpoint using httpx POST."""
    with httpx.Client(timeout=15.0) as client:
        resp = client.post(
            "https://translate.googleapis.com/translate_a/single",
            params={
                "client": "gtx",
                "sl": "en",
                "tl": target_lang_code,
                "dt": "t",
            },
            data={"q": text},
            headers={"User-Agent": "Mozilla/5.0"},
        )
        resp.raise_for_status()
        data = resp.json()
        if not isinstance(data, list) or not data or not isinstance(data[0], list):
            raise RuntimeError("Unexpected GTX response format.")
        return "".join(part[0] for part in data[0] if isinstance(part, list) and part and part[0])


def _translate_via_mymemory(text: str, target_lang_code: str) -> str:
    """Fallback translation via MyMemory REST API (for chunks <= 450 chars)."""
    chunks: List[str] = []
    current = ""
    for line in text.splitlines():
        if len(current) + len(line) + 1 > 430 and current:
            chunks.append(current)
            current = line
        else:
            current = f"{current}\n{line}" if current else line
    if current:
        chunks.append(current)

    translated_chunks: List[str] = []
    with httpx.Client(timeout=15.0) as client:
        for i, chunk in enumerate(chunks):
            if i > 0:
                time.sleep(0.25)
            resp = client.get(
                "https://api.mymemory.translated.net/get",
                params={"q": chunk, "langpair": f"en|{target_lang_code}"},
            )
            resp.raise_for_status()
            payload = resp.json()
            status = payload.get("responseStatus")
            if status != 200:
                raise RuntimeError(f"MyMemory returned status {status}")
            translated_chunks.append(payload["responseData"]["translatedText"])
    return "\n".join(translated_chunks)


def _translate_text_resilient(text: str, target_lang_code: str) -> Tuple[str, str]:
    """Try live translation providers in order; return (translated_text, provider_name)."""
    errors: List[str] = []

    # 1. Google GTX endpoint (chunked up to 1600 chars to stay within URL limits)
    try:
        chunks: List[str] = []
        current = ""
        for line in text.splitlines():
            if len(current) + len(line) + 1 > 1600 and current:
                chunks.append(current)
                current = line
            else:
                current = f"{current}\n{line}" if current else line
        if current:
            chunks.append(current)

        out_chunks = []
        for idx, ch in enumerate(chunks):
            if idx > 0:
                time.sleep(0.2)
            out_chunks.append(_translate_via_gtx(ch, target_lang_code))
        return "\n".join(out_chunks), "google_translate_gtx"
    except Exception as exc:
        errors.append(f"GTX:{type(exc).__name__}")

    # 2. deep-translator GoogleTranslator
    if HAS_DEEP_TRANSLATOR and GoogleTranslator is not None:
        try:
            translator = GoogleTranslator(source="en", target=target_lang_code)
            return translator.translate(text) or text, "deep_translator"
        except Exception as exc:
            errors.append(f"DeepTranslator:{type(exc).__name__}")

    # 3. MyMemory API fallback
    try:
        return _translate_via_mymemory(text, target_lang_code), "mymemory_api"
    except Exception as exc:
        errors.append(f"MyMemory:{type(exc).__name__}")

    raise RuntimeError("; ".join(errors))


def _translate_markdown_sync(
    markdown_text: str,
    target_lang_code: str,
    protected_terms: List[str],
) -> Tuple[str, str]:
    """
    Translate Markdown educational prose while keeping Markdown structure and all
    protected medical measurements untouched.
    Returns (translated_markdown, provider_used).
    """
    lines = markdown_text.splitlines()
    out_lines: List[Optional[str]] = []
    segments: List[Tuple[int, str, str, Dict[str, str], str]] = []

    for idx, line in enumerate(lines):
        stripped = line.strip()
        if not stripped:
            out_lines.append("")
            continue

        prefix = ""
        body = stripped
        if body.startswith("### "):
            prefix = "### "
            body = body[4:]
        elif body.startswith("## "):
            prefix = "## "
            body = body[3:]
        elif body.startswith("> "):
            prefix = "> "
            body = body[2:]
        elif body.startswith("- "):
            prefix = "- "
            body = body[2:]
        else:
            m_num = re.match(r"^(\d+\.\s+)(.*)$", body)
            if m_num:
                prefix = m_num.group(1)
                body = m_num.group(2)

        m_bold_only = re.match(r"^\*\*([^*]+)\*\*:?\s*$", body)
        if m_bold_only:
            protected, tmap = _protect_line(m_bold_only.group(1), protected_terms)
            out_lines.append(None)
            segments.append((idx, prefix + "**", protected, tmap, "**"))
            continue

        body_clean = body.replace("**", "")
        protected, tmap = _protect_line(body_clean, protected_terms)
        out_lines.append(None)
        segments.append((idx, prefix, protected, tmap, ""))

    provider_used = "none"
    if segments:
        joined = "\n".join(item[2] for item in segments)
        translated_joined, provider_used = _translate_text_resilient(joined, target_lang_code)
        translated_parts = translated_joined.splitlines()

        if len(translated_parts) != len(segments):
            translated_parts = []
            for item in segments:
                part, provider_used = _translate_text_resilient(item[2], target_lang_code)
                translated_parts.append(part.replace("\n", " "))

        for item, trans_line in zip(segments, translated_parts):
            line_idx, pfx, _orig, tmap, sfx = item
            restored = _restore_tokens(trans_line.strip(), tmap)
            out_lines[line_idx] = f"{pfx}{restored}{sfx}"

    return "\n".join(ln if ln is not None else "" for ln in out_lines), provider_used


async def translate_educational_explanation(
    english_markdown: str,
    target_language: str,
    measurements: List[LabMeasurement],
    doc_title: str,
    report_date: Optional[str],
    settings: Settings,
) -> Tuple[str, bool, Optional[str], str]:
    """
    Translate an English educational explanation to Telugu or Hindi while preserving
    original test names, numbers, units, and reference ranges verbatim.
    """
    lang = target_language.lower().strip()
    if lang == "english":
        return english_markdown, True, None, "native_english"

    target_code = LANG_CODE_MAP.get(lang)
    lang_label = LANG_DISPLAY_MAP.get(lang, target_language.title())
    if not target_code:
        return english_markdown, False, f"Unsupported language '{target_language}'.", "none"

    if getattr(settings, "TRANSLATION_PROVIDER", "auto") == "none":
        return (
            english_markdown,
            False,
            f"Live {lang_label} translation is disabled (TRANSLATION_PROVIDER=none). Original English explanation and preserved measurements are shown below.",
            "disabled",
        )

    protected_terms = _build_protected_terms(measurements, doc_title, report_date)
    try:
        translated_md, provider_used = await asyncio.to_thread(
            _translate_markdown_sync,
            english_markdown,
            target_code,
            protected_terms,
        )
        notice = (
            f"Translated into {lang_label} via {provider_used} with original laboratory test names, "
            "numerical values, measurement units, and reference intervals preserved verbatim."
        )
        return translated_md, True, notice, provider_used
    except Exception as exc:
        notice = (
            f"Live {lang_label} translation service could not be reached ({exc}). "
            "To avoid displaying fake or inaccurate translations, the verified English summary and original "
            "report measurements are shown below instead."
        )
        return english_markdown, False, notice, "unavailable"
