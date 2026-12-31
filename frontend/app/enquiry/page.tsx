"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { ArrowLeft } from "lucide-react";
import { submitEnquiry } from "@/services/customerApi";

export default function EnquiryPage() {
  const router = useRouter();
  const [name, setName] = useState("");
  const [phone, setPhone] = useState("");
  const [email, setEmail] = useState("");
  const [bhk, setBhk] = useState("3 BHK");
  const [purpose, setPurpose] = useState("SELF_USE");
  const [budget, setBudget] = useState("");
  const [visitDate, setVisitDate] = useState("");
  const [notes, setNotes] = useState("");
  const [consent, setConsent] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (!consent) {
      setError("Please confirm contact consent so our team can reach you.");
      return;
    }
    setSubmitting(true);
    try {
      const res = await submitEnquiry({
        name: name.trim(),
        phone: phone.trim(),
        email: email.trim() || undefined,
        preferred_bhk: bhk,
        purpose,
        budget: budget.trim() || undefined,
        preferred_visit_date: visitDate || undefined,
        notes: notes.trim() || undefined,
        consent_granted: true,
        source: "FACEBOOK_AD",
      });
      if (typeof BroadcastChannel !== "undefined") {
        const ch = new BroadcastChannel("propertyconnect-leads");
        ch.postMessage({ type: "lead.created", lead_ref: res.lead_ref });
        ch.close();
      }
      const last4 = phone.replace(/\D/g, "").slice(-4);
      router.push(
        `/enquiry-status?ref=${encodeURIComponent(res.lead_ref)}&last4=${encodeURIComponent(last4)}&dup=${res.duplicate ? "1" : "0"}`
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not submit enquiry.");
    } finally {
      setSubmitting(false);
    }
  };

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

        <form onSubmit={onSubmit} className="space-y-4 rounded-2xl bg-white p-6 shadow-sm">
          <div>
            <h1 className="text-xl font-semibold tracking-tight text-slate-900">
              Enquire — Mahima Palm Springs
            </h1>
            <p className="mt-1 text-xs text-slate-500">
              Tonk Road, Jaipur · 3 BHK & 4 BHK · Possession January 2027
            </p>
          </div>

          {error && (
            <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-800">
              {error}
            </div>
          )}

          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label htmlFor="name" className="mb-1 block text-xs font-medium text-slate-700">
                Full Name *
              </label>
              <input
                id="name"
                required
                minLength={2}
                value={name}
                onChange={(e) => setName(e.target.value)}
                className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm focus:border-[#1877F2] focus:outline-none"
              />
            </div>
            <div>
              <label htmlFor="phone" className="mb-1 block text-xs font-medium text-slate-700">
                Phone Number *
              </label>
              <input
                id="phone"
                required
                type="tel"
                minLength={10}
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                placeholder="e.g. 9876543210"
                className="tabular w-full rounded-lg border border-slate-200 px-3 py-2 text-sm focus:border-[#1877F2] focus:outline-none"
              />
            </div>
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label htmlFor="email" className="mb-1 block text-xs font-medium text-slate-700">
                Email (optional)
              </label>
              <input
                id="email"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm focus:border-[#1877F2] focus:outline-none"
              />
            </div>
            <div>
              <label htmlFor="bhk" className="mb-1 block text-xs font-medium text-slate-700">
                Preferred Configuration
              </label>
              <select
                id="bhk"
                value={bhk}
                onChange={(e) => setBhk(e.target.value)}
                className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm focus:border-[#1877F2] focus:outline-none"
              >
                <option value="3 BHK">3 BHK</option>
                <option value="4 BHK">4 BHK</option>
              </select>
            </div>
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label htmlFor="purpose" className="mb-1 block text-xs font-medium text-slate-700">
                Purpose
              </label>
              <select
                id="purpose"
                value={purpose}
                onChange={(e) => setPurpose(e.target.value)}
                className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm focus:border-[#1877F2] focus:outline-none"
              >
                <option value="SELF_USE">Self-use</option>
                <option value="INVESTMENT">Investment</option>
              </select>
            </div>
            <div>
              <label htmlFor="budget" className="mb-1 block text-xs font-medium text-slate-700">
                Budget (optional)
              </label>
              <input
                id="budget"
                value={budget}
                onChange={(e) => setBudget(e.target.value)}
                placeholder="e.g. 1 Crore"
                className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm focus:border-[#1877F2] focus:outline-none"
              />
            </div>
          </div>

          <div>
            <label htmlFor="visitDate" className="mb-1 block text-xs font-medium text-slate-700">
              Preferred Site Visit Date (optional)
            </label>
            <input
              id="visitDate"
              type="date"
              value={visitDate}
              onChange={(e) => setVisitDate(e.target.value)}
              className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm focus:border-[#1877F2] focus:outline-none"
            />
          </div>

          <div>
            <label htmlFor="notes" className="mb-1 block text-xs font-medium text-slate-700">
              Additional Requirements (optional)
            </label>
            <textarea
              id="notes"
              rows={3}
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm focus:border-[#1877F2] focus:outline-none"
            />
          </div>

          <label className="flex items-start gap-2.5 text-xs text-slate-600">
            <input
              type="checkbox"
              checked={consent}
              onChange={(e) => setConsent(e.target.checked)}
              className="mt-0.5 size-4 rounded border-slate-300"
            />
            <span>
              I agree to be contacted by Mahima Palm Springs regarding my enquiry via phone call
              and WhatsApp.
            </span>
          </label>

          <button
            type="submit"
            disabled={submitting}
            className="w-full rounded-lg bg-[#1877F2] px-4 py-2.5 text-sm font-semibold text-white transition-transform duration-150 ease-out active:scale-[0.97] hover:bg-[#166FE5] disabled:opacity-50"
          >
            {submitting ? "Submitting…" : "Submit Enquiry"}
          </button>
        </form>
      </div>
    </main>
  );
}
