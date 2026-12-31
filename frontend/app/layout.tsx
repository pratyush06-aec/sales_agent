import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "PropertyConnect — Mahima Palm Springs",
  description: "Human-in-the-loop real estate lead acquisition and sales workspace.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-dvh antialiased">{children}</body>
    </html>
  );
}
