import type {
  LeadCreatePayload,
  PropertyFacts,
  PublicLeadCreateResponse,
  PublicLeadStatusResponse,
} from "@/types/customer";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export const VERIFIED_PROPERTY_FALLBACK: PropertyFacts = {
  slug: "mahima-palm-springs",
  project_name: "Mahima Palm Springs",
  location: {
    area: "Tonk Road, Jaipur",
    landmark: "Near Radha Swami Satsang Beas",
    distance_note: "Approximately 3 kilometres from Chokhi Dhani",
  },
  property_type: "Premium gated township",
  configurations: ["3 BHK", "4 BHK"],
  size_range_sqft: { min: 1705, max: 2619, display: "1,705 sq. ft. to 2,619 sq. ft." },
  pricing: {
    quoted_rate_per_sqft_inr: 5500,
    display: "₹5,500 per sq. ft.",
    disclaimer:
      "Current quoted base rate only — NOT a confirmed all-inclusive price. Taxes, registration, PLC, maintenance, and other applicable charges must be confirmed by the sales team.",
  },
  possession: "January 2027",
  default_lead_source: "FACEBOOK_AD",
};

export async function fetchPropertyFacts(): Promise<PropertyFacts> {
  try {
    const res = await fetch(`${API_BASE}/api/properties/mahima-palm-springs`, {
      cache: "no-store",
    });
    if (!res.ok) return VERIFIED_PROPERTY_FALLBACK;
    return (await res.json()) as PropertyFacts;
  } catch {
    return VERIFIED_PROPERTY_FALLBACK;
  }
}

export async function submitEnquiry(
  payload: LeadCreatePayload
): Promise<PublicLeadCreateResponse> {
  const res = await fetch(`${API_BASE}/api/leads`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail ?? `Unable to submit enquiry (${res.status})`);
  }
  return (await res.json()) as PublicLeadCreateResponse;
}

export async function fetchPublicStatus(
  leadRef: string,
  phoneLast4: string
): Promise<PublicLeadStatusResponse> {
  const res = await fetch(
    `${API_BASE}/api/leads/${encodeURIComponent(leadRef.trim().toUpperCase())}/status?phone_last4=${encodeURIComponent(phoneLast4.trim())}`,
    { cache: "no-store" }
  );
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Enquiry not found." }));
    throw new Error(err.detail ?? "Enquiry not found.");
  }
  return (await res.json()) as PublicLeadStatusResponse;
}
