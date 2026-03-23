"use client";

import { useEffect, useState, useRef } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { api, setAuthToken } from "@/lib/api";
import { useStore } from "@/lib/store";
import {
  LayoutDashboard,
  MessageSquare,
  Database,
  Plug,
  LogOut,
  Settings,
} from "lucide-react";

const DEMO_EMAIL = "demo@example.com";
const DEMO_PASSWORD = "demo1234";
const nav = [
  { href: "/dashboard", label: "Overview", icon: LayoutDashboard },
  { href: "/dashboard/chat", label: "Chat", icon: MessageSquare },
  { href: "/dashboard/datasets", label: "Datasets", icon: Database },
  { href: "/dashboard/integrations", label: "Integrations", icon: Plug },
  { href: "/dashboard/settings", label: "Settings", icon: Settings },
];

export default function DashboardLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const pathname = usePathname();
  const router = useRouter();
  const user = useStore((s) => s.user);
  const workspaces = useStore((s) => s.workspaces);
  const currentWorkspace = useStore((s) => s.currentWorkspace);
  const setUser = useStore((s) => s.setUser);
  const setCurrentWorkspace = useStore((s) => s.setCurrentWorkspace);
  const [error, setError] = useState<string | null>(null);
  const loginStarted = useRef(false);

  useEffect(() => {
    if (user) return;
    if (loginStarted.current) return;
    loginStarted.current = true;
    (async () => {
      try {
        try {
          const data = await api.post("/auth/login", { email: DEMO_EMAIL, password: DEMO_PASSWORD });
          setAuthToken(data.access_token);
          setUser(data.user);
        } catch {
          const data = await api.post("/auth/register", {
            email: DEMO_EMAIL,
            password: DEMO_PASSWORD,
            full_name: "Demo User",
          });
          setAuthToken(data.access_token);
          setUser(data.user);
        }
      } catch (e) {
        loginStarted.current = false;
        setError(e instanceof Error ? e.message : "Connection failed");
      }
    })();
  }, [user, setUser]);

  const logout = () => {
    setUser(null);
    localStorage.removeItem("rag_token");
    localStorage.removeItem("rag-app");
    loginStarted.current = false;
    router.push("/dashboard");
  };

  if (error) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-primary/5 to-primary/20">
        <div className="text-center p-8 max-w-md">
          <h1 className="text-xl font-bold text-destructive mb-2">Connection Error</h1>
          <p className="text-muted-foreground mb-4">{error}</p>
          <p className="text-sm text-muted-foreground mb-4">Ensure backend is running on port 8000.</p>
          <button
            onClick={() => { setError(null); loginStarted.current = false; }}
            className="px-4 py-2 rounded-lg bg-primary text-primary-foreground"
          >
            Retry
          </button>
        </div>
      </div>
    );
  }

  if (!user) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="animate-pulse text-muted-foreground">Loading...</div>
      </div>
    );
  }

  return (
    <div className="flex h-screen">
      <aside className="w-64 border-r bg-card flex flex-col">
        <div className="p-4 border-b">
          <h2 className="font-semibold">RAG Builder</h2>
          <p className="text-xs text-muted-foreground truncate">{user.email}</p>
          {workspaces.length > 0 && (
            <select
              value={currentWorkspace?.id || ""}
              onChange={(e) => {
                const w = workspaces.find((x) => x.id === e.target.value);
                if (w) setCurrentWorkspace(w);
              }}
              className="mt-2 w-full text-sm rounded border bg-background px-2 py-1"
            >
              {workspaces.map((w) => (
                <option key={w.id} value={w.id}>{w.name}</option>
              ))}
            </select>
          )}
        </div>
        <nav className="flex-1 p-2 space-y-1">
          {nav.map((item) => {
            const Icon = item.icon;
            const active = pathname === item.href;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`flex items-center gap-2 px-3 py-2 rounded-lg text-sm ${
                  active ? "bg-primary/10 text-primary" : "hover:bg-muted"
                }`}
              >
                <Icon className="w-4 h-4" />
                {item.label}
              </Link>
            );
          })}
        </nav>
        <div className="p-2 border-t">
          <button
            onClick={logout}
            className="flex items-center gap-2 w-full px-3 py-2 rounded-lg text-sm hover:bg-muted text-muted-foreground"
          >
            <LogOut className="w-4 h-4" />
            Logout
          </button>
        </div>
      </aside>
      <main className="flex-1 overflow-auto">{children}</main>
    </div>
  );
}
