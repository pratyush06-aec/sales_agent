import type {
  AppointmentItem,
  DashboardMetrics,
  PendingApprovalItem,
  TicketRecord,
} from "@/types/sales";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export interface AuthContextHeaders {
  token?: string | null;
  devEmail?: string | null;
}

async function apiFetch<T>(
  path: string,
  auth: AuthContextHeaders,
  init?: RequestInit
): Promise<T> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...((init?.headers as Record<string, string>) ?? {}),
  };
  if (auth.token) {
    headers.Authorization = `Bearer ${auth.token}`;
  } else if (auth.devEmail) {
    headers["X-Dev-User-Email"] = auth.devEmail;
  }
  const res = await fetch(`${API_BASE}${path}`, { ...init, headers, cache: "no-store" });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail ?? `Request failed (${res.status})`);
  }
  return res.json() as Promise<T>;
}

export const salesApi = {
  metrics: (auth: AuthContextHeaders) => apiFetch<DashboardMetrics>("/api/dashboard/metrics", auth),
  approvals: (auth: AuthContextHeaders) =>
    apiFetch<{ items: PendingApprovalItem[]; count: number }>("/api/approvals", auth),
  tickets: (
    auth: AuthContextHeaders,
    params?: { category?: string; status?: string; q?: string }
  ) => {
    const qs = new URLSearchParams();
    if (params?.category) qs.set("category", params.category);
    if (params?.status) qs.set("ticket_status", params.status);
    if (params?.q) qs.set("q", params.q);
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return apiFetch<{ items: TicketRecord[]; count: number }>(`/api/tickets${suffix}`, auth);
  },
  appointments: (auth: AuthContextHeaders) =>
    apiFetch<{ items: AppointmentItem[]; count: number }>("/api/appointments", auth),
  decideLead: (
    auth: AuthContextHeaders,
    leadId: number,
    action: "approve" | "reject" | "request-information",
    notes: string
  ) =>
    apiFetch(`/api/leads/${leadId}/${action}`, auth, {
      method: "POST",
      body: JSON.stringify({ notes: notes || undefined }),
    }),
  startCall: (auth: AuthContextHeaders, leadId: number) =>
    apiFetch(`/api/calls/start`, auth, {
      method: "POST",
      body: JSON.stringify({ lead_id: leadId }),
    }),
  patchTicket: (
    auth: AuthContextHeaders,
    ticketRef: string,
    body: { assigned_to?: string; ticket_status?: string; next_action?: string }
  ) =>
    apiFetch<TicketRecord>(`/api/tickets/${ticketRef}`, auth, {
      method: "PATCH",
      body: JSON.stringify(body),
    }),
};
