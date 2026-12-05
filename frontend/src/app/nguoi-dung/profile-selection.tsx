"use client";

import { createContext, useContext, useState, type ReactNode } from "react";

export const K_OPTIONS = ["5", "10", "20"] as const;
type ListSize = (typeof K_OPTIONS)[number];

const ProfileContext = createContext<{
  selectedId: string;
  selectProfile: (id: string) => void;
  k: ListSize;
  setK: (size: ListSize) => void;
} | null>(null);

export function ProfileSelection({ children }: { children: ReactNode }) {
  const [selectedId, selectProfile] = useState("1788");
  const [k, setK] = useState<ListSize>("10");
  return (
    <ProfileContext.Provider value={{ selectedId, selectProfile, k, setK }}>
      {children}
    </ProfileContext.Provider>
  );
}

export function useProfileSelection() {
  const selection = useContext(ProfileContext);
  if (!selection) throw new Error("Profile selection provider is missing");
  return selection;
}
