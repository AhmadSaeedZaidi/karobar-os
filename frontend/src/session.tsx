import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode
} from 'react';
import { useNavigate } from 'react-router-dom';
import { fetchSession, setUnauthorizedHandler } from './api/client';
import type { Business, Channel, User } from './api/types';

export interface SessionState {
  user: User;
  business: Business;
  channel: Channel | null;
}

interface SessionValue {
  session: SessionState | null;
  checked: boolean;
  refresh: () => Promise<SessionState | null>;
}

const SessionContext = createContext<SessionValue | null>(null);

export function SessionProvider({ children }: { children: ReactNode }) {
  const navigate = useNavigate();
  const [session, setSession] = useState<SessionState | null>(null);
  const [checked, setChecked] = useState(false);
  const sessionRef = useRef<SessionState | null>(null);

  const refresh = useCallback(async (): Promise<SessionState | null> => {
    try {
      const result = await fetchSession();
      const next: SessionState = {
        user: result.user,
        business: result.business,
        channel: result.channel
      };
      setSession(next);
      return next;
    } catch {
      setSession(null);
      return null;
    } finally {
      setChecked(true);
    }
  }, []);

  useEffect(() => {
    sessionRef.current = session;
  }, [session]);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  useEffect(() => {
    setUnauthorizedHandler(() => {
      if (sessionRef.current) {
        navigate('/login');
      }
      setSession(null);
    });
  }, [navigate]);

  const value = useMemo(() => ({ session, checked, refresh }), [session, checked, refresh]);

  return <SessionContext.Provider value={value}>{children}</SessionContext.Provider>;
}

export function useSession(): SessionValue {
  const value = useContext(SessionContext);
  if (value === null) {
    throw new Error('useSession must be used inside SessionProvider');
  }
  return value;
}
