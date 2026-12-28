import { useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  AlertCircle,
  ArrowRight,
  CheckCircle2,
  FileText,
  Image as ImageIcon,
  Loader2,
  ShieldCheck,
  UploadCloud,
} from "lucide-react";
import AppShell from "../components/AppShell";
import { useToast } from "../components/ToastContext";
import { extractErrorMessage, mediAssistApi } from "../services/api";

const ALLOWED_EXTENSIONS = ["pdf", "jpg", "jpeg", "png"];
const MAX_MB = 15;

export default function UploadPage() {
  const navigate = useNavigate();
  const { showToast } = useToast();
  const fileInputRef = useRef(null);

  const [dragActive, setDragActive] = useState(false);
  const [selectedFile, setSelectedFile] = useState(null);
  const [title, setTitle] = useState("");
  const [category, setCategory] = useState("");
  const [reportDate, setReportDate] = useState("");
  const [patientLabel, setPatientLabel] = useState("");

  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [stageLabel, setStageLabel] = useState("");
  const [errorMsg, setErrorMsg] = useState("");
  const [uploadedReport, setUploadedReport] = useState(null);

  const validateFile = (file) => {
    if (!file) return false;
    const ext = file.name.split(".").pop()?.toLowerCase() || "";
    if (!ALLOWED_EXTENSIONS.includes(ext)) {
      const msg = `Unsupported file format '.${ext}'. Allowed formats: PDF, JPG, JPEG, PNG.`;
      setErrorMsg(msg);
      showToast(msg, "error");
      return false;
    }
    if (file.size === 0) {
      const msg = "Selected file is empty.";
      setErrorMsg(msg);
      showToast(msg, "error");
      return false;
    }
    if (file.size > MAX_MB * 1024 * 1024) {
      const msg = `File exceeds maximum allowed size of ${MAX_MB} MB.`;
      setErrorMsg(msg);
      showToast(msg, "error");
      return false;
    }
    setErrorMsg("");
    setSelectedFile(file);
    setUploadedReport(null);
    if (!title) {
      setTitle(file.name.replace(/\.[^.]+$/, "").replace(/[_-]+/g, " "));
    }
    return true;
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      validateFile(e.dataTransfer.files[0]);
    }
  };

  const handleUpload = async (e) => {
    e.preventDefault();
    if (!selectedFile) {
      setErrorMsg("Please select a medical report file (PDF, JPG, JPEG, PNG) first.");
      return;
    }

    setUploading(true);
    setProgress(10);
    setStageLabel("Uploading document securely...");
    setErrorMsg("");

    try {
      const result = await mediAssistApi.uploadReport(
        selectedFile,
        {
          title: title.trim() || undefined,
          category: category.trim() || undefined,
          report_date: reportDate || undefined,
          patient_label: patientLabel.trim() || undefined,
        },
        (evt) => {
          if (evt.total) {
            const pct = Math.min(85, Math.round((evt.loaded / evt.total) * 80));
            setProgress(pct);
            if (pct >= 75) {
              setStageLabel("Extracting text/OCR & parsing laboratory values...");
            }
          }
        }
      );
      setProgress(100);
      setStageLabel("Completed! Indexed for analysis and RAG Q&A.");
      setUploadedReport(result);
      showToast(`Processed "${result.title}" (${result.measurement_count} lab measurements found).`, "success");
    } catch (err) {
      const msg = extractErrorMessage(err, "Upload or document processing failed.");
      setErrorMsg(msg);
      setStageLabel("");
      showToast(msg, "error");
    } finally {
      setUploading(false);
    }
  };

  return (
    <AppShell
      title="Upload Medical Report"
      subtitle="Drag and drop a digital PDF or scanned lab image for deterministic extraction & RAG indexing"
    >
      <div className="grid gap-6 lg:grid-cols-12">
        <form onSubmit={handleUpload} className="saas-card p-6 lg:col-span-8 space-y-6">
          {/* Drag & Drop Zone */}
          <div
            onDragEnter={(e) => {
              e.preventDefault();
              setDragActive(true);
            }}
            onDragOver={(e) => {
              e.preventDefault();
              setDragActive(true);
            }}
            onDragLeave={(e) => {
              e.preventDefault();
              setDragActive(false);
            }}
            onDrop={handleDrop}
            onClick={() => fileInputRef.current?.click()}
            role="button"
            tabIndex={0}
            onKeyDown={(e) => {
              if (e.key === "Enter" || e.key === " ") fileInputRef.current?.click();
            }}
            className={`cursor-pointer rounded-2xl border-2 border-dashed p-8 text-center transition-all ${
              dragActive
                ? "border-tealmed-600 bg-tealmed-50/70 dark:bg-tealmed-700/15"
                : "border-slate-300 hover:border-tealmed-500 hover:bg-slate-50 dark:border-slate-700 dark:hover:bg-navy-800/50"
            }`}
          >
            <input
              ref={fileInputRef}
              type="file"
              accept=".pdf,.jpg,.jpeg,.png"
              className="hidden"
              onChange={(e) => e.target.files?.[0] && validateFile(e.target.files[0])}
            />
            <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-tealmed-50 text-tealmed-700 dark:bg-tealmed-700/20 dark:text-tealmed-500">
              <UploadCloud className="h-7 w-7" />
            </div>
            <p className="mt-4 text-base font-bold text-navy-900 dark:text-white">
              {selectedFile ? selectedFile.name : "Drop your medical report here, or click to browse"}
            </p>
            <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
              Supported formats: <span className="font-semibold">PDF, JPG, JPEG, PNG</span> · Max size: {MAX_MB} MB
            </p>
            {selectedFile && (
              <div className="mt-3 inline-flex items-center gap-2 rounded-full bg-navy-900/5 px-3 py-1 text-xs font-medium text-navy-900 dark:bg-white/10 dark:text-slate-200">
                {selectedFile.name.toLowerCase().endsWith(".pdf") ? (
                  <FileText className="h-3.5 w-3.5 text-tealmed-600" />
                ) : (
                  <ImageIcon className="h-3.5 w-3.5 text-accentpurple-600" />
                )}
                {(selectedFile.size / 1024).toFixed(1)} KB selected
              </div>
            )}
          </div>

          {/* Optional Metadata */}
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="report-title" className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1.5">
                Document Title (Optional)
              </label>
              <input
                id="report-title"
                type="text"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="e.g., Synthetic CBC & Lipid Panel"
                className="input-field"
              />
            </div>

            <div>
              <label htmlFor="report-category" className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1.5">
                Category (Auto-detected if blank)
              </label>
              <select
                id="report-category"
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                className="input-field"
              >
                <option value="">Auto-detect from report contents</option>
                <option value="Complete Blood Count (CBC)">Complete Blood Count (CBC)</option>
                <option value="Lipid Profile">Lipid Profile</option>
                <option value="Metabolic & Glycemic Panel">Metabolic &amp; Glycemic Panel</option>
                <option value="Thyroid Function Panel">Thyroid Function Panel</option>
                <option value="Liver Function Panel">Liver Function Panel</option>
                <option value="Laboratory Report">General Laboratory Report</option>
              </select>
            </div>

            <div>
              <label htmlFor="report-date" className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1.5">
                Report Date (Auto-detected if blank)
              </label>
              <input
                id="report-date"
                type="date"
                value={reportDate}
                onChange={(e) => setReportDate(e.target.value)}
                className="input-field"
              />
            </div>

            <div>
              <label htmlFor="patient-label" className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1.5">
                Patient / Profile Label (Optional)
              </label>
              <input
                id="patient-label"
                type="text"
                value={patientLabel}
                onChange={(e) => setPatientLabel(e.target.value)}
                placeholder="e.g., Aarav Sharma (Synthetic)"
                className="input-field"
              />
            </div>
          </div>

          {/* Progress & Status */}
          {(uploading || progress > 0) && (
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 dark:border-slate-800 dark:bg-navy-950/60 space-y-2">
              <div className="flex items-center justify-between text-xs font-semibold">
                <span className="flex items-center gap-2 text-navy-900 dark:text-white">
                  {uploading ? (
                    <Loader2 className="h-4 w-4 animate-spin text-tealmed-600" />
                  ) : (
                    <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                  )}
                  {stageLabel}
                </span>
                <span className="font-mono">{progress}%</span>
              </div>
              <div className="h-2 w-full overflow-hidden rounded-full bg-slate-200 dark:bg-slate-800">
                <div
                  className="h-full rounded-full bg-tealmed-600 transition-all duration-300"
                  style={{ width: `${progress}%` }}
                />
              </div>
            </div>
          )}

          {errorMsg && (
            <div role="alert" className="flex items-start gap-2.5 rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800 dark:border-rose-800 dark:bg-rose-950/40 dark:text-rose-200">
              <AlertCircle className="h-5 w-5 shrink-0 mt-0.5" />
              <div>
                <p className="font-semibold">Upload Validation / Processing Error</p>
                <p className="text-xs mt-0.5">{errorMsg}</p>
              </div>
            </div>
          )}

          <div className="flex flex-wrap items-center justify-between gap-3">
            <button type="submit" disabled={uploading || !selectedFile} className="btn-primary px-6 py-3">
              {uploading ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Processing Report...
                </>
              ) : (
                <>
                  <UploadCloud className="h-4 w-4" />
                  Upload &amp; Extract Lab Data
                </>
              )}
            </button>

            {uploadedReport && (
              <button
                type="button"
                onClick={() => navigate(`/analyzer/${uploadedReport.id}`)}
                className="btn-secondary border-tealmed-600 text-tealmed-700 dark:text-tealmed-100"
              >
                Open in Report Analyzer
                <ArrowRight className="h-4 w-4" />
              </button>
            )}
          </div>
        </form>

        {/* Pipeline & Synthetic Demo Guidance */}
        <aside className="space-y-6 lg:col-span-4">
          <div className="saas-card p-6 space-y-4">
            <div className="flex items-center gap-2 text-tealmed-700 dark:text-tealmed-500">
              <ShieldCheck className="h-5 w-5" />
              <h3 className="font-bold text-navy-900 dark:text-white">How Processing Works</h3>
            </div>
            <ol className="space-y-3 text-xs text-slate-600 dark:text-slate-300">
              <li>
                <span className="font-semibold text-navy-900 dark:text-white">1. Safe Validation:</span> Checks file extension, size limit, and binary magic header bytes before storing under a protected UUID filename.
              </li>
              <li>
                <span className="font-semibold text-navy-900 dark:text-white">2. Digital &amp; OCR Extraction:</span> Uses PyMuPDF for digital PDFs and automatically falls back to Pillow + Tesseract OCR for scanned PDFs and JPG/PNG images.
              </li>
              <li>
                <span className="font-semibold text-navy-900 dark:text-white">3. Deterministic Parsing:</span> Extracts numerical values, units, and printed reference intervals without inventing missing ranges.
              </li>
              <li>
                <span className="font-semibold text-navy-900 dark:text-white">4. RAG Indexing:</span> Splits pages into source-labeled chunks for grounded assistant retrieval.
              </li>
            </ol>
          </div>

          {uploadedReport && (
            <div className="saas-card border-emerald-200 bg-emerald-50/70 p-6 dark:border-emerald-800 dark:bg-emerald-950/30 space-y-3">
              <h3 className="text-sm font-bold text-emerald-900 dark:text-emerald-200">
                Extraction Summary
              </h3>
              <dl className="space-y-1.5 text-xs text-emerald-900 dark:text-emerald-100">
                <div className="flex justify-between">
                  <dt className="opacity-75">Method:</dt>
                  <dd className="font-semibold">{uploadedReport.extraction_method}</dd>
                </div>
                <div className="flex justify-between">
                  <dt className="opacity-75">Detected Date:</dt>
                  <dd className="font-mono font-semibold">{uploadedReport.report_date || "Not detected"}</dd>
                </div>
                <div className="flex justify-between">
                  <dt className="opacity-75">Parsed Tests:</dt>
                  <dd className="font-mono font-semibold">{uploadedReport.measurement_count}</dd>
                </div>
                <div className="flex justify-between">
                  <dt className="opacity-75">Category:</dt>
                  <dd className="font-semibold">{uploadedReport.category}</dd>
                </div>
              </dl>
              {uploadedReport.processing_error && (
                <p className="text-xs text-amber-800 dark:text-amber-300 border-t border-emerald-200/70 pt-2">
                  Note: {uploadedReport.processing_error}
                </p>
              )}
            </div>
          )}
        </aside>
      </div>
    </AppShell>
  );
}
