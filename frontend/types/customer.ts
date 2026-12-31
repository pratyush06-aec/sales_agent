export interface PropertyFacts {
  slug: string;
  project_name: string;
  location: {
    area: string;
    landmark: string;
    distance_note: string;
  };
  property_type: string;
  configurations: string[];
  size_range_sqft: {
    min: number;
    max: number;
    display: string;
  };
  pricing: {
    quoted_rate_per_sqft_inr: number;
    display: string;
    disclaimer: string;
  };
  possession: string;
  default_lead_source: string;
}

export interface LeadCreatePayload {
  name: string;
  phone: string;
  email?: string;
  preferred_bhk?: string;
  purpose?: string;
  budget?: string;
  preferred_visit_date?: string;
  notes?: string;
  consent_granted: boolean;
  source: string;
}

export interface PublicLeadCreateResponse {
  lead_ref: string;
  ticket_ref: string;
  status: string;
  message: string;
  submitted_at: string;
  duplicate: boolean;
}

export interface PublicLeadStatusResponse {
  lead_ref: string;
  property_name: string;
  preferred_bhk: string | null;
  purpose?: string | null;
  budget?: string | null;
  preferred_visit_date?: string | null;
  enquiry_notes?: string | null;
  status_label: string;
  submitted_at: string;
  has_communication_summary: boolean;
}
