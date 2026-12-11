import { describe, expect, it } from 'vitest';
import {
  inventoryModule,
  makeField,
  makeModule,
  makeRecord,
  ordersModule,
  receiptsModule
} from '../../test/factories';
import {
  buildBoard,
  buildRail,
  buildShelf,
  fixtureKind,
  MAX_CRATES,
  MAX_NOTES,
  PARCELS_PER_LANE
} from './fixtures';

describe('fixtureKind', () => {
  it('makes a shelf from a module with a visible number field', () => {
    expect(fixtureKind(inventoryModule())).toBe('shelf');
  });

  it('makes a rail from a module with a status field and no number field', () => {
    expect(fixtureKind(ordersModule())).toBe('rail');
  });

  it('makes a board when the configured status field does not exist', () => {
    expect(fixtureKind(receiptsModule())).toBe('board');
  });

  it('ignores a hidden number field', () => {
    const module = makeModule('notes', [makeField('weight', 'number', { show: false })]);
    expect(fixtureKind(module)).toBe('board');
  });
});

describe('buildShelf', () => {
  const module = inventoryModule();

  it('fills each crate in proportion to the largest quantity shown', () => {
    const shelf = buildShelf(module, [
      makeRecord('a', 'inventory', { name: 'Rice', qty: 24 }),
      makeRecord('b', 'inventory', { name: 'Oil', qty: 9 }),
      makeRecord('c', 'inventory', { name: 'Sugar', qty: 40 })
    ]);
    expect(shelf.crates.map((crate) => crate.fill)).toEqual([0.6, 0.225, 1]);
    expect(shelf.total).toBe(73);
  });

  it('puts the most recently updated records first', () => {
    const shelf = buildShelf(module, [
      makeRecord('a', 'inventory', { name: 'Rice', qty: 1 }, '', '2026-12-01T00:00:00Z'),
      makeRecord('b', 'inventory', { name: 'Oil', qty: 1 }, '', '2026-12-03T00:00:00Z'),
      makeRecord('c', 'inventory', { name: 'Sugar', qty: 1 }, '', '2026-12-02T00:00:00Z')
    ]);
    expect(shelf.crates.map((crate) => crate.id)).toEqual(['b', 'c', 'a']);
  });

  it('shows at most eight crates and keeps the rest in the total', () => {
    const records = Array.from({ length: 12 }, (_, index) =>
      makeRecord(String(index), 'inventory', { name: 'Item ' + index, qty: index })
    );
    const shelf = buildShelf(module, records);
    expect(shelf.crates).toHaveLength(MAX_CRATES);
    expect(shelf.hidden).toBe(4);
    expect(shelf.total).toBe(66);
  });

  it('leaves a crate empty when the quantity is missing or zero', () => {
    const shelf = buildShelf(module, [
      makeRecord('a', 'inventory', { name: 'Rice', qty: 0 }),
      makeRecord('b', 'inventory', { name: 'Oil' }),
      makeRecord('c', 'inventory', { name: 'Sugar', qty: 5 })
    ]);
    expect(shelf.crates.map((crate) => crate.fill)).toEqual([0, 0, 1]);
  });
});

describe('buildRail', () => {
  const module = ordersModule();

  it('counts every record in the lane of its status', () => {
    const rail = buildRail(module, [
      makeRecord('a', 'orders', {}, 'new'),
      makeRecord('b', 'orders', {}, 'packed'),
      makeRecord('c', 'orders', {}, 'packed'),
      makeRecord('d', 'orders', {}, 'cancelled')
    ]);
    expect(rail.lanes.map((lane) => [lane.status, lane.count])).toEqual([
      ['new', 1],
      ['pending_approval', 0],
      ['confirmed', 0],
      ['packed', 2],
      ['delivered', 0],
      ['cancelled', 1]
    ]);
    expect(rail.parcels.map((parcel) => [parcel.id, parcel.lane])).toEqual([
      ['a', 0],
      ['b', 3],
      ['c', 3],
      ['d', 5]
    ]);
  });

  it('caps the parcels in a lane and counts the rest as hidden', () => {
    const records = Array.from({ length: 5 }, (_, index) => makeRecord(String(index), 'orders', {}, 'new'));
    const rail = buildRail(module, records);
    expect(rail.parcels).toHaveLength(PARCELS_PER_LANE);
    expect(rail.lanes[0].count).toBe(5);
    expect(rail.hidden).toBe(2);
  });

  it('hides a record whose status is not a lane', () => {
    const rail = buildRail(module, [
      makeRecord('a', 'orders', {}, 'refunded'),
      makeRecord('b', 'orders', {}, 'new')
    ]);
    expect(rail.parcels.map((parcel) => parcel.id)).toEqual(['b']);
    expect(rail.hidden).toBe(1);
  });

  it('derives lanes from the records when the status field has no options', () => {
    const free = makeModule('jobs', [makeField('status', 'select')]);
    const rail = buildRail(free, [makeRecord('a', 'jobs', {}, 'open'), makeRecord('b', 'jobs', {}, 'done')]);
    expect(rail.lanes.map((lane) => lane.status)).toEqual(['open', 'done']);
  });
});

describe('buildBoard', () => {
  it('pins the six most recent records', () => {
    const module = receiptsModule();
    const records = Array.from({ length: 9 }, (_, index) =>
      makeRecord(String(index), 'receipts', { title: 'R' + index }, 'confirmed', '2026-12-0' + (index + 1) + 'T00:00:00Z')
    );
    const board = buildBoard(module, records);
    expect(board.notes).toHaveLength(MAX_NOTES);
    expect(board.notes[0].id).toBe('8');
    expect(board.hidden).toBe(3);
  });
});
