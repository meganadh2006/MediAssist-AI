import { useEffect, useState } from "react";
import { NavLink, Link } from "react-router-dom";
import {
  Activity,
  Bot,
  CalendarClock,
  ClipboardList,
  FileSearch,
  FolderHeart,
  Home,
  Languages,
  LayoutDashboard,
  Menu,
  Moon,
  ShieldCheck,
  Sun,
  UploadCloud,
  X,
} from "lucide-react";
import { useTheme } from "./ThemeContext";
import DisclaimerBanner from "./DisclaimerBanner";
import { mediAssistApi } from "../services/api";

const NAV_ITEMS = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/upload", label: "Upload Report", icon: UploadCloud },
  { to: "/analyzer", label: "Report Analyzer", icon: FileSearch },
  { to: "/assistant", label: "AI Assistant", icon: Bot },
  { to: "/records", label: "My Medical Records", icon: FolderHeart },
  { to: "/timeline", label: "Health Timeline", icon: CalendarClock },
  { to: "/multilingual", label: "Multilingual View", icon: Languages },
  { to: "/consultation", label: "Doctor Prep", icon: ClipboardList },
];

export default function AppShell({ title, subtitle, children }) {
  const { theme, toggleTheme } = useTheme();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [health, setHealth] = useState(null);

  useEffect(() => {
    let mounted = true;
    mediAssistApi
      .getHealth()
      .then((res) => {
        if (mounted) setHealth(res);
      })
      .catch(() => {
        if (mounted) setHealth({ status: "offline" });
      });
    return () => {
      mounted = false;
    };
  }, []);

  const SidebarContent = () => (
    <div className="flex h-full flex-col justify-between bg-navy-900 text-white">
      <div>
        <div className="flex items-center justify-between border-b border-white/10 px-5 py-4">
          <Link to="/" className="flex items-center gap-2.5" onClick={() => setMobileOpen(false)}>
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-tealmed-600 text-white shadow-sm">
              <Activity className="h-5 w-5" />
            </div>
            <div>
              <span className="block font-display text-base font-bold tracking-tight">MediAssist AI</span>
              <span className="block text-[11px] text-tealmed-100/80">Healthcare Support</span>
            </div>
          </Link>
          <button
            type="button"
            onClick={() => setMobileOpen(false)}
            aria-label="Close navigation menu"
            className="rounded-lg p-1.5 text-slate-300 hover:bg-white/10 lg:hidden"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav aria-label="Primary navigation" className="space-y-1 px-3 py-4">
          <Link
            to="/"
            onClick={() => setMobileOpen(false)}
            className="flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium text-slate-300 hover:bg-white/10 hover:text-white transition-colors"
          >
            <Home className="h-4 w-4" />
            Landing Overview
          </Link>

          <div className="px-3.5 pt-3 pb-1 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
            Workspace
          </div>

          {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              onClick={() => setMobileOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition-colors ${
                  isActive
                    ? "bg-tealmed-600 text-white shadow-sm"
                    : "text-slate-300 hover:bg-white/10 hover:text-white"
                }`
              }
            >
              <Icon className="h-4 w-4 shrink-0" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>
      </div>

      <div className="border-t border-white/10 p-4 space-y-3">
        <div className="rounded-xl bg-navy-800/90 p-3 text-xs text-slate-300 space-y-1.5">
          <div className="flex items-center justify-between">
            <span className="font-semibold text-white">Backend API</span>
            <span
              className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                health?.status === "healthy"
                  ? "bg-emerald-500/20 text-emerald-300"
                  : "bg-rose-500/20 text-rose-300"
              }`}
            >
              <span
                className={`h-1.5 w-1.5 rounded-full ${
                  health?.status === "healthy" ? "bg-emerald-400" : "bg-rose-400"
                }`}
              />
              {health?.status === "healthy" ? "Connected" : "Checking..."}
            </span>
          </div>
          <p className="text-[11px] text-slate-400 leading-snug">
            Single-User Synthetic Demo Mode · SQLite Local Storage
          </p>
        </div>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex bg-slate-50 dark:bg-navy-950">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:block lg:w-64 lg:shrink-0 border-r border-slate-200 dark:border-slate-800">
        <div className="sticky top-0 h-screen overflow-y-auto">
          <SidebarContent />
        </div>
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="fixed inset-0 bg-navy-950/60 backdrop-blur-sm" onClick={() => setMobileOpen(false)} />
          <div className="relative z-10 w-72 max-w-[85vw] h-full shadow-2xl">
            <SidebarContent />
          </div>
        </div>
      )}

      {/* Main Column */}
      <div className="flex flex-1 flex-col min-w-0">
        <header className="sticky top-0 z-30 border-b border-slate-200/80 bg-white/90 backdrop-blur-md dark:border-slate-800 dark:bg-navy-900/85">
          <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-4 py-3.5 sm:px-6">
            <div className="flex items-center gap-3 min-w-0">
              <button
                type="button"
                onClick={() => setMobileOpen(true)}
                aria-label="Open navigation menu"
                className="rounded-xl border border-slate-200 p-2 text-navy-900 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-100 dark:hover:bg-navy-800 lg:hidden"
              >
                <Menu className="h-5 w-5" />
              </button>
              <div className="min-w-0">
                <h1 className="truncate text-lg sm:text-xl font-bold text-navy-900 dark:text-white">
                  {title}
                </h1>
                {subtitle && (
                  <p className="truncate text-xs sm:text-sm text-slate-500 dark:text-slate-400">
                    {subtitle}
                  </p>
                )}
              </div>
            </div>

            <div className="flex items-center gap-2.5 shrink-0">
              <span className="hidden md:inline-flex items-center gap-1.5 rounded-full border border-accentpurple-500/30 bg-accentpurple-50 px-3 py-1 text-xs font-semibold text-accentpurple-700 dark:bg-accentpurple-700/20 dark:text-accentpurple-100">
                <ShieldCheck className="h-3.5 w-3.5" />
                Educational Support Only
              </span>
              <button
                type="button"
                onClick={toggleTheme}
                aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
                className="rounded-xl border border-slate-200 bg-white p-2 text-slate-600 hover:bg-slate-100 dark:border-slate-700 dark:bg-navy-800 dark:text-slate-200 dark:hover:bg-navy-700 transition-colors"
              >
                {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
              </button>
            </div>
          </div>
        </header>

        <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6 space-y-6">
          {children}
        </main>

        <footer className="mx-auto w-full max-w-7xl px-4 pb-6 sm:px-6">
          <DisclaimerBanner compact />
        </footer>
      </div>
    </div>
  );
}
