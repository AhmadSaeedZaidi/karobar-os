import type { EventRow } from '../../api/types';

export type Cue =
  | { kind: 'inbound'; text: string }
  | { kind: 'visit'; target: string }
  | { kind: 'ring' }
  | { kind: 'reply'; delivered: boolean }
  | { kind: 'alert' };

export interface CueContext {
  /** Keys of the modules that have a station in the shop. */
  stations: ReadonlySet<string>;
  /** The module a record belongs to, or null when it is not known. */
  moduleOfRecord: (recordId: string) => string | null;
}

const TOOL_TARGETS: Record<string, string> = {
  request_approval: 'bell',
  send_whatsapp: 'phone',
  handover_to_human: 'phone'
};

function stationOf(payload: Record<string, unknown>, ctx: CueContext): string | null {
  for (const source of [payload, payload.arguments, payload.result]) {
    if (!source || typeof source !== 'object') {
      continue;
    }
    const fields = source as Record<string, unknown>;
    for (const key of ['module', 'module_key']) {
      const value = fields[key];
      if (typeof value === 'string' && ctx.stations.has(value)) {
        return value;
      }
    }
    const recordId = fields.record_id;
    if (typeof recordId === 'string') {
      const module = ctx.moduleOfRecord(recordId);
      if (module && ctx.stations.has(module)) {
        return module;
      }
    }
  }
  return null;
}

function visit(target: string | null): Cue | null {
  return target ? { kind: 'visit', target } : null;
}

/** The scene animation an event triggers, or null when it triggers none. */
export function cueForEvent(event: EventRow, ctx: CueContext): Cue | null {
  const payload = event.payload ?? {};
  switch (event.kind) {
    case 'message.inbound':
    case 'ocr.extracted':
      return { kind: 'inbound', text: event.title };
    case 'agent.inbound':
      return { kind: 'visit', target: 'phone' };
    case 'agent.reply':
      return { kind: 'reply', delivered: payload.delivered !== false };
    case 'agent.approval_requested':
      return { kind: 'ring' };
    case 'approval.decided':
    case 'approval.executed':
      return { kind: 'visit', target: 'bell' };
    case 'agent.fallback':
    case 'agent.error':
      return { kind: 'alert' };
    case 'agent.tool_call':
    case 'agent.tool_result': {
      const tool = payload.tool;
      if (typeof tool === 'string' && TOOL_TARGETS[tool]) {
        return { kind: 'visit', target: TOOL_TARGETS[tool] };
      }
      return visit(stationOf(payload, ctx));
    }
    case 'agent.record_created':
    case 'agent.record_updated':
    case 'agent.stock_adjusted':
    case 'agent.order_created':
    case 'record.created':
    case 'record.updated':
      return visit(stationOf(payload, ctx));
    default:
      return null;
  }
}
