"use client";

import { useEffect, useMemo, useState } from "react";
import { api } from "@/lib/api";
import { useStore } from "@/lib/store";
import { Database, MessageSquare, Plus, Upload, Activity, ArrowRight, BarChart3 } from "lucide-react";
import toast from "react-hot-toast";
import Link from "next/link";

export default function DashboardPage() {
  const [loading, setLoading] = useState(true);
  const [newWorkspaceName, setNewWorkspaceName] = useState("");
  const [creating, setCreating] = useState(false);
  const [datasetStats, setDatasetStats] = useState<{ datasets: number; documents: number; chunks: number }>({ datasets: 0, documents: 0, chunks: 0 });
  const [datasetsList, setDatasetsList] = useState<{ id: string; name: string; document_count: number; chunk_count: number }[]>([]);
  const [chatCount, setChatCount] = useState(0);
  const [activity, setActivity] = useState<{ id: string; action: string; detail: string; created_at: string }[]>([]);
  const setWorkspaces = useStore((s) => s.setWorkspaces);
  const setCurrentWorkspace = useStore((s) => s.setCurrentWorkspace);
  const workspaces = useStore((s) => s.workspaces);
  const currentWorkspace = useStore((s) => s.currentWorkspace);

  const loadWorkspaces = () => {
    api.get("/workspaces/").then((data: unknown) => {
      const w = (data as { id: string; name: string; slug: string }[]);
      setWorkspaces(w);
      if (w.length) setCurrentWorkspace(w[0] as never);
      setLoading(false);
    }).catch(() => setLoading(false));
  };

  useEffect(() => { loadWorkspaces(); }, []);

  useEffect(() => {
    if (!currentWorkspace?.id) return;
    const wsId = currentWorkspace.id;
    api.get(`/datasets/?workspace_id=${wsId}`).then((data: unknown) => {
      const ds = (data as { id: string; name: string; document_count: number; chunk_count: number }[]) || [];
      setDatasetsList(ds);
      const documents = ds.reduce((acc, d) => acc + (d.document_count || 0), 0);
      const chunks = ds.reduce((acc, d) => acc + (d.chunk_count || 0), 0);
      setDatasetStats({ datasets: ds.length, documents, chunks });
    }).catch(() => setDatasetStats({ datasets: 0, documents: 0, chunks: 0 }));

    api.get(`/chat/sessions?workspace_id=${wsId}`).then((data: unknown) => {
      setChatCount(((data as { id: string }[]) || []).length);
    }).catch(() => setChatCount(0));

    api.get(`/audit/?workspace_id=${wsId}&limit=5`).then((data: unknown) => {
      const items = (data as any[]) || [];
      const mapped = items.map((a) => ({
        id: a.id,
        action: a.action,
        detail: a.detail?.filename || a.detail?.format || a.target_type || "",
        created_at: a.created_at,
      }));
      setActivity(mapped);
    }).catch(() => setActivity([]));
  }, [currentWorkspace]);

  async function createWorkspace() {
    if (!newWorkspaceName.trim()) return;
    setCreating(true);
    try {
      await api.post("/workspaces/", { name: newWorkspaceName.trim() });
      setNewWorkspaceName("");
      toast.success("Workspace created");
      loadWorkspaces();
    } catch {
      toast.error("Failed to create workspace");
    } finally {
      setCreating(false);
    }
  }

  const checklist = useMemo(() => {
    return [
      { label: "Create a workspace", done: workspaces.length > 0 },
      { label: "Create a dataset", done: datasetStats.datasets > 0 },
      { label: "Upload documents", done: datasetStats.documents > 0 },
      { label: "Ask a question in Chat", done: chatCount > 0 },
    ];
  }, [workspaces.length, datasetStats, chatCount]);

  const checklistProgress = Math.round(
    (checklist.filter((c) => c.done).length / checklist.length) * 100
  );

  return (
    <div className="p-8 max-w-6xl space-y-6">
      <div className="flex items-center justify-between gap-4 flex-wrap">
        <div>
          <p className="text-xs uppercase tracking-[0.2em] text-primary mb-1">Overview</p>
          <h1 className="text-3xl font-bold leading-tight">Dashboard</h1>
          <p className="text-sm text-muted-foreground">Keep an eye on ingestion, datasets, and chat activity.</p>
        </div>
        <div className="flex gap-2">
          {workspaces.length > 0 && (
            <select
              value={currentWorkspace?.id || ""}
              onChange={(e) => {
                const ws = workspaces.find((w) => w.id === e.target.value);
                if (ws) setCurrentWorkspace(ws as never);
              }}
              className="px-3 py-2 rounded-lg border bg-white text-sm"
            >
              {workspaces.map((w) => (
                <option key={w.id} value={w.id}>{w.name}</option>
              ))}
            </select>
          )}
          <Link href="/dashboard/datasets" className="px-3 py-2 rounded-lg border bg-white text-sm hover:bg-muted/50 flex items-center gap-2">
            <Upload className="w-4 h-4" /> Go to Datasets
          </Link>
          <Link href="/dashboard/chat" className="px-3 py-2 rounded-lg bg-primary text-primary-foreground text-sm hover:opacity-90 flex items-center gap-2">
            <MessageSquare className="w-4 h-4" /> Open Chat
          </Link>
        </div>
      </div>

      {loading ? (
        <div className="animate-pulse text-muted-foreground">Loading...</div>
      ) : (
        <>
        <div className="flex gap-2 mb-6">
          <input
            value={newWorkspaceName}
            onChange={(e) => setNewWorkspaceName(e.target.value)}
            placeholder="New workspace name"
            className="flex-1 max-w-xs px-4 py-2 rounded-lg border"
          />
          <button
            onClick={createWorkspace}
            disabled={creating || !newWorkspaceName.trim()}
            className="px-4 py-2 rounded-lg bg-primary text-primary-foreground disabled:opacity-50 flex items-center gap-2"
          >
            <Plus className="w-4 h-4" /> Create Workspace
          </button>
        </div>
        <div className="grid gap-4 md:grid-cols-4">
          <StatCard title="Workspaces" value={workspaces.length} icon={<WorkspacesIcon className="w-8 h-8 text-primary" />} />
          <StatCard title="Datasets" value={datasetStats.datasets} icon={<Database className="w-8 h-8 text-primary" />} />
          <StatCard title="Documents" value={datasetStats.documents} icon={<Upload className="w-8 h-8 text-primary" />} />
          <StatCard title="Chats" value={chatCount} icon={<MessageSquare className="w-8 h-8 text-primary" />} />
        </div>
        </>
      )}

      <div className="grid gap-4 md:grid-cols-2">
        <div className="p-6 rounded-xl border bg-card">
          <div className="flex items-center justify-between mb-3">
            <div>
              <p className="text-xs uppercase tracking-[0.2em] text-primary mb-1">Onboarding</p>
              <h3 className="font-semibold">RAG readiness checklist</h3>
            </div>
            <span className="text-sm text-muted-foreground">{checklistProgress}%</span>
          </div>
          <div className="w-full h-2 rounded-full bg-muted mb-3 overflow-hidden">
            <div className="h-full bg-primary" style={{ width: `${checklistProgress}%` }} />
          </div>
          <ul className="space-y-2 text-sm">
            {checklist.map((item, i) => (
              <li key={i} className="flex items-center gap-2">
                <span className={`w-2.5 h-2.5 rounded-full ${item.done ? "bg-green-500" : "bg-muted-foreground"}`} />
                <span className={item.done ? "line-through text-muted-foreground" : ""}>{item.label}</span>
              </li>
            ))}
          </ul>
        </div>

        <div className="p-6 rounded-xl border bg-card">
          <div className="flex items-center justify-between mb-3">
            <div>
              <p className="text-xs uppercase tracking-[0.2em] text-primary mb-1">Recent activity</p>
              <h3 className="font-semibold">Latest events</h3>
            </div>
            <Activity className="w-5 h-5 text-primary" />
          </div>
          {activity.length === 0 ? (
            <p className="text-sm text-muted-foreground">No activity yet.</p>
          ) : (
            <ul className="space-y-2 text-sm">
              {activity.map((a) => (
                <li key={a.id} className="flex items-center justify-between gap-2 border-b pb-2 last:border-0 last:pb-0">
                  <div>
                    <p className="font-medium capitalize">{a.action.toLowerCase()}</p>
                    <p className="text-xs text-muted-foreground">{a.detail}</p>
                  </div>
                  <span className="text-[11px] text-muted-foreground">{new Date(a.created_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}</span>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <div className="p-6 rounded-xl border bg-card">
          <div className="flex items-center justify-between mb-3">
            <div>
              <p className="text-xs uppercase tracking-[0.2em] text-primary mb-1">Coverage</p>
              <h3 className="font-semibold">Datasets ready for RAG</h3>
            </div>
            <span className="text-sm text-muted-foreground">{datasetStats.datasets ? `${Math.round((datasetsList.filter(d => d.document_count > 0).length / datasetStats.datasets) * 100)}%` : "0%"}</span>
          </div>
          <p className="text-sm text-muted-foreground mb-2">
            {datasetStats.datasets ? `${datasetsList.filter(d => d.document_count > 0).length}/${datasetStats.datasets} datasets have documents ingested.` : "Create your first dataset to start."}
          </p>
          <div className="w-full h-2 rounded-full bg-muted mb-4 overflow-hidden">
            <div
              className="h-full bg-primary"
              style={{ width: `${datasetStats.datasets ? Math.round((datasetsList.filter(d => d.document_count > 0).length / datasetStats.datasets) * 100) : 0}%` }}
            />
          </div>
          <ul className="space-y-2 text-sm">
            {datasetsList.slice(0, 4).map((d) => (
              <li key={d.id} className="flex items-center justify-between border-b pb-2 last:border-0 last:pb-0">
                <div>
                  <p className="font-medium">{d.name}</p>
                  <p className="text-xs text-muted-foreground">{d.document_count} docs · {d.chunk_count} chunks</p>
                </div>
                <Link href="/dashboard/datasets" className="text-xs text-primary hover:underline">Manage</Link>
              </li>
            ))}
            {datasetsList.length === 0 && <li className="text-sm text-muted-foreground">No datasets yet.</li>}
          </ul>
        </div>

        <div className="p-6 rounded-xl border bg-card">
          <div className="flex items-center justify-between mb-3">
            <div>
              <p className="text-xs uppercase tracking-[0.2em] text-primary mb-1">Next steps</p>
              <h3 className="font-semibold">Build a stronger RAG dataset</h3>
            </div>
            <BarChart3 className="w-5 h-5 text-primary" />
          </div>
          <div className="grid md:grid-cols-2 gap-3 text-sm">
            <QuickLink title="Create dataset" href="/dashboard/datasets" desc="Configure chunking & embeddings." />
            <QuickLink title="Upload files" href="/dashboard/datasets" desc="Docs, CSV, audio, video, URLs." />
            <QuickLink title="Chat with data" href="/dashboard/chat" desc="Validate answers with citations." />
            <QuickLink title="Review activity" href="/dashboard" desc="Exports, uploads, downloads." />
          </div>
        </div>
      </div>

      <div className="p-6 rounded-xl border bg-card">
        <div className="flex items-center justify-between mb-3">
          <div>
            <p className="text-xs uppercase tracking-[0.2em] text-primary mb-1">Quick Start</p>
            <h3 className="font-semibold">Do the first lap</h3>
          </div>
        </div>
        <ol className="list-decimal list-inside space-y-2 text-muted-foreground text-sm">
          <li>Create a workspace (or use existing)</li>
          <li>Create a dataset and upload documents</li>
          <li>Optionally set chunk size/overlap to match your data</li>
          <li>Open Chat, ask a question, and verify sources</li>
        </ol>
      </div>
    </div>
  );
}

function WorkspacesIcon({ className }: { className?: string }) {
  return (
    <svg className={className} fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10" />
    </svg>
  );
}

function StatCard({ title, value, icon }: { title: string; value: number | string; icon: React.ReactNode }) {
  return (
    <div className="p-6 rounded-xl border bg-card shadow-sm flex items-center justify-between">
      <div>
        <p className="text-sm text-muted-foreground">{title}</p>
        <p className="text-2xl font-semibold">{value}</p>
      </div>
      <div className="p-3 rounded-full bg-primary/10 text-primary">
        {icon}
      </div>
    </div>
  );
}

function QuickLink({ title, desc, href }: { title: string; desc: string; href: string }) {
  return (
    <Link href={href} className="flex items-center justify-between gap-2 rounded-lg border px-3 py-3 hover:bg-muted/50 transition-colors">
      <div>
        <p className="font-medium">{title}</p>
        <p className="text-xs text-muted-foreground">{desc}</p>
      </div>
      <ArrowRight className="w-4 h-4 text-muted-foreground" />
    </Link>
  );
}
