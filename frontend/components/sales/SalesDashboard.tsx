"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { SignIn, UserButton, useAuth, useUser } from "@clerk/nextjs";
import {
  CalendarCheck,
  CheckCircle2,
  HelpCircle,
  PhoneCall,
  RefreshCw,
  Search,
  ShieldCheck,
  X,
  XCircle,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { salesApi, type AuthContextHeaders } from "@/services/salesApi";
import type {
  AppointmentItem,
  DashboardMetrics,
  PendingApprovalItem,
  TicketRecord,
} from "@/types/sales";

const HAS_CLERK = Boolean(process.env.NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY);

function CategoryBadge({ category }: { category: TicketRecord["lead_category"] }) {
  if (!category) {
    return (
      <span className="inline-flex items-center rounded-full bg-slate-100 px-2 py-0.5 text-xs font-medium text-slate-600">
        Pending
      </span>
    );
  }
  const styles = {
    HOT: "bg-rose-50 text-rose-700 ring-1 ring-inset ring-rose-200",
    WARM: "bg-amber-50 text-amber-700 ring-1 ring-inset ring-amber-200",
    COLD: "bg-sky-50 text-sky-700 ring-1 ring-inset ring-sky-200",
  }[category];
  return (
    <span className={cn("inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium", styles)}>
      {category}
    </span>
  );
}

function DashboardBody({
  auth,
  emailLabel,
  getFreshToken,
}: {
  auth: AuthContextHeaders;
  emailLabel: string;
  getFreshToken?: () => Promise<string | null>;
}) {
  const [metrics, setMetrics] = useState<DashboardMetrics | null>(null);
  const [approvals, setApprovals] = useState<PendingApprovalItem[]>([]);
  const [tickets, setTickets] = useState<TicketRecord[]>([]);
  const [appointments, setAppointments] = useState<AppointmentItem[]>([]);
  const [selected, setSelected] = useState<TicketRecord | null>(null);
  const [categoryFilter, setCategoryFilter] = useState("");
  const [search, setSearch] = useState("");
  const [notes, setNotes] = useState<Record<number, string>>({});
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [toast, setToast] = useState<string | null>(null);

  const flash = (msg: string) => {
    setToast(msg);
    setTimeout(() => setToast(null), 3200);
  };

  const authToken = auth.token;
  const authDevEmail = auth.devEmail;
  const inFlightRef = useRef(false);

  const loadAll = useCallback(async (silent = false) => {
    if (silent && inFlightRef.current) return;
    inFlightRef.current = true;
    const freshToken = getFreshToken ? await getFreshToken() : authToken;
    const reqAuth = { token: freshToken ?? authToken, devEmail: authDevEmail };
    if (!silent) {
      setLoading(true);
      setError(null);
    }
    try {
      const [m, a, t, ap] = await Promise.all([
        salesApi.metrics(reqAuth),
        salesApi.approvals(reqAuth),
        salesApi.tickets(reqAuth, {
          category: categoryFilter || undefined,
          q: search.trim() || undefined,
        }),
        salesApi.appointments(reqAuth),
      ]);
      setError(null);
      setMetrics(m);
      setApprovals(a.items);
      setTickets(t.items);
      setAppointments(ap.items);
      setSelected((prev) =>
        prev ? t.items.find((x) => x.ticket_ref === prev.ticket_ref) ?? null : null
      );
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load dashboard.");
    } finally {
      inFlightRef.current = false;
      if (!silent) setLoading(false);
    }
  }, [authToken, authDevEmail, categoryFilter, search, getFreshToken]);

  useEffect(() => {
    loadAll();
    const id = window.setInterval(() => loadAll(true), 2000);
    const onFocus = () => loadAll(true);
    window.addEventListener("focus", onFocus);
    const ch =
      typeof BroadcastChannel !== "undefined"
        ? new BroadcastChannel("propertyconnect-leads")
        : null;
    if (ch) {
      ch.onmessage = () => loadAll(true);
    }
    return () => {
      window.clearInterval(id);
      window.removeEventListener("focus", onFocus);
      ch?.close();
    };
  }, [loadAll]);

  const handleDecision = async (
    leadId: number,
    action: "approve" | "reject" | "request-information"
  ) => {
    setBusyId(leadId);
    try {
      await salesApi.decideLead(auth, leadId, action, notes[leadId] ?? "");
      flash(`Lead updated: ${action.replace("-", " ")}.`);
      await loadAll();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Action failed.");
    } finally {
      setBusyId(null);
    }
  };

  const handleStartCall = async (leadId: number) => {
    setBusyId(leadId);
    try {
      await salesApi.startCall(auth, leadId);
      flash("Outbound AI call queued for approved lead.");
      await loadAll();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Call blocked by backend rule.");
    } finally {
      setBusyId(null);
    }
  };

  const kpis = metrics
    ? [
        ["Total Leads", metrics.total_leads],
        ["Pending Approvals", metrics.pending_approvals],
        ["Approved / Ready", metrics.approved_leads],
        ["Rejected", metrics.rejected_leads],
        ["Calls Queued", metrics.calls_queued],
        ["Calls Completed", metrics.calls_completed],
        ["Hot Leads", metrics.hot_leads],
        ["Warm Leads", metrics.warm_leads],
        ["Cold Leads", metrics.cold_leads],
        ["Site Visits", metrics.site_visits_booked],
        ["Follow-ups", metrics.pending_follow_ups],
      ]
    : [];

  return (
    <div className="min-h-dvh bg-slate-50 text-slate-900">
      <header className="sticky top-0 z-20 border-b border-slate-200 bg-white/95 backdrop-blur-sm">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-4 py-3 sm:px-6">
          <div className="flex items-center gap-3">
            <div className="flex size-9 shrink-0 items-center justify-center rounded-lg bg-slate-900 text-white">
              <ShieldCheck className="size-4 shrink-0" />
            </div>
            <div>
              <h1 className="text-sm font-semibold tracking-tight text-slate-900">
                PropertyConnect Sales Desk
              </h1>
              <p className="text-xs text-slate-500">
                Mahima Palm Springs · Mandatory human approval before every AI call
              </p>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <span className="hidden text-xs text-slate-500 sm:inline">{emailLabel}</span>
            <button
              type="button"
              onClick={() => loadAll(false)}
              aria-label="Refresh dashboard"
              className="inline-flex size-9 shrink-0 items-center justify-center rounded-lg border border-slate-200 bg-white text-slate-700 transition-transform duration-150 ease-out active:scale-[0.97] hover:bg-slate-50"
            >
              <RefreshCw className={cn("size-4 shrink-0", loading && "animate-spin")} />
            </button>
            {HAS_CLERK && <UserButton />}
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl space-y-6 px-4 py-6 sm:px-6">
        {toast && (
          <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-sm text-emerald-800">
            {toast}
          </div>
        )}
        {error && (
          <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-2.5 text-sm text-rose-800">
            {error}
          </div>
        )}

        {/* KPI Overview */}
        <section aria-label="Dashboard metrics" className="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-6">
          {kpis.map(([label, value]) => (
            <div
              key={label as string}
              className="rounded-xl border border-slate-200 bg-white p-3.5 shadow-[0_1px_2px_rgba(15,23,42,0.04)]"
            >
              <p className="text-xs font-medium text-slate-500">{label}</p>
              <p className="tabular mt-1 text-2xl font-semibold tracking-tight text-slate-900">
                {value}
              </p>
            </div>
          ))}
        </section>

        {/* Pending Approvals Queue (Initial Raised Ticket) */}
        <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-[0_1px_2px_rgba(15,23,42,0.04)]">
          <div className="flex items-center justify-between gap-2">
            <div>
              <h2 className="text-base font-semibold tracking-tight text-slate-900">
                Pending Approvals Queue
              </h2>
              <p className="text-xs text-slate-500">
                Review each initial enquiry before authorizing an outbound AI call.
              </p>
            </div>
            <span className="tabular rounded-full bg-amber-50 px-2.5 py-0.5 text-xs font-semibold text-amber-700 ring-1 ring-inset ring-amber-200">
              {approvals.length} pending
            </span>
          </div>

          {approvals.length === 0 ? (
            <p className="mt-4 rounded-xl border border-dashed border-slate-200 p-6 text-center text-sm text-slate-500">
              No enquiries waiting for approval right now.
            </p>
          ) : (
            <div className="mt-4 grid gap-3 md:grid-cols-2">
              {approvals.map((item) => (
                <div key={item.id} className="rounded-xl border border-slate-200 p-4">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <p className="font-medium text-slate-900">{item.customer_name}</p>
                      <p className="tabular text-xs text-slate-500">
                        {item.customer_phone} · {item.lead_ref} · {item.ticket_ref}
                      </p>
                    </div>
                    <span className="rounded bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-600">
                      {item.source}
                    </span>
                  </div>
                  <p className="mt-2 text-xs text-slate-600">
                    Config: {item.preferred_bhk ?? "Unspecified"} · Budget:{" "}
                    {item.budget ?? "Unspecified"} · Purpose: {item.purpose ?? "Unspecified"}
                  </p>
                  <input
                    type="text"
                    value={notes[item.id] ?? ""}
                    onChange={(e) => setNotes((p) => ({ ...p, [item.id]: e.target.value }))}
                    placeholder="Optional internal review note"
                    className="mt-3 w-full rounded-lg border border-slate-200 px-3 py-1.5 text-xs focus:border-slate-400 focus:outline-none"
                  />
                  <div className="mt-3 flex flex-wrap gap-2">
                    <button
                      type="button"
                      disabled={busyId === item.id}
                      onClick={() => handleDecision(item.id, "approve")}
                      className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-medium text-white transition-transform duration-150 ease-out active:scale-[0.97] hover:bg-emerald-700 disabled:opacity-50"
                    >
                      <CheckCircle2 className="size-3.5 shrink-0" />
                      Approve AI Call
                    </button>
                    <button
                      type="button"
                      disabled={busyId === item.id}
                      onClick={() => handleDecision(item.id, "request-information")}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 transition-transform duration-150 ease-out active:scale-[0.97] hover:bg-slate-50 disabled:opacity-50"
                    >
                      <HelpCircle className="size-3.5 shrink-0" />
                      Request Info
                    </button>
                    <button
                      type="button"
                      disabled={busyId === item.id}
                      onClick={() => handleDecision(item.id, "reject")}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-rose-200 bg-rose-50 px-3 py-1.5 text-xs font-medium text-rose-700 transition-transform duration-150 ease-out active:scale-[0.97] hover:bg-rose-100 disabled:opacity-50"
                    >
                      <XCircle className="size-3.5 shrink-0" />
                      Reject
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>

        {/* Unified Tickets (Initial + Post-Call Context) */}
        <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-[0_1px_2px_rgba(15,23,42,0.04)]">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h2 className="text-base font-semibold tracking-tight text-slate-900">
                Tickets — Initial & Post-Conversation Context
              </h2>
              <p className="text-xs text-slate-500">
                One enriched ticket per lead across enquiry, approval, AI call, and follow-up.
              </p>
            </div>
            <div className="flex flex-wrap gap-2">
              <div className="relative">
                <Search className="pointer-events-none absolute left-2.5 top-2 size-3.5 text-slate-400" />
                <input
                  type="search"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Search name or ID"
                  className="rounded-lg border border-slate-200 py-1.5 pl-8 pr-3 text-xs focus:border-slate-400 focus:outline-none"
                />
              </div>
              <select
                value={categoryFilter}
                onChange={(e) => setCategoryFilter(e.target.value)}
                aria-label="Filter by lead category"
                className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs focus:border-slate-400 focus:outline-none"
              >
                <option value="">All Categories</option>
                <option value="HOT">HOT</option>
                <option value="WARM">WARM</option>
                <option value="COLD">COLD</option>
              </select>
            </div>
          </div>

          <div className="mt-4 overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-slate-200 text-xs text-slate-500">
                  <th className="py-2 pr-3 font-medium">Ticket / Lead</th>
                  <th className="py-2 pr-3 font-medium">Customer</th>
                  <th className="py-2 pr-3 font-medium">Category</th>
                  <th className="py-2 pr-3 font-medium">Status</th>
                  <th className="py-2 pr-3 font-medium">Call</th>
                  <th className="py-2 font-medium text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {tickets.length === 0 ? (
                  <tr>
                    <td colSpan={6} className="py-8 text-center text-sm text-slate-500">
                      No tickets match the current filters.
                    </td>
                  </tr>
                ) : (
                  tickets.map((t) => (
                    <tr key={t.ticket_ref} className="hover:bg-slate-50/70">
                      <td className="tabular py-3 pr-3 text-xs">
                        <div className="font-medium text-slate-900">{t.ticket_ref}</div>
                        <div className="text-slate-500">{t.lead_ref}</div>
                      </td>
                      <td className="py-3 pr-3">
                        <div className="font-medium text-slate-900">{t.customer_name}</div>
                        <div className="tabular text-xs text-slate-500">{t.customer_phone}</div>
                      </td>
                      <td className="py-3 pr-3">
                        <CategoryBadge category={t.lead_category} />
                      </td>
                      <td className="py-3 pr-3 text-xs text-slate-700">{t.ticket_status}</td>
                      <td className="py-3 pr-3 text-xs text-slate-600">{t.call_status ?? "—"}</td>
                      <td className="py-3 text-right">
                        <div className="inline-flex items-center gap-2">
                          {t.lead_status === "READY_TO_CALL" && (
                            <button
                              type="button"
                              disabled={busyId === t.lead_id}
                              onClick={() => handleStartCall(t.lead_id)}
                              className="inline-flex items-center gap-1 rounded-lg bg-slate-900 px-2.5 py-1 text-xs font-medium text-white transition-transform duration-150 ease-out active:scale-[0.97] hover:bg-slate-800 disabled:opacity-50"
                            >
                              <PhoneCall className="size-3 shrink-0" />
                              Start Call
                            </button>
                          )}
                          <button
                            type="button"
                            onClick={() => setSelected(t)}
                            className="rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-xs font-medium text-slate-700 transition-transform duration-150 ease-out active:scale-[0.97] hover:bg-slate-50"
                          >
                            View Context
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </section>

        {/* Site Visit Appointments */}
        <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-[0_1px_2px_rgba(15,23,42,0.04)]">
          <h2 className="flex items-center gap-2 text-base font-semibold tracking-tight text-slate-900">
            <CalendarCheck className="size-4 shrink-0 text-slate-700" />
            Site Visit Appointments
          </h2>
          {appointments.length === 0 ? (
            <p className="mt-3 text-sm text-slate-500">No site visits booked yet.</p>
          ) : (
            <div className="mt-3 grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
              {appointments.map((a) => (
                <div key={a.id} className="rounded-lg border border-slate-200 p-3 text-xs">
                  <p className="font-medium text-slate-900">{a.customer_name}</p>
                  <p className="tabular text-slate-600">
                    {a.preferred_date} at {a.preferred_time}
                  </p>
                  <p className="tabular mt-1 text-slate-500">
                    Ref: {a.confirmation_reference} · {a.appointment_status}
                  </p>
                </div>
              ))}
            </div>
          )}
        </section>
      </main>

      {/* Ticket Detail Drawer (Initial + Post-Call Context) */}
      {selected && (
        <div className="fixed inset-0 z-30 flex justify-end bg-slate-900/30">
          <div className="flex h-dvh w-full max-w-lg flex-col bg-white shadow-xl">
            <div className="flex items-center justify-between border-b border-slate-200 px-5 py-4">
              <div>
                <h3 className="text-base font-semibold text-slate-900">{selected.customer_name}</h3>
                <p className="tabular text-xs text-slate-500">
                  {selected.ticket_ref} · {selected.lead_ref}
                </p>
              </div>
              <button
                type="button"
                aria-label="Close ticket drawer"
                onClick={() => setSelected(null)}
                className="inline-flex size-9 shrink-0 items-center justify-center rounded-lg border border-slate-200 text-slate-600 hover:bg-slate-50"
              >
                <X className="size-4 shrink-0" />
              </button>
            </div>
            <div className="flex-1 space-y-4 overflow-y-auto p-5 text-sm">
              <div className="rounded-xl bg-slate-50 p-3.5 text-xs space-y-1">
                <p className="font-semibold text-slate-800">Initial Enquiry (Frontend Form)</p>
                <p>Phone: {selected.customer_phone}</p>
                <p>Source: {selected.source}</p>
                <p>Purpose: {selected.purpose ?? "—"}</p>
                <p>Budget: {selected.budget ?? "—"}</p>
                <p>Preferred Visit Date: {selected.preferred_visit_date ?? "—"}</p>
                <p>Requirements: {selected.enquiry_notes ?? "—"}</p>
                <p>Approval Decision: {selected.approval_decision}</p>
              </div>
              <div className="rounded-xl border border-slate-200 p-3.5 text-xs space-y-1.5">
                <div className="flex items-center justify-between">
                  <p className="font-semibold text-slate-800">Post-Call Context</p>
                  <CategoryBadge category={selected.lead_category} />
                </div>
                <p>Config: {selected.configuration ?? "—"}</p>
                <p>Budget: {selected.budget ?? "—"}</p>
                <p>Timeline: {selected.purchase_timeline ?? "—"}</p>
                <p>Site Visit Interest: {selected.site_visit_interest ? "Yes" : "No / Unknown"}</p>
                <p>Objections: {selected.objections.join(", ") || "None noted"}</p>
                <p className="pt-1 text-slate-700">
                  <strong>Summary:</strong> {selected.summary ?? "Pending conversation analysis"}
                </p>
                <p className="text-slate-700">
                  <strong>Next Action:</strong> {selected.next_action}
                </p>
                {selected.recording_url && (
                  <a
                    href={selected.recording_url}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-block pt-1 font-medium text-sky-700 underline"
                  >
                    Open Call Recording
                  </a>
                )}
              </div>
              {selected.transcript && (
                <div className="rounded-xl border border-slate-200 p-3.5 text-xs">
                  <p className="mb-1.5 font-semibold text-slate-800">Conversation Transcript</p>
                  <p className="whitespace-pre-wrap leading-relaxed text-slate-600">
                    {selected.transcript}
                  </p>
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

function ClerkSalesDashboard() {
  const { isLoaded, isSignedIn, getToken } = useAuth();
  const { user } = useUser();
  const [token, setToken] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    if (!isLoaded || !isSignedIn) {
      setToken(null);
      return;
    }
    getToken().then((t) => {
      if (active) setToken(t);
    });
    return () => {
      active = false;
    };
  }, [isLoaded, isSignedIn, getToken]);

  if (!isLoaded) {
    return (
      <div className="min-h-dvh flex items-center justify-center bg-slate-50 text-sm text-slate-500">
        Checking authentication…
      </div>
    );
  }
  if (!isSignedIn) {
    return (
      <main className="min-h-dvh flex flex-col items-center justify-center gap-4 bg-slate-50 p-6">
        <div className="text-center">
          <h1 className="text-base font-semibold tracking-tight text-slate-900">
            PropertyConnect Sales Desk
          </h1>
          <p className="mt-1 text-xs text-slate-500">
            Sign in with Clerk to access enquiries and approve outbound AI calls.
          </p>
        </div>
        <SignIn routing="hash" forceRedirectUrl="/sales" />
      </main>
    );
  }
  if (!token) {
    return (
      <div className="min-h-dvh flex items-center justify-center bg-slate-50 text-sm text-slate-500">
        Verifying Clerk session…
      </div>
    );
  }
  const emailLabel = user?.primaryEmailAddress?.emailAddress ?? "Clerk Authenticated";
  return <DashboardBody auth={{ token }} emailLabel={emailLabel} getFreshToken={getToken} />;
}

export function SalesDashboard() {
  if (HAS_CLERK) {
    return <ClerkSalesDashboard />;
  }
  if (process.env.NEXT_PUBLIC_DEV_AUTH_BYPASS === "true") {
    const devEmail = process.env.NEXT_PUBLIC_DEV_USER_EMAIL ?? "sales@example.com";
    return <DashboardBody auth={{ devEmail }} emailLabel={`Dev Mode (${devEmail})`} />;
  }
  return (
    <main className="min-h-dvh flex items-center justify-center bg-slate-50 p-6">
      <div className="max-w-sm w-full rounded-2xl border border-slate-200 bg-white p-6 text-sm text-slate-700 shadow-sm">
        <h1 className="text-base font-semibold text-slate-900">Clerk Authentication Required</h1>
        <p className="mt-2 text-slate-600">
          Add{" "}
          <code className="rounded bg-slate-100 px-1">NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY</code> and{" "}
          <code className="rounded bg-slate-100 px-1">CLERK_SECRET_KEY</code> to{" "}
          <code className="rounded bg-slate-100 px-1">frontend/.env.local</code>, then restart the
          frontend server to sign in with Clerk.
        </p>
      </div>
    </main>
  );
}
