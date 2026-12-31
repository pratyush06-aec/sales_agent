import type { Metadata } from "next";
import { ClerkProvider } from "@clerk/nextjs";
import "./globals.css";

export const metadata: Metadata = {
  title: "PropertyConnect — Mahima Palm Springs",
  description: "Human-in-the-loop real estate lead acquisition and sales workspace.",
};

const clerkKey = process.env.NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY;

export default function RootLayout({ children }: { children: React.ReactNode }) {
  const body = (
    <html lang="en">
      <body className="min-h-dvh antialiased">{children}</body>
    </html>
  );
  return clerkKey ? (
    <ClerkProvider publishableKey={clerkKey} afterSignOutUrl="/sales/sign-in">
      {body}
    </ClerkProvider>
  ) : (
    body
  );
}
