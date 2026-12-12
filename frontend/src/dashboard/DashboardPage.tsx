import { lazy, useEffect, useMemo, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  Activity,
  Boxes,
  LayoutGrid,
  LogOut,
  MessageSquare,
  ShieldAlert,
  Signal,
  SignalZero
} from 'lucide-react';
import { logout } from '../api/client';
import { SceneHost } from '../components/SceneHost';
import { Badge, Button, Card, EmptyState, Spinner } from '../components/ui';
import { URDU } from '../lib/roman-urdu';
import { ActivityFeed } from './ActivityFeed';
import { ApprovalsView } from './ApprovalsView';
import { ConversationsView } from './ConversationsView';
import { ModuleView } from './ModuleView';
import { SimulatorPanel } from './SimulatorPanel';
import { useDashboard } from './DashboardContext';

const ShopStage = lazy(() => import('../three/ShopStage'));

const SHOP_KEY = 'karobar.shop-view';

function prefersShop(): boolean {
  try {
    return window.localStorage.getItem(SHOP_KEY) === 'true';
  } catch {
    return false;
  }
}

type Section = 'modules' | 'activity' | 'conversations' | 'approvals';

const TABS: Array<{ id: Section; label: string; urdu: string; icon: typeof Activity }> = [
  { id: 'modules', label: 'Modules', urdu: URDU.modules, icon: LayoutGrid },
  { id: 'activity', label: 'Activity', urdu: URDU.activity, icon: Activity },
  { id: 'conversations', label: 'Chats', urdu: URDU.chats, icon: MessageSquare },
  { id: 'approvals', label: 'Approvals', urdu: URDU.approvals, icon: ShieldAlert }
];

export function DashboardPage() {
  const navigate = useNavigate();
  const { state, events, loading, error, lastUpdated, paused, refresh } = useDashboard();
  const [section, setSection] = useState<Section>('modules');
  const [activeModule, setActiveModule] = useState<string | null>(null);
  const [showShop, setShowShop] = useState(prefersShop);

  useEffect(() => {
    try {
      window.localStorage.setItem(SHOP_KEY, String(showShop));
    } catch {
      // A blocked storage does not stop the toggle working for this visit.
    }
  }, [showShop]);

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

  const open = (target: string) => {
    if (target === 'phone') {
      setSection('conversations');
      return;
    }
    if (target === 'bell') {
      setSection('approvals');
      return;
    }
    setSection('modules');
    setActiveModule(target);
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
    <div className="flex h-dvh flex-col bg-slate-50">
      <header className="z-30 shrink-0 border-b border-slate-200 bg-white">
        <div className="flex h-14 items-center justify-between gap-4 px-4 lg:px-6">
          <div className="flex min-w-0 items-center gap-3">
            <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-emerald-600 text-[15px] font-bold text-white">
              K
            </span>
            <div className="min-w-0">
              <p className="truncate text-[16px] font-semibold text-slate-900">{business.name}</p>
              <div className="mt-0.5 flex flex-wrap items-center gap-1.5">
                {business.template_key && <Badge tone="emerald">{business.template_key}</Badge>}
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
              <span className="text-[14px] font-medium text-slate-600">
                {error ? 'Disconnected' : paused ? 'Paused' : 'Live'}
              </span>
              <span className="text-[13px] text-slate-400">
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
            <button
              type="button"
              onClick={() => setShowShop((value) => !value)}
              aria-pressed={showShop}
              aria-label={showShop ? 'Hide the shop view' : 'Show the shop view'}
              className={
                'inline-flex h-9 items-center gap-2 rounded-lg border px-3 text-[13px] font-medium transition ' +
                (showShop
                  ? 'border-emerald-600 bg-emerald-50 text-emerald-800'
                  : 'border-slate-300 bg-white text-slate-700 hover:bg-slate-50')
              }
            >
              <Boxes size={15} className="shrink-0" />
              <span className="hidden sm:inline">Shop view</span>
              <span className="sm:hidden">Shop</span>
            </button>
            <Button variant="ghost" size="sm" onClick={() => void signOut()} icon={<LogOut size={15} />}>
              Log out
            </Button>
          </div>
        </div>
      </header>

      <div className="flex min-h-0 flex-1 flex-col lg:flex-row">
        {showShop && (
          <div
            className="relative h-[40dvh] shrink-0 overflow-hidden border-b border-slate-200 lg:h-auto lg:min-w-0 lg:flex-1 lg:border-b-0 lg:border-r"
            style={{
              background:
                'radial-gradient(120% 95% at 50% 10%, #faf7f0 0%, #efe8d9 55%, #ded4bf 100%)'
            }}
          >
            <SceneHost
              fallback={
                <div className="flex h-full items-center justify-center px-6 text-center text-[13px] text-slate-500">
                  The 3D shop needs WebGL. Every module is still here in the panel.
                </div>
              }
            >
              <ShopStage
                state={state}
                events={events}
                active={
                  section === 'modules'
                    ? currentModule?.key ?? null
                    : section === 'conversations'
                      ? 'phone'
                      : section === 'approvals'
                        ? 'bell'
                        : null
                }
                onSelect={open}
              />
            </SceneHost>
          </div>
        )}

        <main
          className={
            'min-h-0 flex-1 overflow-y-auto bg-slate-50 ' +
            (showShop ? 'lg:w-[560px] lg:flex-none lg:border-l lg:border-slate-200 lg:bg-white' : '')
          }
        >
          <div
            className={
              'space-y-4 p-4 lg:p-6 ' + (showShop ? '' : 'mx-auto max-w-5xl')
            }
          >
            <div className="sticky top-0 z-10 -mx-4 -mt-4 bg-slate-50/95 px-4 pb-2 pt-4 backdrop-blur lg:-mx-6 lg:-mt-6 lg:bg-white/95 lg:px-6 lg:pt-6">
              <div className="flex gap-1 rounded-lg bg-slate-100 p-1">
                {TABS.map((tab) => {
                  const Icon = tab.icon;
                  const active = section === tab.id;
                  return (
                    <button
                      key={tab.id}
                      type="button"
                      onClick={() => setSection(tab.id)}
                      className={
                        'flex flex-1 flex-col items-center justify-center gap-0.5 rounded-md px-2 py-2 font-medium transition ' +
                        (active
                          ? 'bg-white text-slate-900 shadow-sm'
                          : 'text-slate-600 hover:text-slate-900')
                      }
                    >
                      <span className="flex items-center gap-1.5">
                        <Icon size={14} className="shrink-0" />
                        <span className="truncate text-[13px]">{tab.label}</span>
                        {tab.id === 'approvals' && pendingApprovals.length > 0 && (
                          <Badge tone="amber">{pendingApprovals.length}</Badge>
                        )}
                      </span>
                      <span
                        className={
                          'truncate text-[10px] font-normal ' +
                          (active ? 'text-emerald-700' : 'text-slate-500')
                        }
                      >
                        {tab.urdu}
                      </span>
                    </button>
                  );
                })}
              </div>
            </div>

            {error && (
              <div className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-[13px] font-medium text-red-800">
                {error}
              </div>
            )}

            {section === 'modules' && sortedModules.length > 1 && (
              <div className="-mx-1 flex gap-2 overflow-x-auto px-1 pb-1">
                {sortedModules.map((module) => {
                  const active = currentModule?.key === module.key;
                  return (
                    <button
                      key={module.key}
                      type="button"
                      onClick={() => {
                        setSection('modules');
                        setActiveModule(module.key);
                      }}
                      className={
                        'shrink-0 rounded-lg border px-3 py-1.5 text-[14px] font-medium transition ' +
                        (active
                          ? 'border-emerald-500 bg-emerald-50 text-emerald-800'
                          : 'border-slate-300 bg-white text-slate-700 hover:border-slate-400')
                      }
                    >
                      {module.title}
                    </button>
                  );
                })}
              </div>
            )}

            {section === 'modules' && currentModule && (
              <>
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <h1 className="text-2xl font-bold tracking-tight text-slate-900">
                      {currentModule.title}
                    </h1>
                    <p className="mt-0.5 text-[14px] text-slate-500">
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

            {section === 'conversations' && (
              <ConversationsView conversations={state.conversations} compact={showShop} />
            )}

            {section === 'approvals' && <ApprovalsView approvals={state.approvals} onChanged={refresh} />}

            {state.simulator_enabled && <SimulatorPanel onSent={refresh} />}

            <ChannelPanel channel={channel} />
          </div>
        </main>
      </div>
    </div>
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
