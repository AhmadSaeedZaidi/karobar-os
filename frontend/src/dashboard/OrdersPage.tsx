import { useEffect, useMemo, useState } from 'react';
import { MessagesSquare, UserRound } from 'lucide-react';
import { ApiError, fetchRecords } from '../api/client';
import type { ConversationRow, Module, RecordRow } from '../api/types';
import { Badge, Card, Spinner, statusTone } from '../components/ui';
import { formatDate, formatItems, formatMoney, relativeTime, toNumber } from '../lib/format';

interface OrdersPageProps {
  module: Module | null;
  conversations: ConversationRow[];
  version: number;
  onOpenChat: (conversationId: string) => void;
}

function text(record: RecordRow, key: string): string {
  const value = record.data[key];
  return value === null || value === undefined ? '' : String(value);
}

export function OrdersPage({ module, conversations, version, onOpenChat }: OrdersPageProps) {
  const [records, setRecords] = useState<RecordRow[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);

  useEffect(() => {
    if (!module) {
      return;
    }
    let cancelled = false;
    setLoading(true);
    fetchRecords({ module: module.key, limit: 100 })
      .then((rows) => {
        if (!cancelled) {
          setRecords(rows);
          setError(null);
        }
      })
      .catch((cause) => {
        if (!cancelled) {
          setError(cause instanceof ApiError ? cause.message : 'Could not load orders.');
        }
      })
      .finally(() => {
        if (!cancelled) {
          setLoading(false);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [module, version]);

  const selected = records.find((record) => record.id === selectedId) ?? null;
  const customerName = selected ? text(selected, 'customer_name') : '';

  const history = useMemo(
    () =>
      records
        .filter((record) => text(record, 'customer_name').toLowerCase() === customerName.toLowerCase())
        .sort((a, b) => (b.created_at ?? '').localeCompare(a.created_at ?? '')),
    [records, customerName]
  );

  const spend = history.reduce((total, record) => total + (toNumber(record.data['total']) ?? 0), 0);
  const conversation =
    conversations.find(
      (row) => row.contact_name.toLowerCase().trim() === customerName.toLowerCase().trim()
    ) ?? null;

  if (!module) {
    return (
      <div className="p-6 text-[14px] text-slate-600">
        This workspace has no orders module. Pick a template from onboarding to create one.
      </div>
    );
  }

  return (
    <div className="grid min-h-0 gap-4 p-4 lg:grid-cols-[1fr_330px] lg:p-6">
      <Card padded={false} title="Orders" subtitle={records.length + ' orders'}>
        {loading && records.length === 0 && (
          <div className="p-6">
            <Spinner label="Loading orders" />
          </div>
        )}
        {error && <p className="px-4 py-3 text-[13px] font-medium text-red-700">{error}</p>}
        {!loading && records.length === 0 && (
          <p className="px-4 py-6 text-[13px] text-slate-500">No orders yet.</p>
        )}
        {records.length > 0 && (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[520px] border-collapse text-left">
              <thead>
                <tr className="border-b border-slate-200 text-[11px] uppercase tracking-wide text-slate-500">
                  <th className="px-4 py-2 font-semibold">Order</th>
                  <th className="px-4 py-2 font-semibold">Customer</th>
                  <th className="px-4 py-2 font-semibold">Total</th>
                  <th className="px-4 py-2 font-semibold">Status</th>
                  <th className="hidden px-4 py-2 font-semibold sm:table-cell">Placed</th>
                </tr>
              </thead>
              <tbody>
                {records.map((record) => {
                  const active = record.id === selectedId;
                  return (
                    <tr
                      key={record.id}
                      onClick={() => setSelectedId(record.id)}
                      className={
                        'cursor-pointer border-b border-slate-100 text-[13px] ' +
                        (active ? 'bg-emerald-50' : 'hover:bg-slate-50')
                      }
                    >
                      <td className="px-4 py-2.5 font-medium text-slate-900">
                        {text(record, 'order_no') || record.title}
                      </td>
                      <td className="px-4 py-2.5 text-slate-700">{text(record, 'customer_name') || '—'}</td>
                      <td className="px-4 py-2.5 text-slate-700">{formatMoney(record.data['total'])}</td>
                      <td className="px-4 py-2.5">
                        <Badge tone={statusTone(record.status)}>{record.status || 'new'}</Badge>
                      </td>
                      <td className="hidden px-4 py-2.5 text-slate-500 sm:table-cell">
                        {formatDate(record.data['placed_at'] ?? record.created_at)}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      <Card title="Customer" subtitle={selected ? 'Profile and history' : 'Select an order'}>
        {!selected && (
          <p className="flex items-center gap-2 text-[13px] text-slate-500">
            <UserRound size={15} /> Click an order to see who placed it.
          </p>
        )}
        {selected && (
          <div className="space-y-4">
            <div>
              <p className="text-[18px] font-semibold text-slate-900">{customerName || 'Unknown customer'}</p>
              <p className="mt-0.5 text-[13px] text-slate-500">
                {history.length} {history.length === 1 ? 'order' : 'orders'} · {formatMoney(spend)} lifetime
              </p>
            </div>

            {conversation ? (
              <button
                type="button"
                onClick={() => onOpenChat(conversation.id)}
                className="flex w-full items-center justify-between gap-2 rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2 text-left hover:bg-emerald-100"
              >
                <span className="min-w-0">
                  <span className="flex items-center gap-1.5 text-[12px] font-semibold text-emerald-800">
                    <MessagesSquare size={14} /> WhatsApp thread
                  </span>
                  <span className="mt-0.5 block truncate text-[12px] text-emerald-900/80">
                    {conversation.last_message || 'No message'}
                  </span>
                </span>
                <span className="shrink-0 text-[11px] text-emerald-800">
                  {relativeTime(conversation.last_message_at)}
                </span>
              </button>
            ) : (
              <p className="rounded-lg bg-slate-50 px-3 py-2 text-[12px] text-slate-500">
                No WhatsApp thread matches this name yet.
              </p>
            )}

            <div>
              <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">Orders</p>
              <ul className="mt-2 space-y-1.5">
                {history.slice(0, 5).map((record) => (
                  <li
                    key={record.id}
                    className="flex items-center justify-between gap-2 rounded-lg bg-slate-50 px-2.5 py-1.5 text-[12px]"
                  >
                    <span className="font-medium text-slate-800">
                      {text(record, 'order_no') || record.title}
                    </span>
                    <span className="text-slate-600">{formatMoney(record.data['total'])}</span>
                  </li>
                ))}
              </ul>
            </div>

            <div>
              <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">Items</p>
              <p className="mt-1 whitespace-pre-wrap text-[13px] leading-relaxed text-slate-700">
                {formatItems(selected.data['items']) || 'No items recorded.'}
              </p>
            </div>

            {text(selected, 'note') && (
              <div>
                <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">Note</p>
                <p className="mt-1 text-[13px] text-slate-700">{text(selected, 'note')}</p>
              </div>
            )}
          </div>
        )}
      </Card>
    </div>
  );
}
