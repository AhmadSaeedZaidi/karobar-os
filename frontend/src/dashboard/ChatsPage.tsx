import { useEffect, useRef, useState } from 'react';
import { Check, MessageSquare, Send } from 'lucide-react';
import { ApiError, fetchMessages, mediaUrl, sendSimulatorMessage } from '../api/client';
import type { ConversationRow, MessageRow } from '../api/types';
import { Button, Spinner } from '../components/ui';
import { formatDateTime, relativeTime } from '../lib/format';

interface ChatsPageProps {
  conversations: ConversationRow[];
  initialId?: string | null;
  onChanged: () => void;
}

/** Full-height WhatsApp style thread view, with a demo composer that injects a customer message. */
export function ChatsPage({ conversations, initialId = null, onChanged }: ChatsPageProps) {
  const [activeId, setActiveId] = useState<string | null>(conversations[0]?.id ?? null);
  const [messages, setMessages] = useState<MessageRow[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [text, setText] = useState('');
  const [fromPhone, setFromPhone] = useState('+92 300 0000000');
  const [sending, setSending] = useState(false);
  const endRef = useRef<HTMLDivElement | null>(null);

  const active = conversations.find((conversation) => conversation.id === activeId) ?? null;

  useEffect(() => {
    if (!activeId && conversations.length > 0) {
      setActiveId(conversations[0].id);
    }
  }, [activeId, conversations]);

  useEffect(() => {
    if (initialId) {
      setActiveId(initialId);
    }
  }, [initialId]);

  useEffect(() => {
    if (!activeId) {
      setMessages([]);
      return;
    }
    let cancelled = false;
    const load = () => {
      fetchMessages(activeId)
        .then((rows) => {
          if (!cancelled) {
            setMessages(rows);
            setError(null);
          }
        })
        .catch((cause) => {
          if (!cancelled) {
            setError(cause instanceof ApiError ? cause.message : 'Could not load messages.');
          }
        })
        .finally(() => {
          if (!cancelled) {
            setLoading(false);
          }
        });
    };
    setLoading(true);
    load();
    const timer = setInterval(() => {
      if (!document.hidden) {
        load();
      }
    }, 4000);
    return () => {
      cancelled = true;
      clearInterval(timer);
    };
  }, [activeId]);

  useEffect(() => {
    endRef.current?.scrollIntoView({ block: 'end' });
  }, [messages.length]);

  const send = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!text.trim()) {
      return;
    }
    setSending(true);
    setError(null);
    try {
      await sendSimulatorMessage({
        from_name: active?.contact_name ?? 'Made-up Customer',
        from_phone: fromPhone,
        text: text.trim()
      });
      setText('');
      onChanged();
      if (activeId) {
        const rows = await fetchMessages(activeId);
        setMessages(rows);
      }
    } catch (cause) {
      setError(cause instanceof ApiError ? cause.message : 'Could not send the demo message.');
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="grid h-full min-h-0 min-w-0 grid-rows-[auto_1fr] md:grid-cols-[290px_1fr] md:grid-rows-1">
      <aside className="flex min-h-0 min-w-0 flex-col border-b border-slate-200 bg-white md:border-b-0 md:border-r">
        <div className="flex items-center justify-between px-4 py-3">
          <h2 className="text-[14px] font-semibold text-slate-900">Chats</h2>
          <span className="text-[12px] text-slate-500">{conversations.length}</span>
        </div>
        <ul className="max-h-[32vh] min-h-0 flex-1 divide-y divide-slate-100 overflow-y-auto md:max-h-none">
          {conversations.map((conversation) => (
            <li key={conversation.id}>
              <button
                type="button"
                onClick={() => setActiveId(conversation.id)}
                className={
                  'w-full min-w-0 px-4 py-3 text-left transition ' +
                  (activeId === conversation.id ? 'bg-emerald-50' : 'hover:bg-slate-50')
                }
              >
                <span className="flex items-center justify-between gap-2">
                  <span className="truncate text-[14px] font-semibold text-slate-900">
                    {conversation.contact_name}
                  </span>
                  <span className="shrink-0 text-[11px] text-slate-500">
                    {relativeTime(conversation.last_message_at)}
                  </span>
                </span>
                <span className="mt-0.5 block truncate text-[13px] text-slate-500">
                  {conversation.last_message || 'No message yet'}
                </span>
              </button>
            </li>
          ))}
          {conversations.length === 0 && (
            <li className="px-4 py-6 text-[13px] text-slate-500">
              No threads yet. Send a demo message below to start one.
            </li>
          )}
        </ul>
      </aside>

      <section className="flex min-h-0 min-w-0 flex-col bg-[#efeae2]">
        <header className="flex items-center gap-3 border-b border-slate-300/60 bg-[#f0f2f5] px-4 py-2.5">
          <span className="flex h-9 w-9 items-center justify-center rounded-full bg-emerald-600 text-[13px] font-bold text-white">
            {(active?.contact_name ?? 'C').slice(0, 1).toUpperCase()}
          </span>
          <div className="min-w-0">
            <p className="truncate text-[14px] font-semibold text-slate-900">
              {active?.contact_name ?? 'Pick a customer'}
            </p>
            <p className="truncate text-[12px] text-slate-500">
              {active ? 'WhatsApp thread' : 'No thread selected'}
            </p>
          </div>
        </header>

        <div className="min-h-0 flex-1 overflow-y-auto px-4 py-4">
          {!active && (
            <div className="flex h-full items-center justify-center text-[13px] text-slate-500">
              <span className="flex items-center gap-2">
                <MessageSquare size={16} /> Pick a conversation on the left.
              </span>
            </div>
          )}
          {active && loading && messages.length === 0 && <Spinner label="Loading messages" />}
          {error && (
            <p className="mb-3 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-[13px] font-medium text-red-800">
              {error}
            </p>
          )}
          <ul className="space-y-2.5">
            {messages.map((message) => {
              const inbound = message.direction === 'inbound';
              return (
                <li key={message.id} className={inbound ? 'flex justify-start' : 'flex justify-end'}>
                  <div
                    className={
                      'max-w-[78%] rounded-lg px-3 py-2 shadow-sm ' +
                      (inbound ? 'bg-white text-slate-800' : 'bg-[#d9fdd3] text-slate-900')
                    }
                  >
                    {message.media && (
                      <img
                        src={mediaUrl(message.media.id)}
                        alt={'Attachment from ' + (inbound ? 'customer' : 'agent')}
                        className="mb-1.5 max-h-64 rounded-md"
                      />
                    )}
                    {message.media?.extracted_text && (
                      <p className="mb-1 text-[12px] text-slate-600">{message.media.extracted_text}</p>
                    )}
                    {message.body && (
                      <p className="whitespace-pre-wrap text-[14px] leading-relaxed">{message.body}</p>
                    )}
                    <p className="mt-1 flex items-center justify-end gap-1 text-[11px] text-slate-500">
                      {formatDateTime(message.created_at)}
                      {!inbound && <Check size={13} className="text-emerald-600" />}
                    </p>
                  </div>
                </li>
              );
            })}
          </ul>
          <div ref={endRef} />
        </div>

        <form
          onSubmit={send}
          className="flex flex-wrap items-center gap-2 border-t border-slate-300/60 bg-[#f0f2f5] px-3 py-2.5"
        >
          <input
            value={fromPhone}
            onChange={(event) => setFromPhone(event.target.value)}
            aria-label="Demo customer phone"
            className="hidden h-9 w-40 rounded-lg border border-slate-300 bg-white px-2.5 text-[13px] focus:border-emerald-600 focus:outline-none focus:ring-1 focus:ring-emerald-600 sm:block"
          />
          <input
            value={text}
            onChange={(event) => setText(event.target.value)}
            placeholder="Demo: write as the customer"
            aria-label="Demo customer message"
            className="h-9 min-w-0 flex-1 rounded-lg border border-slate-300 bg-white px-3 text-[14px] focus:border-emerald-600 focus:outline-none focus:ring-1 focus:ring-emerald-600"
          />
          <Button type="submit" size="sm" loading={sending} icon={<Send size={15} />}>
            Send
          </Button>
        </form>
      </section>
    </div>
  );
}
