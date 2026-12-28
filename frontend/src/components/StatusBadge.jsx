import { AlertTriangle, ArrowDown, ArrowUp, CheckCircle2, HelpCircle, ShieldCheck } from "lucide-react";

export function StatusBadge({ status }) {
  const configs = {
    "Within Range": {
      classes:
        "bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-950/60 dark:text-emerald-300 dark:border-emerald-800",
      icon: <CheckCircle2 className="h-3.5 w-3.5" />,
    },
    "Above Range": {
      classes:
        "bg-rose-50 text-rose-700 border-rose-200 dark:bg-rose-950/60 dark:text-rose-300 dark:border-rose-800",
      icon: <ArrowUp className="h-3.5 w-3.5" />,
    },
    "Below Range": {
      classes:
        "bg-amber-50 text-amber-800 border-amber-200 dark:bg-amber-950/60 dark:text-amber-300 dark:border-amber-800",
      icon: <ArrowDown className="h-3.5 w-3.5" />,
    },
    "Unable to Determine": {
      classes:
        "bg-slate-100 text-slate-700 border-slate-300 dark:bg-slate-800 dark:text-slate-300 dark:border-slate-700",
      icon: <HelpCircle className="h-3.5 w-3.5" />,
    },
  };

  const cfg = configs[status] || configs["Unable to Determine"];
  return (
    <span className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-semibold ${cfg.classes}`}>
      {cfg.icon}
      {status}
    </span>
  );
}

export function VerifiedBadge({ isVerified }) {
  if (isVerified) {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-tealmed-50 px-2.5 py-0.5 text-xs font-semibold text-tealmed-700 border border-tealmed-500/30 dark:bg-tealmed-700/20 dark:text-tealmed-100">
        <ShieldCheck className="h-3.5 w-3.5" />
        Verified
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 rounded-full bg-accentpurple-50 px-2.5 py-0.5 text-xs font-semibold text-accentpurple-700 border border-accentpurple-500/30 dark:bg-accentpurple-700/20 dark:text-accentpurple-100">
      <AlertTriangle className="h-3.5 w-3.5" />
      Needs Review
    </span>
  );
}
