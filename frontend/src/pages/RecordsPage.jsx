import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Calendar,
  Eye,
  FileSearch,
  FileText,
  Filter,
  Loader2,
  Search,
  Trash2,
  UploadCloud,
  X,
} from "lucide-react";
import AppShell from "../components/AppShell";
import { StatusBadge } from "../components/StatusBadge";
import { useToast } from "../components/ToastContext";
import { extractErrorMessage, mediAssistApi } from "../services/api";

export default function RecordsPage() {
  const { showToast } = useToast();

  const [reports, setReports] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("all");
  const [sort, setSort] = useState("date_desc");

  const [detailModal, setDetailModal] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [deletingId, setDeletingId] = useState("");

  const fetchReports = useCallback(async () => {
    setLoading(true);
    try {
      const data = await mediAssistApi.listReports({
        search: search.trim() || undefined,
        category: category !== "all" ? category : undefined,
        sort,
      });
      setReports(data);
    } catch (err) {
      showToast(extractErrorMessage(err, "Failed to load medical records."), "error");
    } finally {
      setLoading(false);
    }
  }, [search, category, sort, showToast]);

  useEffect(() => {
    const timer = setTimeout(() => {
      fetchReports();
    }, 200);
    return () => clearTimeout(timer);
  }, [fetchReports]);

  const openDetails = async (reportId) => {
    setDetailLoading(true);
    try {
      const detail = await mediAssistApi.getReport(reportId);
      setDetailModal(detail);
    } catch (err) {
      showToast(extractErrorMessage(err, "Could not load document details."), "error");
    } finally {
      setDetailLoading(false);
    }
  };

  const handleDelete = async (rep) => {
    if (!window.confirm(`Delete "${rep.title}" and all extracted measurements from local storage?`)) {
      return;
    }
    setDeletingId(rep.id);
    try {
      await mediAssistApi.deleteReport(rep.id);
      setReports((prev) => prev.filter((r) => r.id !== rep.id));
      if (detailModal?.id === rep.id) setDetailModal(null);
      showToast(`Deleted "${rep.title}".`, "success");
    } catch (err) {
      showToast(extractErrorMessage(err, "Failed to delete report."), "error");
    } finally {
      setDeletingId("");
    }
  };

  const uniqueCategories = Array.from(new Set(reports.map((r) => r.category)));

  return (
    <AppShell
      title="My Medical Records"
      subtitle="Search, filter, sort, inspect, and manage your uploaded documents stored in SQLite"
    >
      {/* Filters Toolbar */}
      <section className="saas-card p-4 flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
        <div className="flex flex-1 flex-wrap items-center gap-3">
          <div className="relative flex-1 min-w-[220px]">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
            <input
              type="search"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search by title, filename, category, or report text..."
              className="input-field pl-9"
            />
          </div>

          <div className="flex items-center gap-2">
            <Filter className="h-4 w-4 text-slate-400" />
            <select
              aria-label="Filter by document category"
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              className="input-field w-auto"
            >
              <option value="all">All Categories</option>
              {uniqueCategories.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          </div>

          <select
            aria-label="Sort medical records"
            value={sort}
            onChange={(e) => setSort(e.target.value)}
            className="input-field w-auto"
          >
            <option value="date_desc">Report Date (Newest First)</option>
            <option value="date_asc">Report Date (Oldest First)</option>
            <option value="uploaded_desc">Uploaded (Newest First)</option>
            <option value="uploaded_asc">Uploaded (Oldest First)</option>
          </select>
        </div>

        <Link to="/upload" className="btn-primary shrink-0">
          <UploadCloud className="h-4 w-4" />
          Upload Report
        </Link>
      </section>

      {/* Records List */}
      {loading ? (
        <div className="saas-card flex items-center justify-center py-16">
          <Loader2 className="h-6 w-6 animate-spin text-tealmed-600" />
          <span className="ml-3 text-sm text-slate-500">Loading medical records...</span>
        </div>
      ) : reports.length === 0 ? (
        <div className="saas-card p-12 text-center space-y-3">
          <FileText className="mx-auto h-10 w-10 text-slate-400" />
          <h2 className="text-lg font-bold text-navy-900 dark:text-white">No matching medical records</h2>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            {search || category !== "all"
              ? "Try clearing your search filter or upload a new report."
              : "Upload a PDF or image report to start building your medical archive."}
          </p>
          <Link to="/upload" className="btn-primary inline-flex">
            <UploadCloud className="h-4 w-4" />
            Upload Medical Report
          </Link>
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {reports.map((rep) => (
            <article key={rep.id} className="saas-card p-5 flex flex-col justify-between gap-4">
              <div className="space-y-2">
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <h3 className="truncate text-base font-bold text-navy-900 dark:text-white">
                      {rep.title}
                    </h3>
                    <p className="truncate text-xs text-slate-500 dark:text-slate-400 font-mono">
                      {rep.original_filename} · {(rep.file_size_bytes / 1024).toFixed(1)} KB
                    </p>
                  </div>
                  <span className="rounded-full bg-tealmed-50 px-2.5 py-0.5 text-[11px] font-semibold text-tealmed-700 dark:bg-tealmed-700/20 dark:text-tealmed-100 shrink-0">
                    {rep.file_type.toUpperCase()}
                  </span>
                </div>

                <div className="flex flex-wrap gap-2 text-xs text-slate-600 dark:text-slate-300 pt-1">
                  <span className="inline-flex items-center gap-1 rounded-lg bg-slate-100 px-2.5 py-1 dark:bg-navy-800">
                    <Calendar className="h-3.5 w-3.5 text-tealmed-600" />
                    {rep.report_date || "Date Not Detected"}
                  </span>
                  <span className="rounded-lg bg-slate-100 px-2.5 py-1 dark:bg-navy-800">
                    {rep.category}
                  </span>
                  <span className="rounded-lg bg-slate-100 px-2.5 py-1 dark:bg-navy-800 font-mono">
                    {rep.measurement_count} tests ({rep.verified_count} verified)
                  </span>
                </div>
              </div>

              <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3 dark:border-slate-800">
                <div className="flex items-center gap-2">
                  <Link to={`/analyzer/${rep.id}`} className="btn-primary px-3 py-1.5 text-xs">
                    <FileSearch className="h-3.5 w-3.5" />
                    Open Analysis
                  </Link>
                  <button
                    type="button"
                    onClick={() => openDetails(rep.id)}
                    className="btn-secondary px-3 py-1.5 text-xs"
                  >
                    <Eye className="h-3.5 w-3.5" />
                    Details
                  </button>
                </div>

                <button
                  type="button"
                  disabled={deletingId === rep.id}
                  onClick={() => handleDelete(rep)}
                  aria-label={`Delete ${rep.title}`}
                  className="inline-flex items-center gap-1 rounded-xl px-2.5 py-1.5 text-xs font-semibold text-rose-600 hover:bg-rose-50 dark:text-rose-400 dark:hover:bg-rose-950/40"
                >
                  {deletingId === rep.id ? (
                    <Loader2 className="h-3.5 w-3.5 animate-spin" />
                  ) : (
                    <Trash2 className="h-3.5 w-3.5" />
                  )}
                  Delete
                </button>
              </div>
            </article>
          ))}
        </div>
      )}

      {/* Details Modal */}
      {(detailModal || detailLoading) && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-navy-950/60 p-4 backdrop-blur-sm">
          <div className="saas-card max-h-[85vh] w-full max-w-2xl overflow-y-auto p-6 space-y-4">
            {detailLoading ? (
              <div className="flex items-center justify-center py-12">
                <Loader2 className="h-6 w-6 animate-spin text-tealmed-600" />
              </div>
            ) : (
              <>
                <div className="flex items-start justify-between gap-4 border-b border-slate-200 pb-3 dark:border-slate-800">
                  <div>
                    <h3 className="text-lg font-bold text-navy-900 dark:text-white">{detailModal.title}</h3>
                    <p className="text-xs text-slate-500">
                      {detailModal.category} · {detailModal.extraction_method} · Report Date: {detailModal.report_date || "Undated"}
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => setDetailModal(null)}
                    aria-label="Close details dialog"
                    className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 dark:hover:bg-navy-800"
                  >
                    <X className="h-5 w-5" />
                  </button>
                </div>

                <div>
                  <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-2">
                    Extracted Measurements ({detailModal.measurements?.length || 0})
                  </h4>
                  <div className="space-y-1.5">
                    {(detailModal.measurements || []).map((m) => (
                      <div
                        key={m.id}
                        className="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-slate-50 px-3 py-2 text-xs dark:bg-navy-950/60"
                      >
                        <div>
                          <span className="font-semibold text-navy-900 dark:text-white">{m.test_name}</span>
                          <span className="ml-2 font-mono text-slate-600 dark:text-slate-300">
                            {m.reported_value} {m.unit || ""}
                          </span>
                        </div>
                        <StatusBadge status={m.status} />
                      </div>
                    ))}
                  </div>
                </div>

                <div>
                  <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-2">
                    Processing Pipeline Logs
                  </h4>
                  <div className="space-y-1 text-xs text-slate-600 dark:text-slate-300">
                    {(detailModal.processing_logs || []).map((log) => (
                      <div key={log.id} className="flex justify-between gap-3 rounded-lg border border-slate-200 px-3 py-1.5 dark:border-slate-800">
                        <span className="font-semibold">{log.stage}</span>
                        <span className="text-right text-slate-500 dark:text-slate-400">{log.detail}</span>
                      </div>
                    ))}
                  </div>
                </div>
              </>
            )}
          </div>
        </div>
      )}
    </AppShell>
  );
}
