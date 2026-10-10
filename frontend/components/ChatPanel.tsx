"use client";

import { useEffect, useRef, useState } from "react";

export interface ChatMessage {
  role: "user" | "assistant";
  text: string;
  action?: string;
}

interface ChatPanelProps {
  businessId: string;
  onSend: (query: string) => Promise<{ action: string; explanation: string }>;
}

const QUICK_PROMPTS = [
  "What if I raise prices 10%?",
  "What is the best marketing budget?",
  "Forecast sales for the next 2 weeks",
  "What if we cut prices by 5% and hire 1 more staff?",
];

export default function ChatPanel({ businessId, onSend }: ChatPanelProps) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight });
  }, [messages, busy]);

  const send = async (text: string) => {
    const trimmed = text.trim();
    if (!trimmed || busy) return;
    setMessages((m) => [...m, { role: "user", text: trimmed }]);
    setInput("");
    setBusy(true);
    try {
      const res = await onSend(trimmed);
      setMessages((m) => [
        ...m,
        { role: "assistant", text: res.explanation, action: res.action },
      ]);
    } catch (err) {
      setMessages((m) => [
        ...m,
        {
          role: "assistant",
          text: `Something went wrong: ${err instanceof Error ? err.message : err}`,
        },
      ]);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="card flex h-full min-h-[440px] flex-col overflow-hidden">
      <div className="flex items-center gap-2 border-b border-border px-4 py-3">
        <span className="flex h-7 w-7 items-center justify-center rounded-md border border-border bg-surface-2 text-muted">
          <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
          </svg>
        </span>
        <div>
          <h3 className="text-sm font-semibold">Ask in plain English</h3>
          <p className="text-xs text-muted">e.g. &quot;What if I raise prices 10%?&quot;</p>
        </div>
      </div>

      <div ref={scrollRef} className="flex-1 space-y-3 overflow-y-auto p-4">
        {messages.length === 0 && (
          <div className="flex flex-wrap gap-2 pt-1">
            {QUICK_PROMPTS.map((p) => (
              <button
                key={p}
                onClick={() => send(p)}
                className="rounded-full border border-border bg-surface-2 px-3 py-1.5 text-xs font-medium text-muted transition hover:border-border-strong hover:text-foreground"
              >
                {p}
              </button>
            ))}
          </div>
        )}

        {messages.map((m, i) => (
          <div
            key={i}
            className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}
          >
            <div
              className={`max-w-[85%] rounded-lg px-3.5 py-2.5 text-sm ${
                m.role === "user"
                  ? "bg-accent text-[#0b0c0e]"
                  : "border border-border bg-surface-2 text-foreground"
              }`}
            >
              {m.action && (
                <span className="chip mr-2 mb-1 inline-block">{m.action}</span>
              )}
              {m.text}
            </div>
          </div>
        ))}

        {busy && (
          <div className="flex justify-start">
            <div className="flex items-center gap-2 rounded-lg border border-border bg-surface-2 px-3.5 py-2.5 text-sm text-muted">
              <span className="status-dot h-1.5 w-1.5 rounded-full bg-accent" />
              Analyzing…
            </div>
          </div>
        )}
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          void send(input);
        }}
        className="flex gap-2 border-t border-border p-3"
      >
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder={`Ask about ${businessId}…`}
          className="input flex-1"
        />
        <button type="submit" disabled={busy} className="btn btn-primary">
          Ask
        </button>
      </form>
    </div>
  );
}
