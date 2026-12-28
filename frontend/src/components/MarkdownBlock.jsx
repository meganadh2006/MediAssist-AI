/**
 * Safe structured Markdown-subset renderer for educational explanations and chat replies.
 * Avoids raw HTML injection while preserving headings, lists, blockquotes, bold, and code spans.
 */

function renderInline(text) {
  const parts = String(text).split(/(\*\*[^*]+\*\*|`[^`]+`|_[^_]+_)/g);
  return parts.map((part, idx) => {
    if (part.startsWith("**") && part.endsWith("**") && part.length > 4) {
      return (
        <strong key={idx} className="font-semibold text-navy-900 dark:text-white">
          {part.slice(2, -2)}
        </strong>
      );
    }
    if (part.startsWith("`") && part.endsWith("`") && part.length > 2) {
      return (
        <code
          key={idx}
          className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[0.85em] text-navy-900 dark:bg-navy-800 dark:text-tealmed-100"
        >
          {part.slice(1, -1)}
        </code>
      );
    }
    if (part.startsWith("_") && part.endsWith("_") && part.length > 2) {
      return (
        <em key={idx} className="italic text-slate-600 dark:text-slate-300">
          {part.slice(1, -1)}
        </em>
      );
    }
    return <span key={idx}>{part}</span>;
  });
}

export default function MarkdownBlock({ content }) {
  if (!content) return null;
  const lines = content.split(/\r?\n/);

  return (
    <div className="space-y-2 text-sm leading-relaxed text-slate-700 dark:text-slate-200">
      {lines.map((line, i) => {
        const trimmed = line.trim();
        if (!trimmed) return <div key={i} className="h-1" />;

        if (trimmed.startsWith("### ")) {
          return (
            <h4
              key={i}
              className="pt-2 text-sm font-bold uppercase tracking-wide text-tealmed-700 dark:text-tealmed-500"
            >
              {renderInline(trimmed.slice(4))}
            </h4>
          );
        }
        if (trimmed.startsWith("## ")) {
          return (
            <h3 key={i} className="pt-2 text-base font-bold text-navy-900 dark:text-white">
              {renderInline(trimmed.slice(3))}
            </h3>
          );
        }
        if (trimmed.startsWith("> ")) {
          return (
            <blockquote
              key={i}
              className="rounded-r-lg border-l-4 border-accentpurple-500 bg-accentpurple-50/70 px-3 py-2 text-xs text-slate-700 dark:bg-accentpurple-700/15 dark:text-slate-200"
            >
              {renderInline(trimmed.slice(2))}
            </blockquote>
          );
        }
        if (trimmed.startsWith("- ") || trimmed.startsWith("* ")) {
          return (
            <div key={i} className="flex items-start gap-2 pl-2">
              <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-tealmed-600 dark:bg-tealmed-500" />
              <div>{renderInline(trimmed.slice(2))}</div>
            </div>
          );
        }
        const numMatch = trimmed.match(/^(\d+)\.\s+(.*)$/);
        if (numMatch) {
          return (
            <div key={i} className="flex items-start gap-2 pl-2">
              <span className="font-mono text-xs font-semibold text-tealmed-700 dark:text-tealmed-500 mt-0.5">
                {numMatch[1]}.
              </span>
              <div>{renderInline(numMatch[2])}</div>
            </div>
          );
        }
        return <p key={i}>{renderInline(trimmed)}</p>;
      })}
    </div>
  );
}
