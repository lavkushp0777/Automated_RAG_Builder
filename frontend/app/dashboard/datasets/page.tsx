"use client";

import { useEffect, useState, useCallback } from "react";
import { useDropzone } from "react-dropzone";
import { api } from "@/lib/api";
import { useStore } from "@/lib/store";
import { useIngestionWebSocket } from "@/lib/useIngestionWS";
import toast from "react-hot-toast";
import { Upload, Database, Plus, FileText, Link, Loader2, Check, XCircle } from "lucide-react";

interface Document {
  id: string;
  filename: string;
  file_type: string;
  document_type: string;
  status: string;
  page_count?: number;
  error_message?: string;
  created_at: string;
}

export default function DatasetsPage() {
  const [datasets, setDatasets] = useState<{ id: string; name: string; document_count: number; chunk_count: number }[]>([]);
  const [documents, setDocuments] = useState<Document[]>([]);
  const [loading, setLoading] = useState(true);
  const [creating, setCreating] = useState(false);
  const [newName, setNewName] = useState("");
  const [urlInput, setUrlInput] = useState("");
  const [ingestingUrl, setIngestingUrl] = useState(false);
  const [previewDoc, setPreviewDoc] = useState<Document | null>(null);
  const [previewText, setPreviewText] = useState("");
  const [statusFilter, setStatusFilter] = useState<"all" | "pending" | "processing" | "completed" | "failed">("all");
  const [search, setSearch] = useState("");
  const workspaces = useStore((s) => s.workspaces);
  const currentWorkspace = useStore((s) => s.currentWorkspace);
  const currentDataset = useStore((s) => s.currentDataset);
  const setCurrentDataset = useStore((s) => s.setCurrentDataset);
  const setStoreDatasets = useStore((s) => s.setDatasets);

  const workspaceId = currentWorkspace?.id || workspaces[0]?.id;
  const datasetId = currentDataset?.id;

  const totalDocs = datasets.reduce((acc, d) => acc + (d.document_count || 0), 0);
  const totalChunks = datasets.reduce((acc, d) => acc + (d.chunk_count || 0), 0);

  const loadDatasets = useCallback(() => {
    if (!workspaceId) return;
    api.get(`/datasets/?workspace_id=${workspaceId}`).then((data: unknown) => {
      const d = (data as { id: string; name: string; document_count: number; chunk_count: number }[]);
      setDatasets(d);
      setStoreDatasets(d);
      setLoading(false);
    }).catch(() => setLoading(false));
  }, [workspaceId, setStoreDatasets]);

  const loadDocuments = useCallback(() => {
    if (!datasetId) return;
    api.get(`/documents/?dataset_id=${datasetId}`).then((data: unknown) => {
      setDocuments((data as Document[]) || []);
    });
  }, [datasetId]);

  useEffect(() => loadDatasets(), [loadDatasets]);
  useEffect(() => loadDocuments(), [loadDocuments]);

  useIngestionWebSocket(datasetId || null, (data) => {
    setDocuments((prev) =>
      prev.map((d) =>
        d.id === data.document_id
          ? { ...d, status: data.status, error_message: data.error }
          : d
      )
    );
    if (data.status === "completed" || data.status === "failed") loadDocuments();
  });

  const onDrop = useCallback(async (files: File[]) => {
    if (!datasetId || !files.length) {
      toast.error("Select a dataset first");
      return;
    }
    for (const file of files) {
      try {
        await api.upload("/documents/upload", file, datasetId);
        toast.success(`Uploaded ${file.name}`);
        loadDocuments();
        loadDatasets();
      } catch {
        toast.error(`Failed to upload ${file.name}`);
      }
    }
  }, [datasetId, loadDocuments, loadDatasets]);

  async function ingestUrl() {
    if (!urlInput.trim() || !datasetId) return;
    setIngestingUrl(true);
    try {
      await api.post("/documents/ingest-url", {
        dataset_id: datasetId,
        url: urlInput.trim().startsWith("http") ? urlInput.trim() : `https://${urlInput.trim()}`,
      });
      toast.success("URL queued for ingestion");
      setUrlInput("");
      loadDocuments();
      loadDatasets();
    } catch (e: unknown) {
      toast.error(e instanceof Error ? e.message : "Failed to ingest URL");
    } finally {
      setIngestingUrl(false);
    }
  }

  async function showPreview(doc: Document) {
    setPreviewDoc(doc);
    try {
      const data = await api.get(`/documents/${doc.id}/preview`);
      setPreviewText(data.preview || "[No preview]");
    } catch {
      setPreviewText("[Failed to load preview]");
    }
  }

  async function downloadRaw(doc: Document) {
    try {
      await api.download(`/documents/${doc.id}/download/raw`, doc.filename);
    } catch (e: unknown) {
      toast.error(e instanceof Error ? e.message : "Download failed");
    }
  }

  async function downloadChunks(doc: Document) {
    try {
      await api.download(`/documents/${doc.id}/download/chunks?format=csv`, `${doc.filename || doc.id}_chunks.csv`);
    } catch (e: unknown) {
      toast.error(e instanceof Error ? e.message : "Download failed");
    }
  }

  async function downloadEmbeddings(doc: Document) {
    try {
      await api.download(`/documents/${doc.id}/download/embeddings`, `${doc.filename || doc.id}_embeddings.json`);
    } catch (e: unknown) {
      toast.error(e instanceof Error ? e.message : "Download failed");
    }
  }

  async function exportDataset(format: "csv" | "jsonl", includeEmbeddings: boolean) {
    if (!datasetId) {
      toast.error("Select a dataset first");
      return;
    }
    try {
      const qs = `?format=${format}&include_embeddings=${includeEmbeddings ? "true" : "false"}`;
      await api.download(`/datasets/${datasetId}/export${qs}`, `dataset_${datasetId}.${format === "csv" ? "csv" : "jsonl"}`);
    } catch (e: unknown) {
      toast.error(e instanceof Error ? e.message : "Export failed");
    }
  }

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      "application/pdf": [".pdf"],
      "application/vnd.openxmlformats-officedocument.wordprocessingml.document": [".docx"],
      "text/plain": [".txt", ".md"],
      "text/csv": [".csv"],
      "image/*": [".png", ".jpg", ".jpeg"],
      "audio/*": [".mp3", ".wav", ".m4a"],
      "video/*": [".mp4", ".webm"],
    },
    multiple: true,
  });

  async function createDataset() {
    if (!newName.trim() || !workspaceId) return;
    setCreating(true);
    try {
      await api.post("/datasets/", {
        workspace_id: workspaceId,
        name: newName.trim(),
      });
      setNewName("");
      toast.success("Dataset created");
      loadDatasets();
    } catch {
      toast.error("Failed to create dataset");
    } finally {
      setCreating(false);
    }
  }

  const StatusIcon = ({ status }: { status: string }) => {
    if (status === "completed") return <Check className="w-4 h-4 text-green-600" />;
    if (status === "failed") return <XCircle className="w-4 h-4 text-red-600" />;
    if (status === "processing") return <Loader2 className="w-4 h-4 animate-spin text-primary" />;
    return <Loader2 className="w-4 h-4 text-muted-foreground" />;
  };

  const StatusPill = ({ status }: { status: string }) => {
    const map: Record<string, string> = {
      completed: "bg-green-100 text-green-700",
      processing: "bg-amber-100 text-amber-700",
      failed: "bg-red-100 text-red-700",
      pending: "bg-slate-100 text-slate-700",
    };
  const cls = map[status] || map.pending;
    return <span className={`px-2 py-1 rounded-full text-[11px] font-semibold uppercase tracking-wide ${cls}`}>{status}</span>;
  };

  const filteredDocuments = documents.filter((d) => {
    const matchesStatus = statusFilter === "all" || d.status === statusFilter;
    const matchesSearch =
      !search ||
      d.filename.toLowerCase().includes(search.toLowerCase()) ||
      (d.document_type || "").toLowerCase().includes(search.toLowerCase());
    return matchesStatus && matchesSearch;
  });

  if (!workspaceId) {
    return (
      <div className="p-8 text-center text-muted-foreground">
        Create a workspace first.
      </div>
    );
  }

  return (
    <div className="p-8 max-w-6xl space-y-6 bg-gradient-to-b from-white via-slate-50 to-slate-100 min-h-[calc(100vh-64px)] rounded-3xl shadow-sm">
      <div className="flex items-start justify-between gap-4">
        <div>
          <p className="text-xs uppercase tracking-[0.2em] text-primary mb-1">RAG Builder</p>
          <h1 className="text-3xl font-bold leading-tight">Datasets</h1>
          <p className="text-sm text-muted-foreground mt-1">Upload, manage, and export your corpus with production-ready controls.</p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={() => loadDatasets()}
            className="px-3 py-2 rounded-lg border bg-background hover:bg-muted/50 text-sm shadow-sm"
          >
            Refresh
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        <div className="rounded-2xl border bg-white p-4 shadow-sm">
          <p className="text-xs text-muted-foreground">Workspaces</p>
          <p className="text-2xl font-semibold mt-1">{workspaces.length || 0}</p>
          <p className="text-[11px] text-muted-foreground mt-1">active</p>
        </div>
        <div className="rounded-2xl border bg-white p-4 shadow-sm">
          <p className="text-xs text-muted-foreground">Documents</p>
          <p className="text-2xl font-semibold mt-1">{totalDocs}</p>
          <p className="text-[11px] text-muted-foreground mt-1">across datasets</p>
        </div>
        <div className="rounded-2xl border bg-white p-4 shadow-sm">
          <p className="text-xs text-muted-foreground">Chunks</p>
          <p className="text-2xl font-semibold mt-1">{totalChunks}</p>
          <p className="text-[11px] text-muted-foreground mt-1">indexed</p>
        </div>
      </div>

      <div className="flex gap-2 mb-6">
        <input
          value={newName}
          onChange={(e) => setNewName(e.target.value)}
          placeholder="New dataset name"
          className="flex-1 max-w-xs px-4 py-2 rounded-lg border"
        />
        <button
          onClick={createDataset}
          disabled={creating || !newName.trim()}
          className="px-4 py-2 rounded-lg bg-primary text-primary-foreground disabled:opacity-50"
        >
          <Plus className="w-4 h-4 inline mr-1" /> Create
        </button>
      </div>

      <div className="flex flex-wrap gap-3 items-center mb-4">
        <div className="flex items-center gap-2">
          <span className="text-sm text-muted-foreground">Status</span>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value as typeof statusFilter)}
            className="px-3 py-1.5 rounded-lg border bg-white text-sm"
          >
            <option value="all">All</option>
            <option value="pending">Pending</option>
            <option value="processing">Processing</option>
            <option value="completed">Completed</option>
            <option value="failed">Failed</option>
          </select>
        </div>
        <div className="flex-1 min-w-[240px]">
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search documents by name or type"
            className="w-full px-4 py-2 rounded-lg border bg-white text-sm"
          />
        </div>
      </div>

      <div className="grid gap-4 md:grid-cols-2 mb-8">
        {datasets.map((ds) => (
          <div
            key={ds.id}
            onClick={() => setCurrentDataset(ds as never)}
            className={`p-4 rounded-xl border cursor-pointer transition-all shadow-sm ${
              currentDataset?.id === ds.id ? "border-primary bg-primary/5 ring-2 ring-primary/20" : "hover:bg-muted/50"
            }`}
          >
            <div className="flex items-center gap-2">
              <Database className="w-5 h-5 text-primary" />
              <span className="font-medium">{ds.name}</span>
            </div>
            <p className="text-sm text-muted-foreground mt-1 flex items-center gap-2">
              <span className="px-2 py-0.5 rounded-full bg-muted text-xs">{ds.document_count} docs</span>
              <span className="px-2 py-0.5 rounded-full bg-muted text-xs">{ds.chunk_count} chunks</span>
            </p>
          </div>
        ))}
      </div>

      {currentDataset && (
        <>
          <div
            {...getRootProps()}
            className={`border-2 border-dashed rounded-2xl p-8 text-center cursor-pointer transition-colors mb-6 shadow-sm ${
              isDragActive ? "border-primary bg-primary/5" : "border-muted-foreground/30 hover:border-primary/50 bg-card"
            }`}
          >
            <input {...getInputProps()} />
            <Upload className="w-10 h-10 mx-auto text-muted-foreground mb-2" />
            <p className="text-muted-foreground mb-2">Drag & drop files or click to upload</p>
            <p className="text-xs text-muted-foreground">PDF, DOCX, TXT, CSV, Images, Audio, Video</p>
          </div>

          <div className="flex gap-2 mb-6">
            <input
              value={urlInput}
              onChange={(e) => setUrlInput(e.target.value)}
              placeholder="https://example.com/page"
              className="flex-1 px-4 py-2 rounded-lg border"
            />
            <button
              onClick={ingestUrl}
              disabled={ingestingUrl || !urlInput.trim()}
              className="px-4 py-2 rounded-lg bg-secondary hover:bg-secondary/80 disabled:opacity-50 flex items-center gap-2"
            >
              <Link className="w-4 h-4" />
              {ingestingUrl ? "Ingesting..." : "Add URL"}
            </button>
          </div>

          <div className="flex flex-wrap items-center gap-2 mb-4 text-sm">
            <span className="text-muted-foreground">Export dataset:</span>
            <button
              onClick={() => exportDataset("csv", false)}
              className="px-3 py-1 rounded-lg border hover:bg-muted/50"
            >
              CSV (chunks)
            </button>
            <button
              onClick={() => exportDataset("jsonl", false)}
              className="px-3 py-1 rounded-lg border hover:bg-muted/50"
            >
              JSONL
            </button>
            <button
              onClick={() => exportDataset("csv", true)}
              className="px-3 py-1 rounded-lg border hover:bg-muted/50"
            >
              CSV + embeddings
            </button>
          </div>

          <h2 className="text-lg font-semibold mb-4">Documents</h2>
          <div className="space-y-2 mb-6">
            {filteredDocuments.length === 0 ? (
              <p className="text-muted-foreground text-sm">No documents yet. Upload files or add a URL.</p>
            ) : (
              filteredDocuments.map((doc) => (
                <div
                  key={doc.id}
                  className="flex items-center justify-between p-3 rounded-xl border bg-card hover:bg-muted/30 shadow-sm"
                >
                  <div className="flex items-center gap-3 min-w-0">
                    <StatusIcon status={doc.status} />
                    <FileText className="w-4 h-4 text-muted-foreground shrink-0" />
                    <span className="truncate">{doc.filename}</span>
                    <span className="text-xs text-muted-foreground shrink-0 uppercase">{doc.document_type}</span>
                    <StatusPill status={doc.status} />
                  </div>
                  <div className="flex items-center gap-2 shrink-0">
                    {doc.page_count && (
                      <span className="text-xs text-muted-foreground">{doc.page_count} pgs</span>
                    )}
                    {doc.error_message && (
                      <span className="text-xs text-red-600 max-w-[120px] truncate" title={doc.error_message}>
                        {doc.error_message}
                      </span>
                    )}
                    <button
                      onClick={() => downloadRaw(doc)}
                      className="text-xs text-primary hover:underline"
                    >
                      Raw
                    </button>
                    <button
                      onClick={() => downloadChunks(doc)}
                      className="text-xs text-primary hover:underline"
                    >
                      Chunks
                    </button>
                    <button
                      onClick={() => downloadEmbeddings(doc)}
                      className="text-xs text-primary hover:underline"
                    >
                      Embeddings
                    </button>
                    <button
                      onClick={() => showPreview(doc)}
                      className="text-xs text-primary hover:underline"
                    >
                      Preview
                    </button>
                  </div>
                </div>
              ))
            )}
          </div>

          {previewDoc && (
            <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
              <div className="bg-card rounded-xl max-w-2xl w-full max-h-[80vh] overflow-hidden flex flex-col">
                <div className="p-4 border-b flex justify-between items-center">
                  <h3 className="font-medium truncate">{previewDoc.filename}</h3>
                  <button
                    onClick={() => setPreviewDoc(null)}
                    className="text-muted-foreground hover:text-foreground"
                  >
                    ×
                  </button>
                </div>
                <div className="p-4 overflow-auto flex-1">
                  <pre className="whitespace-pre-wrap text-sm font-sans">{previewText}</pre>
                </div>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
