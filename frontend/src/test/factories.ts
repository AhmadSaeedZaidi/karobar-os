import type { EventRow, Module, ModuleConfig, ModuleField, RecordRow } from '../api/types';

export function makeField(key: string, type: ModuleField['type'], extra: Partial<ModuleField> = {}): ModuleField {
  return { key, label: key, type, required: false, show: true, options: [], ...extra };
}

export function makeModule(
  key: string,
  fields: ModuleField[],
  config: Partial<ModuleConfig> = {},
  position = 0
): Module {
  return {
    key,
    title: key,
    kind: 'table',
    fields,
    config: { primary_field: null, status_field: 'status', demo_data: true, ...config },
    position
  };
}

/** The Kiriana template's inventory module. */
export function inventoryModule(position = 0): Module {
  return makeModule(
    'inventory',
    [
      makeField('sku', 'text', { required: true }),
      makeField('name', 'text', { required: true }),
      makeField('qty', 'number', { label: 'In stock', required: true }),
      makeField('unit', 'text'),
      makeField('price', 'money'),
      makeField('reorder_level', 'number', { label: 'Reorder at', show: false }),
      makeField('status', 'select', { options: ['in_stock', 'low', 'out_of_stock'] })
    ],
    { primary_field: 'name' },
    position
  );
}

/** The Kiriana template's orders module. */
export function ordersModule(position = 1): Module {
  return makeModule(
    'orders',
    [
      makeField('order_no', 'text'),
      makeField('customer_name', 'text'),
      makeField('items', 'items'),
      makeField('total', 'money'),
      makeField('status', 'select', {
        options: ['new', 'pending_approval', 'confirmed', 'packed', 'delivered', 'cancelled']
      }),
      makeField('placed_at', 'date'),
      makeField('note', 'note')
    ],
    { primary_field: 'customer_name' },
    position
  );
}

/** The Kiriana template's receipts module, which has no status field. */
export function receiptsModule(position = 2): Module {
  return makeModule(
    'receipts',
    [
      makeField('receipt_no', 'text'),
      makeField('order_no', 'text'),
      makeField('amount', 'money'),
      makeField('method', 'select', { options: ['cash', 'card', 'easypaisa'] }),
      makeField('issued_at', 'date')
    ],
    { primary_field: 'receipt_no' },
    position
  );
}

export function makeRecord(
  id: string,
  moduleKey: string,
  data: Record<string, unknown>,
  status = '',
  updatedAt?: string
): RecordRow {
  return {
    id,
    module_key: moduleKey,
    title: typeof data.name === 'string' ? data.name : typeof data.title === 'string' ? data.title : id,
    status,
    data,
    created_at: updatedAt,
    updated_at: updatedAt
  };
}

export function makeEvent(
  kind: string,
  payload: Record<string, unknown> | null = null,
  overrides: Partial<EventRow> = {}
): EventRow {
  return {
    id: 1,
    kind,
    actor: 'agent',
    title: kind,
    detail: '',
    payload,
    created_at: '2026-12-12T00:00:00Z',
    ...overrides
  };
}
