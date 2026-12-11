import { describe, expect, it } from 'vitest';
import { inventoryModule, makeModule, makeRecord, ordersModule } from '../../test/factories';
import { buildShopModel, recordIndex } from './shop';

describe('buildShopModel', () => {
  it('gives the first five modules a station and lists the rest', () => {
    const modules = Array.from({ length: 7 }, (_, index) =>
      makeModule('m' + index, [], { status_field: null }, index)
    );
    const model = buildShopModel({ modules, records: {}, channel: null, conversations: 0, pendingApprovals: 0 });
    expect(model.stations.map((station) => [station.key, station.slot])).toEqual([
      ['m0', 0],
      ['m1', 1],
      ['m2', 2],
      ['m3', 3],
      ['m4', 4]
    ]);
    expect(model.extras.map((extra) => extra.key)).toEqual(['m5', 'm6']);
  });

  it('orders stations by module position', () => {
    const modules = [
      makeModule('late', [], { status_field: null }, 5),
      makeModule('first', [], { status_field: null }, 1),
      makeModule('middle', [], { status_field: null }, 3)
    ];
    const model = buildShopModel({ modules, records: {}, channel: null, conversations: 0, pendingApprovals: 0 });
    expect(model.stations.map((station) => station.key)).toEqual(['first', 'middle', 'late']);
  });

  it('builds each station from the records of its own module', () => {
    const model = buildShopModel({
      modules: [inventoryModule(0), ordersModule(1)],
      records: {
        inventory: [makeRecord('i1', 'inventory', { name: 'Rice', qty: 20 })],
        orders: [makeRecord('o1', 'orders', {}, 'packed')]
      },
      channel: null,
      conversations: 0,
      pendingApprovals: 0
    });
    expect(model.stations[0].fixture).toMatchObject({ kind: 'shelf', total: 20 });
    expect(model.stations[1].fixture).toMatchObject({ kind: 'rail' });
  });

  it('shows the attached number, the conversation count and the pending approvals', () => {
    const model = buildShopModel({
      modules: [],
      records: {},
      channel: { phone_number: '+923001234567', status: 'connected' },
      conversations: 4,
      pendingApprovals: 2
    });
    expect(model.phone).toEqual({ attached: true, number: '+923001234567', conversations: 4 });
    expect(model.bell).toEqual({ pending: 2 });
  });

  it('leaves the phone detached when no number is attached', () => {
    const model = buildShopModel({ modules: [], records: {}, channel: null, conversations: 0, pendingApprovals: 0 });
    expect(model.phone).toEqual({ attached: false, number: null, conversations: 0 });
  });
});

describe('recordIndex', () => {
  it('maps each record id to its module', () => {
    const model = buildShopModel({
      modules: [inventoryModule(0), ordersModule(1)],
      records: {
        inventory: [makeRecord('i1', 'inventory', { qty: 1 })],
        orders: [makeRecord('o1', 'orders', {}, 'new')]
      },
      channel: null,
      conversations: 0,
      pendingApprovals: 0
    });
    expect(recordIndex(model).get('i1')).toBe('inventory');
    expect(recordIndex(model).get('o1')).toBe('orders');
    expect(recordIndex(model).get('missing')).toBeUndefined();
  });
});
