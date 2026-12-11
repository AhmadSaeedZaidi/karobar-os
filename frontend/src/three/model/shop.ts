import type { Module, RecordRow } from '../../api/types';
import { buildFixture, type Fixture } from './fixtures';
import { MAX_STATIONS } from './layout';

export interface Station {
  key: string;
  title: string;
  slot: number;
  fixture: Fixture;
}

export interface ShopInput {
  modules: Module[];
  records: Record<string, RecordRow[]>;
  channel: { phone_number: string; status: string } | null;
  conversations: number;
  pendingApprovals: number;
}

/** Everything the shop scene draws, as plain data. */
export interface ShopModel {
  stations: Station[];
  /** Modules beyond the five that fit in the room. */
  extras: { key: string; title: string }[];
  phone: { attached: boolean; number: string | null; conversations: number };
  bell: { pending: number };
}

export function buildShopModel(input: ShopInput): ShopModel {
  const ordered = [...input.modules].sort((a, b) => a.position - b.position);
  const stationed = ordered.slice(0, MAX_STATIONS);
  return {
    stations: stationed.map((module, slot) => ({
      key: module.key,
      title: module.title,
      slot,
      fixture: buildFixture(module, input.records[module.key] ?? [])
    })),
    extras: ordered.slice(MAX_STATIONS).map(({ key, title }) => ({ key, title })),
    phone: {
      attached: input.channel !== null,
      number: input.channel?.phone_number ?? null,
      conversations: input.conversations
    },
    bell: { pending: input.pendingApprovals }
  };
}

function recordIds(fixture: Fixture): string[] {
  switch (fixture.kind) {
    case 'shelf':
      return fixture.crates.map((crate) => crate.id);
    case 'rail':
      return fixture.parcels.map((parcel) => parcel.id);
    default:
      return fixture.notes.map((note) => note.id);
  }
}

/** Maps each record shown in the shop to the module it belongs to. */
export function recordIndex(model: ShopModel): Map<string, string> {
  const index = new Map<string, string>();
  for (const station of model.stations) {
    for (const id of recordIds(station.fixture)) {
      index.set(id, station.key);
    }
  }
  return index;
}
