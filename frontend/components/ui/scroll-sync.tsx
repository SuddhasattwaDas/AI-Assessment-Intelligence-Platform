"use client";

import { useRef, useEffect, useCallback } from "react";
import { cn } from "@/lib/utils";

interface ScrollSyncProps {
  children: React.ReactNode;
  className?: string;
  syncId: string;
  direction?: "vertical" | "horizontal" | "both";
}

interface ScrollSyncState {
  scrollLeft: number;
  scrollTop: number;
}

const scrollSyncStore = new Map<string, {
  subscribers: Set<(state: ScrollSyncState) => void>;
  state: ScrollSyncState;
}>();

export function ScrollSync({ children, className, syncId, direction = "vertical" }: ScrollSyncProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const isSyncing = useRef(false);

  useEffect(() => {
    if (!scrollSyncStore.has(syncId)) {
      scrollSyncStore.set(syncId, { subscribers: new Set(), state: { scrollLeft: 0, scrollTop: 0 } });
    }

    const store = scrollSyncStore.get(syncId)!;
    store.subscribers.add(handleScrollSync);

    return () => {
      store.subscribers.delete(handleScrollSync);
      if (store.subscribers.size === 0) {
        scrollSyncStore.delete(syncId);
      }
    };
  }, [syncId]);

  const handleScrollSync = useCallback((state: ScrollSyncState) => {
    if (isSyncing.current) return;
    isSyncing.current = true;

    const container = containerRef.current;
    if (container) {
      if (direction === "vertical" || direction === "both") {
        container.scrollTop = state.scrollTop;
      }
      if (direction === "horizontal" || direction === "both") {
        container.scrollLeft = state.scrollLeft;
      }
    }

    requestAnimationFrame(() => {
      isSyncing.current = false;
    });
  }, [direction]);

  const handleScroll = useCallback(() => {
    if (isSyncing.current) return;

    const container = containerRef.current;
    if (!container) return;

    const store = scrollSyncStore.get(syncId);
    if (!store) return;

    const newState = {
      scrollLeft: container.scrollLeft,
      scrollTop: container.scrollTop,
    };

    if (newState.scrollLeft !== store.state.scrollLeft || newState.scrollTop !== store.state.scrollTop) {
      store.state = newState;
      store.subscribers.forEach(callback => callback(newState));
    }
  }, [syncId]);

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    container.addEventListener("scroll", handleScroll, { passive: true });
    return () => container.removeEventListener("scroll", handleScroll);
  }, [handleScroll]);

  return (
    <div ref={containerRef} className={cn("overflow-auto", className)} onScroll={handleScroll}>
      {children}
    </div>
  );
}