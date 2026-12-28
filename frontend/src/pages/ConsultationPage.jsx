import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ClipboardList,
  Loader2,
  Plus,
  Printer,
  Save,
  Sparkles,
  Trash2,
  UploadCloud,
} from "lucide-react";
import AppShell from "../components/AppShell";
import { useToast } from "../components/ToastContext";
import { extractErrorMessage, mediAssistApi } from "../services/api";

export default function ConsultationPage() {
  const { showToast } = useToast();

  const [reports, setReports] = useState([]);
  const [selectedId, setSelectedId] = useState("");
  const [focusNotes, setFocusNotes] = useState("");
  const [prep, setPrep] = useState(null);
  const [questions, setQuestions] = useState([]);
  const [notesText, setNotesText] = useState("");

  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    mediAssistApi
      .listReports({ sort: "date_desc" })
      .then((list) => {
        setReports(list);
        if (list.length > 0) setSelectedId(list[0].id);
      })
      .catch((err) => showToast(extractErrorMessage(err, "Failed to load reports."), "error"))
      .finally(() => setLoading(false));
  }, [showToast]);

  useEffect(() => {
    if (!selectedId) return;
    mediAssistApi
      .getConsultationPrep(selectedId)
      .then((saved) => {
        if (saved) {
          setPrep(saved);
          setQuestions(saved.questions || []);
          setNotesText(saved.notes_text || "");
        } else {
          setPrep(null);
          setQuestions([]);
          setNotesText("");
        }
      })
      .catch(() => {});
  }, [selectedId]);

  const handleGenerate = async () => {
    if (!selectedId) return;
    setGenerating(true);
    try {
      const data = await mediAssistApi.generateConsultationQuestions({
        report_id: selectedId,
        focus_notes: focusNotes.trim() || undefined,
      });
      setPrep(data);
      setQuestions(data.questions || []);
      setNotesText(data.notes_text || "");
      showToast("Generated structured consultation summary and discussion questions.", "success");
    } catch (err) {
      showToast(extractErrorMessage(err, "Could not generate consultation prep."), "error");
    } finally {
      setGenerating(false);
    }
  };

  const handleSave = async () => {
    if (!selectedId) return;
    setSaving(true);
    try {
      const updated = await mediAssistApi.updateConsultationPrep(selectedId, {
        questions,
        notes_text: notesText,
      });
      setPrep(updated);
      setQuestions(updated.questions || []);
      showToast("Consultation questions and notes saved to SQLite.", "success");
    } catch (err) {
      showToast(extractErrorMessage(err, "Failed to save consultation notes."), "error");
    } finally {
      setSaving(false);
    }
  };

  const updateQuestion = (index, val) => {
    setQuestions((prev) => prev.map((q, i) => (i === index ? val : q)));
  };

  const addQuestion = () => {
    setQuestions((prev) => [...prev, ""]);
  };

  const removeQuestion = (index) => {
    setQuestions((prev) => prev.filter((_, i) => i !== index));
  };

  return (
    <AppShell
      title="Doctor Consultation Preparation"
      subtitle="Build a structured factual report summary, customize educational questions, and save appointment notes"
    >
      {loading ? (
        <div className="saas-card flex items-center justify-center py-16">
          <Loader2 className="h-6 w-6 animate-spin text-tealmed-600" />
        </div>
      ) : reports.length === 0 ? (
        <div className="saas-card p-12 text-center space-y-3">
          <ClipboardList className="mx-auto h-10 w-10 text-slate-400" />
          <h2 className="text-lg font-bold text-navy-900 dark:text-white">No Reports Available Yet</h2>
          <p className="text-sm text-slate-500">Upload a medical report first to prepare consultation prompts.</p>
          <Link to="/upload" className="btn-primary inline-flex">
            <UploadCloud className="h-4 w-4" />
            Upload Report
          </Link>
        </div>
      ) : (
        <div className="space-y-6">
          <section className="saas-card p-6 space-y-4">
            <div className="grid gap-4 md:grid-cols-12 items-end">
              <div className="md:col-span-5">
                <label htmlFor="consult-report" className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1.5">
                  Select Report
                </label>
                <select
                  id="consult-report"
                  value={selectedId}
                  onChange={(e) => setSelectedId(e.target.value)}
                  className="input-field"
                >
                  {reports.map((r) => (
                    <option key={r.id} value={r.id}>
                      {r.title} ({r.report_date || "Undated"})
                    </option>
                  ))}
                </select>
              </div>

              <div className="md:col-span-4">
                <label htmlFor="consult-focus" className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1.5">
                  Optional Focus / Context for Visit
                </label>
                <input
                  id="consult-focus"
                  type="text"
                  value={focusNotes}
                  onChange={(e) => setFocusNotes(e.target.value)}
                  placeholder="e.g., Routine annual follow-up"
                  className="input-field"
                />
              </div>

              <div className="md:col-span-3">
                <button
                  type="button"
                  onClick={handleGenerate}
                  disabled={generating}
                  className="btn-primary w-full py-2.5"
                >
                  {generating ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" />
                      Preparing...
                    </>
                  ) : (
                    <>
                      <Sparkles className="h-4 w-4" />
                      Generate Questions
                    </>
                  )}
                </button>
              </div>
            </div>
          </section>

          {prep && (
            <div className="grid gap-6 lg:grid-cols-12">
              {/* Structured Factual Summary */}
              <section className="saas-card p-6 lg:col-span-5 space-y-3">
                <div className="flex items-center justify-between">
                  <h3 className="text-base font-bold text-navy-900 dark:text-white">
                    Structured Report Summary
                  </h3>
                  <button
                    type="button"
                    onClick={() => window.print()}
                    className="btn-secondary px-3 py-1.5 text-xs"
                  >
                    <Printer className="h-3.5 w-3.5" />
                    Print
                  </button>
                </div>
                <pre className="whitespace-pre-wrap rounded-xl border border-slate-200 bg-slate-50 p-4 font-mono text-xs leading-relaxed text-slate-700 dark:border-slate-800 dark:bg-navy-950/60 dark:text-slate-200">
                  {prep.summary_text}
                </pre>
              </section>

              {/* Editable Questions & Notes */}
              <section className="saas-card p-6 lg:col-span-7 space-y-5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h3 className="text-base font-bold text-navy-900 dark:text-white">
                      Questions for Your Doctor (Editable)
                    </h3>
                    <p className="text-xs text-slate-500 dark:text-slate-400">
                      Educational discussion prompts only — edit, add, or remove items before your appointment.
                    </p>
                  </div>
                  <button type="button" onClick={addQuestion} className="btn-secondary px-3 py-1.5 text-xs">
                    <Plus className="h-3.5 w-3.5" />
                    Add Question
                  </button>
                </div>

                <div className="space-y-2.5">
                  {questions.map((q, idx) => (
                    <div key={idx} className="flex items-start gap-2">
                      <span className="mt-2.5 font-mono text-xs font-bold text-tealmed-700 dark:text-tealmed-500">
                        {idx + 1}.
                      </span>
                      <textarea
                        rows={2}
                        value={q}
                        onChange={(e) => updateQuestion(idx, e.target.value)}
                        aria-label={`Question ${idx + 1}`}
                        className="input-field flex-1 text-xs"
                      />
                      <button
                        type="button"
                        onClick={() => removeQuestion(idx)}
                        aria-label={`Remove question ${idx + 1}`}
                        className="mt-2 rounded-lg p-1.5 text-rose-500 hover:bg-rose-50 dark:hover:bg-rose-950/40"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                  ))}
                </div>

                <div>
                  <label htmlFor="consult-notes" className="block text-xs font-bold text-navy-900 dark:text-white mb-1.5">
                    Personal Consultation Notes
                  </label>
                  <textarea
                    id="consult-notes"
                    rows={4}
                    value={notesText}
                    onChange={(e) => setNotesText(e.target.value)}
                    placeholder="Record symptoms, timing questions, current supplements, or notes during your appointment..."
                    className="input-field text-xs"
                  />
                </div>

                <div className="flex justify-end">
                  <button type="button" disabled={saving} onClick={handleSave} className="btn-primary">
                    {saving ? (
                      <>
                        <Loader2 className="h-4 w-4 animate-spin" />
                        Saving...
                      </>
                    ) : (
                      <>
                        <Save className="h-4 w-4" />
                        Save Consultation Notes
                      </>
                    )}
                  </button>
                </div>
              </section>
            </div>
          )}
        </div>
      )}
    </AppShell>
  );
}
