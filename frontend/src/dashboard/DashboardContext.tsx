import type { ReactNode } from 'react';
import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from 'react';
import { fetchDashboardState } from '../api/client';
import type { DashboardState, EventRow } from '../api/types';

export interface DashboardContextValue {
  state: DashboardState | null;
  events: EventRow[];
  loading: boolean;
  error: string | null;
  lastUpdated: Date | null;
  paused: boolean;
  refresh: () => void;
}

const DashboardContext = createContext<DashboardContextValue | null>(null);

const POLL_INTERVAL = 2000;

export function DashboardProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<DashboardState | null>(null);
  const [events, setEvents] = useState<EventRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);
  const [paused, setPaused] = useState(false);
  const cursorRef = useRef(0);
  const mountedRef = useRef(true);

  const poll = useCallback(async () => {
    if (document.hidden) {
      setPaused(true);
      return;
    }
    setPaused(false);
    try {
      const next = await fetchDashboardState(cursorRef.current);
      if (!mountedRef.current) {
        return;
      }
      cursorRef.current = next.cursor;
      setState(next);
      setEvents((previous) => {
        const merged = new Map<number, EventRow>();
        for (const event of previous) {
          merged.set(event.id, event);
        }
        for (const event of next.events) {
          merged.set(event.id, event);
        }
        return Array.from(merged.values()).sort((a, b) => b.id - a.id);
      });
      setLastUpdated(new Date());
      setError(null);
    } catch (cause) {
      if (!mountedRef.current) {
        return;
      }
      setError(cause instanceof Error ? cause.message : 'Polling failed.');
    } finally {
      if (mountedRef.current) {
        setLoading(false);
      }
    }
  }, []);

  useEffect(() => {
    mountedRef.current = true;
    void poll();
    const timer = window.setInterval(() => {
      void poll();
    }, POLL_INTERVAL);
    const onVisibility = () => {
      if (!document.hidden) {
        void poll();
      }
    };
    document.addEventListener('visibilitychange', onVisibility);
    return () => {
      mountedRef.current = false;
      window.clearInterval(timer);
      document.removeEventListener('visibilitychange', onVisibility);
    };
  }, [poll]);

  const refresh = useCallback(() => {
    void poll();
  }, [poll]);

  const value = useMemo<DashboardContextValue>(
    () => ({ state, events, loading, error, lastUpdated, paused, refresh }),
    [state, events, loading, error, lastUpdated, paused, refresh]
  );

  return <DashboardContext.Provider value={value}>{children}</DashboardContext.Provider>;
}

export function useDashboard(): DashboardContextValue {
  const value = useContext(DashboardContext);
  if (!value) {
    throw new Error('useDashboard must be used inside DashboardProvider');
  }
  return value;
}
