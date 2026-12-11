import { useMemo, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  Activity,
  LayoutGrid,
  LogOut,
  MessageSquare,
  ShieldAlert,
  Signal,
  SignalZero
} from 'lucide-react';
import { logout } from '../api/client';
import { Badge, Button, Card, EmptyState, Spinner } from '../components/ui';
import { ActivityFeed } from './ActivityFeed';
import { ApprovalsView } from './ApprovalsView';
import { ConversationsView } from './ConversationsView';
import { ModuleView } from './ModuleView';
import { SimulatorPanel } from './SimulatorPanel';
import { useDashboard } from './DashboardContext';

type Section = 'modules' | 'activity' | 'conversations' | 'approvals';

export function DashboardPage() {
  const navigate = useNavigate();
  const { state, events, loading, error, lastUpdated, paused, refresh } = useDashboard();
  const [section, setSection] = useState<Section>('modules');
  const [activeModule, setActiveModule] = useState<string | null>(null);

  const modules = state?.modules ?? [];
  const sortedModules = useMemo(
    () => modules.slice().sort((a, b) => a.position - b.position || a.key.localeCompare(b.key)),
    [modules]
  );

  const currentModule = useMemo(
    () => sortedModules.find((module) => module.key === activeModule) ?? sortedModules[0] ?? null,
    [sortedModules, activeModule]
  );

  const pendingApprovals = (state?.approvals ?? []).filter((approval) => approval.status === 'pending');

  const signOut = async () => {
    try {
      await logout();
    } catch {
      void Promise.resolve();
    }
    navigate('/login');
  };

  if (loading && !state) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50">
        <Spinner label="Loading your dashboard" />
      </div>
    );
  }

  if (!state) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50">
        <Card title="Dashboard unavailable">
          <p className="text-[14px] text-slate-600">
            {error ?? 'We could not load your dashboard. Refresh to try again.'}
          </p>
          <div className="mt-4">
            <Button onClick={refresh}>Retry</Button>
          </div>
        </Card>
      </div>
    );
  }

  const business = state.business;
  const channel = state.channel;

  return (
    <div className="flex min-h-screen flex-col bg-slate-50">
      <header className="sticky top-0 z-30 border-b border-slate-200 bg-white">
        <div className="flex h-16 items-center justify-between gap-4 px-4 lg:px-6">
          <div className="flex min-w-0 items-center gap-3">
            <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-emerald-600 text-[15px] font-bold text-white">
              K
            </span>
            <div className="min-w-0">
              <p className="truncate text-[15px] font-semibold text-slate-900">{business.name}</p>
              <div className="mt-0.5 flex flex-wrap items-center gap-1.5">
                {business.template_key && (
                  <Badge tone="emerald">{business.template_key}</Badge>
                )}
                <Badge tone={channel ? 'emerald' : 'amber'}>
                  {channel ? channel.phone_number : 'No WhatsApp number'}
                </Badge>
              </div>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <div className="hidden items-center gap-2 sm:flex">
              <span
                className={
                  'inline-flex h-2.5 w-2.5 rounded-full ' +
                  (error ? 'bg-red-500' : paused ? 'bg-amber-500' : 'bg-emerald-500 animate-pulse')
                }
              />
              <span className="text-[13px] font-medium text-slate-600">
                {error ? 'Disconnected' : paused ? 'Paused' : 'Live'}
              </span>
              <span className="text-[12px] text-slate-400">
                updated{' '}
                {lastUpdated
                  ? lastUpdated.toLocaleTimeString('en-GB', {
                      hour: '2-digit',
                      minute: '2-digit',
                      second: '2-digit'
                    })
                  : 'never'}
              </span>
            </div>
            <Button variant="ghost" size="sm" onClick={() => void signOut()} icon={<LogOut size={15} />}>
              Log out
            </Button>
          </div>
        </div>
      </header>

      <div className="flex flex-1 overflow-hidden">
        <aside className="hidden w-60 shrink-0 flex-col border-r border-slate-200 bg-white lg:flex">
          <nav className="flex-1 overflow-y-auto p-3">
            <p className="px-2 pb-2 text-[11px] font-semibold uppercase tracking-wide text-slate-400">
              Modules
            </p>
            <ul className="space-y-1">
              {sortedModules.map((module) => (
                <li key={module.key}>
                  <button
                    type="button"
                    onClick={() => {
                      setSection('modules');
                      setActiveModule(module.key);
                    }}
                    className={
                      'flex w-full items-center gap-2 rounded-lg px-2.5 py-2 text-left text-[13px] font-medium ' +
                      (section === 'modules' && currentModule?.key === module.key
                        ? 'bg-emerald-50 text-emerald-800'
                        : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900')
                    }
                  >
                    <LayoutGrid size={15} className="shrink-0" />
                    <span className="truncate">{module.title}</span>
                  </button>
                </li>
              ))}
            </ul>

            <p className="px-2 pb-2 pt-5 text-[11px] font-semibold uppercase tracking-wide text-slate-400">
              Workspace
            </p>
            <ul className="space-y-1">
              <RailButton
                icon={Activity}
                label="Agent activity"
                active={section === 'activity'}
                onClick={() => setSection('activity')}
              />
              <RailButton
                icon={MessageSquare}
                label="Conversations"
                active={section === 'conversations'}
                onClick={() => setSection('conversations')}
              />
              <RailButton
                icon={ShieldAlert}
                label="Approvals"
                active={section === 'approvals'}
                onClick={() => setSection('approvals')}
                badge={pendingApprovals.length}
              />
            </ul>
          </nav>
        </aside>

        <main className="flex-1 overflow-y-auto">
          <div className="mx-auto max-w-6xl space-y-4 p-4 lg:p-6">
            {error && (
              <div className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-[13px] font-medium text-red-800">
                {error}
              </div>
            )}

            <div className="flex flex-wrap gap-2 lg:hidden">
              {sortedModules.map((module) => (
                <button
                  key={module.key}
                  type="button"
                  onClick={() => {
                    setSection('modules');
                    setActiveModule(module.key);
                  }}
                  className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-[13px] font-medium text-slate-700"
                >
                  {module.title}
                </button>
              ))}
            </div>

            {section === 'modules' && currentModule && (
              <>
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <h1 className="text-xl font-bold tracking-tight text-slate-900">
                      {currentModule.title}
                    </h1>
                    <p className="mt-0.5 text-[13px] text-slate-500">
                      {currentModule.kind === 'board' ? 'Board view' : 'Table view'} ·{' '}
                      {currentModule.fields.filter((field) => field.show).length} columns
                    </p>
                  </div>
                  {currentModule.config.demo_data && <Badge tone="violet">Demo data</Badge>}
                </div>
                <ModuleView
                  key={currentModule.key}
                  module={currentModule}
                  demoData={currentModule.config.demo_data === true}
                />
              </>
            )}

            {section === 'modules' && !currentModule && (
              <Card padded={false}>
                <EmptyState
                  title="This workspace has no modules yet"
                  hint="Pick a business template and the dashboard will build itself from it."
                  action={
                    <Link
                      to="/onboarding/template"
                      className="inline-flex h-9 items-center rounded-lg bg-emerald-600 px-4 text-[13px] font-medium text-white hover:bg-emerald-700"
                    >
                      Choose a template
                    </Link>
                  }
                />
              </Card>
            )}

            {section === 'activity' && <ActivityFeed events={events} />}

            {section === 'conversations' && <ConversationsView conversations={state.conversations} />}

            {section === 'approvals' && <ApprovalsView approvals={state.approvals} onChanged={refresh} />}

            {state.simulator_enabled && <SimulatorPanel onSent={refresh} />}

            <ChannelPanel channel={channel} />
          </div>
        </main>
      </div>
    </div>
  );
}

function RailButton({
  icon: Icon,
  label,
  active,
  onClick,
  badge
}: {
  icon: typeof Activity;
  label: string;
  active: boolean;
  onClick: () => void;
  badge?: number;
}) {
  return (
    <li>
      <button
        type="button"
        onClick={onClick}
        className={
          'flex w-full items-center gap-2 rounded-lg px-2.5 py-2 text-left text-[13px] font-medium ' +
          (active ? 'bg-emerald-50 text-emerald-800' : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900')
        }
      >
        <Icon size={15} className="shrink-0" />
        <span className="flex-1 truncate">{label}</span>
        {badge !== undefined && badge > 0 && <Badge tone="amber">{badge}</Badge>}
      </button>
    </li>
  );
}

function ChannelPanel({ channel }: { channel: { phone_number: string; status: string } | null }) {
  if (!channel) {
    return (
      <Card title="WhatsApp channel" subtitle="Attach a number to let the agent reply">
        <p className="flex items-center gap-2 text-[13px] text-slate-600">
          <SignalZero size={15} className="text-amber-600" />
          No number attached yet.
        </p>
        <div className="mt-3">
          <Link
            to="/onboarding/whatsapp"
            className="inline-flex h-9 items-center rounded-lg bg-emerald-600 px-4 text-[13px] font-medium text-white hover:bg-emerald-700"
          >
            Attach a number
          </Link>
        </div>
      </Card>
    );
  }

  return (
    <Card title="WhatsApp channel" subtitle="The number the agent is answering on">
      <p className="flex items-center gap-2 text-[13px] text-slate-700">
        <Signal size={15} className="text-emerald-600" />
        <span className="font-medium">{channel.phone_number}</span>
        <Badge tone={channel.status === 'connected' ? 'emerald' : 'neutral'}>{channel.status}</Badge>
      </p>
    </Card>
  );
}
