"use client";

import { useState, useRef, useEffect } from "react";
import { useStore } from "@/lib/store";
import { api, streamChat } from "@/lib/api";
import ReactMarkdown from "react-markdown";
import { Prism as SyntaxHighlighter } from "react-syntax-highlighter";
import { vscDarkPlus } from "react-syntax-highlighter/dist/esm/styles/prism";
import { Send, Sparkles, Wand2, Trash2, Eye, EyeOff } from "lucide-react";

interface Message {
  role: "user" | "assistant";
  content: string;
  sources?: { document?: string; page?: number; score?: number }[];
}

export default function ChatPage() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [sessions, setSessions] = useState<{ id: string; title: string }[]>([]);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const bottomRef = useRef<HTMLDivElement>(null);
  const currentWorkspace = useStore((s) => s.currentWorkspace);
  const currentDataset = useStore((s) => s.currentDataset);
  const workspaces = useStore((s) => s.workspaces);

  const workspaceId = currentWorkspace?.id || workspaces[0]?.id;
  const datasetId = currentDataset?.id || null;
  const datasets = useStore((s) => s.datasets);
  const setDatasets = useStore((s) => s.setDatasets);
  const setCurrentDataset = useStore((s) => s.setCurrentDataset);

  useEffect(() => {
    if (workspaceId) {
      api.get(`/datasets/?workspace_id=${workspaceId}`).then((data: unknown) => {
        setDatasets((data as { id: string; name: string }[]) || []);
      });
    }
  }, [workspaceId, setDatasets]);

  useEffect(() => {
    if (workspaceId) {
      api.get(`/chat/sessions?workspace_id=${workspaceId}`).then((data: unknown) => {
        setSessions((data as { id: string; title: string }[]) || []);
      });
    }
  }, [workspaceId]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const [showSources, setShowSources] = useState(true);

  async function send() {
    if (!input.trim() || !workspaceId || loading) return;
    const userMsg = input.trim();
    setInput("");
    setMessages((m) => [...m, { role: "user", content: userMsg }]);
    setLoading(true);

    let assistantContent = "";
    const sources: { document?: string; page?: number; score?: number }[] = [];

    try {
      for await (const chunk of streamChat(workspaceId, datasetId, userMsg, sessionId)) {
        if (chunk.type === "sources") sources.push(...(chunk.sources || []));
        if (chunk.type === "content") assistantContent += chunk.content || "";
        if (chunk.type === "session" && chunk.session_id) setSessionId(chunk.session_id);
      }
      setMessages((m) => [...m, { role: "assistant", content: assistantContent, sources }]);
    } catch (e) {
      setMessages((m) => [...m, { role: "assistant", content: `Error: ${(e as Error).message}` }]);
    } finally {
      setLoading(false);
    }
  }

  async function exportTranscript() {
    if (!sessionId) {
      alert("Send a message first to create a session.");
      return;
    }
    try {
      await api.download(`/chat/sessions/${sessionId}/export?format=jsonl`, `chat_${sessionId}.jsonl`);
    } catch (e) {
      alert(e instanceof Error ? e.message : "Export failed");
    }
  }

  function clearChat() {
    setMessages([]);
    setSessionId(null);
  }

  if (!workspaceId) {
    return (
      <div className="p-8 text-center text-muted-foreground">
        Create a workspace first from the dashboard.
      </div>
    );
  }

  return (
    <div className="flex flex-col h-full bg-gradient-to-b from-slate-50 to-slate-100">
      <div className="max-w-5xl mx-auto w-full px-6 pt-6">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="text-xs uppercase tracking-[0.2em] text-primary mb-1">Assistant</p>
            <h1 className="text-3xl font-bold leading-tight">Chat with your data</h1>
            <p className="text-sm text-muted-foreground">Grounded answers with citations. Select a dataset to focus context.</p>
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setShowSources((v) => !v)}
              className="px-3 py-2 rounded-lg border bg-white text-sm hover:bg-muted/50"
            >
              {showSources ? <EyeOff className="w-4 h-4 inline mr-1" /> : <Eye className="w-4 h-4 inline mr-1" />}
              {showSources ? "Hide sources" : "Show sources"}
            </button>
            <button
              type="button"
              onClick={clearChat}
              className="px-3 py-2 rounded-lg border bg-white text-sm hover:bg-muted/50"
            >
              <Trash2 className="w-4 h-4 inline mr-1" />
              Clear
            </button>
          </div>
        </div>
      </div>
      <div className="flex-1 overflow-auto p-6 space-y-6 max-w-5xl mx-auto w-full">
        {messages.length === 0 && (
          <div className="text-center text-muted-foreground py-12">
            <p className="text-lg mb-2">Ask anything about your data</p>
            <p className="text-sm">
              {datasetId
                ? "Responses will use your selected dataset and cite sources."
                : "Go to Datasets to create one and upload documents, then select it for RAG."}
            </p>
          </div>
        )}
        {messages.map((m, i) => (
          <div
            key={i}
            className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}
          >
            <div
              className={`max-w-[80%] rounded-2xl px-4 py-3 shadow-sm ${
                m.role === "user"
                  ? "bg-primary text-primary-foreground"
                  : "bg-white border"
              }`}
            >
              {m.role === "assistant" ? (
                <div className="prose-chat prose-sm dark:prose-invert max-w-none">
                  <ReactMarkdown
                    components={{
                      code({ node, className, children, ...props }) {
                        const match = /language-(\w+)/.exec(className || "");
                        return match ? (
                          <SyntaxHighlighter style={vscDarkPlus} language={match[1]} PreTag="div" {...props}>
                            {String(children).replace(/\n$/, "")}
                          </SyntaxHighlighter>
                        ) : (
                          <code className={className} {...props}>{children}</code>
                        );
                      },
                    }}
                  >
                    {m.content}
                  </ReactMarkdown>
                  {showSources && m.sources && m.sources.length > 0 && (
                    <div className="mt-2 pt-2 border-t border-border text-xs text-muted-foreground flex flex-wrap gap-2">
                      {m.sources.map((s, j) => (
                        <span key={j} className="px-2 py-1 rounded-full bg-primary/10 text-primary">
                          Doc {s.document || "?"}{s.page ? ` · p${s.page}` : ""}{s.score ? ` · ${Math.round((s.score || 0) * 100) / 100}` : ""}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              ) : (
                <p>{m.content}</p>
              )}
            </div>
          </div>
        ))}
        {loading && (
          <div className="flex justify-start">
            <div className="bg-muted rounded-2xl px-4 py-2 animate-pulse">Thinking...</div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>
      <div className="p-4 border-t flex flex-col gap-2 bg-white/70 backdrop-blur">
        <div className="flex items-center gap-3 text-sm text-muted-foreground">
          <span className="text-xs">Session: {sessionId ? sessionId : "will be created on send"}</span>
          <button
            type="button"
            onClick={exportTranscript}
            disabled={!sessionId}
            className="px-3 py-1 rounded-lg border hover:bg-muted/50 disabled:opacity-50"
          >
            Export transcript
          </button>
        </div>
        {workspaceId && (
          <select
            value={currentDataset?.id || ""}
            onChange={(e) => {
              const d = datasets.find((x) => x.id === e.target.value);
              setCurrentDataset(d || null);
            }}
            className="w-full max-w-xs text-sm rounded border bg-background px-3 py-1.5"
          >
            <option value="">No dataset (general chat)</option>
            {datasets.map((d) => (
              <option key={d.id} value={d.id}>{d.name}</option>
            ))}
          </select>
        )}
        <form
          onSubmit={(e) => {
            e.preventDefault();
            send();
          }}
          className="flex gap-2"
        >
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask a question..."
            className="flex-1 px-4 py-2 rounded-xl border bg-background"
          />
          <button
            type="submit"
            disabled={loading}
            className="p-2 rounded-xl bg-primary text-primary-foreground hover:opacity-90 disabled:opacity-50"
          >
            <Send className="w-5 h-5" />
          </button>
        </form>
      </div>
    </div>
  );
}
