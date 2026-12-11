import { useEffect, useMemo, useState } from 'react';
import { Database, Plus, Search } from 'lucide-react';
import { ApiError, createRecord, fetchRecords, updateRecord } from '../api/client';
import type { Module, ModuleField, RecordRow } from '../api/types';
import { Badge, Button, Card, EmptyState, Field, InlineError, Spinner, statusTone } from '../components/ui';
import { Drawer } from '../components/Overlays';
import { formatFieldValue, primaryFieldKey, statusFieldKey } from '../lib/format';

interface ModuleViewProps {
  module: Module;
  demoData: boolean;
}

export function ModuleView({ module, demoData }: ModuleViewProps) {
  const [records, setRecords] = useState<RecordRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState('');
  const [selected, setSelected] = useState<RecordRow | null>(null);
  const [creating, setCreating] = useState(false);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const rows = await fetchRecords({ module: module.key, search: search || undefined, limit: 100 });
      setRecords(rows);
    } catch (cause) {
      setError(cause instanceof ApiError ? cause.message : 'Could not load records.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, [module.key]);

  const visibleFields = useMemo(() => module.fields.filter((field) => field.show), [module.fields]);
  const statusKey = statusFieldKey(module);
  const primaryKey = primaryFieldKey(module);

  const onSaved = (row: RecordRow) => {
    setRecords((previous) => {
      const index = previous.findIndex((entry) => entry.id === row.id);
      if (index === -1) {
        return [row, ...previous];
      }
      const next = previous.slice();
      next[index] = row;
      return next;
    });
    setSelected(null);
    setCreating(false);
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-3">
        <div className="relative min-w-[200px] flex-1 max-w-xs">
          <Search size={15} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
          <input
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === 'Enter') {
                void load();
              }
            }}
            placeholder="Search records"
            aria-label="Search records"
            className="h-9 w-full rounded-lg border border-slate-300 bg-white pl-9 pr-3 text-sm focus:border-emerald-600 focus:outline-none focus:ring-1 focus:ring-emerald-600"
          />
        </div>
        <Button size="sm" variant="secondary" onClick={() => void load()}>
          Refresh
        </Button>
        <Button size="sm" onClick={() => setCreating(true)} icon={<Plus size={15} />}>
          New record
        </Button>
      </div>

      <InlineError message={error} />

      {loading && <Spinner label="Loading records" />}

      {!loading && records.length === 0 && (
        <Card padded={false}>
          <EmptyState
            icon={<Database size={28} />}
            title="No records yet"
            hint={
              search
                ? 'Nothing matches that search. Clear it to see everything.'
                : 'Records appear here as the agent works, or add the first one yourself.'
            }
            action={
              <Button size="sm" onClick={() => setCreating(true)} icon={<Plus size={15} />}>
                New record
              </Button>
            }
          />
        </Card>
      )}

      {!loading && records.length > 0 && module.kind === 'board' && (
        <BoardView
          records={records}
          statusKey={statusKey}
          primaryKey={primaryKey}
          demoData={demoData}
          onOpen={setSelected}
        />
      )}

      {!loading && records.length > 0 && module.kind === 'table' && (
        <Card padded={false}>
          <div className="overflow-x-auto">
            <table className="w-full min-w-[640px] border-collapse text-left">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50">
                  {visibleFields.map((field) => (
                    <th
                      key={field.key}
                      scope="col"
                      className="px-3 py-2 text-[12px] font-semibold uppercase tracking-wide text-slate-500"
                    >
                      {field.label}
                    </th>
                  ))}
                  <th
                    scope="col"
                    className="px-3 py-2 text-[12px] font-semibold uppercase tracking-wide text-slate-500"
                  >
                    Status
                  </th>
                </tr>
              </thead>
              <tbody>
                {records.map((record) => (
                  <tr
                    key={record.id}
                    onClick={() => setSelected(record)}
                    className="cursor-pointer border-b border-slate-100 last:border-0 hover:bg-slate-50"
                  >
                    {visibleFields.map((field, index) => (
                      <td key={field.key} className="px-3 py-2 text-slate-800">
                        {index === 0 ? (
                          <span className="flex items-center gap-2 font-medium text-slate-900">
                            {String(record.data[field.key] ?? record.title ?? '—')}
                            {demoData && (
                              <Badge tone="violet" className="font-normal">
                                Demo data
                              </Badge>
                            )}
                          </span>
                        ) : (
                          formatFieldValue(field, record.data[field.key])
                        )}
                      </td>
                    ))}
                    <td className="px-3 py-2">
                      <Badge tone={statusTone(record.status)}>{record.status || '—'}</Badge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      <Drawer
        open={selected !== null}
        title={selected?.title || primaryKey}
        subtitle={selected ? 'Record ' + selected.id : undefined}
        onClose={() => setSelected(null)}
      >
        {selected && (
          <RecordEditor
            module={module}
            record={selected}
            demoData={demoData}
            onCancel={() => setSelected(null)}
            onSaved={onSaved}
          />
        )}
      </Drawer>

      <Drawer
        open={creating}
        title={'New ' + module.title.toLowerCase()}
        subtitle={module.title + ' module'}
        onClose={() => setCreating(false)}
      >
        <RecordEditor
          module={module}
          record={null}
          demoData={demoData}
          onCancel={() => setCreating(false)}
          onSaved={onSaved}
        />
      </Drawer>
    </div>
  );
}

function parseItems(raw: string): unknown {
  const trimmed = raw.trim();
  if (!trimmed) {
    return [];
  }
  try {
    const parsed: unknown = JSON.parse(trimmed);
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return trimmed
      .split(',')
      .map((part) => part.trim())
      .filter((part) => part.length > 0)
      .map((part) => ({ name: part }));
  }
}

function BoardView({
  records,
  statusKey,
  primaryKey,
  demoData,
  onOpen
}: {
  records: RecordRow[];
  statusKey: string;
  primaryKey: string;
  demoData: boolean;
  onOpen: (record: RecordRow) => void;
}) {
  const groups = new Map<string, RecordRow[]>();
  for (const record of records) {
    const key = String(record.data[statusKey] ?? record.status ?? 'unknown');
    const list = groups.get(key) ?? [];
    list.push(record);
    groups.set(key, list);
  }

  return (
    <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
      {Array.from(groups.entries()).map(([status, rows]) => (
        <div key={status} className="rounded-xl border border-slate-200 bg-slate-50 p-3">
          <div className="mb-2 flex items-center justify-between">
            <span className="text-[13px] font-semibold text-slate-700">{status}</span>
            <Badge tone={statusTone(status)}>{rows.length}</Badge>
          </div>
          <ul className="space-y-2">
            {rows.map((record) => (
              <li key={record.id}>
                <button
                  type="button"
                  onClick={() => onOpen(record)}
                  className="w-full rounded-lg border border-slate-200 bg-white p-3 text-left hover:border-emerald-300"
                >
                  <span className="flex items-center gap-2 text-sm font-medium text-slate-900">
                    {String(record.data[primaryKey] ?? record.title ?? '—')}
                    {demoData && (
                      <Badge tone="violet" className="font-normal">
                        Demo data
                      </Badge>
                    )}
                  </span>
                  <span className="mt-1 block text-[12px] text-slate-500">{record.title}</span>
                </button>
              </li>
            ))}
          </ul>
        </div>
      ))}
    </div>
  );
}

function RecordEditor({
  module,
  record,
  demoData,
  onCancel,
  onSaved
}: {
  module: Module;
  record: RecordRow | null;
  demoData: boolean;
  onCancel: () => void;
  onSaved: (record: RecordRow) => void;
}) {
  const [title, setTitle] = useState(record?.title ?? '');
  const [status, setStatus] = useState(record?.status ?? '');
  const [values, setValues] = useState<Record<string, string>>(() => {
    const initial: Record<string, string> = {};
    for (const field of module.fields) {
      const raw = record?.data[field.key];
      if (raw === undefined || raw === null) {
        initial[field.key] = '';
      } else if (field.type === 'items') {
        initial[field.key] = Array.isArray(raw) ? JSON.stringify(raw) : String(raw);
      } else {
        initial[field.key] = String(raw);
      }
    }
    return initial;
  });
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const statusOptions = useMemo(() => {
    const options = module.fields.find((field) => field.key === statusFieldKey(module))?.options ?? [];
    return options;
  }, [module.fields]);

  const save = async (event: React.FormEvent) => {
    event.preventDefault();
    setSaving(true);
    setError(null);

    const data: Record<string, unknown> = {};
    for (const field of module.fields) {
      const raw = values[field.key];
      if (raw === '') {
        continue;
      }
      if (field.type === 'number' || field.type === 'money') {
        const parsed = Number(raw);
        data[field.key] = Number.isFinite(parsed) ? parsed : raw;
      } else if (field.type === 'items') {
        data[field.key] = parseItems(raw);
      } else {
        data[field.key] = raw;
      }
    }

    try {
      if (record) {
        const updated = await updateRecord(record.id, {
          title: title || undefined,
          status: status || undefined,
          data
        });
        onSaved(updated);
      } else {
        const created = await createRecord({
          module_key: module.key,
          title: title || undefined,
          status: status || undefined,
          data
        });
        onSaved(created);
      }
    } catch (cause) {
      setError(cause instanceof ApiError ? cause.message : 'Could not save this record.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <form onSubmit={save} className="space-y-4">
      {demoData && (
        <p className="rounded-lg bg-violet-50 px-3 py-2 text-[13px] font-medium text-violet-800">
          This module is seeded with made-up demo data.
        </p>
      )}
      <InlineError message={error} />

      {record && (
        <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
          <p className="text-[12px] font-semibold uppercase tracking-wide text-slate-500">
            Current values
          </p>
          <dl className="mt-2 space-y-1">
            {module.fields.map((field) => (
              <div key={field.key} className="flex justify-between gap-4 text-[13px]">
                <dt className="text-slate-500">{field.label}</dt>
                <dd className="text-right font-medium text-slate-900">
                  {formatFieldValue(field, record.data[field.key])}
                </dd>
              </div>
            ))}
          </dl>
        </div>
      )}

      <Field label="Title" value={title} onChange={(event) => setTitle(event.target.value)} />

      {statusOptions.length > 0 ? (
        <label className="block">
          <span className="block text-[13px] font-medium text-slate-700">Status</span>
          <select
            value={status}
            onChange={(event) => setStatus(event.target.value)}
            className="mt-1.5 h-10 w-full rounded-lg border border-slate-300 bg-white px-3 text-sm focus:border-emerald-600 focus:outline-none focus:ring-1 focus:ring-emerald-600"
          >
            <option value="">Select status</option>
            {statusOptions.map((option) => (
              <option key={option} value={option}>
                {option}
              </option>
            ))}
          </select>
        </label>
      ) : (
        <Field label="Status" value={status} onChange={(event) => setStatus(event.target.value)} />
      )}

      {module.fields.map((field) => (
        <FieldControl
          key={field.key}
          field={field}
          value={values[field.key] ?? ''}
          onChange={(next) =>
            setValues((previous) => ({ ...previous, [field.key]: next }))
          }
        />
      ))}

      <div className="flex justify-end gap-2 border-t border-slate-200 pt-4">
        <Button variant="secondary" onClick={onCancel}>
          Cancel
        </Button>
        <Button type="submit" loading={saving}>
          {record ? 'Save changes' : 'Create record'}
        </Button>
      </div>
    </form>
  );
}

function FieldControl({
  field,
  value,
  onChange
}: {
  field: ModuleField;
  value: string;
  onChange: (value: string) => void;
}) {
  if (field.type === 'select' && field.options.length > 0) {
    return (
      <label className="block">
        <span className="block text-[13px] font-medium text-slate-700">{field.label}</span>
        <select
          value={value}
          onChange={(event) => onChange(event.target.value)}
          className="mt-1.5 h-10 w-full rounded-lg border border-slate-300 bg-white px-3 text-sm focus:border-emerald-600 focus:outline-none focus:ring-1 focus:ring-emerald-600"
        >
          <option value="">Select</option>
          {field.options.map((option) => (
            <option key={option} value={option}>
              {option}
            </option>
          ))}
        </select>
      </label>
    );
  }

  if (field.type === 'note') {
    return (
      <label className="block">
        <span className="block text-[13px] font-medium text-slate-700">{field.label}</span>
        <textarea
          value={value}
          rows={3}
          onChange={(event) => onChange(event.target.value)}
          className="mt-1.5 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-emerald-600 focus:outline-none focus:ring-1 focus:ring-emerald-600"
        />
      </label>
    );
  }

  if (field.type === 'items') {
    return (
      <label className="block">
        <span className="block text-[13px] font-medium text-slate-700">{field.label}</span>
        <textarea
          value={value}
          rows={3}
          onChange={(event) => onChange(event.target.value)}
          placeholder={'[{ "name": "Atta", "qty": 2, "unit": "bag", "price": 2600 }]'}
          className="mt-1.5 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 font-mono text-[12px] focus:border-emerald-600 focus:outline-none focus:ring-1 focus:ring-emerald-600"
        />
        <span className="mt-1 block text-[12px] text-slate-500">
          One item per line, or a JSON array of items.
        </span>
      </label>
    );
  }

  const inputType =
    field.type === 'number' || field.type === 'money' ? 'number' : field.type === 'date' ? 'date' : 'text';

  return (
    <Field
      label={field.label + (field.required ? ' *' : '')}
      type={inputType}
      value={value}
      onChange={(event) => onChange(event.target.value)}
    />
  );
}
