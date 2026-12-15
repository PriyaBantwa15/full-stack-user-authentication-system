import type { Metadata } from "next";

import { AuthInitializer } from "@/components/AuthInitializer";
import { Navbar } from "@/components/Navbar";

import "./globals.css";

export const metadata: Metadata = {
  title: "AuthVault — Full-Stack Authentication System",
  description:
    "Secure user authentication system built with Next.js App Router, Zustand, FastAPI, and PostgreSQL.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="min-h-screen antialiased">
        <AuthInitializer>
          <Navbar />
          <main className="mx-auto max-w-5xl px-4 py-8 sm:px-6">{children}</main>
        </AuthInitializer>
      </body>
    </html>
  );
}
