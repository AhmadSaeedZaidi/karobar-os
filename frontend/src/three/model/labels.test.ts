import { describe, expect, it } from 'vitest';
import { inventoryModule, makeRecord, ordersModule, receiptsModule } from '../../test/factories';
import { BELL, COUNTER, PHONE, STATION, slotAt } from './layout';
import { shopLabels, spreadLabels } from './labels';
import { buildShopModel, type ShopInput } from './shop';

function model(overrides: Partial<ShopInput> = {}) {
  return buildShopModel({
    modules: [inventoryModule(), ordersModule(), receiptsModule()],
    records: { inventory: [], orders: [], receipts: [] },
    channel: null,
    conversations: 0,
    pendingApprovals: 0,
    ...overrides
  });
}

function detailOf(key: string, overrides: Partial<ShopInput> = {}): string {
  const label = shopLabels(model(overrides)).find((candidate) => candidate.key === key);
  if (!label) {
    throw new Error(`No label for ${key}`);
  }
  return label.detail;
}

describe('shopLabels', () => {
  it('puts a label above every station, the phone and the bell', () => {
    const labels = shopLabels(model());
    expect(labels.map((label) => label.key)).toEqual(['inventory', 'orders', 'receipts', 'phone', 'bell']);
    const slot = slotAt(0);
    expect(labels[0].point).toEqual([slot.x, STATION.height + 0.16, slot.z]);
    expect(labels[3].point).toEqual([PHONE.x, COUNTER.height + 0.6, PHONE.z]);
    expect(labels[4].point).toEqual([BELL.x, COUNTER.height + 0.6, BELL.z]);
  });

  it('reads a shelf as its total, the crates shown and the crates left out', () => {
    const records = Array.from({ length: 9 }, (_, index) =>
      makeRecord(`r${index}`, 'inventory', { name: `Item ${index}`, qty: 10 })
    );
    expect(detailOf('inventory', { records: { inventory: records } })).toBe('Total 90 · 8 crates · 1 more');
    expect(detailOf('inventory')).toBe('Total 0 · 0 crates');
  });

  it('reads a rail as the count in each lane that holds parcels', () => {
    const orders = ['new', 'packed', 'new', 'delivered', 'delivered', 'delivered'].map((status, index) =>
      makeRecord(`o${index}`, 'orders', { order_no: `K-${index}`, customer_name: 'Ali' }, status)
    );
    expect(detailOf('orders', { records: { orders } })).toBe('new 2 · packed 1 · delivered 3');
    expect(detailOf('orders')).toBe('No parcels');
  });

  it('counts a rail record whose status is not a lane as left out', () => {
    const orders = [makeRecord('o1', 'orders', { order_no: 'K-1' }, 'new'), makeRecord('o2', 'orders', { order_no: 'K-2' }, 'refunded')];
    expect(detailOf('orders', { records: { orders } })).toBe('new 1 · 1 more');
  });

  it('reads a board as its note count', () => {
    const one = [makeRecord('p1', 'receipts', { receipt_no: 'R-1' })];
    const two = [...one, makeRecord('p2', 'receipts', { receipt_no: 'R-2' })];
    expect(detailOf('receipts', { records: { receipts: one } })).toBe('1 note');
    expect(detailOf('receipts', { records: { receipts: two } })).toBe('2 notes');
  });

  it('reads the phone as its number and chats, or says that no number is attached', () => {
    const channel = { phone_number: '+923001234567', status: 'connected' };
    expect(detailOf('phone', { channel, conversations: 3 })).toBe('+923001234567 · 3 chats');
    expect(detailOf('phone')).toBe('No number attached');
  });

  it('reads the bell as the number of approvals waiting', () => {
    expect(detailOf('bell', { pendingApprovals: 2 })).toBe('2 waiting');
    expect(detailOf('bell')).toBe('Nothing waiting');
  });
});

describe('spreadLabels', () => {
  const box = (x: number, y: number) => ({ x, y, width: 90, height: 30 });

  it('leaves labels that do not touch each other where they are', () => {
    const boxes = [box(50, 60), box(50, 200)];
    expect(spreadLabels(boxes, 600)).toEqual(boxes);
  });

  it('lifts a label that would cover another one', () => {
    const [low, high] = spreadLabels([box(50, 100), box(52, 110)], 600);
    expect(high.y).toBe(100 - 30 - 8);
    expect(low.y).toBe(100);
  });

  it('keeps a label inside the canvas', () => {
    const stacked = [box(50, 40), box(50, 45), box(50, 50), box(50, 55)];
    for (const placed of spreadLabels(stacked, 600)) {
      expect(placed.y).toBeGreaterThanOrEqual(placed.height);
      expect(placed.y).toBeLessThanOrEqual(596);
    }
  });
});
