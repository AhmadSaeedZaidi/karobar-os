import { lazy, useMemo, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Boxes, LogOut, MessageSquare, Package, ShoppingCart, SignalZero } from 'lucide-react';
import { logout } from '../api/client';
import { SceneHost } from '../components/SceneHost';
import { Badge, Button, Card, Spinner } from '../components/ui';
import { URDU } from '../lib/roman-urdu';
import { ChatsPage } from './ChatsPage';
import { InventoryPage } from './InventoryPage';
import { OrdersPage } from './OrdersPage';
import { useDashboard } from './DashboardContext';

const ShopStage = lazy(() => import('../three/ShopStage'));

type Tab = 'chats' | 'orders' | 'inventory' | 'shop';

const TABS: Array<{ id: Tab; label: string; urdu: string; icon: typeof MessageSquare }> = [
  { id: 'chats', label: 'Chats', urdu: URDU.chats, icon: MessageSquare },
  { id: 'orders', label: 'Orders', urdu: URDU.orders, icon: ShoppingCart },
  { id: 'inventory', label: 'Inventory', urdu: URDU.inventory, icon: Package },
  { id: 'shop', label: 'Shop', urdu: URDU.shop, icon: Boxes }
];

export function DashboardPage() {
  const navigate = useNavigate();
  const { state, events, loading, error, lastUpdated, paused, refresh } = useDashboard();
  const [tab, setTab] = useState<Tab>('chats');
  const [focusChat, setFocusChat] = useState<string | null>(null);

  const modules = state?.modules ?? [];

  const ordersModule = useMemo(
    () => modules.find((module) => module.key === 'orders') ?? modules.find((module) => module.key.includes('order')) ?? null,
    [modules]
  );
  const inventoryModule = useMemo(
    () =>
      modules.find((module) => module.key === 'inventory') ??
      modules.find((module) => module.key.includes('invent') || module.key.includes('stock')) ??
      null,
    [modules]
  );

  const pendingApprovals = (state?.approvals ?? []).filter((approval) => approval.status === 'pending');
  const version = events.length;

  const signOut = async () => {
    try {
      await logout();
    } catch {
      void Promise.resolve();
    }
    navigate('/login');
  };

  const openChat = (conversationId: string) => {
    setFocusChat(conversationId);
    setTab('chats');
  };

  const openFromShop = (target: string) => {
    if (target === 'phone') {
      setTab('chats');
      return;
    }
    if (target === 'orders') {
      setTab('orders');
      return;
    }
    setTab('inventory');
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
  const fillsHeight = tab === 'chats' || tab === 'shop';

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
                {channel ? (
                  <Badge tone="emerald">{channel.phone_number}</Badge>
                ) : (
                  <Link to="/onboarding/whatsapp">
                    <Badge tone="amber">Attach number</Badge>
                  </Link>
                )}
                {pendingApprovals.length > 0 && (
                  <Badge tone="amber">{pendingApprovals.length} waiting</Badge>
                )}
              </div>
            </div>
          </div>

          <div className="flex items-center gap-2">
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
            <Button variant="ghost" size="sm" onClick={() => void signOut()} icon={<LogOut size={15} />}>
              Log out
            </Button>
          </div>
        </div>
      </header>

      <main className="flex min-h-0 flex-1 flex-col bg-slate-50">
        <div className="shrink-0 border-b border-slate-200 bg-white">
          <div className="mx-auto flex max-w-[1500px] gap-1 overflow-x-auto px-3 py-2 lg:px-6">
            {TABS.map((item) => {
              const Icon = item.icon;
              const active = tab === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => setTab(item.id)}
                  aria-current={active ? 'page' : undefined}
                  className={
                    'flex shrink-0 items-center gap-2 rounded-lg px-3 py-1.5 text-left transition ' +
                    (active
                      ? 'bg-emerald-50 text-emerald-800'
                      : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900')
                  }
                >
                  <Icon size={16} className="shrink-0" />
                  <span>
                    <span className="block text-[14px] font-medium leading-tight">{item.label}</span>
                    <span
                      className={
                        'block text-[10px] leading-tight ' +
                        (active ? 'text-emerald-700' : 'text-slate-500')
                      }
                    >
                      {item.urdu}
                    </span>
                  </span>
                  {item.id === 'inventory' && pendingApprovals.length > 0 && (
                    <Badge tone="amber">{pendingApprovals.length}</Badge>
                  )}
                </button>
              );
            })}
          </div>
        </div>

        {error && (
          <div className="shrink-0 border-b border-red-200 bg-red-50 px-4 py-2 text-[13px] font-medium text-red-800 lg:px-6">
            {error}
          </div>
        )}

        <div className={'min-h-0 flex-1 overflow-x-hidden ' + (fillsHeight ? 'overflow-y-hidden' : 'overflow-y-auto')}>
          {tab === 'chats' && (
            <div className="mx-auto h-full max-w-[1500px] border-x border-slate-200 bg-white">
              <ChatsPage
                conversations={state.conversations}
                initialId={focusChat}
                onChanged={refresh}
              />
            </div>
          )}

          {tab === 'orders' && (
            <div className="mx-auto max-w-[1500px]">
              <OrdersPage
                module={ordersModule}
                conversations={state.conversations}
                version={version}
                onOpenChat={openChat}
              />
            </div>
          )}

          {tab === 'inventory' && (
            <div className="mx-auto max-w-[1500px]">
              <InventoryPage
                module={inventoryModule}
                approvals={state.approvals}
                version={version}
                onChanged={refresh}
              />
            </div>
          )}

          {tab === 'shop' && (
            <div
              className="relative h-full"
              style={{
                background:
                  'radial-gradient(120% 95% at 50% 10%, #faf7f0 0%, #efe8d9 55%, #ded4bf 100%)'
              }}
            >
              <SceneHost
                fallback={
                  <div className="flex h-full items-center justify-center px-6 text-center text-[13px] text-slate-500">
                    <span className="flex items-center gap-2">
                      <SignalZero size={16} /> The 3D shop needs WebGL. The records still work in the
                      other tabs.
                    </span>
                  </div>
                }
              >
                <ShopStage
                  state={state}
                  events={events}
                  active={tab === 'shop' ? inventoryModule?.key ?? null : null}
                  onSelect={openFromShop}
                />
              </SceneHost>
            </div>
          )}
        </div>
      </main>
    </div>
  );
}
