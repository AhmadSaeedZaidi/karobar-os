import { useEffect, useRef, useState } from 'react';
import { Check, Image as ImageIcon, Package, X } from 'lucide-react';
import { ApiError, decideApproval, fetchRecords, sendSimulatorMedia } from '../api/client';
import type { ApprovalRow, Module, RecordRow } from '../api/types';
import { Badge, Button, Card, InlineError, Spinner, statusTone } from '../components/ui';
import { formatMoney, formatNumber, relativeTime, toNumber } from '../lib/format';

interface InventoryPageProps {
  module: Module | null;
  approvals: ApprovalRow[];
  version: number;
  onChanged: () => void;
}

function text(record: RecordRow, key: string): string {
  const value = record.data[key];
  return value === null || value === undefined ? '' : String(value);
}

/** Stock table plus a photo intake, so stock can be added from a supplier slip or a shelf photo. */
export function InventoryPage({ module, approvals, version, onChanged }: InventoryPageProps) {
  const [records, setRecords] = useState<RecordRow[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [file, setFile] = useState<File | null>(null);
  const [caption, setCaption] = useState('');
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [intakeError, setIntakeError] = useState<string | null>(null);
  const [deciding, setDeciding] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    if (!module) {
      return;
    }
    let cancelled = false;
    setLoading(true);
    fetchRecords({ module: module.key, limit: 200 })
      .then((rows) => {
        if (!cancelled) {
          setRecords(rows);
          setError(null);
        }
      })
      .catch((cause) => {
        if (!cancelled) {
          setError(cause instanceof ApiError ? cause.message : 'Could not load stock.');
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

  const pending = approvals.filter((approval) => approval.status === 'pending');

  const upload = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!file) {
      setIntakeError('Choose a photo of the stock first.');
      return;
    }
    setBusy(true);
    setIntakeError(null);
    setNotice(null);
    try {
      await sendSimulatorMedia({
        file,
        from_name: 'Stock intake',
        from_phone: '+92 300 0000000',
        caption: caption.trim() || 'Stock intake photo'
      });
      setFile(null);
      setCaption('');
      if (inputRef.current) {
        inputRef.current.value = '';
      }
      setNotice('Photo sent. The agent reads the lines and files the stock, or asks you first.');
      onChanged();
    } catch (cause) {
      setIntakeError(cause instanceof ApiError ? cause.message : 'Could not send the photo.');
    } finally {
      setBusy(false);
    }
  };

  const decide = async (approval: ApprovalRow, decision: 'approve' | 'reject') => {
    setDeciding(approval.id);
    setIntakeError(null);
    try {
      await decideApproval(approval.id, decision);
      onChanged();
    } catch (cause) {
      setIntakeError(cause instanceof ApiError ? cause.message : 'Could not record the decision.');
    } finally {
      setDeciding(null);
    }
  };

  if (!module) {
    return (
      <div className="p-6 text-[14px] text-slate-600">
        This workspace has no inventory module. Pick a template from onboarding to create one.
      </div>
    );
  }

  return (
    <div className="space-y-4 p-4 lg:p-6">
      <Card
        title="Add stock from a photo"
        subtitle="A supplier slip, a shelf photo or a handwritten list"
        className="border-emerald-200 bg-emerald-50/40"
      >
        <form onSubmit={upload} className="flex flex-wrap items-end gap-3">
          <label className="block min-w-[220px] flex-1">
            <span className="block text-[13px] font-medium text-slate-700">Photo</span>
            <input
              ref={inputRef}
              type="file"
              accept="image/*"
              onChange={(event) =>
                setFile(event.target.files && event.target.files[0] ? event.target.files[0] : null)
              }
              className="mt-1.5 block w-full text-[13px] text-slate-600 file:mr-3 file:rounded-lg file:border file:border-slate-300 file:bg-white file:px-3 file:py-1.5 file:text-[13px] file:font-medium file:text-slate-700"
            />
          </label>
          <label className="block min-w-[200px] flex-1">
            <span className="block text-[13px] font-medium text-slate-700">Caption</span>
            <input
              value={caption}
              onChange={(event) => setCaption(event.target.value)}
              placeholder="Naya stock aya hai"
              className="mt-1.5 h-10 w-full rounded-lg border border-slate-300 bg-white px-3 text-[14px] focus:border-emerald-600 focus:outline-none focus:ring-1 focus:ring-emerald-600"
            />
          </label>
          <Button type="submit" loading={busy} icon={<ImageIcon size={15} />}>
            Read the photo
          </Button>
        </form>
        <InlineError message={intakeError} />
        {notice && (
          <p className="mt-3 rounded-lg bg-white px-3 py-2 text-[13px] font-medium text-emerald-800">
            {notice}
          </p>
        )}
      </Card>

      {pending.length > 0 && (
        <Card
          title="Waiting for you"
          subtitle="The agent will not write these on its own"
          className="border-amber-200 bg-amber-50/40"
        >
          <ul className="space-y-2">
            {pending.map((approval) => (
              <li
                key={approval.id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-lg bg-white px-3 py-2"
              >
                <div className="min-w-0">
                  <p className="truncate text-[13px] font-semibold text-slate-900">{approval.title}</p>
                  <p className="truncate text-[12px] text-slate-500">
                    {approval.summary || approval.kind} · {relativeTime(approval.created_at)}
                  </p>
                </div>
                <div className="flex shrink-0 gap-2">
                  <Button
                    size="sm"
                    onClick={() => void decide(approval, 'approve')}
                    loading={deciding === approval.id}
                    icon={<Check size={14} />}
                  >
                    Approve
                  </Button>
                  <Button
                    size="sm"
                    variant="secondary"
                    onClick={() => void decide(approval, 'reject')}
                    disabled={deciding === approval.id}
                    icon={<X size={14} />}
                  >
                    Reject
                  </Button>
                </div>
              </li>
            ))}
          </ul>
        </Card>
      )}

      <Card padded={false} title="Inventory" subtitle={records.length + ' items'}>
        {loading && records.length === 0 && (
          <div className="p-6">
            <Spinner label="Loading stock" />
          </div>
        )}
        {error && <p className="px-4 py-3 text-[13px] font-medium text-red-700">{error}</p>}
        {!loading && records.length === 0 && (
          <p className="px-4 py-6 text-[13px] text-slate-500">
            No stock yet. Add a photo above, or let a customer order through the chat.
          </p>
        )}
        {records.length > 0 && (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[600px] border-collapse text-left">
              <thead>
                <tr className="border-b border-slate-200 text-[11px] uppercase tracking-wide text-slate-500">
                  <th className="px-4 py-2 font-semibold">SKU</th>
                  <th className="px-4 py-2 font-semibold">Item</th>
                  <th className="px-4 py-2 font-semibold">In stock</th>
                  <th className="hidden px-4 py-2 font-semibold sm:table-cell">Unit</th>
                  <th className="hidden px-4 py-2 font-semibold sm:table-cell">Price</th>
                  <th className="px-4 py-2 font-semibold">Status</th>
                </tr>
              </thead>
              <tbody>
                {records.map((record) => {
                  const qty = toNumber(record.data['qty']) ?? 0;
                  return (
                    <tr key={record.id} className="border-b border-slate-100 text-[13px]">
                      <td className="px-4 py-2.5 font-medium text-slate-900">{text(record, 'sku')}</td>
                      <td className="px-4 py-2.5 text-slate-700">
                        <span className="flex items-center gap-1.5">
                          <Package size={13} className="text-slate-400" />
                          {text(record, 'name') || record.title}
                        </span>
                      </td>
                      <td className="px-4 py-2.5">
                        <span className={'tabular font-semibold ' + (qty <= 10 ? 'text-amber-700' : 'text-slate-900')}>
                          {formatNumber(qty)}
                        </span>
                      </td>
                      <td className="hidden px-4 py-2.5 text-slate-600 sm:table-cell">
                        {text(record, 'unit')}
                      </td>
                      <td className="hidden px-4 py-2.5 text-slate-600 sm:table-cell">
                        {formatMoney(record.data['price'])}
                      </td>
                      <td className="px-4 py-2.5">
                        <Badge tone={statusTone(record.status)}>{record.status || 'in_stock'}</Badge>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
}
