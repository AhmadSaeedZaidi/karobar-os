import type {
  ApprovalRow,
  AttachResult,
  Business,
  Channel,
  ConversationRow,
  DashboardState,
  DecideResponse,
  EventRow,
  MessageRow,
  Module,
  ModuleConfig,
  ModuleField,
  ProvisionResult,
  RecordRow,
  RecordsResponse,
  MessagesResponse,
  Session,
  SimulatorResult,
  Stats,
  Template,
  WhatsappOptions,
  User
} from './types';

const BASE: string = import.meta.env.VITE_API_BASE_URL ?? '/api/v1';

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

type UnauthorizedHandler = () => void;

let unauthorizedHandler: UnauthorizedHandler | null = null;

export function setUnauthorizedHandler(handler: UnauthorizedHandler): void {
  unauthorizedHandler = handler;
}

interface RequestOptions {
  method?: string;
  body?: unknown;
  form?: FormData;
}

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const headers: Record<string, string> = { Accept: 'application/json' };
  let body: BodyInit | undefined;

  if (options.form) {
    body = options.form;
  } else if (options.body !== undefined) {
    headers['Content-Type'] = 'application/json';
    body = JSON.stringify(options.body);
  }

  let response: Response;

  try {
    response = await fetch(BASE + path, {
      method: options.method ?? 'GET',
      headers,
      body,
      credentials: 'include'
    });
  } catch {
    throw new ApiError(0, 'Cannot reach the server. Check that the backend is running.');
  }

  if (response.status === 401) {
    const raw = await response.text();
    let parsed: unknown = null;
    if (raw) {
      try {
        parsed = JSON.parse(raw);
      } catch {
        parsed = raw;
      }
    }
    const isSignIn = path.startsWith('/auth/login') || path.startsWith('/auth/signup');
    if (unauthorizedHandler && !isSignIn) {
      unauthorizedHandler();
    }
    const hasDetail =
      typeof parsed === 'object' && parsed !== null && (parsed as { detail?: unknown }).detail !== undefined;
    throw new ApiError(
      401,
      hasDetail ? detailMessage(parsed, 401) : 'Your session has expired. Sign in again.'
    );
  }

  if (response.status === 204) {
    return undefined as unknown as T;
  }

  const raw = await response.text();
  let parsed: unknown = null;

  if (raw) {
    try {
      parsed = JSON.parse(raw);
    } catch {
      parsed = raw;
    }
  }

  if (!response.ok) {
    throw new ApiError(response.status, detailMessage(parsed, response.status));
  }

  return parsed as T;
}

function detailMessage(parsed: unknown, status: number): string {
  if (typeof parsed === 'object' && parsed !== null) {
    const detail = (parsed as { detail?: unknown }).detail;
    if (typeof detail === 'string' && detail) {
      return detail;
    }
    if (Array.isArray(detail)) {
      const first = detail[0] as { msg?: unknown } | undefined;
      if (first && typeof first.msg === 'string') {
        return first.msg;
      }
    }
  }
  if (status === 403) {
    return 'You do not have access to this resource.';
  }
  if (status === 404) {
    return 'That resource could not be found.';
  }
  return 'Request failed with status ' + status + '.';
}

function asRecord(value: unknown): Record<string, unknown> {
  return typeof value === 'object' && value !== null ? (value as Record<string, unknown>) : {};
}

function asString(value: unknown): string {
  return typeof value === 'string' ? value : '';
}

/** Ids arrive as numbers from the API and as strings from the fixtures, so accept both. */
function asId(value: unknown): string {
  if (typeof value === 'string') {
    return value;
  }
  if (typeof value === 'number' && Number.isFinite(value)) {
    return String(value);
  }
  return '';
}

function asStringOrNull(value: unknown): string | null {
  return typeof value === 'string' ? value : null;
}

function normalizeFields(raw: unknown): ModuleField[] {
  if (!Array.isArray(raw)) {
    return [];
  }
  return raw.map((entry) => {
    const item = asRecord(entry);
    const options = Array.isArray(item.options)
      ? item.options.map((option) => (typeof option === 'string' ? option : asString(asRecord(option).value)))
      : [];
    return {
      key: asString(item.key),
      label: asString(item.label) || asString(item.key),
      type: (asString(item.type) || 'text') as ModuleField['type'],
      required: item.required === true,
      show: item.show !== false,
      options
    };
  });
}

function normalizeConfig(raw: unknown): ModuleConfig {
  const item = asRecord(raw);
  return {
    primary_field: asStringOrNull(item.primary_field),
    status_field: asStringOrNull(item.status_field),
    demo_data: item.demo_data === true,
    ...item
  };
}

export function normalizeModule(raw: unknown): Module {
  const item = asRecord(raw);
  const fieldsRaw = item.fields ?? item.fields_json;
  const configRaw = item.config ?? item.config_json;
  return {
    id: asStringOrNull(item.id) ?? undefined,
    key: asString(item.key),
    title: asString(item.title) || asString(item.key),
    kind: asString(item.kind) === 'board' ? 'board' : 'table',
    fields: normalizeFields(fieldsRaw),
    config: normalizeConfig(configRaw),
    position: typeof item.position === 'number' ? item.position : 0
  };
}

function normalizeRecord(raw: unknown): RecordRow {
  const item = asRecord(raw);
  const data = asRecord(item.data ?? item.data_json);
  return {
    id: asId(item.id),
    module_key: asString(item.module_key),
    title: asString(item.title),
    status: asString(item.status),
    data,
    created_at: asStringOrNull(item.created_at) ?? undefined,
    updated_at: asStringOrNull(item.updated_at) ?? undefined
  };
}

function normalizeEvent(raw: unknown): EventRow {
  const item = asRecord(raw);
  const actor = asString(item.actor);
  return {
    id: typeof item.id === 'number' ? item.id : 0,
    kind: asString(item.kind),
    actor: (['agent', 'customer', 'owner', 'system'].includes(actor) ? actor : 'system') as EventRow['actor'],
    title: asString(item.title),
    detail: asString(item.detail),
    payload: item.payload === undefined || item.payload === null ? null : asRecord(item.payload),
    created_at: asString(item.created_at)
  };
}

function normalizeApproval(raw: unknown): ApprovalRow {
  const item = asRecord(raw);
  const status = asString(item.status);
  return {
    id: asId(item.id),
    kind: asString(item.kind),
    title: asString(item.title),
    summary: asString(item.summary),
    payload: item.payload === undefined || item.payload === null ? null : asRecord(item.payload),
    status: (['pending', 'executing', 'approved', 'rejected', 'failed'].includes(status)
      ? status
      : 'pending') as ApprovalRow['status'],
    decision_note: asStringOrNull(item.decision_note),
    result: item.result === undefined || item.result === null ? null : asRecord(item.result),
    decided_at: asStringOrNull(item.decided_at),
    created_at: asString(item.created_at)
  };
}

function normalizeConversation(raw: unknown): ConversationRow {
  const item = asRecord(raw);
  const contact = asRecord(item.contact);
  return {
    id: asId(item.id),
    contact_id: asId(item.contact_id),
    contact_name:
      asString(item.contact_name) ||
      asString(item.display_name) ||
      asString(contact.display_name) ||
      asString(contact.name) ||
      'Unknown contact',
    status: asString(item.status),
    last_message_at: asStringOrNull(item.last_message_at),
    last_message: asString(item.last_message) || asString(item.last_message_body)
  };
}

function normalizeMessage(raw: unknown): MessageRow {
  const item = asRecord(raw);
  const mediaRaw = asRecord(item.media ?? item.media_asset);
  const mediaId = asId(item.media_asset_id) || asId(mediaRaw.id);
  const hasMedia = Boolean(mediaId);
  const direction = asString(item.direction);
  return {
    id: asId(item.id),
    conversation_id: asId(item.conversation_id),
    direction: direction === 'outbound' ? 'outbound' : 'inbound',
    body: asString(item.body),
    message_type: asString(item.message_type) || 'text',
    media_asset_id: mediaId || null,
    media: hasMedia
      ? {
          id: mediaId,
          mime_type: asString(mediaRaw.mime_type) || 'image/jpeg',
          extracted_text: asString(mediaRaw.extracted_text),
          structured: mediaRaw.structured_json === undefined || mediaRaw.structured_json === null
            ? null
            : asRecord(mediaRaw.structured_json)
        }
      : null,
    created_at: asString(item.created_at)
  };
}

export function mediaUrl(mediaId: string): string {
  return BASE + '/media/' + mediaId;
}

export async function signup(payload: {
  email: string;
  password: string;
  full_name: string;
  business_name: string;
}): Promise<{ user: User; business: Business }> {
  return request<{ user: User; business: Business }>('/auth/signup', {
    method: 'POST',
    body: payload
  });
}

export async function login(payload: { email: string; password: string }): Promise<{
  user: User;
  business: Business;
}> {
  return request<{ user: User; business: Business }>('/auth/login', {
    method: 'POST',
    body: payload
  });
}

export async function logout(): Promise<void> {
  await request<void>('/auth/logout', { method: 'POST' });
}

export async function fetchSession(): Promise<Session> {
  const raw = await request<{
    user: User;
    business: Business;
    channel: Channel | null;
  }>('/auth/me');
  return {
    user: raw.user,
    business: raw.business,
    channel: raw.channel ?? null
  };
}

export async function fetchWhatsappOptions(): Promise<WhatsappOptions> {
  const raw = await request<{ mode: string; options: Array<Record<string, unknown>> }>(
    '/onboarding/whatsapp/options'
  );
  return {
    mode: asString(raw.mode),
    options: (raw.options ?? []).map((entry) => ({
      phone_number: asString(entry.phone_number),
      phone_number_id: asString(entry.phone_number_id),
      label: asString(entry.label) || asString(entry.phone_number)
    }))
  };
}

export async function attachWhatsapp(payload: {
  phone_number: string;
  phone_number_id: string;
  access_token?: string;
  waba_id?: string;
}): Promise<AttachResult> {
  const raw = await request<{ channel: Record<string, unknown>; webhook: Record<string, unknown> }>(
    '/onboarding/whatsapp',
    { method: 'POST', body: payload }
  );
  const channel = asRecord(raw.channel);
  const webhook = asRecord(raw.webhook);
  return {
    channel: {
      id: asString(channel.id),
      phone_number: asString(channel.phone_number),
      phone_number_id: asString(channel.phone_number_id),
      waba_id: asStringOrNull(channel.waba_id),
      verify_token: asString(channel.verify_token),
      status: asString(channel.status)
    },
    webhook: {
      url: asString(webhook.url),
      verify_token: asString(webhook.verify_token)
    }
  };
}

export async function fetchTemplates(): Promise<Template[]> {
  const raw = await request<Array<Record<string, unknown>>>('/templates');
  return raw.map((entry) => {
    const item = asRecord(entry);
    const modules = Array.isArray(item.modules) ? item.modules : [];
    return {
      key: asString(item.key),
      name: asString(item.name),
      tagline: asString(item.tagline),
      description: asString(item.description),
      tracks: Array.isArray(item.tracks) ? item.tracks.map((track) => asString(track)) : [],
      modules: modules.map((moduleEntry) => {
        const moduleItem = asRecord(moduleEntry);
        const configRaw = moduleItem.config ?? moduleItem.config_json;
        const config = normalizeConfig(configRaw);
        const records = Array.isArray(moduleItem.records) ? moduleItem.records : [];
        return {
          key: asString(moduleItem.key),
          title: asString(moduleItem.title) || asString(moduleItem.key),
          kind: asString(moduleItem.kind) === 'board' ? 'board' : 'table',
          fields: normalizeFields(moduleItem.fields ?? moduleItem.fields_json),
          config,
          records: records.map((recordEntry) => {
            const recordItem = asRecord(recordEntry);
            return {
              title: asString(recordItem.title),
              status: asString(recordItem.status),
              data: asRecord(recordItem.data ?? recordItem.data_json)
            };
          })
        };
      }),
      tools: Array.isArray(item.tools) ? item.tools.map((tool) => asString(tool)) : [],
      sample_messages: Array.isArray(item.sample_messages)
        ? item.sample_messages.map((message) => asString(message))
        : []
    };
  });
}

export async function chooseTemplate(templateKey: string): Promise<ProvisionResult> {
  const raw = await request<{ business: Business; modules: unknown[]; agent: Record<string, unknown> }>(
    '/onboarding/template',
    { method: 'POST', body: { template_key: templateKey } }
  );
  const agent = asRecord(raw.agent);
  const tools = Array.isArray(agent.tools) ? agent.tools.map((tool) => asString(tool)) : [];
  return {
    business: raw.business,
    modules: (raw.modules ?? []).map(normalizeModule),
    agent: {
      model: asString(agent.model),
      tools
    }
  };
}

export async function fetchDashboardState(since: number): Promise<DashboardState> {
  const raw = await request<Record<string, unknown>>('/dashboard/state?since=' + since);
  const statsRaw = asRecord(raw.stats);
  const simulatorRaw = raw.simulator_enabled ?? statsRaw.simulator_enabled ?? raw.simulator;
  return {
    business: asRecord(raw.business) as unknown as Business,
    channel: raw.channel === undefined || raw.channel === null ? null : (asRecord(raw.channel) as unknown as Channel),
    modules: Array.isArray(raw.modules) ? raw.modules.map(normalizeModule) : [],
    stats: statsRaw as Stats,
    events: Array.isArray(raw.events) ? raw.events.map(normalizeEvent) : [],
    approvals: Array.isArray(raw.approvals) ? raw.approvals.map(normalizeApproval) : [],
    conversations: Array.isArray(raw.conversations) ? raw.conversations.map(normalizeConversation) : [],
    cursor: typeof raw.cursor === 'number' ? raw.cursor : 0,
    simulator_enabled: simulatorRaw === true || simulatorRaw === 'true'
  };
}

export async function fetchRecords(params: {
  module: string;
  status?: string;
  search?: string;
  limit?: number;
}): Promise<RecordRow[]> {
  const query = new URLSearchParams();
  query.set('module', params.module);
  if (params.status) {
    query.set('status', params.status);
  }
  if (params.search) {
    query.set('search', params.search);
  }
  if (params.limit) {
    query.set('limit', String(params.limit));
  }
  const raw = await request<RecordsResponse>('/records?' + query.toString());
  return (raw.records ?? []).map(normalizeRecord);
}

export async function createRecord(payload: {
  module_key: string;
  title?: string;
  status?: string;
  data: Record<string, unknown>;
}): Promise<RecordRow> {
  const raw = await request<{ record: Record<string, unknown> }>('/records', {
    method: 'POST',
    body: payload
  });
  return normalizeRecord(raw.record);
}

export async function updateRecord(
  recordId: string,
  payload: { title?: string; status?: string; data: Record<string, unknown> }
): Promise<RecordRow> {
  const raw = await request<{ record: Record<string, unknown> }>('/records/' + recordId, {
    method: 'PATCH',
    body: payload
  });
  return normalizeRecord(raw.record);
}

export async function fetchMessages(conversationId: string, limit = 50): Promise<MessageRow[]> {
  const raw = await request<MessagesResponse>(
    '/conversations/' + conversationId + '/messages?limit=' + limit
  );
  return (raw.messages ?? []).map(normalizeMessage);
}

export async function decideApproval(
  approvalId: string,
  decision: 'approve' | 'reject',
  note?: string
): Promise<DecideResponse> {
  const raw = await request<{ approval: Record<string, unknown>; result: unknown }>(
    '/approvals/' + approvalId + '/decide',
    { method: 'POST', body: { decision, note } }
  );
  return {
    approval: normalizeApproval(raw.approval),
    result: raw.result === undefined || raw.result === null ? null : asRecord(raw.result)
  };
}

export async function sendSimulatorMessage(payload: {
  from_name: string;
  from_phone: string;
  text: string;
}): Promise<SimulatorResult> {
  const raw = await request<{ message: Record<string, unknown>; events: unknown[] }>('/simulator/message', {
    method: 'POST',
    body: payload
  });
  return {
    message: normalizeMessage(raw.message),
    events: (raw.events ?? []).map(normalizeEvent)
  };
}

export async function sendSimulatorMedia(payload: {
  file: File;
  from_name: string;
  from_phone: string;
  caption?: string;
}): Promise<SimulatorResult> {
  const form = new FormData();
  form.append('file', payload.file);
  form.append('from_name', payload.from_name);
  form.append('from_phone', payload.from_phone);
  if (payload.caption) {
    form.append('caption', payload.caption);
  }
  const raw = await request<{ message: Record<string, unknown>; events: unknown[] }>('/simulator/media', {
    method: 'POST',
    form
  });
  return {
    message: normalizeMessage(raw.message),
    events: (raw.events ?? []).map(normalizeEvent)
  };
}
