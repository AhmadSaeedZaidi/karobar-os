export type FieldType = 'text' | 'number' | 'money' | 'date' | 'select' | 'phone' | 'items' | 'note';

export interface ModuleField {
  key: string;
  label: string;
  type: FieldType;
  required: boolean;
  show: boolean;
  options: string[];
}

export interface ModuleConfig {
  primary_field: string | null;
  status_field: string | null;
  demo_data: boolean;
  [key: string]: unknown;
}

export interface Module {
  id?: string;
  key: string;
  title: string;
  kind: 'table' | 'board';
  fields: ModuleField[];
  config: ModuleConfig;
  position: number;
}

export interface RecordRow {
  id: string;
  module_key: string;
  title: string;
  status: string;
  data: Record<string, unknown>;
  created_at?: string;
  updated_at?: string;
}

export interface EventRow {
  id: number;
  kind: string;
  actor: 'agent' | 'customer' | 'owner' | 'system';
  title: string;
  detail: string;
  payload: Record<string, unknown> | null;
  created_at: string;
}

export interface ApprovalRow {
  id: string;
  kind: string;
  title: string;
  summary: string;
  payload: Record<string, unknown> | null;
  status: 'pending' | 'executing' | 'approved' | 'rejected' | 'failed';
  decision_note: string | null;
  result: Record<string, unknown> | null;
  decided_at: string | null;
  created_at: string;
}

export interface ConversationRow {
  id: string;
  contact_id: string;
  contact_name: string;
  status: string;
  last_message_at: string | null;
  last_message: string;
}

export interface MediaAsset {
  id: string;
  mime_type: string;
  extracted_text: string;
  structured: Record<string, unknown> | null;
}

export interface MessageRow {
  id: string;
  conversation_id: string;
  direction: 'inbound' | 'outbound';
  body: string;
  message_type: string;
  media_asset_id: string | null;
  media: MediaAsset | null;
  created_at: string;
}

export interface User {
  id: string;
  email: string;
  full_name: string;
}

export interface Business {
  id: string;
  name: string;
  slug: string;
  template_key: string | null;
  status: string;
}

export interface Channel {
  id: string;
  phone_number: string;
  phone_number_id: string;
  waba_id: string | null;
  verify_token: string;
  status: string;
}

export interface Session {
  user: User;
  business: Business;
  channel: Channel | null;
}

export interface WhatsappOption {
  phone_number: string;
  phone_number_id: string;
  label: string;
}

export interface WhatsappOptions {
  mode: string;
  options: WhatsappOption[];
}

export interface WebhookInfo {
  url: string;
  verify_token: string;
}

export interface AttachResult {
  channel: Channel;
  webhook: WebhookInfo;
}

export interface TemplateSeedRecord {
  title: string;
  status: string;
  data: Record<string, unknown>;
}

export interface TemplateModule {
  key: string;
  title: string;
  kind: 'table' | 'board';
  fields: ModuleField[];
  config: ModuleConfig;
  records: TemplateSeedRecord[];
}

export interface Template {
  key: string;
  name: string;
  tagline: string;
  description: string;
  tracks: string[];
  modules: TemplateModule[];
  tools: string[];
  sample_messages: string[];
}

export interface ProvisionResult {
  business: Business;
  modules: Module[];
  agent: { model: string; tools: string[] };
}

export type Stats = Record<string, number | string | boolean | null>;

export interface DashboardState {
  business: Business;
  channel: Channel | null;
  modules: Module[];
  stats: Stats;
  events: EventRow[];
  approvals: ApprovalRow[];
  conversations: ConversationRow[];
  cursor: number;
  simulator_enabled: boolean;
}

export interface AgentConfig {
  model: string;
  tools: string[];
  system_prompt: string;
}

export interface RecordsResponse {
  records: RecordRow[];
}

export interface MessagesResponse {
  messages: MessageRow[];
}

export interface DecideResponse {
  approval: ApprovalRow;
  result: Record<string, unknown> | null;
}

export interface SimulatorResult {
  message: MessageRow;
  events: EventRow[];
}
