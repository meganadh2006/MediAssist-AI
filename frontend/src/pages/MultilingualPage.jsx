import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { AlertTriangle, CheckCircle2, Languages, Loader2, Sparkles, UploadCloud } from "lucide-react";
import AppShell from "../components/AppShell";
import MarkdownBlock from "../components/MarkdownBlock";
import { StatusBadge } from "../components/StatusBadge";
import { useToast } from "../components/ToastContext";
import { extractErrorMessage, mediAssistApi } from "../services/api";

const LANGUAGES = [
  { id: "english", label: "English", native: "English" },
  { id: "telugu", label: "Telugu", native: "తెలుగు" },
  { id: "hindi", label: "Hindi", native: "हिन्दी" },
];

export default function MultilingualPage() {
  const { showToast } = useToast();

  const [reports, setReports] = useState([]);
  const [selectedId, setSelectedId] = useState("");
  const [language, setLanguage] = useState("telugu");
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [result, setResult] = useState(null);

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

  const handleGenerate = async () => {
    if (!selectedId) return;
    setGenerating(true);
    try {
      const data = await mediAssistApi.explainReport(selectedId, { language });
      setResult(data);
    } catch (err) {
      showToast(extractErrorMessage(err, "Failed to generate multilingual explanation."), "error");
    } finally {
      setGenerating(false);
    }
  };

  return (
    <AppShell
      title="Multilingual Explanation"
      subtitle="Request simplified explanations in English, Telugu, or Hindi while preserving exact original laboratory values"
    >
      {loading ? (
        <div className="saas-card flex items-center justify-center py-16">
          <Loader2 className="h-6 w-6 animate-spin text-tealmed-600" />
        </div>
      ) : reports.length === 0 ? (
        <div className="saas-card p-12 text-center space-y-3">
          <Languages className="mx-auto h-10 w-10 text-slate-400" />
          <h2 className="text-lg font-bold text-navy-900 dark:text-white">No Reports Available Yet</h2>
          <p className="text-sm text-slate-500">Upload a medical report first to generate multilingual explanations.</p>
          <Link to="/upload" className="btn-primary inline-flex">
            <UploadCloud className="h-4 w-4" />
            Upload Report
          </Link>
        </div>
      ) : (
        <div className="space-y-6">
          {/* Controls */}
          <section className="saas-card p-6 space-y-4">
            <div className="grid gap-4 md:grid-cols-12 items-end">
              <div className="md:col-span-5">
                <label htmlFor="multi-report" className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1.5">
                  Select Uploaded Report
                </label>
                <select
                  id="multi-report"
                  value={selectedId}
                  onChange={(e) => {
                    setSelectedId(e.target.value);
                    setResult(null);
                  }}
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
                <span className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1.5">
                  Preferred Language
                </span>
                <div className="grid grid-cols-3 gap-2">
                  {LANGUAGES.map((lang) => (
                    <button
                      key={lang.id}
                      type="button"
                      onClick={() => setLanguage(lang.id)}
                      className={`rounded-xl border px-3 py-2 text-xs font-semibold transition-colors ${
                        language === lang.id
                          ? "border-tealmed-600 bg-tealmed-600 text-white"
                          : "border-slate-200 bg-white text-navy-900 hover:bg-slate-50 dark:border-slate-700 dark:bg-navy-950 dark:text-slate-200"
                      }`}
                    >
                      {lang.label}
                      <span className="block text-[10px] opacity-80">{lang.native}</span>
                    </button>
                  ))}
                </div>
              </div>

              <div className="md:col-span-3">
                <button
                  type="button"
                  onClick={handleGenerate}
                  disabled={generating}
                  className="btn-primary w-full py-3"
                >
                  {generating ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" />
                      Generating...
                    </>
                  ) : (
                    <>
                      <Sparkles className="h-4 w-4" />
                      Explain in {LANGUAGES.find((l) => l.id === language)?.label}
                    </>
                  )}
                </button>
              </div>
            </div>

            <p className="text-xs text-slate-500 dark:text-slate-400">
              Safety Policy: Original test names, numerical measurements, units, and reference intervals are always preserved verbatim. If a live translation service is unavailable, MediAssist AI displays an honest limitation message rather than fake translations.
            </p>
          </section>

          {result && (
            <div className="space-y-6">
              {result.translation_notice && (
                result.translation_available ? (
                  <div
                    role="status"
                    className="rounded-2xl border border-tealmed-500/30 bg-tealmed-50/80 p-4 text-sm text-navy-900 dark:border-tealmed-700/60 dark:bg-tealmed-700/15 dark:text-slate-100 flex items-start gap-3"
                  >
                    <CheckCircle2 className="h-5 w-5 shrink-0 text-tealmed-600 dark:text-tealmed-500 mt-0.5" />
                    <div>
                      <p className="font-bold">Live Translation Complete</p>
                      <p className="mt-0.5 text-xs leading-relaxed opacity-90">{result.translation_notice}</p>
                    </div>
                  </div>
                ) : (
                  <div
                    role="alert"
                    className="rounded-2xl border border-amber-300 bg-amber-50 p-5 text-sm text-amber-950 dark:border-amber-800 dark:bg-amber-950/40 dark:text-amber-100 flex items-start gap-3"
                  >
                    <AlertTriangle className="h-5 w-5 shrink-0 text-amber-600 dark:text-amber-400 mt-0.5" />
                    <div>
                      <p className="font-bold">Live Translation Service Unavailable</p>
                      <p className="mt-1 text-xs leading-relaxed">{result.translation_notice}</p>
                    </div>
                  </div>
                )
              )}

              {/* Preserved Original Facts Table */}
              <section className="saas-card p-6 space-y-3">
                <h3 className="text-base font-bold text-navy-900 dark:text-white">
                  Preserved Original Laboratory Measurements
                </h3>
                <div className="overflow-x-auto rounded-xl border border-slate-200 dark:border-slate-800">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-slate-100 text-navy-900 dark:bg-navy-800 dark:text-slate-200">
                      <tr>
                        <th className="px-3 py-2 font-semibold">Original Test Name</th>
                        <th className="px-3 py-2 font-semibold">Value</th>
                        <th className="px-3 py-2 font-semibold">Unit</th>
                        <th className="px-3 py-2 font-semibold">Reference Interval</th>
                        <th className="px-3 py-2 font-semibold">Status</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                      {result.verified_facts_used.map((m) => (
                        <tr key={m.id}>
                          <td className="px-3 py-2 font-medium text-navy-900 dark:text-white">{m.test_name}</td>
                          <td className="px-3 py-2 font-mono font-semibold">{m.reported_value}</td>
                          <td className="px-3 py-2 font-mono">{m.unit || "—"}</td>
                          <td className="px-3 py-2 font-mono">{m.reference_range || "Not Specified"}</td>
                          <td className="px-3 py-2">
                            <StatusBadge status={m.status} />
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>

              {/* Explanation Body */}
              <section className="saas-card p-6 space-y-3">
                <div className="flex items-center justify-between">
                  <h3 className="text-base font-bold text-navy-900 dark:text-white">
                    Educational Explanation ({result.language.toUpperCase()})
                  </h3>
                  <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-semibold text-slate-700 dark:bg-navy-800 dark:text-slate-200">
                    {result.mode}
                  </span>
                </div>
                <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-5 dark:border-slate-800 dark:bg-navy-950/60">
                  <MarkdownBlock content={result.explanation} />
                </div>
              </section>
            </div>
          )}
        </div>
      )}
    </AppShell>
  );
}
