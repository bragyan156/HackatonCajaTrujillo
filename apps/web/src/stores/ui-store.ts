import { create } from 'zustand'

interface UiState {
  sidebarOpen: boolean
  selectedDatasetId: string | null
  toggleSidebar: () => void
  selectDataset: (id: string | null) => void
}

/** Client-only UI state. Server state lives in TanStack Query. */
export const useUiStore = create<UiState>((set) => ({
  sidebarOpen: true,
  selectedDatasetId: null,
  toggleSidebar: () => set((state) => ({ sidebarOpen: !state.sidebarOpen })),
  selectDataset: (id) => set({ selectedDatasetId: id }),
}))
