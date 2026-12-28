import { ShieldAlert } from "lucide-react";

export const MEDICAL_DISCLAIMER =
  "MediAssist AI provides educational information only and does not replace professional medical advice, diagnosis or treatment. Consult a qualified healthcare professional for medical decisions.";

export default function DisclaimerBanner({ compact = false }) {
  return (
    <div
      role="note"
      className={`rounded-xl border border-amber-200 bg-amber-50/80 text-amber-950 dark:border-amber-800/70 dark:bg-amber-950/35 dark:text-amber-100 ${
        compact ? "px-3.5 py-2 text-xs" : "px-4 py-3 text-xs sm:text-sm"
      }`}
    >
      <div className="flex items-start gap-2.5">
        <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-amber-600 dark:text-amber-400" />
        <p className="leading-relaxed">
          <span className="font-semibold">Responsible AI Medical Disclaimer: </span>
          {MEDICAL_DISCLAIMER}
        </p>
      </div>
    </div>
  );
}
