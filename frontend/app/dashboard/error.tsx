"use client";

import { useEffect } from "react";

export default function DashboardError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  useEffect(() => {
    console.error(error);
  }, [error]);

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-primary/5 to-primary/20">
      <div className="text-center p-8 max-w-md">
        <h1 className="text-xl font-bold text-destructive mb-2">Connection Error</h1>
        <p className="text-muted-foreground mb-4">{error.message}</p>
        <p className="text-sm text-muted-foreground mb-4">
          Ensure the backend is running on port 8000.
        </p>
        <button
          onClick={reset}
          className="px-4 py-2 rounded-lg bg-primary text-primary-foreground hover:opacity-90"
        >
          Retry
        </button>
      </div>
    </div>
  );
}
