import { describe, expect, it } from 'vitest';
import { makeEvent } from '../../test/factories';
import { cueForEvent } from './cues';

const context = {
  stations: new Set(['inventory', 'orders']),
  moduleOfRecord: (id: string) => ({ 'rec-1': 'orders', 'rec-9': 'suppliers' })[id] ?? null
};

describe('cueForEvent', () => {
  it('shows a message arriving on the phone', () => {
    expect(cueForEvent(makeEvent('message.inbound', { message_id: 'm1' }, { title: 'New message' }), context)).toEqual({
      kind: 'inbound',
      text: 'New message'
    });
  });

  it('shows a photo being read on the phone', () => {
    expect(cueForEvent(makeEvent('ocr.extracted', { line_count: 3 }, { title: 'Read 3 line items' }), context)).toEqual({
      kind: 'inbound',
      text: 'Read 3 line items'
    });
  });

  it('sends the lantern to the phone when the agent starts', () => {
    expect(cueForEvent(makeEvent('agent.inbound', { message_id: 'm1' }), context)).toEqual({
      kind: 'visit',
      target: 'phone'
    });
  });

  it('sends the lantern to the module a tool call names', () => {
    const event = makeEvent('agent.tool_call', { tool: 'list_records', arguments: { module: 'inventory' } });
    expect(cueForEvent(event, context)).toEqual({ kind: 'visit', target: 'inventory' });
  });

  it('sends the lantern to the module a tool call names at the top level', () => {
    const event = makeEvent('agent.tool_call', { tool: 'list_records', module: 'orders' });
    expect(cueForEvent(event, context)).toEqual({ kind: 'visit', target: 'orders' });
  });

  it('sends the lantern to the module of the record a tool call touches', () => {
    const event = makeEvent('agent.tool_call', { tool: 'get_record', arguments: { record_id: 'rec-1' } });
    expect(cueForEvent(event, context)).toEqual({ kind: 'visit', target: 'orders' });
  });

  it('sends the lantern to the bell for an approval request', () => {
    const event = makeEvent('agent.tool_call', { tool: 'request_approval', arguments: { kind: 'stock_adjustment' } });
    expect(cueForEvent(event, context)).toEqual({ kind: 'visit', target: 'bell' });
  });

  it('sends the lantern to the phone for a handover', () => {
    const event = makeEvent('agent.tool_call', { tool: 'handover_to_human', arguments: {} });
    expect(cueForEvent(event, context)).toEqual({ kind: 'visit', target: 'phone' });
  });

  it('ignores a tool call that touches no station', () => {
    const event = makeEvent('agent.tool_call', { tool: 'get_record', arguments: { record_id: 'rec-9' } });
    expect(cueForEvent(event, context)).toBeNull();
    const unknown = makeEvent('agent.tool_call', { tool: 'list_records', arguments: { module: 'nope' } });
    expect(cueForEvent(unknown, context)).toBeNull();
  });

  it('follows a stock adjustment to the module of its record', () => {
    const event = makeEvent('agent.stock_adjusted', { record_id: 'rec-1', sku: 'SKU-1', delta: -2, qty: 22 });
    expect(cueForEvent(event, context)).toEqual({ kind: 'visit', target: 'orders' });
  });

  it('does not move for a stock adjustment on an unknown record', () => {
    const event = makeEvent('agent.stock_adjusted', { record_id: 'rec-404', delta: -2, qty: 22 });
    expect(cueForEvent(event, context)).toBeNull();
  });

  it('follows a record the owner creates', () => {
    expect(cueForEvent(makeEvent('record.created', { record_id: 'r', module_key: 'inventory' }), context)).toEqual({
      kind: 'visit',
      target: 'inventory'
    });
  });

  it('rings the bell for a pending approval', () => {
    expect(cueForEvent(makeEvent('agent.approval_requested', { approval_id: 'a1', kind: 'stock_adjustment' }), context)).toEqual({
      kind: 'ring'
    });
  });

  it('sends the lantern to the bell when an approval is decided', () => {
    expect(cueForEvent(makeEvent('approval.decided', { approval_id: 'a1', decision: 'approved' }), context)).toEqual({
      kind: 'visit',
      target: 'bell'
    });
    expect(cueForEvent(makeEvent('approval.executed', { approval_id: 'a1' }), context)).toEqual({
      kind: 'visit',
      target: 'bell'
    });
  });

  it('shows the reply leaving the phone', () => {
    expect(cueForEvent(makeEvent('agent.reply', { delivered: true, mode: 'text' }), context)).toEqual({
      kind: 'reply',
      delivered: true
    });
    expect(cueForEvent(makeEvent('agent.reply', { delivered: false }), context)).toEqual({
      kind: 'reply',
      delivered: false
    });
  });

  it('flickers the lantern on a fallback or an error', () => {
    expect(cueForEvent(makeEvent('agent.fallback', { stage: 'round_cap' }), context)).toEqual({ kind: 'alert' });
    expect(cueForEvent(makeEvent('agent.error', { stage: 'delivery' }), context)).toEqual({ kind: 'alert' });
  });

  it('ignores an event it does not know', () => {
    expect(cueForEvent(makeEvent('something.else'), context)).toBeNull();
    expect(cueForEvent(makeEvent('agent.tool_result', { tool: 'list_records', result: { count: 3 } }), context)).toBeNull();
  });
});
