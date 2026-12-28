import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  AlertCircle,
  ArrowRight,
  Bot,
  CheckCircle2,
  FileSearch,
  FileText,
  FolderOpen,
  Loader2,
  UploadCloud,
} from "lucide-react";
import AppShell from "../components/AppShell";
import { extractErrorMessage, mediAssistApi } from "../services/api";

export default function DashboardPage() {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    setLoading(true);
    mediAssistApi
      .getDashboardStats()
      .then((data) => {
        if (active) {
          setStats(data);
          setError("");
        }
      })
      .catch((err) => {
        if (active) setError(extractErrorMessage(err, "Could not load dashboard metrics."));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <AppShell
      title="Healthcare Dashboard"
      subtitle="Overview of your uploaded medical documents, verification status, and quick shortcuts"
    >
      {/* Welcome Banner */}
      <section className="saas-card overflow-hidden bg-gradient-to-r from-navy-900 via-navy-800 to-navy-900 text-white border-0 p-6 sm:p-7">
        <div className="flex flex-col gap-5 lg:flex-row lg:items-center lg:justify-between">
          <div className="space-y-2 max-w-2xl">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-tealmed-600/25 px-3 py-1 text-xs font-semibold text-tealmed-100">
              <Activity className="h-3.5 w-3.5 text-tealmed-500" />
              Welcome to MediAssist AI
            </span>
            <h2 className="text-xl sm:text-2xl font-bold">
              Organize, Verify &amp; Understand Your Medical Reports
            </h2>
            <p className="text-sm text-slate-300">
              All metrics shown here come directly from your SQLite database. Upload synthetic laboratory reports to explore extraction, verification, and grounded Q&amp;A.
            </p>
          </div>

          <div className="flex flex-wrap gap-3">
            <Link to="/upload" className="btn-primary">
              <UploadCloud className="h-4 w-4" />
              Quick Upload
            </Link>
            <Link
              to="/analyzer"
              className="inline-flex items-center gap-2 rounded-xl border border-white/25 bg-white/10 px-4 py-2.5 text-sm font-semibold text-white hover:bg-white/15 transition-colors"
            >
              <FileSearch className="h-4 w-4" />
              Report Analyzer
            </Link>
            <Link
              to="/assistant"
              className="inline-flex items-center gap-2 rounded-xl border border-accentpurple-500/40 bg-accentpurple-600/25 px-4 py-2.5 text-sm font-semibold text-white hover:bg-accentpurple-600/40 transition-colors"
            >
              <Bot className="h-4 w-4" />
              AI Assistant
            </Link>
          </div>
        </div>
      </section>

      {loading && (
        <div className="saas-card flex items-center justify-center py-16">
          <Loader2 className="h-7 w-7 animate-spin text-tealmed-600" />
          <span className="ml-3 text-sm font-medium text-slate-500 dark:text-slate-400">
            Loading live dashboard records...
          </span>
        </div>
      )}

      {error && !loading && (
        <div className="rounded-2xl border border-rose-200 bg-rose-50 p-5 text-sm text-rose-800 dark:border-rose-800 dark:bg-rose-950/40 dark:text-rose-200 flex items-start gap-3">
          <AlertCircle className="h-5 w-5 shrink-0 mt-0.5" />
          <div>
            <p className="font-semibold">Unable to fetch backend dashboard statistics</p>
            <p className="mt-1 opacity-90">{error}</p>
          </div>
        </div>
      )}

      {stats && !loading && (
        <>
          {/* Stat Cards */}
          <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="saas-card p-5">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                  Total Uploaded Reports
                </span>
                <FileText className="h-5 w-5 text-tealmed-600" />
              </div>
              <p className="mt-3 font-display text-3xl font-extrabold text-navy-900 dark:text-white">
                {stats.total_reports}
              </p>
              <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                Stored in local SQLite database
              </p>
            </div>

            <div className="saas-card p-5">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                  Extracted Measurements
                </span>
                <Activity className="h-5 w-5 text-accentpurple-600" />
              </div>
              <p className="mt-3 font-display text-3xl font-extrabold text-navy-900 dark:text-white">
                {stats.total_measurements}
              </p>
              <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                Parsed from uploaded reports
              </p>
            </div>

            <div className="saas-card p-5">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                  Verified Measurements
                </span>
                <CheckCircle2 className="h-5 w-5 text-emerald-600" />
              </div>
              <p className="mt-3 font-display text-3xl font-extrabold text-navy-900 dark:text-white">
                {stats.verified_measurements}
              </p>
              <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                Confirmed by user review
              </p>
            </div>

            <div className="saas-card p-5">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                  Pending Verification
                </span>
                <FileSearch className="h-5 w-5 text-amber-500" />
              </div>
              <p className="mt-3 font-display text-3xl font-extrabold text-navy-900 dark:text-white">
                {stats.reports_pending_review}
              </p>
              <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                Reports with unverified rows
              </p>
            </div>
          </section>

          <div className="grid gap-6 lg:grid-cols-12">
            {/* Recently Uploaded Documents */}
            <section className="saas-card p-6 lg:col-span-7 space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="text-base font-bold text-navy-900 dark:text-white">
                  Recently Uploaded Documents
                </h3>
                <Link
                  to="/records"
                  className="text-xs font-semibold text-tealmed-700 hover:underline dark:text-tealmed-500"
                >
                  View All Records
                </Link>
              </div>

              {stats.recent_reports.length === 0 ? (
                <div className="rounded-xl border border-dashed border-slate-300 p-8 text-center dark:border-slate-700">
                  <FolderOpen className="mx-auto h-9 w-9 text-slate-400" />
                  <p className="mt-3 text-sm font-semibold text-navy-900 dark:text-white">
                    No medical reports uploaded yet
                  </p>
                  <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                    Upload one of the synthetic reports from the sample_reports folder to begin.
                  </p>
                  <Link to="/upload" className="btn-primary mt-4">
                    <UploadCloud className="h-4 w-4" />
                    Upload First Report
                  </Link>
                </div>
              ) : (
                <div className="divide-y divide-slate-100 dark:divide-slate-800">
                  {stats.recent_reports.map((rep) => (
                    <div
                      key={rep.id}
                      className="flex flex-col gap-2 py-3.5 sm:flex-row sm:items-center sm:justify-between"
                    >
                      <div className="min-w-0">
                        <p className="truncate text-sm font-semibold text-navy-900 dark:text-white">
                          {rep.title}
                        </p>
                        <p className="text-xs text-slate-500 dark:text-slate-400">
                          {rep.category} · Date: {rep.report_date || "Not detected"} · {rep.measurement_count} tests ({rep.verified_count} verified)
                        </p>
                      </div>
                      <Link
                        to={`/analyzer/${rep.id}`}
                        className="btn-secondary shrink-0 px-3 py-1.5 text-xs"
                      >
                        Analyze
                        <ArrowRight className="h-3.5 w-3.5" />
                      </Link>
                    </div>
                  ))}
                </div>
              )}
            </section>

            {/* Categories + Recent Activity */}
            <div className="space-y-6 lg:col-span-5">
              <section className="saas-card p-6 space-y-3">
                <h3 className="text-base font-bold text-navy-900 dark:text-white">
                  Document Categories
                </h3>
                {stats.categories.length === 0 ? (
                  <p className="text-xs text-slate-500 dark:text-slate-400">
                    Categories will appear automatically once reports are uploaded.
                  </p>
                ) : (
                  <div className="space-y-2">
                    {stats.categories.map((cat) => (
                      <div
                        key={cat.category}
                        className="flex items-center justify-between rounded-xl bg-slate-50 px-3.5 py-2.5 text-sm dark:bg-navy-950/60"
                      >
                        <span className="font-medium text-slate-700 dark:text-slate-200">
                          {cat.category}
                        </span>
                        <span className="rounded-full bg-tealmed-50 px-2.5 py-0.5 font-mono text-xs font-semibold text-tealmed-700 dark:bg-tealmed-700/20 dark:text-tealmed-100">
                          {cat.count}
                        </span>
                      </div>
                    ))}
                  </div>
                )}
              </section>

              <section className="saas-card p-6 space-y-3">
                <h3 className="text-base font-bold text-navy-900 dark:text-white">
                  Recent Activity
                </h3>
                {stats.recent_activity.length === 0 ? (
                  <p className="text-xs text-slate-500 dark:text-slate-400">
                    Processing logs and verification events will appear here.
                  </p>
                ) : (
                  <ul className="space-y-3">
                    {stats.recent_activity.slice(0, 5).map((act) => (
                      <li key={act.id} className="flex items-start gap-3 text-xs">
                        <span className="mt-1.5 h-2 w-2 shrink-0 rounded-full bg-tealmed-600" />
                        <div className="min-w-0">
                          <p className="font-semibold text-navy-900 dark:text-white truncate">
                            {act.title}
                          </p>
                          <p className="text-slate-500 dark:text-slate-400 line-clamp-2">
                            {act.detail}
                          </p>
                        </div>
                      </li>
                    ))}
                  </ul>
                )}
              </section>
            </div>
          </div>
        </>
      )}
    </AppShell>
  );
}
