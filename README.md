# MediAssist AI

**Intelligent Medical Document Understanding and Personalized Healthcare Support Platform**  
*Built for the OpenVerse 2026 Hackathon*

> **Tagline:** *"Understand Your Reports. Organize Your Health Records. Prepare for Better Healthcare Conversations."*

> **Medical Disclaimer:** MediAssist AI provides educational information only and does not replace professional medical advice, diagnosis or treatment. Consult a qualified healthcare professional for medical decisions.

---

## 1. Project Overview

MediAssist AI is a full-stack healthcare document literacy platform built with **React + Vite + Tailwind CSS** on the frontend and **FastAPI + SQLAlchemy + SQLite + PyMuPDF + Tesseract OCR + FAISS/TF-IDF RAG** on the backend.

It enables users to upload laboratory reports (digital PDFs or scanned JPG/PNG images), deterministically extract test measurements with exact source references, verify or edit extracted rows side-by-side against the original uploaded report, view reference-range comparisons without invented bounds, generate educational explanations, and ask document-grounded questions.

---

## 2. Features

### Core Implemented Workflow
1. **Landing Page (`/`)**: Branding, tagline, feature overview, architecture workflow, Responsible AI commitments, light/dark toggle.
2. **Healthcare Dashboard (`/dashboard`)**: Live metrics aggregated from SQLite (`total_reports`, `total_measurements`, `verified_measurements`, `reports_pending_review`), categories, recent uploads, and processing activity logs.
3. **Upload Medical Report (`/upload`)**: Drag-and-drop interface validating extension (`PDF`, `JPG`, `JPEG`, `PNG`), size (`<= 15 MB`), and binary magic header bytes with upload progress and pipeline status.
4. **AI Medical Report Analyzer (`/analyzer`)**:
   - Digital PDF word-row reconstruction via **PyMuPDF** (`fitz`) and automatic **Pillow + Tesseract OCR** fallback for scanned PDFs and images.
   - Deterministic laboratory measurement parser extracting test name, reported value, unit, reference interval, date, and exact page/line source.
   - Strict status classification (`Below Range`, `Within Range`, `Above Range`, `Unable to Determine`) — **never invents missing reference ranges**.
   - Inline verification editor (`PUT /api/reports/{report_id}/verify`) + side-by-side original document comparison (`GET /api/reports/{report_id}/file`).
   - **"Explain My Report"** button (`POST /api/reports/{report_id}/explain`) separating extracted facts from educational explanations.
5. **Personalized AI Assistant (`/assistant`)**: Document-grounded conversational Q&A backed by FAISS/TF-IDF chunk + table retrieval (`POST /api/chat`), displaying source references and clearly flagging when no external LLM key is configured.
6. **My Medical Records (`/records`)**: Search, category filtering, date sorting, processing-log details modal, and safe record + file deletion.
7. **Health Timeline (`/timeline`)**: Chronological report timeline and historical comparisons displayed **only when canonical test identity and normalized units match**, with no disease-progression claims.
8. **Multilingual Explanation (`/multilingual`)**: Language selector (`English`, `Telugu`, `Hindi`) preserving original test names, numbers, units, and intervals, and displaying an honest limitation notice when no external AI/translation key is configured.
9. **Doctor Consultation Preparation (`/consultation`)**: Structured factual summary, editable educational doctor discussion questions, persistent consultation notes in SQLite, and print view.

---

## 3. Technology Stack

- **Frontend:** React 19, Vite, JavaScript, HTML5, CSS3, Tailwind CSS, React Router, Axios, Lucide Icons
- **Backend:** Python 3.10+, FastAPI, Uvicorn, Pydantic, SQLAlchemy
- **Database:** SQLite (`mediassist.db`, PostgreSQL-ready via `DATABASE_URL`)
- **Document Processing:** PyMuPDF (`fitz`), Tesseract OCR (`pytesseract`), Pillow (`PIL`)
- **AI / RAG:** Configurable LLM provider (`openai`, `gemini`, `anthropic`, `ollama`, `openai_compatible`), FAISS (`IndexFlatIP`) + `scikit-learn` TF-IDF retrieval (with optional `sentence-transformers`), plus clearly labeled deterministic Rule-Based Educational Mode fallback

---

## 4. Folder Structure

```text
MediAssist-AI/
├── frontend/
│   ├── index.html
│   ├── package.json
│   ├── .env
│   ├── .env.example
│   └── src/
│       ├── components/
│       ├── pages/
│       ├── services/
│       ├── styles/
│       ├── App.jsx
│       └── main.jsx
├── backend/
│   ├── main.py
│   ├── requirements.txt
│   ├── .env.example
│   ├── app/
│   │   ├── api/
│   │   ├── database/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   └── utils/
│   └── uploads/
├── sample_reports/
│   ├── generate_samples.py
│   ├── synthetic_cbc_lipid_panel_2026_06.pdf
│   ├── synthetic_followup_metabolic_panel_2026_10.pdf
│   ├── synthetic_thyroid_vitamin_scan_2026_11.png
│   └── README.txt
├── README.md
└── .gitignore
```

---

## 5. Installation Requirements

- **Python** 3.10+
- **Node.js** 18+ and **npm**
- **Tesseract OCR** (required for scanned PDFs and JPG/PNG image uploads):
  - Windows: Install from UB Mannheim Tesseract OCR (`C:\Program Files\Tesseract-OCR\tesseract.exe` is auto-detected)
  - macOS: `brew install tesseract`
  - Ubuntu/Debian: `sudo apt-get install tesseract-ocr`

---

## 6. Backend Setup & Database Initialization

```powershell
cd MediAssist-AI/backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
python -m app.database.init_db
```

*(On macOS/Linux, activate with `source .venv/bin/activate` and copy with `cp .env.example .env`.)*

### Generate Synthetic Sample Reports (if not already present)

```powershell
cd MediAssist-AI
.\backend\.venv\Scripts\python.exe sample_reports/generate_samples.py
```

---

## 7. Frontend Setup

```powershell
cd MediAssist-AI/frontend
npm install
copy .env.example .env
```

---

## 8. Environment Variables

### Backend (`MediAssist-AI/backend/.env`)
| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./mediassist.db` | SQLite path or PostgreSQL URL (`postgresql+psycopg2://...`) |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Allowed frontend origins |
| `MAX_FILE_SIZE_MB` | `15` | Upload file size limit |
| `TESSERACT_CMD` | Auto-detected | Full path to `tesseract` executable if not on `PATH` |
| `AI_PROVIDER` | `none` | `none`, `openai`, `gemini`, `anthropic`, `openai_compatible`, `ollama` |
| `AI_API_KEY` | *(empty)* | Server-side API key (never exposed to frontend) |
| `AI_MODEL` | *(empty)* | Optional model override (e.g. `gpt-4o-mini`, `gemini-2.0-flash`) |
| `AI_BASE_URL` | *(empty)* | Optional custom base URL for Ollama / OpenAI-compatible endpoints |
| `EMBEDDING_BACKEND` | `tfidf_faiss` | `tfidf_faiss` (lightweight offline) or `sentence_transformers` |

### Frontend (`MediAssist-AI/frontend/.env`)
| Variable | Default | Description |
|---|---|---|
| `VITE_API_BASE_URL` | `http://localhost:8000` | FastAPI backend URL |

---

## 9. How to Run Both Servers

**Terminal 1 — Start FastAPI Backend (`http://localhost:8000`):**
```powershell
cd MediAssist-AI/backend
.\.venv\Scripts\uvicorn.exe main:app --host localhost --port 8000 --reload
```
API docs are available at `http://localhost:8000/docs`.

**Terminal 2 — Start React Frontend (`http://localhost:5173`):**
```powershell
cd MediAssist-AI/frontend
npm run dev
```
Open `http://localhost:5173` in your browser.

---

## 10. How to Test Document Uploads

1. Open `http://localhost:5173/upload`.
2. Upload `sample_reports/synthetic_cbc_lipid_panel_2026_06.pdf`.
3. Inspect the extracted table in **Report Analyzer**, verify/edit any measurement, and click **Explain My Report**.
4. Upload `sample_reports/synthetic_followup_metabolic_panel_2026_10.pdf` and `sample_reports/synthetic_thyroid_vitamin_scan_2026_11.png` (tests Tesseract OCR!).
5. Visit **Health Timeline** to view unit-verified comparisons between June and October 2026.
6. Visit **AI Assistant** and ask `"Which values are outside the report's reference ranges?"` to verify source-grounded citations.

---

## 11. How to Configure the AI Model

By default (`AI_PROVIDER=none`), MediAssist AI operates in a clearly labeled **Rule-Based Educational Mode** so it works out of the box without API keys.  
To enable generative AI synthesis and live Telugu/Hindi translation, update `MediAssist-AI/backend/.env`:

```env
AI_PROVIDER=gemini
AI_API_KEY=your_server_side_api_key
AI_MODEL=gemini-2.0-flash
```
*(Or use `AI_PROVIDER=openai`, `AI_PROVIDER=anthropic`, or `AI_PROVIDER=ollama` for local models.)* Restart the backend server after updating `.env`.

---

## 12. Known Limitations

- **Single-User Prototype Mode:** Uses a single local demo profile (`Single-User Hackathon Demo Mode`) without authentication/authorization. Do not deploy directly with real patient PII/PHI without adding authentication, encryption-at-rest, and HTTPS.
- **OCR Sensitivity:** Blurry, skewed, or handwritten scans reduce Tesseract OCR accuracy; manual verification in the Analyzer table is always recommended.
- **Translation Requirement:** Live Telugu/Hindi explanation prose requires a configured `AI_PROVIDER` API key; otherwise an honest limitation notice is shown instead of fabricated translations.
- **Lab Layout Variance:** Complex multi-page hospital layouts may require adding or adjusting rows via the Analyzer verification UI.

---

## 13. Future Improvements

- Multi-user JWT/OAuth authentication and encrypted cloud object storage
- PostgreSQL + `pgvector` deployment profile
- DICOM / HL7 FHIR structured data import
- Longitudinal trend charts for verified comparable analytes
- Native offline translation models for regional Indian languages
