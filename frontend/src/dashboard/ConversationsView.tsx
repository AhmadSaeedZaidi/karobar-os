import { useEffect, useState } from 'react';
import { MessageSquare, Paperclip } from 'lucide-react';
import { ApiError, fetchMessages, mediaUrl } from '../api/client';
import type { ConversationRow, MessageRow } from '../api/types';
import { Badge, Card, EmptyState, Spinner } from '../components/ui';
import { formatDateTime, relativeTime } from '../lib/format';

export function ConversationsView({
  conversations,
  compact = false
}: {
  conversations: ConversationRow[];
  /** Stacks the thread list above the chat when the panel is narrow. */
  compact?: boolean;
}) {
  const [activeId, setActiveId] = useState<string | null>(null);
  const [messages, setMessages] = useState<MessageRow[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!activeId) {
      setMessages([]);
      return;
    }
    let active = true;
    setLoading(true);
    setError(null);
    fetchMessages(activeId)
      .then((rows) => {
        if (active) {
          setMessages(rows);
        }
      })
      .catch((cause) => {
        if (active) {
          setError(cause instanceof ApiError ? cause.message : 'Could not load messages.');
        }
      })
      .finally(() => {
        if (active) {
          setLoading(false);
        }
      });
    return () => {
      active = false;
    };
  }, [activeId]);

  return (
    <div className={'grid min-w-0 gap-4 ' + (compact ? '' : 'lg:grid-cols-[320px_1fr]')}>
      <Card title="Recent conversations" subtitle={conversations.length + ' threads'} padded={false}>
        {conversations.length === 0 ? (
          <EmptyState
            icon={<MessageSquare size={26} />}
            title="No conversations yet"
            hint="When a customer messages the WhatsApp number, the thread shows up here."
          />
        ) : (
          <ul className="divide-y divide-slate-100">
            {conversations.map((conversation) => (
              <li key={conversation.id}>
                <button
                  type="button"
                  onClick={() => setActiveId(conversation.id)}
                  className={
                    'w-full px-4 py-3 text-left ' +
                    (activeId === conversation.id ? 'bg-emerald-50' : 'hover:bg-slate-50')
                  }
                >
                  <span className="flex items-center justify-between gap-2">
                    <span className="truncate text-[13px] font-semibold text-slate-900">
                      {conversation.contact_name}
                    </span>
                    <span className="shrink-0 text-[11px] text-slate-500">
                      {relativeTime(conversation.last_message_at)}
                    </span>
                  </span>
                  <span className="mt-0.5 block truncate text-[12px] text-slate-500">
                    {conversation.last_message || 'No message preview'}
                  </span>
                  {conversation.status && (
                    <span className="mt-1 inline-block">
                      <Badge tone={conversation.status === 'handover' ? 'amber' : 'neutral'}>
                        {conversation.status}
                      </Badge>
                    </span>
                  )}
                </button>
              </li>
            ))}
          </ul>
        )}
      </Card>

      <Card title="Chat" subtitle={activeId ? 'Full thread with the customer' : 'Select a conversation'} padded={false}>
        {!activeId && (
          <EmptyState
            icon={<MessageSquare size={28} />}
            title="Pick a conversation"
            hint="Select a thread on the left to read what was said and what the agent replied."
          />
        )}
        {activeId && loading && (
          <div className="p-4">
            <Spinner label="Loading messages" />
          </div>
        )}
        {activeId && error && (
          <div className="p-4">
            <p className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-[13px] font-medium text-red-800">
              {error}
            </p>
          </div>
        )}
        {activeId && !loading && !error && (
          <ul className="space-y-3 p-4">
            {messages.length === 0 && (
              <li>
                <EmptyState title="No messages in this thread" />
              </li>
            )}
            {messages.map((message) => {
              const inbound = message.direction === 'inbound';
              return (
                <li key={message.id} className={inbound ? 'flex justify-start' : 'flex justify-end'}>
                  <div
                    className={
                      'max-w-[85%] rounded-xl border px-3 py-2 ' +
                      (inbound
                        ? 'border-slate-200 bg-white text-slate-800'
                        : 'border-emerald-200 bg-emerald-50 text-emerald-950')
                    }
                  >
                    <p className="text-[12px] font-semibold uppercase tracking-wide text-slate-500">
                      {inbound ? 'Customer' : 'Agent'}
                    </p>
                    {message.media && (
                      <div className="mt-1.5">
                        <img
                          src={mediaUrl(message.media.id)}
                          alt={'Attachment from ' + (inbound ? 'customer' : 'agent')}
                          className="max-h-56 rounded-lg border border-slate-200"
                        />
                        <p className="mt-1.5 flex items-center gap-1.5 text-[12px] text-slate-600">
                          <Paperclip size={12} />
                          {message.media.extracted_text || 'No text extracted from this image.'}
                        </p>
                      </div>
                    )}
                    {message.body && <p className="mt-1 text-[13px] leading-relaxed">{message.body}</p>}
                    <p className="mt-1 text-right text-[11px] text-slate-400">
                      {formatDateTime(message.created_at)}
                    </p>
                  </div>
                </li>
              );
            })}
          </ul>
        )}
      </Card>
    </div>
  );
}
