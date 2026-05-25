export type UserRole = "admin" | "analyst" | "viewer";

export interface User {
  id: string;
  org_id: string;
  email: string;
  name: string;
  role: UserRole;
  org_name?: string;
  onboarding_completed?: boolean;
  avatar_url?: string;
}

export interface Jurisdiction {
  id: string;
  code: string;
  name: string;
  region: string;
}

export interface Industry {
  id: string;
  code: string;
  name: string;
}

export interface OnboardingStatus {
  onboarding_completed: boolean;
  org_name: string;
  org_slug: string;
  selected_jurisdictions: Jurisdiction[];
  selected_industries: Industry[];
}

export interface OrgMember {
  id: string;
  email: string;
  name: string;
  role: UserRole;
  last_login_at?: string;
}

export interface Entity {
  id: string;
  org_id: string;
  name: string;
  entity_type: string;
  jurisdictions: string[];
  sectors: string[];
  is_active: boolean;
  created_at: string;
  updated_at: string;
  compliance_rate?: number | null;
  total_obligations?: number | null;
  risk_score?: number | null;
}

export interface Regulation {
  id: string;
  jurisdiction: string;
  source: string;
  title: string;
  reference_number?: string;
  url?: string;
  effective_date?: string;
  last_amended?: string;
  status: string;
  sectors: string[];
  summary?: string;
  full_text?: string;
  obligation_count?: number;
  created_at: string;
}

export interface Obligation {
  id: string;
  regulation_id: string;
  title: string;
  description: string;
  obligation_type: string;
  addressee?: string;
  severity: string;
  frequency?: string;
  deadline_rule?: string;
  applicable_sectors: string[];
  applicable_entity_types: string[];
  source_section?: string;
  source_text?: string;
  extraction_confidence?: number;
  regulation_title?: string;
  regulation_jurisdiction?: string;
  created_at: string;
}

export interface ObligationDetail extends Obligation {
  regulation_url?: string;
  regulation_reference?: string;
  affected_entities: number;
  compliance_breakdown: Record<string, number>;
}

export interface ObligationHistoryEntry {
  id: string;
  old_status: string;
  new_status: string;
  notes?: string;
  changed_at: string;
  changed_by_name: string;
}

export interface RiskMatrixEntry {
  entity_id: string;
  entity_name: string;
  entity_type: string;
  jurisdictions: string[];
  risk_score: number;
  compliance_rate: number;
  total_obligations: number;
  critical_count: number;
}

export interface ComplianceStatus {
  id: string;
  entity_id: string;
  obligation_id: string;
  status: string;
  risk_score?: number;
  due_date?: string;
  last_assessed?: string;
  notes?: string;
  evidence_links: string[];
  obligation_title?: string;
  obligation_type?: string;
  obligation_severity?: string;
  regulation_title?: string;
  regulation_jurisdiction?: string;
}

export interface Alert {
  id: string;
  org_id: string;
  entity_id?: string;
  alert_type: string;
  title: string;
  body: string;
  severity: string;
  is_read: boolean;
  created_at: string;
}

export interface DashboardSummary {
  total_entities: number;
  total_obligations: number;
  compliance_rate: number;
  upcoming_deadlines: number;
  recent_changes: number;
  critical_alerts: number;
  compliance_by_jurisdiction: Record<string, Record<string, number>>;
  risk_distribution: Record<string, number>;
}

export interface DeadlineEntry {
  entity_name: string;
  entity_id: string;
  obligation_title: string;
  obligation_id: string;
  due_date: string;
  days_remaining: number;
  status: string;
  severity: string;
}

export interface ChangeEntry {
  id: string;
  regulation_title: string;
  regulation_id: string;
  change_type: string;
  summary: string;
  impact_level: string;
  detected_at: string;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  per_page: number;
  pages: number;
}

export interface Conversation {
  id: string;
  org_id: string;
  user_id: string;
  entity_id?: string;
  title?: string;
  created_at: string;
  last_message?: string;
}

export interface PipelineRun {
  id: string;
  source: string;
  status: string;
  regulations_fetched: number;
  regulations_new: number;
  regulations_updated: number;
  obligations_extracted: number;
  changes_detected: number;
  errors: string[] | null;
  started_at: string;
  completed_at: string | null;
  log: string | null;
}

export interface PipelineStats {
  total_regulations: number;
  regulations_by_jurisdiction: Record<string, number>;
  total_obligations: number;
  last_runs: Record<string, {
    id: string;
    status: string;
    started_at: string;
    regulations_fetched: number;
    obligations_extracted: number;
  }>;
}

export interface Message {
  id: string;
  conversation_id: string;
  role: "user" | "assistant";
  content: string;
  sources: Array<{ obligation_id: string; obligation_title: string; regulation_title: string }>;
  created_at: string;
}
