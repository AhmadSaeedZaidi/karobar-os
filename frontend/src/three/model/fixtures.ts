import type { Module, ModuleField, RecordRow } from '../../api/types';
import { toNumber } from '../../lib/format';

export const MAX_CRATES = 8;
export const MAX_NOTES = 6;
export const MAX_LANES = 6;
export const PARCELS_PER_LANE = 3;

export type FixtureKind = 'shelf' | 'rail' | 'board';

export interface Crate {
  id: string;
  title: string;
  qty: number;
  /** Height of the stock in the crate, from 0 (empty) to 1 (full). */
  fill: number;
}

export interface ShelfFixture {
  kind: 'shelf';
  crates: Crate[];
  /** Quantity across every record, including the ones not shown. */
  total: number;
  hidden: number;
}

export interface Lane {
  status: string;
  count: number;
}

export interface Parcel {
  id: string;
  title: string;
  lane: number;
}

export interface RailFixture {
  kind: 'rail';
  lanes: Lane[];
  parcels: Parcel[];
  hidden: number;
}

export interface Note {
  id: string;
  title: string;
  status: string;
}

export interface BoardFixture {
  kind: 'board';
  notes: Note[];
  hidden: number;
}

export type Fixture = ShelfFixture | RailFixture | BoardFixture;

/** The field a rail uses for its lanes, or null when the module has none. */
export function statusField(module: Module): ModuleField | null {
  const key = module.config.status_field || 'status';
  return module.fields.find((field) => field.key === key) ?? null;
}

/** The field a shelf uses for its quantity, or null when the module has none. */
export function quantityField(module: Module): ModuleField | null {
  return module.fields.find((field) => field.type === 'number' && field.show) ?? null;
}

export function fixtureKind(module: Module): FixtureKind {
  if (quantityField(module)) {
    return 'shelf';
  }
  const status = statusField(module);
  return status && status.options.length > 0 ? 'rail' : 'board';
}

/** Orders records by last update, newest first. Records updated at the same time keep their order. */
function byRecency(a: RecordRow, b: RecordRow): number {
  const left = a.updated_at ?? '';
  const right = b.updated_at ?? '';
  if (left === right) {
    return 0;
  }
  return left < right ? 1 : -1;
}

export function buildShelf(module: Module, records: RecordRow[]): ShelfFixture {
  const key = quantityField(module)?.key ?? '';
  const qty = (record: RecordRow) => Math.max(0, toNumber(record.data[key]) ?? 0);
  const shown = [...records].sort(byRecency).slice(0, MAX_CRATES);
  const largest = Math.max(1, ...shown.map(qty));
  return {
    kind: 'shelf',
    crates: shown.map((record) => ({
      id: record.id,
      title: record.title,
      qty: qty(record),
      fill: qty(record) / largest
    })),
    total: records.reduce((sum, record) => sum + qty(record), 0),
    hidden: records.length - shown.length
  };
}

export function buildRail(module: Module, records: RecordRow[]): RailFixture {
  const options = statusField(module)?.options ?? [];
  const statuses = options.length
    ? options.slice(0, MAX_LANES)
    : [...new Set(records.map((record) => record.status).filter(Boolean))].slice(0, MAX_LANES);
  const lanes = statuses.map((status) => ({ status, count: 0 }));
  const parcels: Parcel[] = [];
  for (const record of [...records].sort(byRecency)) {
    const lane = statuses.indexOf(record.status);
    if (lane < 0) {
      continue;
    }
    lanes[lane].count += 1;
    if (lanes[lane].count <= PARCELS_PER_LANE) {
      parcels.push({ id: record.id, title: record.title, lane });
    }
  }
  return { kind: 'rail', lanes, parcels, hidden: records.length - parcels.length };
}

export function buildBoard(_module: Module, records: RecordRow[]): BoardFixture {
  const notes = [...records].sort(byRecency).slice(0, MAX_NOTES);
  return {
    kind: 'board',
    notes: notes.map((record) => ({ id: record.id, title: record.title, status: record.status })),
    hidden: records.length - notes.length
  };
}

export function buildFixture(module: Module, records: RecordRow[]): Fixture {
  switch (fixtureKind(module)) {
    case 'shelf':
      return buildShelf(module, records);
    case 'rail':
      return buildRail(module, records);
    default:
      return buildBoard(module, records);
  }
}
