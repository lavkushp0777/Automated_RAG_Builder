"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import toast from "react-hot-toast";
import { Key, Save } from "lucide-react";

const LLM_MODELS = [
  "gpt-4-turbo-preview",
  "gpt-4-turbo",
  "gpt-4o",
  "gpt-4o-mini",
  "gpt-3.5-turbo",
  "claude-3-opus-20240229",
  "claude-3-sonnet-20240229",
  "claude-3-haiku-20240307",
  "gemini-pro",
  "gemini-1.5-pro",
];

const EMBEDDING_MODELS = [
  "text-embedding-3-small",
  "text-embedding-3-large",
  "text-embedding-ada-002",
];

export default function SettingsPage() {
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [openaiKey, setOpenaiKey] = useState("");
  const [anthropicKey, setAnthropicKey] = useState("");
  const [googleKey, setGoogleKey] = useState("");
  const [llmProvider, setLlmProvider] = useState("openai");
  const [llmModel, setLlmModel] = useState("gpt-4-turbo-preview");
  const [embeddingModel, setEmbeddingModel] = useState("text-embedding-3-small");

  const [hasOpenai, setHasOpenai] = useState(false);
  const [hasAnthropic, setHasAnthropic] = useState(false);
  const [hasGoogle, setHasGoogle] = useState(false);

  useEffect(() => {
    api
      .get("/settings/")
      .then((data: Record<string, unknown>) => {
        setHasOpenai(!!data.has_openai_key);
        setHasAnthropic(!!data.has_anthropic_key);
        setHasGoogle(!!data.has_google_key);
        setLlmProvider((data.default_llm_provider as string) || "openai");
        setLlmModel((data.default_llm_model as string) || "gpt-4-turbo-preview");
        setEmbeddingModel((data.default_embedding_model as string) || "text-embedding-3-small");
      })
      .catch(() => toast.error("Failed to load settings"))
      .finally(() => setLoading(false));
  }, []);

  async function save() {
    setSaving(true);
    try {
      const payload: Record<string, unknown> = {
        default_llm_provider: llmProvider,
        default_llm_model: llmModel,
        default_embedding_model: embeddingModel,
      };
      if (openaiKey.trim()) payload.openai_api_key = openaiKey.trim();
      if (anthropicKey.trim()) payload.anthropic_api_key = anthropicKey.trim();
      if (googleKey.trim()) payload.google_api_key = googleKey.trim();

      await api.put("/settings/", payload);
      toast.success("Settings saved");
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Failed to save");
    } finally {
      setSaving(false);
    }
  }

  if (loading) {
    return (
      <div className="p-8">
        <div className="animate-pulse text-muted-foreground">Loading...</div>
      </div>
    );
  }

  return (
    <div className="p-8 max-w-2xl">
      <h1 className="text-2xl font-bold mb-6">Settings</h1>
      <p className="text-muted-foreground mb-8">
        Configure API keys and default models. Keys are stored securely. You can also set them in backend/.env
      </p>

      <div className="space-y-8">
        <div className="space-y-4">
          <h2 className="text-lg font-semibold flex items-center gap-2">
            <Key className="w-5 h-5" /> API Keys
          </h2>
          <div>
            <label className="block text-sm font-medium mb-1">OpenAI API Key</label>
            <input
              type="password"
              value={openaiKey}
              onChange={(e) => setOpenaiKey(e.target.value)}
              placeholder={hasOpenai ? "•••••••• (leave blank to keep)" : "sk-..."}
              className="w-full px-4 py-2 rounded-lg border bg-background"
            />
            <p className="text-xs text-muted-foreground mt-1">Required for embeddings and GPT models</p>
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Anthropic API Key</label>
            <input
              type="password"
              value={anthropicKey}
              onChange={(e) => setAnthropicKey(e.target.value)}
              placeholder={hasAnthropic ? "•••••••• (leave blank to keep)" : "sk-ant-..."}
              className="w-full px-4 py-2 rounded-lg border bg-background"
            />
            <p className="text-xs text-muted-foreground mt-1">Optional, for Claude models</p>
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Google API Key</label>
            <input
              type="password"
              value={googleKey}
              onChange={(e) => setGoogleKey(e.target.value)}
              placeholder={hasGoogle ? "•••••••• (leave blank to keep)" : "AIza..."}
              className="w-full px-4 py-2 rounded-lg border bg-background"
            />
            <p className="text-xs text-muted-foreground mt-1">Optional, for Gemini models</p>
          </div>
        </div>

        <div className="space-y-4">
          <h2 className="text-lg font-semibold">LLM Model</h2>
          <div>
            <label className="block text-sm font-medium mb-1">Provider</label>
            <select
              value={llmProvider}
              onChange={(e) => setLlmProvider(e.target.value)}
              className="w-full px-4 py-2 rounded-lg border bg-background"
            >
              <option value="openai">OpenAI (GPT)</option>
              <option value="anthropic">Anthropic (Claude)</option>
              <option value="google">Google (Gemini)</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Model</label>
            <select
              value={llmModel}
              onChange={(e) => setLlmModel(e.target.value)}
              className="w-full px-4 py-2 rounded-lg border bg-background"
            >
              {LLM_MODELS.map((m) => (
                <option key={m} value={m}>
                  {m}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="space-y-4">
          <h2 className="text-lg font-semibold">Embedding Model</h2>
          <div>
            <label className="block text-sm font-medium mb-1">Model</label>
            <select
              value={embeddingModel}
              onChange={(e) => setEmbeddingModel(e.target.value)}
              className="w-full px-4 py-2 rounded-lg border bg-background"
            >
              {EMBEDDING_MODELS.map((m) => (
                <option key={m} value={m}>
                  {m}
                </option>
              ))}
            </select>
            <p className="text-xs text-muted-foreground mt-1">Used for document indexing and search</p>
          </div>
        </div>

        <button
          onClick={save}
          disabled={saving}
          className="flex items-center gap-2 px-6 py-2 rounded-lg bg-primary text-primary-foreground hover:opacity-90 disabled:opacity-50"
        >
          <Save className="w-4 h-4" />
          {saving ? "Saving..." : "Save Settings"}
        </button>
      </div>
    </div>
  );
}
