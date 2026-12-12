import { useEffect, useMemo, useRef, useState } from 'react';
import { fetchRecords } from '../api/client';
import type { DashboardState, EventRow, RecordRow } from '../api/types';
import ShopCanvas from './ShopCanvas';
import { CueQueue, type ActiveCue } from './model/queue';
import { buildShopModel, recordIndex } from './model/shop';

export interface ShopStageProps {
  state: DashboardState | null;
  events: EventRow[];
  active?: string | null;
  onSelect?: (target: string) => void;
}

/** How long one cue holds the scene. */
const CUE_MS = 1700;
/** How long to wait for a burst of record events to settle before reloading. */
const RELOAD_MS = 400;

const REFETCH_KINDS = new Set([
  'record.created',
  'record.updated',
  'agent.record_created',
  'agent.record_updated',
  'agent.stock_adjusted',
  'agent.order_created',
  'agent.receipt_created',
  'approval.executed'
]);

/** Feeds live records and agent events into the shop scene. */
export default function ShopStage({ state, events, active = null, onSelect }: ShopStageProps) {
  const modules = state?.modules ?? [];
  const keys = useMemo(() => modules.map((module) => module.key).join('|'), [modules]);

  const [records, setRecords] = useState<Record<string, RecordRow[]>>({});
  const [reload, setReload] = useState(0);

  useEffect(() => {
    const list = keys ? keys.split('|') : [];
    if (list.length === 0) {
      return;
    }
    let cancelled = false;
    Promise.all(
      list.map(async (key) => {
        try {
          return [key, await fetchRecords({ module: key, limit: 200 })] as const;
        } catch {
          return [key, [] as RecordRow[]] as const;
        }
      })
    ).then((pairs) => {
      if (!cancelled) {
        setRecords(Object.fromEntries(pairs));
      }
    });
    return () => {
      cancelled = true;
    };
  }, [keys, reload]);

  const [stale, setStale] = useState(false);
  const newest = useRef(0);

  useEffect(() => {
    const latest = events.reduce((max, event) => (event.id > max ? event.id : max), 0);
    if (latest <= newest.current) {
      return;
    }
    const fresh = events.filter((event) => event.id > newest.current);
    newest.current = latest;
    if (fresh.some((event) => REFETCH_KINDS.has(event.kind))) {
      setStale(true);
    }
  }, [events]);

  useEffect(() => {
    if (!stale) {
      return;
    }
    const timer = setTimeout(() => {
      setStale(false);
      setReload((count) => count + 1);
    }, RELOAD_MS);
    return () => clearTimeout(timer);
  }, [stale]);

  const model = useMemo(() => {
    if (!state) {
      return null;
    }
    return buildShopModel({
      modules: state.modules,
      records,
      channel: state.channel,
      conversations: state.conversations.length,
      pendingApprovals: state.approvals.filter((approval) => approval.status === 'pending').length
    });
  }, [state, records]);

  const index = useMemo(() => (model ? recordIndex(model) : new Map<string, string>()), [model]);
  const context = useMemo(
    () => ({
      stations: new Set(model?.stations.map((station) => station.key) ?? []),
      moduleOfRecord: (recordId: string) => index.get(recordId) ?? null
    }),
    [model, index]
  );

  const queue = useRef(new CueQueue());
  const [cue, setCue] = useState<ActiveCue | null>(null);
  const [hidden, setHidden] = useState(() => typeof document !== 'undefined' && document.hidden);

  useEffect(() => {
    const onChange = () => {
      const nowHidden = document.hidden;
      setHidden(nowHidden);
      if (nowHidden) {
        queue.current.drop();
      }
    };
    document.addEventListener('visibilitychange', onChange);
    return () => document.removeEventListener('visibilitychange', onChange);
  }, []);

  useEffect(() => {
    if (!model) {
      return;
    }
    queue.current.push(events, context);
    if (hidden) {
      queue.current.drop();
      return;
    }
    if (!cue) {
      const next = queue.current.pop();
      if (next) {
        setCue(next);
      }
    }
  }, [events, context, model, cue, hidden]);

  useEffect(() => {
    if (!cue) {
      return;
    }
    const timer = setTimeout(() => setCue(null), CUE_MS);
    return () => clearTimeout(timer);
  }, [cue]);

  if (!model) {
    return null;
  }

  return <ShopCanvas model={model} cue={cue} active={active} onSelect={onSelect} />;
}
