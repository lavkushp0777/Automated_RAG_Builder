"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import toast from "react-hot-toast";
import { Plug, Plus, Check } from "lucide-react";

const STORAGE_PROVIDERS = [
  { id: "aws_s3", name: "AWS S3", config: ["bucket", "region"], creds: ["access_key", "secret_key"] },
  { id: "gcs", name: "Google Cloud Storage", config: ["bucket"], creds: ["service_account_json"] },
  { id: "azure_blob", name: "Azure Blob", config: ["container"], creds: ["connection_string"] },
];

const VECTOR_PROVIDERS = [
  { id: "pinecone", name: "Pinecone", config: ["environment"], creds: ["api_key"] },
  { id: "weaviate", name: "Weaviate", config: ["url"], creds: ["api_key"] },
  { id: "chroma", name: "Chroma", config: ["url"], creds: [] },
  { id: "milvus", name: "Milvus", config: ["host", "port"], creds: [] },
];

const ALL_PROVIDERS = [...STORAGE_PROVIDERS, ...VECTOR_PROVIDERS];

export default function IntegrationsPage() {
  const [integrations, setIntegrations] = useState<
    { id: string; name: string; provider: string; is_active: boolean }[]
  >([]);
  const [providers, setProviders] = useState<{
    storage: string[];
    database: string[];
    vector: string[];
  } | null>(null);
  const [showAdd, setShowAdd] = useState(false);
  const [creating, setCreating] = useState(false);
  const [newName, setNewName] = useState("");
  const [newProvider, setNewProvider] = useState("aws_s3");
  const [config, setConfig] = useState<Record<string, string>>({});
  const [credentials, setCredentials] = useState<Record<string, string>>({});

  useEffect(() => {
    api
      .get("/integrations/")
      .then((data: unknown) => {
        setIntegrations(
          (data as { id: string; name: string; provider: string; is_active: boolean }[]) || []
        );
      })
      .catch(() => {});
    api
      .get("/integrations/providers")
      .then((data: unknown) => {
        setProviders(data as { storage: string[]; database: string[]; vector: string[] });
      })
      .catch(() => {});
  }, []);

  const providerMeta = ALL_PROVIDERS.find((p) => p.id === newProvider);

  async function createIntegration() {
    if (!newName.trim()) {
      toast.error("Enter a name");
      return;
    }
    setCreating(true);
    try {
      const configClean: Record<string, string> = {};
      const credsClean: Record<string, string> = {};
      providerMeta?.config.forEach((k) => {
        if (config[k]) configClean[k] = config[k];
      });
      providerMeta?.creds.forEach((k) => {
        if (credentials[k]) credsClean[k] = credentials[k];
      });

      await api.post("/integrations/", {
        name: newName.trim(),
        provider: newProvider,
        config: configClean,
        credentials: credsClean,
      });
      toast.success("Integration added");
      setShowAdd(false);
      setNewName("");
      setConfig({});
      setCredentials({});
      api.get("/integrations/").then((data: unknown) => {
        setIntegrations(
          (data as { id: string; name: string; provider: string; is_active: boolean }[]) || []
        );
      });
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Failed to add");
    } finally {
      setCreating(false);
    }
  }

  return (
    <div className="p-8 max-w-4xl">
      <h1 className="text-2xl font-bold mb-6">Integrations (BYOI)</h1>
      <p className="text-muted-foreground mb-6">
        Connect your own cloud storage and vector databases. Add your API keys and configuration
        below.
      </p>

      <div className="mb-8">
        <div className="flex justify-between items-center mb-4">
          <h2 className="text-lg font-semibold">Your Integrations</h2>
          <button
            onClick={() => setShowAdd(!showAdd)}
            className="flex items-center gap-2 px-4 py-2 rounded-lg bg-primary text-primary-foreground hover:opacity-90"
          >
            <Plus className="w-4 h-4" />
            Add Integration
          </button>
        </div>

        {showAdd && (
          <div className="p-6 rounded-xl border bg-card mb-6 space-y-4">
            <h3 className="font-medium">Add New Integration</h3>
            <div>
              <label className="block text-sm font-medium mb-1">Name</label>
              <input
                value={newName}
                onChange={(e) => setNewName(e.target.value)}
                placeholder="My S3 Bucket"
                className="w-full px-4 py-2 rounded-lg border bg-background"
              />
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">Provider</label>
              <select
                value={newProvider}
                onChange={(e) => {
                  setNewProvider(e.target.value);
                  setConfig({});
                  setCredentials({});
                }}
                className="w-full px-4 py-2 rounded-lg border bg-background"
              >
                {ALL_PROVIDERS.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.name}
                  </option>
                ))}
              </select>
            </div>
            {providerMeta?.config.map((key) => (
              <div key={key}>
                <label className="block text-sm font-medium mb-1 capitalize">
                  {key.replace(/_/g, " ")}
                </label>
                <input
                  value={config[key] || ""}
                  onChange={(e) => setConfig({ ...config, [key]: e.target.value })}
                  placeholder={key === "url" ? "https://..." : key}
                  className="w-full px-4 py-2 rounded-lg border bg-background"
                />
              </div>
            ))}
            {providerMeta?.creds.map((key) => (
              <div key={key}>
                <label className="block text-sm font-medium mb-1 capitalize">
                  {key.replace(/_/g, " ")}
                </label>
                <input
                  type="password"
                  value={credentials[key] || ""}
                  onChange={(e) => setCredentials({ ...credentials, [key]: e.target.value })}
                  placeholder="••••••••"
                  className="w-full px-4 py-2 rounded-lg border bg-background"
                />
              </div>
            ))}
            <div className="flex gap-2">
              <button
                onClick={createIntegration}
                disabled={creating || !newName.trim()}
                className="px-4 py-2 rounded-lg bg-primary text-primary-foreground disabled:opacity-50"
              >
                {creating ? "Adding..." : "Add"}
              </button>
              <button
                onClick={() => setShowAdd(false)}
                className="px-4 py-2 rounded-lg border hover:bg-muted"
              >
                Cancel
              </button>
            </div>
          </div>
        )}

        <div className="space-y-2">
          {integrations.length === 0 ? (
            <p className="text-muted-foreground text-sm">
              No integrations yet. Click &quot;Add Integration&quot; to connect cloud storage or
              vector DBs.
            </p>
          ) : (
            integrations.map((i) => (
              <div
                key={i.id}
                className="flex items-center justify-between p-4 rounded-lg border bg-card"
              >
                <div className="flex items-center gap-3">
                  <Plug className="w-5 h-5 text-primary" />
                  <div>
                    <p className="font-medium">{i.name}</p>
                    <p className="text-sm text-muted-foreground">{i.provider}</p>
                  </div>
                  {i.is_active && (
                    <span className="flex items-center gap-1 text-sm text-green-600">
                      <Check className="w-4 h-4" /> Active
                    </span>
                  )}
                </div>
              </div>
            ))
          )}
        </div>
      </div>

      <div>
        <h2 className="text-lg font-semibold mb-4">Supported Providers</h2>
        {providers && (
          <div className="grid gap-4 md:grid-cols-3">
            <div className="p-4 rounded-lg border">
              <h3 className="font-medium mb-2">Storage</h3>
              <ul className="text-sm text-muted-foreground space-y-1">
                {providers.storage?.map((p) => (
                  <li key={p}>{p}</li>
                ))}
              </ul>
            </div>
            <div className="p-4 rounded-lg border">
              <h3 className="font-medium mb-2">Database</h3>
              <ul className="text-sm text-muted-foreground space-y-1">
                {providers.database?.map((p) => (
                  <li key={p}>{p}</li>
                ))}
              </ul>
            </div>
            <div className="p-4 rounded-lg border">
              <h3 className="font-medium mb-2">Vector DB</h3>
              <ul className="text-sm text-muted-foreground space-y-1">
                {providers.vector?.map((p) => (
                  <li key={p}>{p}</li>
                ))}
              </ul>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
