import { formatNumber } from '../../lib/format';
import type { BoardFixture, Fixture, RailFixture, ShelfFixture } from './fixtures';
import { BELL, COUNTER, PHONE, STATION, slotAt } from './layout';
import type { ShopModel } from './shop';

export interface ShopLabel {
  /** What selecting the label opens: a station key, `phone` or `bell`. */
  key: string;
  title: string;
  detail: string;
  /** Where the label sits in the room. */
  point: [number, number, number];
}

/** A label seen on the page: its bottom centre in canvas pixels and the space it takes. */
export interface LabelBox {
  x: number;
  y: number;
  width: number;
  height: number;
}

const SPREAD = 8;

function overlaps(a: LabelBox, b: LabelBox): boolean {
  return (
    Math.abs(a.x - b.x) < (a.width + b.width) / 2 && Math.abs(a.y - b.y) < (a.height + b.height) / 2
  );
}

/**
 * Lifts labels that would sit on top of each other, so that a small canvas still shows all of them.
 * Labels keep their x and only ever move up.
 */
export function spreadLabels(boxes: readonly LabelBox[], height: number): LabelBox[] {
  const placed: LabelBox[] = [];
  const result = boxes.map((box) => ({ ...box }));
  const order = boxes.map((_, index) => index).sort((a, b) => boxes[a].y - boxes[b].y);
  for (const index of order) {
    const box = { ...boxes[index] };
    for (let tries = 0; tries < 12; tries += 1) {
      const clash = placed.find((other) => overlaps(box, other));
      if (!clash) {
        break;
      }
      box.y = clash.y - (box.height + clash.height) / 2 - SPREAD;
    }
    box.y = Math.min(height - 4, Math.max(box.height + 4, box.y));
    result[index] = box;
    placed.push(box);
  }
  return result;
}

const GAP = ' · ';

function hidden(count: number): string {
  return count > 0 ? `${GAP}${formatNumber(count)} more` : '';
}

function shelfDetail(fixture: ShelfFixture): string {
  return `Total ${formatNumber(fixture.total)}${GAP}${fixture.crates.length} crates${hidden(fixture.hidden)}`;
}

function railDetail(fixture: RailFixture): string {
  const filled = fixture.lanes.filter((lane) => lane.count > 0);
  const counts = filled.length > 0 ? filled.map((lane) => `${lane.status} ${lane.count}`).join(GAP) : 'No parcels';
  return counts + hidden(fixture.hidden);
}

function boardDetail(fixture: BoardFixture): string {
  const count = fixture.notes.length;
  return `${count} ${count === 1 ? 'note' : 'notes'}${hidden(fixture.hidden)}`;
}

function detail(fixture: Fixture): string {
  switch (fixture.kind) {
    case 'shelf':
      return shelfDetail(fixture);
    case 'rail':
      return railDetail(fixture);
    default:
      return boardDetail(fixture);
  }
}

/** One label per thing that can be opened from the shop: every station, the phone and the bell. */
export function shopLabels(model: ShopModel): ShopLabel[] {
  const labels: ShopLabel[] = model.stations.map((station) => {
    const slot = slotAt(station.slot);
    return {
      key: station.key,
      title: station.title,
      detail: detail(station.fixture),
      point: [slot.x, STATION.height + 0.16, slot.z]
    };
  });
  const phone = model.phone;
  labels.push({
    key: 'phone',
    title: 'WhatsApp',
    detail: phone.attached ? `${phone.number ?? ''}${GAP}${phone.conversations} chats` : 'No number attached',
    point: [PHONE.x, COUNTER.height + 0.6, PHONE.z]
  });
  labels.push({
    key: 'bell',
    title: 'Approvals',
    detail: model.bell.pending > 0 ? `${model.bell.pending} waiting` : 'Nothing waiting',
    point: [BELL.x, COUNTER.height + 0.6, BELL.z]
  });
  return labels;
}
