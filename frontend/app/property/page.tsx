import Link from "next/link";
import { ArrowLeft, Calendar, CheckCircle2, MapPin, Ruler } from "lucide-react";
import { fetchPropertyFacts } from "@/services/customerApi";

export default async function PropertyDetailsPage() {
  const facts = await fetchPropertyFacts();

  return (
    <main className="min-h-dvh bg-[#F0F2F5] px-4 py-6 text-[#050505]">
      <div className="mx-auto max-w-2xl space-y-4">
        <Link
          href="/"
          className="inline-flex items-center gap-1.5 text-sm font-medium text-[#1877F2] hover:underline"
        >
          <ArrowLeft className="size-4 shrink-0" />
          Back to Feed
        </Link>

        <article className="overflow-hidden rounded-2xl bg-white shadow-sm">
          <div className="bg-slate-900 p-6 text-white">
            <p className="inline-flex items-center gap-1.5 text-xs text-slate-300">
              <MapPin className="size-3.5 shrink-0" />
              {facts.location.area}
            </p>
            <h1 className="mt-2 text-2xl font-semibold tracking-tight">{facts.project_name}</h1>
            <p className="mt-1 text-sm text-slate-300">{facts.property_type}</p>
          </div>

          <div className="space-y-5 p-6">
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
              <div className="rounded-xl border border-slate-200 p-3.5">
                <p className="text-xs text-slate-500">Configurations</p>
                <p className="mt-1 text-sm font-semibold">{facts.configurations.join(" & ")}</p>
              </div>
              <div className="rounded-xl border border-slate-200 p-3.5">
                <p className="flex items-center gap-1 text-xs text-slate-500">
                  <Ruler className="size-3.5 shrink-0" />
                  Flat Sizes
                </p>
                <p className="tabular mt-1 text-sm font-semibold">{facts.size_range_sqft.display}</p>
              </div>
              <div className="rounded-xl border border-slate-200 p-3.5">
                <p className="flex items-center gap-1 text-xs text-slate-500">
                  <Calendar className="size-3.5 shrink-0" />
                  Possession
                </p>
                <p className="mt-1 text-sm font-semibold">{facts.possession}</p>
              </div>
            </div>

            <div className="rounded-xl bg-slate-50 p-4">
              <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                Current Quoted Rate
              </p>
              <p className="tabular mt-1 text-xl font-semibold text-slate-900">
                {facts.pricing.display}
              </p>
              <p className="mt-1.5 text-xs leading-relaxed text-slate-600">
                {facts.pricing.disclaimer}
              </p>
            </div>

            <ul className="space-y-2 text-sm text-slate-700">
              <li className="flex items-start gap-2">
                <CheckCircle2 className="mt-0.5 size-4 shrink-0 text-emerald-600" />
                {facts.location.landmark}
              </li>
              <li className="flex items-start gap-2">
                <CheckCircle2 className="mt-0.5 size-4 shrink-0 text-emerald-600" />
                {facts.location.distance_note}
              </li>
              <li className="flex items-start gap-2">
                <CheckCircle2 className="mt-0.5 size-4 shrink-0 text-emerald-600" />
                Official amenities list, unit availability, and final cost sheet shared by our sales
                team upon enquiry.
              </li>
            </ul>

            <div className="flex flex-wrap gap-3 pt-2">
              <Link
                href="/enquiry"
                className="inline-flex flex-1 items-center justify-center rounded-lg bg-[#1877F2] px-5 py-2.5 text-sm font-semibold text-white transition-transform duration-150 ease-out active:scale-[0.97] hover:bg-[#166FE5]"
              >
                Submit Enquiry / Request Site Visit
              </Link>
              <Link
                href="/enquiry-status"
                className="inline-flex items-center justify-center rounded-lg border border-slate-200 bg-white px-4 py-2.5 text-sm font-medium text-slate-700 hover:bg-slate-50"
              >
                Check Status
              </Link>
            </div>
          </div>
        </article>
      </div>
    </main>
  );
}
