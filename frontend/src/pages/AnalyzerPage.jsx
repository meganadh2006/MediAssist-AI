import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  AlertTriangle,
  CheckCircle2,
  Edit3,
  Eye,
  FileSearch,
  FileText,
  Loader2,
  Plus,
  Save,
  Sparkles,
  Trash2,
  UploadCloud,
} from "lucide-react";
import AppShell from "../components/AppShell";
import MarkdownBlock from "../components/MarkdownBlock";
import { StatusBadge, VerifiedBadge } from "../components/StatusBadge";
import { useToast } from "../components/ToastContext";
import { extractErrorMessage, mediAssistApi } from "../services/api";

export default function AnalyzerPage() {
  const { reportId } = useParams();
  const navigate = useNavigate();
  const { showToast } = useToast();

  const [reports, setReports] = useState([]);
  const [selectedId, setSelectedId] = useState(reportId || "");
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);

  // Original document preview state
  const [previewTab, setPreviewTab] = useState("document"); // "document" | "text"
  const [previewUrl, setPreviewUrl] = useState("");
  const [previewError, setPreviewError] = useState("");

  // Verification editing state
  const [editMode, setEditMode] = useState(false);
  const [editableRows, setEditableRows] = useState([]);
  const [editDate, setEditDate] = useState("");
  const [savingVerify, setSavingVerify] = useState(false);

  // Educational explanation state
  const [language, setLanguage] = useState("english");
  const [explaining, setExplaining] = useState(false);
  const [explanationResult, setExplanationResult] = useState(null);

  useEffect(() => {
    mediAssistApi
      .listReports({ sort: "uploaded_desc" })
      .then((list) => {
        setReports(list);
        if (reportId) {
          setSelectedId(reportId);
        } else if (list.length > 0) {
          setSelectedId(list[0].id);
        } else {
          setLoading(false);
        }
      })
      .catch((err) => {
        showToast(extractErrorMessage(err, "Failed to load report list."), "error");
        setLoading(false);
      });
  }, [reportId, showToast]);

  useEffect(() => {
    if (!selectedId) return;
    let active = true;
    let createdBlobUrl = "";

    setLoading(true);
    setExplanationResult(null);
    setPreviewError("");

    Promise.all([
      mediAssistApi.getReport(selectedId),
      mediAssistApi.fetchReportFileBlobUrl(selectedId).catch((err) => {
        setPreviewError(extractErrorMessage(err, "Could not load original file preview."));
        return "";
      }),
    ])
      .then(([detail, blobUrl]) => {
        if (!active) {
          if (blobUrl) URL.revokeObjectURL(blobUrl);
          return;
        }
        createdBlobUrl = blobUrl;
        setReport(detail);
        setEditableRows(
          detail.measurements.map((m) => ({
            id: m.id,
            test_name: m.test_name,
            reported_value: m.reported_value,
            unit: m.unit || "",
            reference_range: m.reference_range || "",
            source_reference: m.source_reference,
            is_verified: m.is_verified,
            status: m.status,
          }))
        );
        setEditDate(detail.report_date || "");
        setPreviewUrl(blobUrl);
        if (detail.ai_explanation) {
          setExplanationResult({
            explanation: detail.ai_explanation,
            mode: detail.ai_explanation_mode || "rule_based_educational_fallback",
            is_generative_ai: (detail.ai_explanation_mode || "").startsWith("llm_provider"),
            language: detail.ai_explanation_lang || "english",
            translation_available: true,
            translation_notice: null,
          });
        }
      })
      .catch((err) => {
        if (active) showToast(extractErrorMessage(err, "Failed to load report details."), "error");
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
      if (createdBlobUrl) URL.revokeObjectURL(createdBlobUrl);
    };
  }, [selectedId, showToast]);

  const handleRowChange = (index, field, value) => {
    setEditableRows((prev) =>
      prev.map((row, idx) => (idx === index ? { ...row, [field]: value } : row))
    );
  };

  const handleAddRow = () => {
    setEditMode(true);
    setEditableRows((prev) => [
      ...prev,
      {
        id: null,
        test_name: "",
        reported_value: "",
        unit: "",
        reference_range: "",
        source_reference: "User manual entry",
        is_verified: true,
        status: "Unable to Determine",
      },
    ]);
  };

  const handleRemoveRow = (index) => {
    setEditableRows((prev) => prev.filter((_, idx) => idx !== index));
  };

  const handleSaveVerification = async (verifyAll = false) => {
    if (!report) return;
    const validRows = editableRows.filter((r) => r.test_name.trim() && r.reported_value.trim());
    if (validRows.length !== editableRows.length) {
      showToast("Every row must have a Test Name and Reported Value (or remove blank rows).", "warning");
      return;
    }

    setSavingVerify(true);
    try {
      const updated = await mediAssistApi.verifyReport(report.id, {
        report_date: editDate || null,
        measurements: validRows.map((r) => ({
          id: r.id,
          test_name: r.test_name.trim(),
          reported_value: r.reported_value.trim(),
          unit: r.unit.trim(),
          reference_range: r.reference_range.trim(),
          source_reference: r.source_reference || "User verified entry",
          is_verified: verifyAll ? true : Boolean(r.is_verified),
        })),
      });
      setReport(updated);
      setEditableRows(
        updated.measurements.map((m) => ({
          id: m.id,
          test_name: m.test_name,
          reported_value: m.reported_value,
          unit: m.unit || "",
          reference_range: m.reference_range || "",
          source_reference: m.source_reference,
          is_verified: m.is_verified,
          status: m.status,
        }))
      );
      setEditMode(false);
      showToast("Report verification saved and reference comparisons updated.", "success");
    } catch (err) {
      showToast(extractErrorMessage(err, "Failed to save verification."), "error");
    } finally {
      setSavingVerify(false);
    }
  };

  const handleExplainReport = async () => {
    if (!report) return;
    setExplaining(true);
    try {
      const res = await mediAssistApi.explainReport(report.id, { language });
      setExplanationResult(res);
      showToast("Educational explanation generated from report facts.", "success");
    } catch (err) {
      showToast(extractErrorMessage(err, "Failed to generate report explanation."), "error");
    } finally {
      setExplaining(false);
    }
  };

  return (
    <AppShell
      title="AI Medical Report Analyzer"
      subtitle="Inspect extracted measurements side-by-side with the original report, verify facts, and generate educational explanations"
    >
      {/* Report Selector Bar */}
      <div className="saas-card p-4 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex flex-1 items-center gap-3 min-w-0">
          <FileSearch className="h-5 w-5 text-tealmed-600 shrink-0" />
          <select
            aria-label="Select medical report to analyze"
            value={selectedId}
            onChange={(e) => {
              setSelectedId(e.target.value);
              navigate(`/analyzer/${e.target.value}`);
            }}
            className="input-field max-w-md"
          >
            {reports.length === 0 && <option value="">No uploaded reports found</option>}
            {reports.map((r) => (
              <option key={r.id} value={r.id}>
                {r.title} ({r.report_date || "Undated"} · {r.measurement_count} tests)
              </option>
            ))}
          </select>
        </div>

        <Link to="/upload" className="btn-secondary shrink-0 text-xs">
          <UploadCloud className="h-4 w-4" />
          Upload Another Report
        </Link>
      </div>

      {loading && (
        <div className="saas-card flex items-center justify-center py-20">
          <Loader2 className="h-7 w-7 animate-spin text-tealmed-600" />
          <span className="ml-3 text-sm text-slate-500">Loading report analysis...</span>
        </div>
      )}

      {!loading && !report && (
        <div className="saas-card p-12 text-center space-y-3">
          <FileText className="mx-auto h-10 w-10 text-slate-400" />
          <h2 className="text-lg font-bold text-navy-900 dark:text-white">No Medical Reports Available</h2>
          <p className="text-sm text-slate-500 dark:text-slate-400 max-w-md mx-auto">
            Upload a laboratory report PDF or image first to inspect extracted tests, verify values, and run Explain My Report.
          </p>
          <Link to="/upload" className="btn-primary inline-flex">
            <UploadCloud className="h-4 w-4" />
            Upload Medical Report
          </Link>
        </div>
      )}

      {!loading && report && (
        <div className="space-y-6">
          {/* Metadata & Warning Banner */}
          <div className="saas-card p-5 flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
            <div className="space-y-1">
              <div className="flex flex-wrap items-center gap-2">
                <h2 className="text-lg font-bold text-navy-900 dark:text-white">{report.title}</h2>
                <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-semibold text-slate-700 dark:bg-navy-800 dark:text-slate-200">
                  {report.category}
                </span>
                <span className="rounded-full bg-tealmed-50 px-2.5 py-0.5 text-xs font-semibold text-tealmed-700 dark:bg-tealmed-700/20 dark:text-tealmed-100">
                  {report.extraction_method}
                </span>
              </div>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Original file: <span className="font-mono">{report.original_filename}</span> · Report Date:{" "}
                {editMode ? (
                  <input
                    type="date"
                    value={editDate}
                    onChange={(e) => setEditDate(e.target.value)}
                    className="ml-1 rounded border border-slate-300 px-2 py-0.5 text-xs dark:border-slate-700 dark:bg-navy-950"
                  />
                ) : (
                  <span className="font-mono font-semibold">{report.report_date || "Not detected"}</span>
                )}
                {report.ocr_confidence !== null && report.ocr_confidence !== undefined && (
                  <span> · OCR Confidence: {report.ocr_confidence}%</span>
                )}
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-2.5">
              <select
                aria-label="Explanation language"
                value={language}
                onChange={(e) => setLanguage(e.target.value)}
                className="input-field w-auto py-2 text-xs font-semibold"
              >
                <option value="english">English</option>
                <option value="telugu">Telugu</option>
                <option value="hindi">Hindi</option>
              </select>

              <button
                type="button"
                onClick={handleExplainReport}
                disabled={explaining}
                className="btn-primary bg-accentpurple-600 hover:bg-accentpurple-700 focus:ring-accentpurple-500"
              >
                {explaining ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Generating...
                  </>
                ) : (
                  <>
                    <Sparkles className="h-4 w-4" />
                    Explain My Report
                  </>
                )}
              </button>
            </div>
          </div>

          {report.processing_error && (
            <div className="rounded-xl border border-amber-200 bg-amber-50 p-3.5 text-xs text-amber-900 dark:border-amber-800 dark:bg-amber-950/40 dark:text-amber-200 flex items-start gap-2.5">
              <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5 text-amber-600" />
              <p>{report.processing_error}</p>
            </div>
          )}

          {/* Split View: Extracted Table & Original Document */}
          <div className="grid gap-6 xl:grid-cols-12">
            {/* Left/Top: Structured Extraction & Verification Table */}
            <section className="saas-card p-5 xl:col-span-7 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h3 className="text-base font-bold text-navy-900 dark:text-white">
                    Extracted Laboratory Facts &amp; Verification
                  </h3>
                  <p className="text-xs text-slate-500 dark:text-slate-400">
                    Statuses compare values strictly against extracted report ranges. Missing intervals remain{" "}
                    <span className="font-semibold">Unable to Determine</span>.
                  </p>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <button
                    type="button"
                    onClick={() => setEditMode((v) => !v)}
                    className="btn-secondary px-3 py-1.5 text-xs"
                  >
                    <Edit3 className="h-3.5 w-3.5" />
                    {editMode ? "Cancel Edit" : "Review / Edit"}
                  </button>
                  <button
                    type="button"
                    onClick={handleAddRow}
                    className="btn-secondary px-3 py-1.5 text-xs"
                  >
                    <Plus className="h-3.5 w-3.5" />
                    Add Row
                  </button>
                  <button
                    type="button"
                    disabled={savingVerify}
                    onClick={() => handleSaveVerification(true)}
                    className="btn-primary px-3 py-1.5 text-xs"
                  >
                    {savingVerify ? (
                      <Loader2 className="h-3.5 w-3.5 animate-spin" />
                    ) : (
                      <CheckCircle2 className="h-3.5 w-3.5" />
                    )}
                    Verify All &amp; Save
                  </button>
                </div>
              </div>

              <div className="overflow-x-auto rounded-xl border border-slate-200 dark:border-slate-800">
                <table className="w-full text-left text-xs">
                  <thead className="bg-slate-100 text-navy-900 dark:bg-navy-800 dark:text-slate-200">
                    <tr>
                      <th className="px-3 py-2.5 font-semibold">Test Name</th>
                      <th className="px-3 py-2.5 font-semibold">Reported Value</th>
                      <th className="px-3 py-2.5 font-semibold">Unit</th>
                      <th className="px-3 py-2.5 font-semibold">Reference Range</th>
                      <th className="px-3 py-2.5 font-semibold">Status</th>
                      <th className="px-3 py-2.5 font-semibold">Source</th>
                      <th className="px-3 py-2.5 font-semibold">Verify</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                    {editableRows.length === 0 ? (
                      <tr>
                        <td colSpan={7} className="px-4 py-8 text-center text-slate-500">
                          No laboratory rows detected automatically. Click &ldquo;Add Row&rdquo; to enter measurements from the document preview.
                        </td>
                      </tr>
                    ) : (
                      editableRows.map((row, idx) => (
                        <tr
                          key={row.id || `new-${idx}`}
                          className="hover:bg-slate-50/80 dark:hover:bg-navy-800/40"
                        >
                          <td className="px-3 py-2.5 font-medium text-navy-900 dark:text-white">
                            {editMode ? (
                              <input
                                type="text"
                                value={row.test_name}
                                onChange={(e) => handleRowChange(idx, "test_name", e.target.value)}
                                className="input-field py-1 px-2 text-xs min-w-[130px]"
                              />
                            ) : (
                              row.test_name
                            )}
                          </td>
                          <td className="px-3 py-2.5 font-mono font-semibold">
                            {editMode ? (
                              <input
                                type="text"
                                value={row.reported_value}
                                onChange={(e) => handleRowChange(idx, "reported_value", e.target.value)}
                                className="input-field py-1 px-2 text-xs w-20 font-mono"
                              />
                            ) : (
                              row.reported_value
                            )}
                          </td>
                          <td className="px-3 py-2.5 font-mono text-slate-600 dark:text-slate-300">
                            {editMode ? (
                              <input
                                type="text"
                                value={row.unit}
                                onChange={(e) => handleRowChange(idx, "unit", e.target.value)}
                                className="input-field py-1 px-2 text-xs w-20 font-mono"
                              />
                            ) : (
                              row.unit || "—"
                            )}
                          </td>
                          <td className="px-3 py-2.5 font-mono text-slate-600 dark:text-slate-300">
                            {editMode ? (
                              <input
                                type="text"
                                value={row.reference_range}
                                onChange={(e) => handleRowChange(idx, "reference_range", e.target.value)}
                                placeholder="e.g. 13.0 - 17.0"
                                className="input-field py-1 px-2 text-xs w-28 font-mono"
                              />
                            ) : (
                              row.reference_range || "Not Specified"
                            )}
                          </td>
                          <td className="px-3 py-2.5 whitespace-nowrap">
                            <StatusBadge status={row.status} />
                          </td>
                          <td className="px-3 py-2.5 text-[11px] text-slate-500 dark:text-slate-400 max-w-[150px]">
                            {row.source_reference}
                          </td>
                          <td className="px-3 py-2.5">
                            {editMode ? (
                              <div className="flex items-center gap-2">
                                <input
                                  type="checkbox"
                                  checked={row.is_verified}
                                  onChange={(e) => handleRowChange(idx, "is_verified", e.target.checked)}
                                  aria-label="Mark row verified"
                                  className="h-4 w-4 rounded text-tealmed-600"
                                />
                                <button
                                  type="button"
                                  onClick={() => handleRemoveRow(idx)}
                                  aria-label="Remove measurement row"
                                  className="text-rose-500 hover:text-rose-700"
                                >
                                  <Trash2 className="h-4 w-4" />
                                </button>
                              </div>
                            ) : (
                              <VerifiedBadge isVerified={row.is_verified} />
                            )}
                          </td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>

              {editMode && (
                <div className="flex justify-end">
                  <button
                    type="button"
                    disabled={savingVerify}
                    onClick={() => handleSaveVerification(false)}
                    className="btn-primary text-xs"
                  >
                    <Save className="h-3.5 w-3.5" />
                    Save Edits
                  </button>
                </div>
              )}
            </section>

            {/* Right: Original Document Comparison */}
            <section className="saas-card p-5 xl:col-span-5 flex flex-col space-y-3">
              <div className="flex items-center justify-between">
                <h3 className="text-base font-bold text-navy-900 dark:text-white flex items-center gap-2">
                  <Eye className="h-4 w-4 text-tealmed-600" />
                  Original Document Comparison
                </h3>
                <div className="inline-flex rounded-xl bg-slate-100 p-1 text-xs dark:bg-navy-800">
                  <button
                    type="button"
                    onClick={() => setPreviewTab("document")}
                    className={`rounded-lg px-2.5 py-1 font-semibold transition-colors ${
                      previewTab === "document"
                        ? "bg-white text-navy-900 shadow-sm dark:bg-navy-900 dark:text-white"
                        : "text-slate-600 dark:text-slate-300"
                    }`}
                  >
                    Original File
                  </button>
                  <button
                    type="button"
                    onClick={() => setPreviewTab("text")}
                    className={`rounded-lg px-2.5 py-1 font-semibold transition-colors ${
                      previewTab === "text"
                        ? "bg-white text-navy-900 shadow-sm dark:bg-navy-900 dark:text-white"
                        : "text-slate-600 dark:text-slate-300"
                    }`}
                  >
                    Extracted Text
                  </button>
                </div>
              </div>

              {previewTab === "document" ? (
                previewError ? (
                  <div className="rounded-xl border border-slate-200 p-6 text-xs text-slate-500 dark:border-slate-800">
                    {previewError}
                  </div>
                ) : !previewUrl ? (
                  <div className="flex h-96 items-center justify-center rounded-xl border border-slate-200 dark:border-slate-800">
                    <Loader2 className="h-6 w-6 animate-spin text-tealmed-600" />
                  </div>
                ) : report.file_type === "pdf" ? (
                  <iframe
                    src={previewUrl}
                    title={`Original PDF preview for ${report.title}`}
                    className="h-[460px] w-full rounded-xl border border-slate-200 bg-white dark:border-slate-800"
                  />
                ) : (
                  <div className="max-h-[460px] overflow-auto rounded-xl border border-slate-200 bg-slate-100 p-2 dark:border-slate-800 dark:bg-navy-950">
                    <img
                      src={previewUrl}
                      alt={`Original uploaded report ${report.title}`}
                      className="mx-auto max-w-full rounded-lg"
                    />
                  </div>
                )
              ) : (
                <pre className="h-[460px] overflow-auto rounded-xl border border-slate-200 bg-slate-50 p-4 font-mono text-[11px] leading-relaxed text-slate-700 whitespace-pre-wrap dark:border-slate-800 dark:bg-navy-950 dark:text-slate-300">
                  {report.extracted_text || "No extracted text available."}
                </pre>
              )}
            </section>
          </div>

          {/* Educational Explanation Output */}
          {explanationResult && (
            <section className="saas-card p-6 space-y-4 border-t-4 border-t-accentpurple-600">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h3 className="text-lg font-bold text-navy-900 dark:text-white flex items-center gap-2">
                    <Sparkles className="h-5 w-5 text-accentpurple-600" />
                    Educational Report Explanation
                  </h3>
                  <p className="text-xs text-slate-500 dark:text-slate-400">
                    Extracted report facts are strictly separated from general educational context.
                  </p>
                </div>
                <span
                  className={`rounded-full px-3 py-1 text-xs font-semibold ${
                    explanationResult.is_generative_ai
                      ? "bg-tealmed-50 text-tealmed-700 dark:bg-tealmed-700/20 dark:text-tealmed-100"
                      : "bg-accentpurple-50 text-accentpurple-700 dark:bg-accentpurple-700/20 dark:text-accentpurple-100"
                  }`}
                >
                  {explanationResult.is_generative_ai
                    ? `AI Model: ${explanationResult.mode}`
                    : "Rule-Based Educational Mode (No LLM Key Configured)"}
                </span>
              </div>

              {explanationResult.translation_notice && (
                <div
                  className={`rounded-xl border p-3.5 text-xs ${
                    explanationResult.translation_available
                      ? "border-tealmed-500/30 bg-tealmed-50/70 text-navy-900 dark:border-tealmed-700/60 dark:bg-tealmed-700/15 dark:text-slate-100"
                      : "border-amber-200 bg-amber-50 text-amber-900 dark:border-amber-800 dark:bg-amber-950/40 dark:text-amber-200"
                  }`}
                >
                  <strong>Multilingual Notice:</strong> {explanationResult.translation_notice}
                </div>
              )}

              <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-5 dark:border-slate-800 dark:bg-navy-950/60">
                <MarkdownBlock content={explanationResult.explanation} />
              </div>
            </section>
          )}
        </div>
      )}
    </AppShell>
  );
}
