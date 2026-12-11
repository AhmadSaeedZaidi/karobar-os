import { useState } from 'react';
import { CheckCircle2, ShieldAlert, XCircle } from 'lucide-react';
import { ApiError, decideApproval } from '../api/client';
import type { ApprovalRow } from '../api/types';
import { Badge, Button, Card, EmptyState } from '../components/ui';
import { formatDateTime } from '../lib/format';

export function ApprovalsView({
  approvals,
  onChanged
}: {
  approvals: ApprovalRow[];
  onChanged: () => void;
}) {
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [results, setResults] = useState<Record<string, string>>({});

  const decide = async (approval: ApprovalRow, decision: 'approve' | 'reject') => {
    setBusy(approval.id);
    setError(null);
    try {
      const response = await decideApproval(approval.id, decision);
      const summary =
        decision === 'approve'
          ? 'Approved. ' + describeResult(response.result)
          : 'Rejected. ' + describeResult(response.result);
      setResults((previous) => ({ ...previous, [approval.id]: summary }));
      onChanged();
    } catch (cause) {
      setError(cause instanceof ApiError ? cause.message : 'Could not record this decision.');
    } finally {
      setBusy(null);
    }
  };

  return (
    <Card
      title="Approvals"
      subtitle="Risky actions wait for you before the agent runs them"
      padded={false}
    >
      {error && (
        <div className="p-4">
          <p className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-[13px] font-medium text-red-800">
            {error}
          </p>
        </div>
      )}
      {approvals.length === 0 ? (
        <EmptyState
          icon={<ShieldAlert size={28} />}
          title="Nothing waiting on you"
          hint="Large stock writes, spending money or messaging a new number land here for approval."
        />
      ) : (
        <ul className="divide-y divide-slate-100">
          {approvals.map((approval) => (
            <li key={approval.id} className="px-4 py-3">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-[14px] font-semibold text-slate-900">{approval.title}</span>
                    <Badge tone={approval.status === 'pending' ? 'amber' : approval.status === 'approved' ? 'emerald' : 'red'}>
                      {approval.status}
                    </Badge>
                    <Badge tone="neutral">{approval.kind}</Badge>
                  </div>
                  {approval.summary && (
                    <p className="mt-1 text-[13px] text-slate-600">{approval.summary}</p>
                  )}
                  {approval.payload && Object.keys(approval.payload).length > 0 && (
                    <pre className="mt-2 overflow-x-auto rounded-lg bg-slate-900 px-3 py-2 text-[12px] leading-relaxed text-slate-100">
                      {JSON.stringify(approval.payload, null, 2)}
                    </pre>
                  )}
                  <p className="mt-2 text-[12px] text-slate-400">
                    Raised {formatDateTime(approval.created_at)}
                  </p>
                  {results[approval.id] && (
                    <p className="mt-2 flex items-center gap-1.5 text-[13px] font-medium text-emerald-800">
                      <CheckCircle2 size={14} />
                      {results[approval.id]}
                    </p>
                  )}
                </div>
                {approval.status === 'pending' && (
                  <div className="flex shrink-0 gap-2">
                    <Button
                      size="sm"
                      variant="danger"
                      loading={busy === approval.id}
                      onClick={() => void decide(approval, 'reject')}
                      icon={<XCircle size={15} />}
                    >
                      Reject
                    </Button>
                    <Button
                      size="sm"
                      loading={busy === approval.id}
                      onClick={() => void decide(approval, 'approve')}
                      icon={<CheckCircle2 size={15} />}
                    >
                      Approve
                    </Button>
                  </div>
                )}
              </div>
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}

function describeResult(result: Record<string, unknown> | null): string {
  if (!result) {
    return 'The agent has been told your decision.';
  }
  const keys = Object.keys(result);
  if (keys.length === 0) {
    return 'The agent has been told your decision.';
  }
  return 'Result: ' + keys.map((key) => key + '=' + String(result[key])).join(', ');
}
