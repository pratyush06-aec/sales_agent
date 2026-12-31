import { SignIn } from "@clerk/nextjs";

export default function SalesSignInPage() {
  const hasClerk = Boolean(process.env.NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY);
  return (
    <main className="min-h-dvh flex items-center justify-center p-6 bg-slate-50">
      {hasClerk ? (
        <SignIn routing="hash" forceRedirectUrl="/sales" />
      ) : (
        <div className="max-w-sm w-full rounded-2xl border border-slate-200 bg-white p-6 text-sm text-slate-700 shadow-sm">
          <h1 className="text-base font-semibold text-slate-900">Clerk Sign-In Not Configured</h1>
          <p className="mt-2 text-slate-600">
            Add <code className="rounded bg-slate-100 px-1">NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY</code>{" "}
            in <code className="rounded bg-slate-100 px-1">frontend/.env.local</code> to enable live
            Clerk login.
          </p>
        </div>
      )}
    </main>
  );
}
