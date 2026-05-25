import type {
  User, Entity, Regulation, Obligation, ComplianceStatus,
  Alert, DashboardSummary, DeadlineEntry, ChangeEntry,
  Conversation, Message, PaginatedResponse,
  Jurisdiction, Industry, OnboardingStatus, OrgMember,
} from "@/types";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("regcomply_token");
}

export function setToken(token: string): void {
  localStorage.setItem("regcomply_token", token);
}

export function clearToken(): void {
  localStorage.removeItem("regcomply_token");
}

async function fetchAPI<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string>),
  };
  if (token) headers["Authorization"] = `Bearer ${token}`;

  const res = await fetch(`${API_URL}${path}`, { ...options, headers });

  if (res.status === 401) {
    clearToken();
    if (typeof window !== "undefined") {
      window.location.href = "/login";
    }
    throw new Error("Unauthorized");
  }

  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: `Request failed with status ${res.status}` }));
    throw new Error(error.detail || `Request failed with status ${res.status}`);
  }

  if (res.status === 204) return undefined as T;

  return res.json();
}

export const api = {
  // Auth
  login: (email: string, password: string) =>
    fetchAPI<{ access_token: string }>("/api/auth/login", {
      method: "POST", body: JSON.stringify({ email, password }),
    }),
  register: (org_name: string, email: string, name: string, password: string) =>
    fetchAPI<{ access_token: string }>("/api/auth/register", {
      method: "POST", body: JSON.stringify({ org_name, email, name, password }),
    }),
  registerSupabase: (org_name: string, email: string, name: string, supabase_uid: string) =>
    fetchAPI<{ user_id: string; org_id: string; onboarding_completed: boolean }>("/api/auth/register/supabase", {
      method: "POST", body: JSON.stringify({ org_name, email, name, password: "", supabase_uid }),
    }),
  getMe: () => fetchAPI<User>("/api/auth/me"),

  // Onboarding
  getJurisdictions: () => fetchAPI<Jurisdiction[]>("/api/jurisdictions"),
  getIndustries: () => fetchAPI<Industry[]>("/api/industries"),
  getOnboardingStatus: () => fetchAPI<OnboardingStatus>("/api/onboarding/status"),
  completeOnboarding: (data: {
    org_name: string;
    slug?: string;
    jurisdiction_ids: string[];
    industry_ids: string[];
  }) =>
    fetchAPI<OnboardingStatus>("/api/onboarding/complete", {
      method: "POST", body: JSON.stringify(data),
    }),

  // Org settings
  updateOrg: (data: { name?: string; slug?: string }) =>
    fetchAPI<OnboardingStatus>("/api/org/settings", {
      method: "PATCH", body: JSON.stringify(data),
    }),
  updateOrgJurisdictions: (ids: string[]) =>
    fetchAPI<OnboardingStatus>("/api/org/jurisdictions", {
      method: "PUT", body: JSON.stringify(ids),
    }),
  updateOrgIndustries: (ids: string[]) =>
    fetchAPI<OnboardingStatus>("/api/org/industries", {
      method: "PUT", body: JSON.stringify(ids),
    }),
  getMembers: () => fetchAPI<OrgMember[]>("/api/org/members"),
  inviteMember: (data: { email: string; name: string; role: string }) =>
    fetchAPI<OrgMember>("/api/org/members", {
      method: "POST", body: JSON.stringify(data),
    }),
  updateMemberRole: (memberId: string, role: string) =>
    fetchAPI("/api/org/members/" + memberId + "/role?role=" + role, { method: "PATCH" }),
  removeMember: (memberId: string) =>
    fetchAPI("/api/org/members/" + memberId, { method: "DELETE" }),

  // Profile
  updateProfile: (data: { name?: string; avatar_url?: string }) =>
    fetchAPI<User>("/api/profile", {
      method: "PATCH", body: JSON.stringify(data),
    }),

  // Entities
  getEntities: (params?: Record<string, string>) => {
    const qs = params ? "?" + new URLSearchParams(params).toString() : "";
    return fetchAPI<PaginatedResponse<Entity>>(`/api/entities${qs}`);
  },
  getEntity: (id: string) => fetchAPI<Entity>(`/api/entities/${id}`),
  createEntity: (data: Partial<Entity>) =>
    fetchAPI<Entity>("/api/entities", { method: "POST", body: JSON.stringify(data) }),
  updateEntity: (id: string, data: Partial<Entity>) =>
    fetchAPI<Entity>(`/api/entities/${id}`, { method: "PATCH", body: JSON.stringify(data) }),
  deleteEntity: (id: string) =>
    fetchAPI(`/api/entities/${id}`, { method: "DELETE" }),

  // Regulations
  getRegulations: (params?: Record<string, string>) => {
    const qs = params ? "?" + new URLSearchParams(params).toString() : "";
    return fetchAPI<PaginatedResponse<Regulation>>(`/api/regulations${qs}`);
  },
  getRegulation: (id: string) => fetchAPI<Regulation>(`/api/regulations/${id}`),
  getRegulationObligations: (id: string) => fetchAPI<Obligation[]>(`/api/regulations/${id}/obligations`),

  // Obligations
  getObligations: (params?: Record<string, string>) => {
    const qs = params ? "?" + new URLSearchParams(params).toString() : "";
    return fetchAPI<PaginatedResponse<import("@/types").Obligation>>(`/api/obligations${qs}`);
  },
  getObligation: (id: string) => fetchAPI<import("@/types").ObligationDetail>(`/api/obligations/${id}`),

  // Compliance
  getEntityCompliance: (entityId: string, params?: Record<string, string>) => {
    const qs = params ? "?" + new URLSearchParams(params).toString() : "";
    return fetchAPI<ComplianceStatus[]>(`/api/entities/${entityId}/compliance${qs}`);
  },
  getComplianceSummary: (entityId: string) =>
    fetchAPI<{ total_obligations: number; compliant: number; non_compliant: number; partially_compliant: number; in_progress: number; not_assessed: number; compliance_rate: number; avg_risk_score: number | null }>(`/api/entities/${entityId}/compliance/summary`),
  updateCompliance: (entityId: string, obligationId: string, data: Record<string, unknown>) =>
    fetchAPI(`/api/entities/${entityId}/compliance/${obligationId}`, {
      method: "PATCH", body: JSON.stringify(data),
    }),
  getComplianceHistory: (entityId: string, obligationId: string) =>
    fetchAPI<import("@/types").ObligationHistoryEntry[]>(`/api/entities/${entityId}/compliance/${obligationId}/history`),
  assessEntity: (entityId: string) =>
    fetchAPI(`/api/entities/${entityId}/compliance/assess`, { method: "POST" }),

  // Dashboard
  getDashboard: () => fetchAPI<DashboardSummary>("/api/dashboard/summary"),
  getDeadlines: (days?: number) => fetchAPI<DeadlineEntry[]>(`/api/dashboard/deadlines?days=${days || 30}`),
  getChanges: () => fetchAPI<ChangeEntry[]>("/api/dashboard/changes"),
  getRiskMatrix: () => fetchAPI<import("@/types").RiskMatrixEntry[]>("/api/dashboard/risk-matrix"),

  // Alerts
  getAlerts: () => fetchAPI<Alert[]>("/api/alerts"),
  getAlertCount: () => fetchAPI<{ count: number }>("/api/alerts/count"),
  markAlertRead: (id: string) => fetchAPI(`/api/alerts/${id}/read`, { method: "PATCH" }),
  markAllAlertsRead: () => fetchAPI("/api/alerts/read-all", { method: "POST" }),

  // Pipeline (admin)
  getPipelineRuns: (source?: string) => {
    const qs = source ? `?source=${source}` : "";
    return fetchAPI<import("@/types").PipelineRun[]>(`/api/pipeline/runs${qs}`);
  },
  getPipelineRun: (id: string) => fetchAPI<import("@/types").PipelineRun>(`/api/pipeline/runs/${id}`),
  triggerPipeline: (source: string, extract: boolean = true) =>
    fetchAPI<import("@/types").PipelineRun>("/api/pipeline/trigger", {
      method: "POST", body: JSON.stringify({ source, extract }),
    }),
  uploadRegulation: (data: { title: string; text: string; jurisdiction: string; source?: string; sectors?: string[]; extract?: boolean }) =>
    fetchAPI<{ regulation_id: string; title: string; obligations_extracted: number; message: string }>("/api/pipeline/upload", {
      method: "POST", body: JSON.stringify(data),
    }),
  getPipelineStats: () => fetchAPI<import("@/types").PipelineStats>("/api/pipeline/stats"),

  // Copilot
  getConversations: (entityId?: string) => {
    const qs = entityId ? `?entity_id=${entityId}` : "";
    return fetchAPI<Conversation[]>(`/api/copilot/conversations${qs}`);
  },
  createConversation: (data?: { entity_id?: string; title?: string }) =>
    fetchAPI<Conversation>("/api/copilot/conversations", {
      method: "POST", body: JSON.stringify(data || {}),
    }),
  deleteConversation: (id: string) =>
    fetchAPI(`/api/copilot/conversations/${id}`, { method: "DELETE" }),
  getMessages: (convId: string) => fetchAPI<Message[]>(`/api/copilot/conversations/${convId}/messages`),
  getSuggestedPrompts: (entityId?: string) => {
    const qs = entityId ? `?entity_id=${entityId}` : "";
    return fetchAPI<{ prompts: string[] }>(`/api/copilot/suggested-prompts${qs}`);
  },
  getCopilotUsage: () => fetchAPI<{ total_conversations: number; total_messages: number; total_queries: number; queries_by_user: Array<{ name: string; count: number }> }>("/api/copilot/usage"),
  embedObligations: () => fetchAPI<{ embedded: number; message: string }>("/api/copilot/embed", { method: "POST" }),

  // Feedback
  submitFeedback: (data: { page: string; feedback_type: string; message: string; rating?: number | null }) =>
    fetchAPI<{ status: string; message: string }>("/api/feedback", {
      method: "POST", body: JSON.stringify(data),
    }),
  getFeedback: () => fetchAPI<Array<{ id: string; page: string; feedback_type: string; message: string; rating: number | null; user_name: string; created_at: string }>>("/api/feedback"),

  // Usage
  getUsageSummary: (days?: number) =>
    fetchAPI<{ org_id: string; period_days: number; usage: Record<string, number> }>(`/api/usage/summary?days=${days || 30}`),
};
