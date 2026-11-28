import React, { useState } from "react";
import { MessageSquareText, Send, Sparkles, X } from "lucide-react";
import { api } from "@/lib/api";
import type { AIExplainResponse } from "@/types/news";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

interface AskYourNewsModalProps {
  open: boolean;
  onClose: () => void;
}

export function AskYourNewsModal({ open, onClose }: AskYourNewsModalProps) {
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [messages, setMessages] = useState<Array<{ role: "user" | "assistant"; text: string; sources?: string[] }>>([
    {
      role: "assistant",
      text: "Ask me anything about today's AI, Agentic AI, or Product Management stories in your MyNews feed.",
    },
  ]);

  if (!open) return null;

  const handleAsk = async (e: React.FormEvent) => {
    e.preventDefault();
    const q = question.trim();
    if (!q || loading) return;
    setMessages((prev) => [...prev, { role: "user", text: q }]);
    setQuestion("");
    setLoading(true);
    try {
      const { data } = await api.post<AIExplainResponse>("/ai/chat", { question: q });
      setMessages((prev) => [
        ...prev,
        { role: "assistant", text: data.answer, sources: data.used_sources },
      ]);
    } catch {
      setMessages((prev) => [
        ...prev,
        { role: "assistant", text: "Unable to query your news right now. Please ensure you are signed in." },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 backdrop-blur-sm">
      <div className="flex h-[540px] w-full max-w-lg flex-col rounded-2xl border border-border bg-card shadow-xl">
        <div className="flex items-center justify-between border-b border-border px-4 py-3">
          <div className="flex items-center gap-2">
            <Sparkles className="h-4 w-4 text-primary" />
            <h3 className="text-sm font-bold">Ask Your News</h3>
          </div>
          <button type="button" onClick={onClose} aria-label="Close" className="rounded-lg p-1 hover:bg-secondary">
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="flex-1 space-y-3 overflow-y-auto p-4">
          {messages.map((m, idx) => (
            <div key={idx} className={m.role === "user" ? "flex justify-end" : "flex justify-start"}>
              <div
                className={
                  m.role === "user"
                    ? "max-w-[85%] rounded-2xl rounded-tr-sm bg-primary px-3.5 py-2 text-xs text-primary-foreground"
                    : "max-w-[90%] rounded-2xl rounded-tl-sm bg-secondary px-3.5 py-2.5 text-xs leading-relaxed text-foreground whitespace-pre-line"
                }
              >
                {m.text}
                {m.sources && m.sources.length > 0 && (
                  <div className="mt-2 border-t border-border/60 pt-1.5 text-[10px] text-muted-foreground">
                    Sources: {m.sources.slice(0, 3).join(" • ")}
                  </div>
                )}
              </div>
            </div>
          ))}
          {loading && (
            <div className="flex items-center gap-2 text-xs text-muted-foreground">
              <MessageSquareText className="h-3.5 w-3.5 animate-pulse" />
              <span>Reading your collected articles...</span>
            </div>
          )}
        </div>

        <form onSubmit={handleAsk} className="flex items-center gap-2 border-t border-border p-3">
          <Input
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="e.g., What happened with AI agents this week?"
          />
          <Button type="submit" size="icon" disabled={loading || !question.trim()} aria-label="Send">
            <Send className="h-4 w-4" />
          </Button>
        </form>
      </div>
    </div>
  );
}
