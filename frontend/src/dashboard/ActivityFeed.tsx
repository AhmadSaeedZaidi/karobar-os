import { useMemo } from 'react';
import { Activity, Bot, Cog, MessageSquare, User } from 'lucide-react';
import type { EventRow } from '../api/types';
import { Badge, Card, EmptyState } from '../components/ui';
import { formatDateTime, relativeTime } from '../lib/format';

function actorIcon(actor: EventRow['actor']) {
  if (actor === 'agent') {
    return Bot;
  }
  if (actor === 'customer') {
    return User;
  }
  if (actor === 'owner') {
    return Cog;
  }
  return Activity;
}

function isToolCall(event: EventRow): boolean {
  const kind = event.kind.toLowerCase();
  return kind.includes('tool') || kind.includes('function');
}

export function ActivityFeed({ events }: { events: EventRow[] }) {
  const sorted = useMemo(() => events.slice().sort((a, b) => b.id - a.id), [events]);

  return (
    <Card
      title="Agent activity"
      subtitle="Every tool call and message the agent makes, newest first"
      padded={false}
    >
      {sorted.length === 0 ? (
        <EmptyState
          icon={<Activity size={28} />}
          title="Nothing has happened yet"
          hint="Send a demo customer message and the agent's work will appear here in real time."
        />
      ) : (
        <ol className="divide-y divide-slate-100">
          {sorted.map((event) => {
            const Icon = actorIcon(event.actor);
            const tool = isToolCall(event);
            return (
              <li
                key={event.id}
                className={
                  'flex gap-3 px-4 py-3 ' +
                  (tool ? 'bg-slate-50/80 ring-1 ring-inset ring-slate-200' : '')
                }
              >
                <span
                  className={
                    'flex h-7 w-7 shrink-0 items-center justify-center rounded-lg ' +
                    (tool ? 'bg-slate-800 text-white' : 'bg-emerald-50 text-emerald-700')
                  }
                >
                  <Icon size={14} />
                </span>
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-[13px] font-semibold text-slate-900">{event.title}</span>
                    <Badge tone={tool ? 'sky' : event.actor === 'customer' ? 'violet' : 'neutral'}>
                      {tool ? 'tool call' : event.actor}
                    </Badge>
                  </div>
                  {event.detail && (
                    <p className="mt-1 text-[13px] leading-relaxed text-slate-600">{event.detail}</p>
                  )}
                  {event.kind === 'message' && (
                    <p className="mt-1 flex items-center gap-1.5 text-[12px] text-slate-500">
                      <MessageSquare size={12} />
                      message
                    </p>
                  )}
                </div>
                <div className="shrink-0 text-right">
                  <p className="text-[12px] font-medium text-slate-600">
                    {relativeTime(event.created_at)}
                  </p>
                  <p className="text-[11px] text-slate-400">{formatDateTime(event.created_at)}</p>
                </div>
              </li>
            );
          })}
        </ol>
      )}
    </Card>
  );
}
