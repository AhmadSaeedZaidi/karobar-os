import type { ModuleField } from '../api/types';

export function formatMoney(value: unknown): string {
  const number = toNumber(value);
  if (number === null) {
    return value === null || value === undefined || value === '' ? '—' : String(value);
  }
  return 'Rs ' + number.toLocaleString('en-PK', { maximumFractionDigits: 2 });
}

export function formatNumber(value: unknown): string {
  const number = toNumber(value);
  if (number === null) {
    return value === null || value === undefined || value === '' ? '—' : String(value);
  }
  return number.toLocaleString('en-PK');
}

export function formatDate(value: unknown): string {
  if (typeof value !== 'string' || !value) {
    return '—';
  }
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) {
    return value;
  }
  return parsed.toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric' });
}

export function formatDateTime(value: unknown): string {
  if (typeof value !== 'string' || !value) {
    return '—';
  }
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) {
    return value;
  }
  return parsed.toLocaleString('en-GB', {
    day: '2-digit',
    month: 'short',
    hour: '2-digit',
    minute: '2-digit'
  });
}

export function formatPhone(value: unknown): string {
  if (typeof value === 'number') {
    return String(value);
  }
  if (typeof value !== 'string' || !value) {
    return '—';
  }
  return value;
}

export function formatItems(value: unknown): string {
  if (!Array.isArray(value) || value.length === 0) {
    return '—';
  }
  return value
    .map((entry) => {
      const item = (typeof entry === 'object' && entry !== null ? entry : {}) as Record<string, unknown>;
      const name = typeof item.name === 'string' ? item.name : '';
      const qty = typeof item.qty === 'number' ? item.qty : null;
      const unit = typeof item.unit === 'string' ? item.unit : '';
      const price = typeof item.price === 'number' ? item.price : null;
      const head = name || 'Item';
      const tail = [
        qty === null ? null : qty + (unit ? ' ' + unit : ''),
        price === null ? null : formatMoney(price)
      ]
        .filter((part) => part !== null)
        .join(' · ');
      return tail ? head + ' — ' + tail : head;
    })
    .join('; ');
}

export function toNumber(value: unknown): number | null {
  if (typeof value === 'number') {
    return Number.isFinite(value) ? value : null;
  }
  if (typeof value === 'string' && value.trim() !== '') {
    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : null;
  }
  return null;
}

export function formatFieldValue(field: ModuleField, value: unknown): string {
  switch (field.type) {
    case 'money':
      return formatMoney(value);
    case 'number':
      return formatNumber(value);
    case 'date':
      return formatDate(value);
    case 'phone':
      return formatPhone(value);
    case 'items':
      return formatItems(value);
    case 'select': {
      if (typeof value !== 'string' || !value) {
        return '—';
      }
      return value;
    }
    case 'note':
      return typeof value === 'string' && value ? value : '—';
    default:
      if (value === null || value === undefined || value === '') {
        return '—';
      }
      if (typeof value === 'boolean') {
        return value ? 'Yes' : 'No';
      }
      return String(value);
    }
}

export function statusFieldKey(module: { config: { status_field: string | null } }): string {
  return module.config.status_field || 'status';
}

export function primaryFieldKey(module: { config: { primary_field: string | null } }): string {
  return module.config.primary_field || 'title';
}

export function relativeTime(value: string | null): string {
  if (!value) {
    return 'never';
  }
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) {
    return value;
  }
  const seconds = Math.round((Date.now() - parsed.getTime()) / 1000);
  if (seconds < 10) {
    return 'just now';
  }
  if (seconds < 60) {
    return seconds + 's ago';
  }
  const minutes = Math.round(seconds / 60);
  if (minutes < 60) {
    return minutes + 'm ago';
  }
  const hours = Math.round(minutes / 60);
  if (hours < 24) {
    return hours + 'h ago';
  }
  return Math.round(hours / 24) + 'd ago';
}
