export interface User {
  id: string;
  email: string;
  full_name: string | null;
  is_admin: boolean;
  is_enabled: boolean;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
}

export type TimeRange = '24h' | '7d' | '30d' | '90d' | 'all';

export interface LabelBrief {
  id: string;
  name: string;
}

export interface Conversation {
  id: string;
  conversation_id: string;
  external_user_id: string | null;
  platform: string | null;
  status: string | null;
  sentiment: string | null;
  satisfaction_score: number | null;
  message_count: number | null;
  start_time: string | null;
  end_time: string | null;
  duration_seconds: number | null;
  labels: LabelBrief[];
  created_at: string;
}

export interface Message {
  role: string;
  content: string;
  timestamp?: string;
}

export interface ConversationDetail extends Conversation {
  messages: Message[] | null;
}

export interface ConversationListResponse {
  conversations: Conversation[];
  total: number;
  skip: number;
  limit: number;
  total_pages: number;
}

export interface Label {
  id: string;
  name: string;
  description: string | null;
  conversation_count: number;
  created_at: string;
}

export interface LabelsListResponse {
  labels: Label[];
}

export interface SummaryMetrics {
  total_conversations: number;
  unique_users: number;
}

export interface DailyConversation {
  date: string;
  count: number;
  label_name?: string | null;
}

export interface DashboardMetrics {
  summary: SummaryMetrics;
  daily_conversations: DailyConversation[];
}

export interface DataSource {
  id: string;
  filename: string;
  file_type: string;
  status: string;
  row_count: number | null;
  error_message: string | null;
  created_at: string;
}

export interface IngestResult {
  filename: string;
  data_source_id: string;
  status: string;
  message: string;
}

export interface EvaluationResponse {
  id: string;
  conversation_id: string;
  evaluator_model: string;
  criteria: string;
  score: number | null;
  reasoning: string | null;
  created_at: string;
}

export interface RunEvaluationRequest {
  conversation_ids: string[];
  criteria: string[];
  model?: string;
}

export interface RunEvaluationResponse {
  queued: number;
  message: string;
}
