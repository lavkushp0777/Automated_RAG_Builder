import { create } from "zustand";
import { persist } from "zustand/middleware";

export interface Workspace {
  id: string;
  name: string;
  slug: string;
  description?: string;
  storage_provider: string;
  vector_db_provider: string;
}

export interface Dataset {
  id: string;
  workspace_id: string;
  name: string;
  description?: string;
  chunk_size: number;
  chunk_overlap: number;
  document_count: number;
  chunk_count: number;
}

export interface User {
  id: string;
  email: string;
  full_name?: string;
}

interface AppState {
  user: User | null;
  workspaces: Workspace[];
  currentWorkspace: Workspace | null;
  datasets: Dataset[];
  currentDataset: Dataset | null;
  setUser: (u: User | null) => void;
  setWorkspaces: (w: Workspace[]) => void;
  setCurrentWorkspace: (w: Workspace | null) => void;
  setDatasets: (d: Dataset[]) => void;
  setCurrentDataset: (d: Dataset | null) => void;
}

export const useStore = create<AppState>()(
  persist(
    (set) => ({
      user: null,
      workspaces: [],
      currentWorkspace: null,
      datasets: [],
      currentDataset: null,
      setUser: (user) => set({ user }),
      setWorkspaces: (workspaces) => set({ workspaces }),
      setCurrentWorkspace: (currentWorkspace) => set({ currentWorkspace }),
      setDatasets: (datasets) => set({ datasets }),
      setCurrentDataset: (currentDataset) => set({ currentDataset }),
    }),
    { name: "rag-app", partialize: () => ({}) }
  )
);
