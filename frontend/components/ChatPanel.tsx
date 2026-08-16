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
    <div className="card flex h-full min-h-[420px] flex-col">
      <div className="border-b border-border px-4 py-3">
        <h3 className="text-sm font-semibold">Ask in plain English</h3>
        <p className="text-xs text-muted">e.g. &quot;What if I raise prices 10%?&quot;</p>
      </div>

      <div ref={scrollRef} className="flex-1 space-y-3 overflow-y-auto p-4">
        {messages.length === 0 && (
          <div className="flex flex-wrap gap-2 pt-1">
            {QUICK_PROMPTS.map((p) => (
              <button
                key={p}
                onClick={() => send(p)}
                className="rounded-full border border-border bg-accent-soft px-3 py-1.5 text-xs text-accent transition hover:bg-indigo-200"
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
              className={`max-w-[85%] rounded-2xl px-3.5 py-2.5 text-sm ${
                m.role === "user"
                  ? "bg-accent text-white"
                  : "bg-accent-soft text-foreground"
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
            <div className="rounded-2xl bg-accent-soft px-3.5 py-2.5 text-sm text-muted">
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
          className="flex-1 rounded-lg border border-border bg-background px-3 py-2 text-sm outline-none focus:border-accent"
        />
        <button
          type="submit"
          disabled={busy}
          className="rounded-lg bg-accent px-4 py-2 text-sm font-semibold text-white disabled:opacity-50"
        >
          Ask
        </button>
      </form>
    </div>
  );
}