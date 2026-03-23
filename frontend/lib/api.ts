const API_BASE = process.env.NEXT_PUBLIC_API_URL || "/api/proxy";

let token: string | null = null;

export function setAuthToken(t: string) {
  token = t;
  if (typeof window !== "undefined") localStorage.setItem("rag_token", t);
}

export function getAuthToken(): string | null {
  if (token) return token;
  if (typeof window !== "undefined") return localStorage.getItem("rag_token");
  return null;
}

async function fetchApi(path: string, options: RequestInit = {}) {
  const headers: HeadersInit = {
    "Content-Type": "application/json",
    ...options.headers,
  };
  const t = getAuthToken();
  if (t) (headers as Record<string, string>)["Authorization"] = `Bearer ${t}`;

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (res.status === 401) {
    if (typeof window !== "undefined") {
      localStorage.removeItem("rag_token");
      localStorage.removeItem("rag-app");
      window.location.href = "/dashboard";
    }
    throw new Error("Unauthorized");
  }
  if (!res.ok) {
    const text = await res.text();
    let msg = `Request failed (${res.status})`;
    try {
      const body = text ? JSON.parse(text) : {};
      if (body.detail) {
        msg = Array.isArray(body.detail)
          ? body.detail.map((d: { msg?: string }) => d.msg).filter(Boolean).join(", ") || msg
          : String(body.detail);
      }
    } catch (_) {
      if (text) msg = text;
    }
    throw new Error(msg);
  }
  return res;
}

export const api = {
  async post(path: string, body?: unknown) {
    const res = await fetchApi(path, { method: "POST", body: body ? JSON.stringify(body) : undefined });
    const text = await res.text();
    return text ? JSON.parse(text) : {};
  },
  async get(path: string) {
    const res = await fetchApi(path);
    const text = await res.text();
    return text ? JSON.parse(text) : {};
  },
  async put(path: string, body?: unknown) {
    const res = await fetchApi(path, { method: "PUT", body: body ? JSON.stringify(body) : undefined });
    const text = await res.text();
    return text ? JSON.parse(text) : {};
  },
  async upload(path: string, file: File, datasetId: string) {
    const form = new FormData();
    form.append("file", file);
    const t = getAuthToken();
    const headers: HeadersInit = {};
    if (t) headers["Authorization"] = `Bearer ${t}`;
    const res = await fetch(`${API_BASE}${path}?dataset_id=${datasetId}`, {
      method: "POST",
      headers,
      body: form,
    });
    return res.json();
  },
  async download(path: string, filename: string) {
    const t = getAuthToken();
    const res = await fetch(`${API_BASE}${path}`, {
      headers: {
        ...(t ? { Authorization: `Bearer ${t}` } : {}),
      },
    });
    if (!res.ok) {
      const text = await res.text();
      throw new Error(text || `Download failed (${res.status})`);
    }
    const blob = await res.blob();
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    window.URL.revokeObjectURL(url);
  },
};

export async function* streamChat(
  workspaceId: string,
  datasetId: string | null,
  message: string,
  sessionId: string | null
) {
  const t = getAuthToken();
  const res = await fetch(`${API_BASE}/chat/`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...(t ? { Authorization: `Bearer ${t}` } : {}),
    },
    body: JSON.stringify({
      workspace_id: workspaceId,
      dataset_id: datasetId,
      message,
      session_id: sessionId,
      stream: true,
    }),
  });
  if (!res.ok) throw new Error(await res.text());
  const reader = res.body?.getReader();
  if (!reader) throw new Error("No reader");
  const decoder = new TextDecoder();
  let buffer = "";
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split("\n\n");
    buffer = lines.pop() || "";
    for (const line of lines) {
      if (line.startsWith("data: ")) {
        try {
          yield JSON.parse(line.slice(6));
        } catch (_) {}
      }
    }
  }
}
