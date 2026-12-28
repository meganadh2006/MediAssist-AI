import { Link } from "react-router-dom";
import {
  Activity,
  ArrowRight,
  Bot,
  CalendarClock,
  CheckCircle2,
  ClipboardList,
  FileSearch,
  Languages,
  Moon,
  ShieldCheck,
  Sparkles,
  Sun,
  UploadCloud,
} from "lucide-react";
import { useTheme } from "../components/ThemeContext";
import DisclaimerBanner from "../components/DisclaimerBanner";

const FEATURES = [
  {
    icon: UploadCloud,
    title: "Multi-Format Ingestion",
    desc: "Upload digital PDFs or scanned JPG/PNG lab reports with PyMuPDF text extraction and Tesseract OCR preprocessing.",
  },
  {
    icon: FileSearch,
    title: "Deterministic Lab Parsing & Verification",
    desc: "Extracts test names, values, units, and printed reference intervals into a verifiable table without inventing missing numbers.",
  },
  {
    icon: Bot,
    title: "Document-Grounded RAG Assistant",
    desc: "Ask questions about your reports and receive answers backed by FAISS/TF-IDF retrieval with explicit source citations.",
  },
  {
    icon: CalendarClock,
    title: "Unit-Safe Health Timeline",
    desc: "Track laboratory reports chronologically and view historical values side-by-side only when test identities and units match.",
  },
  {
    icon: Languages,
    title: "Multilingual Support",
    desc: "Request simplified English, Telugu, or Hindi explanations while preserving original test names, units, and reference intervals.",
  },
  {
    icon: ClipboardList,
    title: "Doctor Consultation Prep",
    desc: "Turn report findings into structured summaries, editable discussion questions, and personal notes before appointments.",
  },
];

const WORKFLOW_STEPS = [
  {
    step: "01",
    title: "Upload Lab Report",
    detail: "Drag and drop a PDF or scanned image report. Files are validated by header bytes and stored locally.",
  },
  {
    step: "02",
    title: "Extract & Verify Facts",
    detail: "Review extracted tests against the original document side-by-side and confirm or correct any OCR row.",
  },
  {
    step: "03",
    title: "Explore Grounded Insights",
    detail: "Click Explain My Report or chat with the RAG assistant using strictly retrieved document snippets.",
  },
  {
    step: "04",
    title: "Prepare for Your Doctor",
    detail: "Save tailored, non-diagnostic discussion questions and notes for a more productive clinician visit.",
  },
];

export default function LandingPage() {
  const { theme, toggleTheme } = useTheme();

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 dark:bg-navy-950 dark:text-slate-100">
      {/* Top Navbar */}
      <header className="sticky top-0 z-40 border-b border-slate-200/80 bg-white/90 backdrop-blur-md dark:border-slate-800 dark:bg-navy-900/90">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3.5 sm:px-6">
          <Link to="/" className="flex items-center gap-2.5">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-navy-900 to-tealmed-600 text-white shadow-sm">
              <Activity className="h-5 w-5" />
            </div>
            <div>
              <span className="block font-display text-lg font-extrabold text-navy-900 dark:text-white">
                MediAssist AI
              </span>
              <span className="block text-[11px] font-medium text-tealmed-700 dark:text-tealmed-500">
                OpenVerse 2026 Hackathon
              </span>
            </div>
          </Link>

          <nav className="hidden md:flex items-center gap-7 text-sm font-medium text-slate-600 dark:text-slate-300">
            <a href="#features" className="hover:text-tealmed-600 transition-colors">
              Features
            </a>
            <a href="#how-it-works" className="hover:text-tealmed-600 transition-colors">
              How It Works
            </a>
            <a href="#responsible-ai" className="hover:text-tealmed-600 transition-colors">
              Responsible AI
            </a>
          </nav>

          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={toggleTheme}
              aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
              className="rounded-xl border border-slate-200 bg-white p-2.5 text-slate-600 hover:bg-slate-100 dark:border-slate-700 dark:bg-navy-800 dark:text-slate-200 dark:hover:bg-navy-700 transition-colors"
            >
              {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
            <Link to="/dashboard" className="btn-primary">
              Get Started
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="relative overflow-hidden bg-gradient-to-b from-navy-900 via-navy-800 to-navy-900 text-white">
        <div className="absolute inset-0 opacity-20 bg-[radial-gradient(circle_at_top_right,#14B8A6,transparent_45%),radial-gradient(circle_at_bottom_left,#7C3AED,transparent_40%)]" />
        <div className="relative mx-auto max-w-7xl px-4 py-16 sm:px-6 sm:py-24">
          <div className="grid items-center gap-12 lg:grid-cols-12">
            <div className="lg:col-span-7 space-y-6">
              <div className="inline-flex items-center gap-2 rounded-full border border-tealmed-500/40 bg-tealmed-600/15 px-3.5 py-1.5 text-xs font-semibold text-tealmed-100">
                <Sparkles className="h-3.5 w-3.5 text-tealmed-500" />
                Intelligent Medical Document Understanding Platform
              </div>

              <h1 className="font-display text-3xl sm:text-5xl font-extrabold leading-tight tracking-tight">
                Understand Your Reports. Organize Your Health Records. Prepare for Better Healthcare Conversations.
              </h1>

              <p className="max-w-2xl text-base sm:text-lg text-slate-300 leading-relaxed">
                MediAssist AI extracts laboratory data from digital PDFs and scanned report images, lets you verify every value against the original document, and generates grounded educational explanations and doctor discussion prompts.
              </p>

              <div className="flex flex-wrap items-center gap-4 pt-2">
                <Link
                  to="/dashboard"
                  className="inline-flex items-center gap-2 rounded-xl bg-tealmed-600 px-6 py-3.5 text-base font-semibold text-white shadow-lg hover:bg-tealmed-500 transition-colors"
                >
                  Get Started
                  <ArrowRight className="h-5 w-5" />
                </Link>
                <Link
                  to="/upload"
                  className="inline-flex items-center gap-2 rounded-xl border border-white/25 bg-white/10 px-6 py-3.5 text-base font-semibold text-white hover:bg-white/15 transition-colors"
                >
                  <UploadCloud className="h-5 w-5" />
                  Upload Sample Report
                </Link>
              </div>

              <div className="flex flex-wrap gap-6 pt-3 text-xs sm:text-sm text-slate-300">
                <span className="inline-flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 text-tealmed-500" />
                  PyMuPDF + Tesseract OCR
                </span>
                <span className="inline-flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 text-tealmed-500" />
                  User Verification First
                </span>
                <span className="inline-flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 text-tealmed-500" />
                  No Invented Ranges
                </span>
              </div>
            </div>

            {/* Preview Card */}
            <div className="lg:col-span-5">
              <div className="rounded-2xl border border-white/15 bg-white/10 p-5 backdrop-blur-md shadow-2xl space-y-4">
                <div className="flex items-center justify-between border-b border-white/10 pb-3">
                  <div>
                    <p className="text-xs font-semibold uppercase tracking-wider text-tealmed-100">
                      Structured Extraction Preview
                    </p>
                    <p className="text-sm font-bold text-white">Synthetic Lipid &amp; CBC Report</p>
                  </div>
                  <span className="rounded-full bg-tealmed-600/30 px-2.5 py-1 text-[11px] font-semibold text-tealmed-100">
                    Verified Facts
                  </span>
                </div>

                <div className="space-y-2.5 text-xs">
                  {[
                    { name: "Hemoglobin (Hb)", val: "12.1 g/dL", ref: "13.0 - 17.0", badge: "Below Range", color: "bg-amber-500/20 text-amber-200" },
                    { name: "Fasting Blood Glucose", val: "108 mg/dL", ref: "70 - 99", badge: "Above Range", color: "bg-rose-500/20 text-rose-200" },
                    { name: "HDL Cholesterol", val: "46 mg/dL", ref: "> 40", badge: "Within Range", color: "bg-emerald-500/20 text-emerald-200" },
                    { name: "High-Sensitivity CRP", val: "1.9 mg/L", ref: "Not Specified", badge: "Unable to Determine", color: "bg-slate-500/30 text-slate-200" },
                  ].map((item) => (
                    <div
                      key={item.name}
                      className="flex items-center justify-between rounded-xl bg-navy-950/60 px-3.5 py-2.5 border border-white/10"
                    >
                      <div>
                        <p className="font-semibold text-white">{item.name}</p>
                        <p className="text-[11px] text-slate-400 font-mono">
                          {item.val} · Ref: {item.ref}
                        </p>
                      </div>
                      <span className={`rounded-full px-2.5 py-0.5 text-[10px] font-semibold ${item.color}`}>
                        {item.badge}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Feature Overview */}
      <section id="features" className="mx-auto max-w-7xl px-4 py-16 sm:px-6">
        <div className="max-w-2xl space-y-2">
          <span className="text-xs font-bold uppercase tracking-wider text-tealmed-700 dark:text-tealmed-500">
            Platform Capabilities
          </span>
          <h2 className="text-2xl sm:text-3xl font-bold text-navy-900 dark:text-white">
            Built for Clarity, Verification, and Safe Health Literacy
          </h2>
          <p className="text-sm sm:text-base text-slate-600 dark:text-slate-400">
            Every workflow separates extracted laboratory measurements from educational context so you stay in control of your records.
          </p>
        </div>

        <div className="mt-10 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map(({ icon: Icon, title, desc }) => (
            <div key={title} className="saas-card p-6 hover:-translate-y-0.5">
              <div className="mb-4 inline-flex h-11 w-11 items-center justify-center rounded-xl bg-tealmed-50 text-tealmed-700 dark:bg-tealmed-700/20 dark:text-tealmed-500">
                <Icon className="h-5 w-5" />
              </div>
              <h3 className="text-lg font-bold text-navy-900 dark:text-white">{title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-slate-600 dark:text-slate-400">{desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* How It Works */}
      <section id="how-it-works" className="border-y border-slate-200/80 bg-white py-16 dark:border-slate-800 dark:bg-navy-900/50">
        <div className="mx-auto max-w-7xl px-4 sm:px-6">
          <div className="max-w-2xl space-y-2">
            <span className="text-xs font-bold uppercase tracking-wider text-accentpurple-600 dark:text-accentpurple-500">
              End-to-End Architecture
            </span>
            <h2 className="text-2xl sm:text-3xl font-bold text-navy-900 dark:text-white">
              How MediAssist AI Works
            </h2>
          </div>

          <div className="mt-10 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
            {WORKFLOW_STEPS.map((item) => (
              <div
                key={item.step}
                className="rounded-2xl border border-slate-200 bg-slate-50 p-6 dark:border-slate-800 dark:bg-navy-950/60"
              >
                <span className="font-mono text-xs font-bold text-tealmed-700 dark:text-tealmed-500">
                  STEP {item.step}
                </span>
                <h3 className="mt-2 text-base font-bold text-navy-900 dark:text-white">{item.title}</h3>
                <p className="mt-2 text-sm text-slate-600 dark:text-slate-400 leading-relaxed">{item.detail}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Responsible AI */}
      <section id="responsible-ai" className="mx-auto max-w-7xl px-4 py-16 sm:px-6 space-y-6">
        <div className="saas-card p-6 sm:p-8 border-l-4 border-l-accentpurple-600">
          <div className="flex flex-col gap-6 lg:flex-row lg:items-center lg:justify-between">
            <div className="space-y-3 max-w-3xl">
              <div className="inline-flex items-center gap-2 rounded-full bg-accentpurple-50 px-3 py-1 text-xs font-bold text-accentpurple-700 dark:bg-accentpurple-700/20 dark:text-accentpurple-100">
                <ShieldCheck className="h-4 w-4" />
                Responsible Healthcare AI Commitments
              </div>
              <h2 className="text-2xl font-bold text-navy-900 dark:text-white">
                Educational Support — Never Automated Diagnosis
              </h2>
              <ul className="grid gap-2 sm:grid-cols-2 text-sm text-slate-600 dark:text-slate-300">
                <li>• Does not diagnose conditions or prescribe treatments</li>
                <li>• Never invents missing values or reference ranges</li>
                <li>• Requires human verification of extracted OCR data</li>
                <li>• Cites exact document sources for every RAG answer</li>
              </ul>
            </div>
            <Link to="/dashboard" className="btn-primary shrink-0 px-6 py-3">
              Open Application Dashboard
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </div>

        <DisclaimerBanner />
      </section>
    </div>
  );
}
