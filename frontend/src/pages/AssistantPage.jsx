import { useEffect, useRef, useState } from "react";
import { Bot, BookOpen, ChevronDown, ChevronUp, Loader2, Send, Settings2, Trash2, User } from "lucide-react";
import AppShell from "../components/AppShell";
import MarkdownBlock from "../components/MarkdownBlock";
import { useToast } from "../components/ToastContext";
import { extractErrorMessage, mediAssistApi } from "../services/api";

const SUGGESTED_QUESTIONS = [
  "Explain my medical report.",
  "What does this laboratory test measure?",
  "Which values are outside the report's reference ranges?",
  "Summarize my uploaded report.",
  "What information is available in my previous report?",
  "What questions should I discuss with my doctor?",
];

export default function AssistantPage() {
  const { showToast } = useToast();
  const bottomRef = useRef(null);

  const [reports, setReports] = useState([]);
  const [selectedDocId, setSelectedDocId] = useState("");
  const [settings, setSettings] = useState(null);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [loading, setLoading] = useState(true);
  const [expandedSources, setExpandedSources] = useState({});

  useEffect(() => {
    Promise.all([
      mediAssistApi.listReports({ sort: "date_desc" }),
      mediAssistApi.getSettings(),
      mediAssistApi.getChatHistory(),
    ])
      .then(([reps, sysSettings, hist]) => {
        setReports(reps);
        setSettings(sysSettings);
        setMessages(hist);
      })
      .catch((err) => showToast(extractErrorMessage(err, "Failed to load assistant workspace."), "error"))
      .finally(() => setLoading(false));
  }, [showToast]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const sendMessage = async (textToSend) => {
    const query = (textToSend ?? input).trim();
    if (!query || sending) return;

    setSending(true);
    setInput("");

    try {
      const res = await mediAssistApi.sendChatMessage({
        message: query,
        document_id: selectedDocId || null,
        top_k: 5,
      });
      setMessages((prev) => [...prev, res.user_message, res.assistant_message]);
    } catch (err) {
      showToast(extractErrorMessage(err, "Assistant request failed."), "error");
      setInput(query);
    } finally {
      setSending(false);
    }
  };

  const handleClear = async () => {
    try {
      await mediAssistApi.clearChatHistory();
      setMessages([]);
      showToast("Conversation history cleared.", "info");
    } catch (err) {
      showToast(extractErrorMessage(err, "Could not clear history."), "error");
    }
  };

  const toggleSourceCard = (msgId) => {
    setExpandedSources((prev) => ({ ...prev, [msgId]: !prev[msgId] }));
  };

  return (
    <AppShell
      title="Personalized AI Assistant"
      subtitle="Ask document-grounded questions backed by FAISS/TF-IDF retrieval and explicit report citations"
    >
      {/* AI Configuration Status Banner */}
      {settings && !settings.ai_configured && (
        <div className="rounded-2xl border border-accentpurple-500/30 bg-accentpurple-50 p-4 text-xs sm:text-sm text-navy-900 dark:border-accentpurple-700/60 dark:bg-accentpurple-700/15 dark:text-slate-100 flex items-start gap-3">
          <Settings2 className="h-5 w-5 shrink-0 text-accentpurple-600 dark:text-accentpurple-500 mt-0.5" />
          <div>
            <p className="font-bold">AI Provider Not Configured — Running Clearly Labeled Rule-Based Educational Mode</p>
            <p className="mt-1 text-xs text-slate-600 dark:text-slate-300 leading-relaxed">
              No external Generative AI key is configured in <code className="font-mono">backend/.env</code> (
              <code className="font-mono">AI_PROVIDER=none</code>). Responses use local document-grounded retrieval and verified terminology rules without pretending to be a generative LLM. Set <code className="font-mono">AI_PROVIDER</code> and <code className="font-mono">AI_API_KEY</code> on the backend to enable generative model synthesis.
            </p>
          </div>
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Left Controls & Prompt Chips */}
        <aside className="space-y-4 lg:col-span-4">
          <div className="saas-card p-5 space-y-4">
            <div>
              <label htmlFor="chat-doc-scope" className="block text-xs font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-2">
                Document Scope
              </label>
              <select
                id="chat-doc-scope"
                value={selectedDocId}
                onChange={(e) => setSelectedDocId(e.target.value)}
                className="input-field"
              >
                <option value="">All Uploaded Reports ({reports.length})</option>
                {reports.map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.title} ({r.report_date || "Undated"})
                  </option>
                ))}
              </select>
            </div>

            <div className="space-y-2">
              <p className="text-xs font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                Suggested Questions
              </p>
              <div className="flex flex-col gap-2">
                {SUGGESTED_QUESTIONS.map((q) => (
                  <button
                    key={q}
                    type="button"
                    disabled={sending}
                    onClick={() => sendMessage(q)}
                    className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-left text-xs font-medium text-navy-900 hover:border-tealmed-500 hover:bg-tealmed-50/60 dark:border-slate-800 dark:bg-navy-950/60 dark:text-slate-200 dark:hover:border-tealmed-600 transition-colors"
                  >
                    {q}
                  </button>
                ))}
              </div>
            </div>

            {messages.length > 0 && (
              <button
                type="button"
                onClick={handleClear}
                className="btn-secondary w-full text-xs text-rose-600 hover:text-rose-700 dark:text-rose-400"
              >
                <Trash2 className="h-3.5 w-3.5" />
                Clear Conversation History
              </button>
            )}
          </div>
        </aside>

        {/* Right Chat Window */}
        <section className="saas-card lg:col-span-8 flex flex-col h-[640px]">
          <div className="flex items-center justify-between border-b border-slate-200 px-5 py-3.5 dark:border-slate-800">
            <div className="flex items-center gap-2.5">
              <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-tealmed-600 text-white">
                <Bot className="h-4 w-4" />
              </div>
              <div>
                <h2 className="text-sm font-bold text-navy-900 dark:text-white">
                  Document-Grounded Healthcare Assistant
                </h2>
                <p className="text-[11px] text-slate-500 dark:text-slate-400">
                  {settings?.ai_configured
                    ? `Connected Provider: ${settings.ai_provider}`
                    : "Rule-Based Educational Retrieval Mode"}
                </p>
              </div>
            </div>
          </div>

          {/* Messages List */}
          <div className="flex-1 overflow-y-auto p-5 space-y-4">
            {loading ? (
              <div className="flex h-full items-center justify-center">
                <Loader2 className="h-6 w-6 animate-spin text-tealmed-600" />
              </div>
            ) : messages.length === 0 ? (
              <div className="flex h-full flex-col items-center justify-center text-center px-6 space-y-2">
                <Bot className="h-10 w-10 text-tealmed-600/80" />
                <p className="text-sm font-bold text-navy-900 dark:text-white">
                  Ask a question grounded in your uploaded reports
                </p>
                <p className="text-xs text-slate-500 dark:text-slate-400 max-w-md">
                  Select any suggested prompt on the left or ask about specific lab measurements, reference intervals, or previous reports.
                </p>
              </div>
            ) : (
              messages.map((msg) => {
                const isUser = msg.role === "user";
                const showSources = expandedSources[msg.id] ?? true;
                return (
                  <div key={msg.id} className={`flex gap-3 ${isUser ? "justify-end" : "justify-start"}`}>
                    {!isUser && (
                      <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-tealmed-50 text-tealmed-700 dark:bg-tealmed-700/20 dark:text-tealmed-100">
                        <Bot className="h-4 w-4" />
                      </div>
                    )}

                    <div
                      className={`max-w-[85%] rounded-2xl px-4 py-3 ${
                        isUser
                          ? "bg-navy-900 text-white dark:bg-tealmed-700"
                          : "border border-slate-200 bg-slate-50/90 text-slate-800 dark:border-slate-800 dark:bg-navy-950/70 dark:text-slate-100"
                      }`}
                    >
                      {isUser ? (
                        <p className="text-sm leading-relaxed">{msg.content}</p>
                      ) : (
                        <div className="space-y-3">
                          <MarkdownBlock content={msg.content} />

                          {msg.sources && msg.sources.length > 0 && (
                            <div className="border-t border-slate-200/80 pt-2.5 dark:border-slate-800">
                              <button
                                type="button"
                                onClick={() => toggleSourceCard(msg.id)}
                                className="inline-flex items-center gap-1.5 text-[11px] font-semibold text-tealmed-700 hover:underline dark:text-tealmed-500"
                              >
                                <BookOpen className="h-3.5 w-3.5" />
                                Source References ({msg.sources.length})
                                {showSources ? (
                                  <ChevronUp className="h-3.5 w-3.5" />
                                ) : (
                                  <ChevronDown className="h-3.5 w-3.5" />
                                )}
                              </button>

                              {showSources && (
                                <div className="mt-2 space-y-1.5">
                                  {msg.sources.slice(0, 4).map((src, idx) => (
                                    <div
                                      key={`${msg.id}-src-${idx}`}
                                      className="rounded-xl border border-slate-200 bg-white p-2.5 text-[11px] dark:border-slate-800 dark:bg-navy-900"
                                    >
                                      <div className="flex flex-wrap items-center justify-between gap-2 font-semibold text-navy-900 dark:text-white">
                                        <span>
                                          {src.document_title} ({src.report_date || "Undated"})
                                        </span>
                                        <span className="font-mono text-[10px] text-tealmed-700 dark:text-tealmed-500">
                                          {src.source_label} · score {src.relevance_score}
                                        </span>
                                      </div>
                                      <p className="mt-1 text-slate-500 dark:text-slate-400 line-clamp-2">
                                        {src.snippet}
                                      </p>
                                    </div>
                                  ))}
                                </div>
                              )}
                            </div>
                          )}
                        </div>
                      )}
                    </div>

                    {isUser && (
                      <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-navy-900 text-white dark:bg-navy-700">
                        <User className="h-4 w-4" />
                      </div>
                    )}
                  </div>
                );
              })
            )}

            {sending && (
              <div className="flex items-center gap-3 text-xs text-slate-500">
                <Loader2 className="h-4 w-4 animate-spin text-tealmed-600" />
                Retrieving grounded context from uploaded documents...
              </div>
            )}
            <div ref={bottomRef} />
          </div>

          {/* Input Box */}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              sendMessage();
            }}
            className="border-t border-slate-200 p-4 dark:border-slate-800 flex items-center gap-3"
          >
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask about your uploaded laboratory reports..."
              aria-label="Ask MediAssist AI"
              className="input-field flex-1"
            />
            <button type="submit" disabled={sending || !input.trim()} className="btn-primary px-5">
              <Send className="h-4 w-4" />
              Send
            </button>
          </form>
        </section>
      </div>
    </AppShell>
  );
}
