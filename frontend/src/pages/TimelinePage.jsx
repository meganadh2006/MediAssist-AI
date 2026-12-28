import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { AlertCircle, CalendarClock, CheckCircle2, FileSearch, Loader2, ShieldAlert, UploadCloud } from "lucide-react";
import AppShell from "../components/AppShell";
import { StatusBadge } from "../components/StatusBadge";
import { useToast } from "../components/ToastContext";
import { extractErrorMessage, mediAssistApi } from "../services/api";

export default function TimelinePage() {
  const { showToast } = useToast();
  const [timeline, setTimeline] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    mediAssistApi
      .getTimeline()
      .then((data) => setTimeline(data))
      .catch((err) => showToast(extractErrorMessage(err, "Failed to load health timeline."), "error"))
      .finally(() => setLoading(false));
  }, [showToast]);

  return (
    <AppShell
      title="Health Timeline & Historical Comparison"
      subtitle="Chronological medical report history with strict unit-verified lab measurement comparisons"
    >
      {loading ? (
        <div className="saas-card flex items-center justify-center py-20">
          <Loader2 className="h-7 w-7 animate-spin text-tealmed-600" />
          <span className="ml-3 text-sm text-slate-500">Building chronological timeline...</span>
        </div>
      ) : !timeline || timeline.entries.length === 0 ? (
        <div className="saas-card p-12 text-center space-y-3">
          <CalendarClock className="mx-auto h-10 w-10 text-slate-400" />
          <h2 className="text-lg font-bold text-navy-900 dark:text-white">Your Health Timeline Is Empty</h2>
          <p className="text-sm text-slate-500 dark:text-slate-400 max-w-md mx-auto">
            Upload two or more dated synthetic reports (such as June 2026 and October 2026) to see chronological entries and unit-checked comparisons.
          </p>
          <Link to="/upload" className="btn-primary inline-flex">
            <UploadCloud className="h-4 w-4" />
            Upload Medical Report
          </Link>
        </div>
      ) : (
        <div className="space-y-6">
          {/* Non-diagnostic notice */}
          <div className="rounded-xl border border-tealmed-500/30 bg-tealmed-50/70 p-4 text-xs sm:text-sm text-navy-900 dark:bg-tealmed-700/15 dark:text-slate-100 flex items-start gap-2.5">
            <ShieldAlert className="h-5 w-5 shrink-0 text-tealmed-700 dark:text-tealmed-500 mt-0.5" />
            <p>{timeline.non_diagnostic_notice}</p>
          </div>

          {/* Comparable Tests Across Reports */}
          <section className="saas-card p-6 space-y-4">
            <div>
              <h2 className="text-base font-bold text-navy-900 dark:text-white">
                Historical Measurement Comparison (Unit &amp; Identity Verified)
              </h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Displays previous and recent values side-by-side only when test identity and units match across reports.
              </p>
            </div>

            {timeline.comparisons.length === 0 ? (
              <div className="rounded-xl border border-dashed border-slate-300 p-5 text-xs text-slate-500 dark:border-slate-700 dark:text-slate-400">
                Reliable historical comparison is currently unavailable because fewer than two uploaded reports share a matching laboratory test. Upload an additional dated report to compare tests over time.
              </div>
            ) : (
              <div className="grid gap-4 md:grid-cols-2">
                {timeline.comparisons.map((series) => (
                  <div
                    key={series.canonical_name}
                    className="rounded-xl border border-slate-200 bg-slate-50/80 p-4 dark:border-slate-800 dark:bg-navy-950/60 space-y-3"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <h3 className="text-sm font-bold text-navy-900 dark:text-white">
                          {series.display_name}
                        </h3>
                        <p className="text-[11px] text-slate-500 dark:text-slate-400">
                          {series.comparison_note}
                        </p>
                      </div>
                      {series.comparable ? (
                        <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-0.5 text-[10px] font-semibold text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300 shrink-0">
                          <CheckCircle2 className="h-3 w-3" />
                          {series.unit}
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 rounded-full bg-amber-50 px-2.5 py-0.5 text-[10px] font-semibold text-amber-800 dark:bg-amber-950/60 dark:text-amber-300 shrink-0">
                          <AlertCircle className="h-3 w-3" />
                          Unit Mismatch / Unclear
                        </span>
                      )}
                    </div>

                    <div className="space-y-1.5">
                      {series.points.map((pt, idx) => (
                        <div
                          key={`${pt.report_id}-${idx}`}
                          className="flex items-center justify-between rounded-lg bg-white px-3 py-2 text-xs border border-slate-200/80 dark:bg-navy-900 dark:border-slate-800"
                        >
                          <div className="min-w-0">
                            <p className="font-mono font-semibold text-tealmed-700 dark:text-tealmed-500">
                              {pt.report_date || "Undated"}
                            </p>
                            <p className="truncate text-[11px] text-slate-500 dark:text-slate-400">
                              {pt.report_title}
                            </p>
                          </div>
                          <div className="text-right shrink-0">
                            <p className="font-mono font-bold text-navy-900 dark:text-white">
                              {pt.reported_value} {pt.unit}
                            </p>
                            <p className="text-[10px] text-slate-500">{pt.status}</p>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </section>

          {/* Chronological Report Entries */}
          <section className="space-y-4">
            <h2 className="text-base font-bold text-navy-900 dark:text-white">
              Chronological Document Timeline
            </h2>

            <div className="relative space-y-5 pl-6 before:absolute before:left-2.5 before:top-2 before:bottom-2 before:w-0.5 before:bg-slate-200 dark:before:bg-slate-800">
              {timeline.entries.map((entry) => (
                <div key={entry.report_id} className="relative saas-card p-5 space-y-3">
                  <span className="absolute -left-[22px] top-6 h-3.5 w-3.5 rounded-full border-2 border-white bg-tealmed-600 dark:border-navy-950" />

                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div>
                      <span className="font-mono text-xs font-bold text-tealmed-700 dark:text-tealmed-500">
                        {entry.report_date || "Report Date Not Detected"}
                      </span>
                      <h3 className="text-base font-bold text-navy-900 dark:text-white">{entry.title}</h3>
                      <p className="text-xs text-slate-500 dark:text-slate-400">
                        {entry.category} · {entry.extraction_method}
                      </p>
                    </div>
                    <Link to={`/analyzer/${entry.report_id}`} className="btn-secondary px-3 py-1.5 text-xs">
                      <FileSearch className="h-3.5 w-3.5" />
                      Open Report
                    </Link>
                  </div>

                  {entry.measurements.length > 0 && (
                    <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3 pt-1">
                      {entry.measurements.map((m) => (
                        <div
                          key={m.id}
                          className="flex items-center justify-between rounded-xl bg-slate-50 px-3 py-2 text-xs dark:bg-navy-950/60"
                        >
                          <div className="min-w-0 pr-2">
                            <p className="truncate font-semibold text-navy-900 dark:text-white">{m.test_name}</p>
                            <p className="font-mono text-[11px] text-slate-500">
                              {m.reported_value} {m.unit || ""}
                            </p>
                          </div>
                          <StatusBadge status={m.status} />
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </section>
        </div>
      )}
    </AppShell>
  );
}
