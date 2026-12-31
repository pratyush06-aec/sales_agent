"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import { ArrowLeft, CheckCircle2 } from "lucide-react";
import { fetchPublicStatus } from "@/services/customerApi";
import type { PublicLeadStatusResponse } from "@/types/customer";

function EnquiryStatusContent() {
  const params = useSearchParams();
  const [refInput, setRefInput] = useState(params.get("ref") ?? "");
  const [last4, setLast4] = useState(params.get("last4") ?? "");
  const [statusData, setStatusData] = useState<PublicLeadStatusResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const lookup = async (r: string, l4: string) => {
    if (!r.trim() || l4.trim().length !== 4) return;
    setLoading(true);
    setError(null);
    try {
      setStatusData(await fetchPublicStatus(r, l4));
    } catch (e) {
      setStatusData(null);
      setError(e instanceof Error ? e.message : "Enquiry not found.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const r = params.get("ref");
    const l4 = params.get("last4");
    if (r && l4 && l4.length === 4) {
      lookup(r, l4);
    }
  }, [params]);

  return (
    <main className="min-h-dvh bg-[#F0F2F5] px-4 py-6 text-[#050505]">
      <div className="mx-auto max-w-lg space-y-4">
        <Link
          href="/"
          className="inline-flex items-center gap-1.5 text-sm font-medium text-[#1877F2] hover:underline"
        >
          <ArrowLeft className="size-4 shrink-0" />
          Back to Feed
        </Link>

        <section className="rounded-2xl bg-white p-6 shadow-sm">
          <h1 className="text-xl font-semibold tracking-tight text-slate-900">
            Track Your Enquiry
          </h1>
          <p className="mt-1 text-xs text-slate-500">
            Enter your enquiry reference ID and the last 4 digits of your phone number.
          </p>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              lookup(refInput, last4);
            }}
            className="mt-4 flex flex-col gap-2 sm:flex-row"
          >
            <input
              value={refInput}
              onChange={(e) => setRefInput(e.target.value)}
              placeholder="e.g. LD-A1B2C3D4"
              className="tabular flex-1 rounded-lg border border-slate-200 px-3 py-2 text-sm focus:border-[#1877F2] focus:outline-none"
            />
            <input
              value={last4}
              onChange={(e) => setLast4(e.target.value.replace(/\D/g, "").slice(0, 4))}
              placeholder="Last 4 digits"
              className="tabular w-full rounded-lg border border-slate-200 px-3 py-2 text-sm sm:w-32 focus:border-[#1877F2] focus:outline-none"
            />
            <button
              type="submit"
              disabled={loading}
              className="rounded-lg bg-[#1877F2] px-4 py-2 text-sm font-semibold text-white transition-transform duration-150 ease-out active:scale-[0.97] hover:bg-[#166FE5] disabled:opacity-50"
            >
              {loading ? "…" : "Check"}
            </button>
          </form>

          {error && (
            <div className="mt-3 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-800">
              {error}
            </div>
          )}

          {statusData && (
            <div className="mt-4 space-y-2 rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm">
              <p className="flex items-center gap-2 font-semibold text-emerald-900">
                <CheckCircle2 className="size-4 shrink-0 text-emerald-600" />
                {statusData.property_name}
              </p>
              <p className="text-sm font-medium text-emerald-900">
                Somebody would be contacting you soon.
              </p>
              <div className="space-y-1 border-t border-emerald-200 pt-2 text-xs text-emerald-800">
                <p className="tabular">
                  Reference: <strong>{statusData.lead_ref}</strong> · Configuration:{" "}
                  {statusData.preferred_bhk ?? "3 BHK / 4 BHK"}
                </p>
                {statusData.purpose && <p>Purpose: {statusData.purpose}</p>}
                {statusData.budget && <p>Budget: {statusData.budget}</p>}
                {statusData.preferred_visit_date && (
                  <p>Preferred site visit date: {statusData.preferred_visit_date}</p>
                )}
                {statusData.enquiry_notes && <p>Requirements: {statusData.enquiry_notes}</p>}
                <p>
                  WhatsApp summary:{" "}
                  {statusData.has_communication_summary ? "Available" : "Pending call"}
                </p>
              </div>
            </div>
          )}
        </section>
      </div>
    </main>
  );
}

export default function EnquiryStatusPage() {
  return (
    <Suspense
      fallback={
        <main className="min-h-dvh flex items-center justify-center bg-[#F0F2F5] text-sm text-slate-500">
          Loading…
        </main>
      }
    >
      <EnquiryStatusContent />
    </Suspense>
  );
}
