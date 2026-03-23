"use client";

import { useEffect, useRef, useCallback } from "react";

const WS_BASE = (typeof window !== "undefined"
  ? (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1").replace(/^http/, "ws").replace(/^https/, "wss")
  : "ws://localhost:8000/api/v1");

export function useIngestionWebSocket(
  datasetId: string | null,
  onStatus: (data: { document_id: string; status: string; progress?: number; error?: string }) => void
) {
  const wsRef = useRef<WebSocket | null>(null);
  const onStatusRef = useRef(onStatus);
  onStatusRef.current = onStatus;

  useEffect(() => {
    if (!datasetId) return;
    const url = `${WS_BASE}/ws/ingestion`;  // /api/v1 + /ws (prefix) + /ingestion
    const ws = new WebSocket(url);
    wsRef.current = ws;

    ws.onopen = () => {
      ws.send(JSON.stringify({ action: "subscribe", dataset_id: datasetId }));
    };

    ws.onmessage = (e) => {
      try {
        const data = JSON.parse(e.data);
        if (data.type === "ingestion_status") {
          onStatusRef.current?.({
            document_id: data.document_id,
            status: data.status,
            progress: data.progress,
            error: data.error,
          });
        }
      } catch (_) {}
    };

    return () => {
      if (datasetId && wsRef.current) {
        wsRef.current.send(JSON.stringify({ action: "unsubscribe" }));
      }
      ws.close();
      wsRef.current = null;
    };
  }, [datasetId]);
}
