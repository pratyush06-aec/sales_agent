export interface DashboardMetrics {
  total_leads: number;
  pending_approvals: number;
  approved_leads: number;
  rejected_leads: number;
  calls_queued: number;
  calls_completed: number;
  hot_leads: number;
  warm_leads: number;
  cold_leads: number;
  site_visits_booked: number;
  pending_follow_ups: number;
}

export interface PendingApprovalItem {
  id: number;
  lead_ref: string;
  ticket_ref: string | null;
  customer_name: string;
  customer_phone: string;
  preferred_bhk: string | null;
  purpose: string | null;
  budget: string | null;
  source: string;
  created_at: string;
}

export interface TicketRecord {
  ticket_ref: string;
  lead_id: number;
  lead_ref: string;
  customer_name: string;
  customer_phone: string;
  source: string;
  lead_status: string;
  approval_decision: string;
  approved_by: string | null;
  approved_at: string | null;
  call_status: string | null;
  call_duration: number | null;
  transcript: string | null;
  recording_url: string | null;
  intent: string | null;
  lead_score: number | null;
  lead_category: "HOT" | "WARM" | "COLD" | null;
  configuration: string | null;
  purpose?: string | null;
  budget: string | null;
  preferred_visit_date?: string | null;
  enquiry_notes?: string | null;
  purchase_timeline: string | null;
  site_visit_interest: boolean | null;
  objections: string[];
  summary: string | null;
  next_action: string;
  assigned_to: string | null;
  ticket_status: string;
  created_at: string;
  updated_at: string;
}

export interface AppointmentItem {
  id: number;
  lead_ref: string;
  customer_name: string;
  customer_phone: string;
  preferred_date: string;
  preferred_time: string;
  appointment_status: string;
  confirmation_reference: string;
  created_at: string;
}
